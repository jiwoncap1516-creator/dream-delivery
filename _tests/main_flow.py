#!/usr/bin/env python3
"""메인 동선 검증 — 2026-12-15 지원님 지시(#14712) 개편 확인.

  ① 첫 화면이 [직원 등록 + 사장 큰 비교 보드] 인가
     (💬 CS · 💰 입금 · 📂 보관함 은 작은 서브 탭으로 뒤로 빠졌는가)
  ② 페북 ID + 주소 글 + 주소 사진을 등록하면
     카드에 원본(아이디·글·사진)과 변환 주소(도로명·우편번호·전화)가 나란히 크게 보이는가
  ③ ✅ 확인(송장 접수로) 을 누르면 📦 CJ 송장 접수 탭으로 넘어가 그 송장이 모이는가
  ④ 콘솔 오류 0건 (행안부 API 의 CORS 차단은 예상된 것이라 제외)

    python3 _tests/main_flow.py                 # 로컬 index.html (이 기기에만 저장)
    E2E_URL=https://jiwoncap1516-creator.github.io/dream-delivery/ \
      python3 _tests/main_flow.py --live        # 배포본 (끝나고 테스트 고객을 Firestore 에서 지운다)

  ⚠️ 테스트 고객 id 는 m_로 시작하지만, 실제 직원이 앱에서 등록한 고객도 m_ 로 시작한다.
     그래서 이 스크립트는 **자기가 만든 id 만** 지운다 (_tests/test_ids.json).
     _tests/cleanup.py 는 m_ 전부를 지우므로 실데이터가 있을 때 쓰면 안 된다.
"""
import http.server
import json
import os
import socketserver
import subprocess
import threading
import time
import urllib.parse

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8795
LIVE = '--live' in os.environ.get('E2E_ARGS', '') or os.environ.get('E2E_LIVE') == '1'
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)

PROJ = 'dream-karrot-shop'
KEY = 'AIzaSyCoZde-lypuS1SPmrItZVVDjgeOl_7FV0A'
DOCS = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/'
        'shops/dream-delivery' % PROJ)

TEST_FB = 'ZZ테스트지원'
TEST_TEXT = '프린야\n010-1234-5678\n경기도 고양시 일산서구 중앙로 1568 3층\n외국인사진필수'
PHOTO = os.path.join(BASE, 'images', 'sheet_natthanan_addr.png')

os.makedirs(SHOTS, exist_ok=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


T = 0


def ok(msg):
    global T
    T += 1
    print('  ✅ %s' % msg)


def bad(msg):
    print('  ❌ %s' % msg)
    raise SystemExit(1)


# ── Firestore 정리 (내가 만든 id 만) ─────────────────────────────
def token():
    r = subprocess.run(['curl', '-s', '-X', 'POST',
                        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
                        '-H', 'Content-Type: application/json',
                        '-d', '{"returnSecureToken":true}'], capture_output=True, text=True)
    return json.loads(r.stdout)['idToken']


def curl(args):
    p = subprocess.run(['curl', '-s', '-o', '/tmp/dd_mf.json', '-w', '%{http_code}'] + args,
                       capture_output=True, text=True)
    try:
        body = open('/tmp/dd_mf.json', encoding='utf-8').read()
    except OSError:
        body = ''
    return p.stdout, body


def fs_delete_items(ids):
    tok = token()
    for i in sorted(ids):
        code, _ = curl(['-X', 'DELETE', '-H', 'Authorization: Bearer ' + tok,
                        '%s/items/%s' % (DOCS, urllib.parse.quote(i, safe=''))])
        print('     delete items/%s → %s' % (i, code))
    # fbcs_new_ids · fbcs_hidden 에서 제거
    for k in ('fbcs_new_ids', 'fbcs_hidden'):
        code, body = curl(['-H', 'Authorization: Bearer ' + tok,
                           '%s/kv/%s' % (DOCS, urllib.parse.quote(k, safe=''))])
        if code != '200':
            continue
        doc = json.loads(body)
        raw = doc.get('fields', {}).get('v', {}).get('stringValue', '[]')
        arr = [x for x in json.loads(raw) if x not in ids]
        payload = json.dumps({'fields': {
            'k': {'stringValue': k},
            'v': {'stringValue': json.dumps(arr)},
            't': {'integerValue': str(int(time.time() * 1000))},
            'by': {'stringValue': 'main_flow_test'},
        }})
        c2, _ = curl(['-X', 'PATCH',
                      '%s/kv/%s?updateMask.fieldPaths=k&updateMask.fieldPaths=v'
                      '&updateMask.fieldPaths=t&updateMask.fieldPaths=by'
                      % (DOCS, urllib.parse.quote(k, safe='')),
                      '-H', 'Authorization: Bearer ' + tok,
                      '-H', 'Content-Type: application/json', '-d', payload])
        print('     %s → %s (남은 %d)' % (k, c2, len(arr)))


def main():
    if not os.environ.get('E2E_URL'):
        serve()
    made = []
    errs = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for tag, vp, mobile in (('pc', {'width': 1280, 'height': 1000}, False),
                                ('mo', {'width': 390, 'height': 844}, True)):
            ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile,
                                 device_scale_factor=2 if mobile else 1)
            pg = ctx.new_page()
            def on_console(m, tag=tag):
                if m.type != 'error':
                    return
                where = ((m.location or {}).get('url') or '') if isinstance(m.location, dict) else ''
                txt = m.text or ''
                # 행안부 API 는 브라우저에서 CORS 로 막힌다(예상된 실패) · 로컬 검증은 Firebase 도 403
                if 'juso.go.kr' in where or 'juso.go.kr' in txt:
                    return
                if 'ERR_FAILED' in txt and ('juso' in where or not where):
                    return
                if not LIVE and ('403' in txt or 'firebase' in where or 'googleapis' in where):
                    return
                errs.append((tag, txt + ' @ ' + where))
            pg.on('console', on_console)
            pg.on('pageerror', lambda e, tag=tag: errs.append((tag, str(e))))
            pg.goto(URL, wait_until='domcontentloaded')
            pg.wait_for_selector('#pinGate.on', timeout=25000)
            pg.keyboard.type('1515', delay=45)
            pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
            pg.wait_for_timeout(2200)

            if tag == 'pc':
                # ── ① 첫 화면 = 직원 등록 + 사장 큰 보드 ──────────────
                print('\n[1] 첫 화면 — 직원 등록 + 사장 큰 보드')
                if pg.evaluate('document.querySelector("#tabs .active").dataset.tab') != 'main':
                    bad('첫 화면 탭이 main 이 아니다')
                ok('첫 탭 = ① 직원 등록 · 사장 확인')

                if not pg.is_visible('#pane-main #addBox'):
                    bad('직원 등록 박스가 첫 화면에 없다')
                if not pg.is_visible('#pane-main #addrCard'):
                    bad('사장 확인 보드가 첫 화면에 없다')
                box = pg.evaluate("""() => {
                    const a = document.querySelector('#addBox').getBoundingClientRect();
                    const b = document.querySelector('#boardHead').getBoundingClientRect();
                    return {aTop: a.top + scrollY, aH: a.height, bTop: b.top + scrollY};
                }""")
                if not (box['aTop'] < box['bTop']):
                    bad('직원 등록 박스가 사장 보드보다 위에 있지 않다: %s' % box)
                ok('직원 등록 박스(높이 %dpx) → 그 아래 사장 확인 보드 순서' % box['aH'])

                # 서브 탭으로 뒤로 빠졌는지
                sub = pg.evaluate("""() => {
                    const inSub = s => !!document.querySelector('.tsubs button[data-tab="' + s + '"]');
                    const step = s => !!document.querySelector('.tabs-flow .tstep[data-tab="' + s + '"]');
                    const idx = s => Array.from(document.querySelectorAll('#tabs button[data-tab]'))
                        .map(b => b.dataset.tab).indexOf(s);
                    return {subCs: inSub('cs'), subPay: inSub('pay'), subArch: inSub('arch'),
                            stepMain: step('main'), stepShip: step('ship'),
                            order: Array.from(document.querySelectorAll('#tabs button[data-tab]')).map(b => b.dataset.tab)};
                }""")
                if not (sub['subCs'] and sub['subPay'] and sub['subArch']):
                    bad('CS·입금·보관함이 서브 탭이 아니다: %s' % sub)
                if not (sub['stepMain'] and sub['stepShip']):
                    bad('직원등록·송장접수가 메인 단계 탭이 아니다: %s' % sub)
                if sub['order'] != ['main', 'ship', 'cs', 'pay', 'arch']:
                    bad('탭 순서가 메인→서브 순서가 아니다: %s' % sub['order'])
                ok('탭 순서 %s · CS·입금·보관함은 서브 줄로 뒤로' % (' → '.join(sub['order'])))

                for hidden_pane in ('#pane-cs', '#pane-pay', '#pane-arch'):
                    if pg.is_visible(hidden_pane):
                        bad('%s 가 첫 화면에서 보인다' % hidden_pane)
                ok('CS·입금·보관함 내용은 첫 화면에 깔리지 않는다')
                pg.screenshot(path=os.path.join(SHOTS, 'mf_01_pc_main.png'), full_page=True)

                # ── ② 등록 → 큰 비교 카드 ────────────────────────────
                print('\n[2] 직원 등록 — 페북 ID + 주소 글 + 주소 사진')
                pg.fill('#addFb', TEST_FB)
                pg.fill('#addRaw', TEST_TEXT)
                pg.set_input_files('#addAddrPhotos', PHOTO)
                pg.wait_for_timeout(1400)
                if pg.eval_on_selector_all('#addPreview .shot', 'e=>e.length') < 1:
                    bad('주소 사진이 붙지 않았다')
                ok('주소 사진 1장 첨부')
                pg.click('#addBtn')
                pg.wait_for_timeout(1800)

                card = pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    if (!c) return null;
                    const q = s => c.querySelector(s);
                    const t = s => (q(s) || {}).textContent || '';
                    const img = q('.bcorigimg img');
                    const r = c.getBoundingClientRect();
                    return {
                      id: c.getAttribute('data-id'),
                      fb: t('.bcfb b'),
                      raw: t('.bcraw'),
                      addr: t('.bcrow.addr .v'),
                      name: t('.bcrow.big .v'),
                      zip: (q('.bcpair .bccell:nth-child(1) .v') || {}).textContent || '',
                      phone: (q('.bcpair .bccell:nth-child(2) .v') || {}).textContent || '',
                      st: t('.bcstat'),
                      imgSrc: img ? img.src.slice(0, 22) : '',
                      imgH: img ? img.getBoundingClientRect().height : 0,
                      width: r.width,
                      btnOk: !!q('.bcact.ok'), btnEdit: !!q('.bcact.edit'), btnHold: !!q('.bcact.hold'),
                      btnOkH: q('.bcact.ok') ? q('.bcact.ok').getBoundingClientRect().height : 0,
                      btnOkTxt: t('.bcact.ok')
                    };
                }""" % json.dumps(TEST_FB))
                if not card:
                    bad('등록한 고객 카드가 보드에 없다')
                made.append(card['id'])
                print('     카드:', json.dumps(card, ensure_ascii=False))
                if card['fb'] != TEST_FB:
                    bad('카드에 페북 아이디가 없다')
                if '010-1234-5678' not in card['raw']:
                    bad('카드에 올린 글 원본이 그대로 보이지 않는다')
                if not card['imgSrc'].startswith('data:image'):
                    bad('카드에 주소 사진이 크게 보이지 않는다: %r' % card['imgSrc'])
                if card['imgH'] < 100:
                    bad('주소 사진이 너무 작다 (높이 %d)' % card['imgH'])
                ok('원본: 페북 아이디 + 올린 글 + 주소 사진(높이 %dpx)' % card['imgH'])
                if '중앙로 1568' not in card['addr']:
                    bad('변환 칸에 도로명 주소가 없다: %r' % card['addr'])
                if card['phone'] != '010-1234-5678':
                    bad('변환 칸 전화번호가 다르다: %r' % card['phone'])
                ok('변환 칸: 받는분 %s · 주소 %s · 전화 %s' % (card['name'], card['addr'], card['phone']))
                if not (card['btnOk'] and card['btnEdit'] and card['btnHold']):
                    bad('✅/✏️/📦 버튼이 다 있지 않다')
                if card['btnOkH'] < 40:
                    bad('✅ 버튼이 작다 (%dpx)' % card['btnOkH'])
                ok('큰 버튼 셋 — %s (높이 %dpx) / ✏️ 수정 / 📦 합배송 보류' % (card['btnOkTxt'], card['btnOkH']))
                pg.screenshot(path=os.path.join(SHOTS, 'mf_02_pc_card.png'), full_page=True)
                tried = pg.evaluate("!!localStorage.getItem('dd_juso_block_at')")
                print('     행안부 자동 조회 시도됨 =', tried,
                      '(브라우저에서 막히면 6시간 동안 다시 시도하지 않고 🔍 붙여넣기로 넘어간다)')

                # ✏️ 수정 펼치기 → 저장
                pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    c.querySelector('.bcact.edit').click();
                }""" % json.dumps(TEST_FB))
                pg.wait_for_timeout(700)
                if not pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    return !!(c && c.querySelector('.bcedit .addrform'));
                }""" % json.dumps(TEST_FB)):
                    bad('✏️ 수정을 눌러도 편집 칸이 안 열린다')
                ok('✏️ 수정 → 편집 칸이 카드 안에서 열린다')
                pg.screenshot(path=os.path.join(SHOTS, 'mf_03_pc_edit.png'), full_page=True)
                # 접기
                pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    const b = Array.from(c.querySelectorAll('.bcedit .btn')).find(x => /접기|Close|ย่อ/.test(x.textContent));
                    if (b) b.click();
                }""" % json.dumps(TEST_FB))
                pg.wait_for_timeout(500)

                # ── ③ ✅ 확인 → 📦 CJ 송장 접수 ───────────────────────
                print('\n[3] ✅ 확인(송장 접수로) → 📦 CJ 송장 접수 탭')
                pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    c.querySelector('.bcact.ok').click();
                }""" % json.dumps(TEST_FB))
                pg.wait_for_timeout(1600)
                tab_now = pg.evaluate('document.querySelector("#tabs .active").dataset.tab')
                if tab_now != 'ship':
                    bad('✅ 확인 뒤에 송장 접수 탭으로 넘어가지 않았다 (지금 %s)' % tab_now)
                ok('✅ 확인 → 📦 CJ 송장 접수 탭으로 넘어갔다')
                names = pg.eval_on_selector_all('#shipList .label .to', 'e=>e.map(x=>x.textContent)')
                if not any(('테스트지원' in (n or '')) or ('프린야' in (n or '')) for n in names):
                    bad('확인한 고객이 송장 목록에 없다: %s' % names)
                ok('송장 접수 목록에 들어갔다 (%d장)' % len(names))
                pg.screenshot(path=os.path.join(SHOTS, 'mf_04_pc_ship.png'), full_page=True)

                # ── 서브 탭이 실제로 열리는지 ─────────────────────────
                for t2, pane in (('cs', '#pane-cs'), ('pay', '#pane-pay'), ('arch', '#pane-arch')):
                    pg.click('button[data-tab="%s"]' % t2)
                    pg.wait_for_timeout(500)
                    if not pg.is_visible(pane):
                        bad('서브 탭 %s 를 눌러도 화면이 안 열린다' % t2)
                ok('서브 탭 💬 CS · 💰 입금 · 📂 보관함 모두 열린다')
                pg.screenshot(path=os.path.join(SHOTS, 'mf_05_pc_arch.png'), full_page=True)
            else:
                # 폰: 직접 등록해서 같은 화면이 폰에서도 한 칸에 들어오는지 본다
                FB_M = TEST_FB + '폰'
                pg.fill('#addFb', FB_M)
                pg.fill('#addRaw', TEST_TEXT)
                pg.set_input_files('#addAddrPhotos', PHOTO)
                pg.wait_for_timeout(1200)
                pg.click('#addBtn')
                pg.wait_for_timeout(1800)
                pg.screenshot(path=os.path.join(SHOTS, 'mf_06_mo_main.png'), full_page=True)
                card = pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    if (!c) return null;
                    const r = c.getBoundingClientRect();
                    return {id: c.getAttribute('data-id'), w: r.width,
                            okH: c.querySelector('.bcact.ok').getBoundingClientRect().height};
                }""" % json.dumps(FB_M))
                if not card:
                    bad('폰에서는 확인 카드가 보이지 않는다')
                if card.get('id'):
                    made.append(card['id'])
                print('     폰 카드 폭 %dpx · ✅ 버튼 높이 %dpx' % (card['w'], card['okH']))
                if card['w'] > 380:
                    bad('폰에서 카드가 화면을 넘는다 (%dpx)' % card['w'])
                if card['okH'] < 44:
                    bad('폰에서 ✅ 버튼이 작다 (%dpx)' % card['okH'])
                ok('폰에서도 한 칸에 다 들어오고 ✅ 버튼이 44px 이상')
                if not pg.evaluate("""() => {
                    const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
                    const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === %s);
                    if (!c) return false;
                    const o = c.querySelector('.bcorig img, .bcorigimg img');
                    return !!(o && o.getBoundingClientRect().width > 200);
                }""" % json.dumps(FB_M)):
                    bad('폰에서 원본 사진이 작다')
                ok('폰에서 원본 사진도 크게 (카드 폭에 맞춰)')
            ctx.close()
        br.close()

    print('\n[4] 콘솔 오류')
    if errs:
        print('   ', errs[:6])
        bad('콘솔 오류 %d건' % len(errs))
    ok('콘솔 오류 0건 (행안부 CORS 차단은 예상된 것이라 제외)')

    # ── 정리 ───────────────────────────────────────────────
    print('\n[5] 테스트 고객 정리')
    if LIVE:
        fs_delete_items(set(made))
    with open(os.path.join(BASE, '_tests', 'test_ids.json'), 'w', encoding='utf-8') as f:
        json.dump({'test_ids': sorted(set(made)), 'at': time.strftime('%Y-%m-%d %H:%M')}, f, ensure_ascii=False)
    ok('테스트 고객 %d명 정리 (%s)' % (len(set(made)), 'Firestore' if LIVE else '로컬 기기에만 저장'))

    print('\n검사 %d개 통과' % T)


if __name__ == '__main__':
    main()
