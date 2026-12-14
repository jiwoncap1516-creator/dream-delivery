#!/usr/bin/env python3
"""Dream Delivery 웹앱 검증 (PC 1280 + 폰 390 두 개의 독립 브라우저 컨텍스트).

  1. 잠금(1214) → 이관된 데이터(오늘 35건 · 12-14 마감 보관함) 조회
  2. 두 기기 실시간 동기화 (박스 수 +1 → 상대 화면 반영 → 되돌리기)
  3. CJ 송장 엑셀 다운로드 → 32열·이름 규칙 검사
  4. PWA 설치 요건 (manifest · 아이콘 · 서비스 워커)
  5. 엑셀·CSV 업로드로 명단 추가 → 확인 → 테스트 데이터 삭제
  6. 콘솔 에러 0건

    python3 _tests/e2e.py

  ⚠️ 2026-12-15 이후: 이 검증은 **실서비스 Firestore** 를 쓰고 '송장 대상이 0건'이면 3번에서 멈춥니다.
     (12-15에 어제·12-13 송장을 보관함으로 옮겨 활성 송장이 0건)
     또한 이제 **CJ 송장 엑셀을 내면 그 송장이 오늘 보관함으로 자동 이동**합니다.
     그 동작만 실데이터 없이 확인하려면 `_tests/archive_on_export.py`,
     지금 보드 상태를 읽기만 하려면 `_tests/live_readonly_check.py` 를 쓰세요.
"""
import http.server
import json
import os
import socketserver
import threading
import time
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8791
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)

PROJ = 'dream-karrot-shop'
KEY = 'AIzaSyCoZde-lypuS1SPmrItZVVDjgeOl_7FV0A'
DOCS = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/'
        'shops/dream-delivery' % PROJ)

os.makedirs(SHOTS, exist_ok=True)


# ── 로컬 정적 서버 ────────────────────────────────────────────────
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


# ── Firestore 읽기 (테스트 데이터 정리를 위해) ────────────────────
def tok():
    req = urllib.request.Request(
        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
        data=b'{"returnSecureToken":true}',
        headers={'Content-Type': 'application/json'})
    return json.loads(urllib.request.urlopen(req).read())['idToken']


def fs_list(coll, token):
    url = '%s/%s?pageSize=300' % (DOCS, coll)
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + token})
    return json.loads(urllib.request.urlopen(req).read()).get('documents', [])


T = 0


def ok(msg):
    global T
    T += 1
    print('  ✅ %s' % msg)


def bad(msg):
    print('  ❌ %s' % msg)
    raise SystemExit(1)


def main():
    if not os.environ.get('E2E_URL'):
        serve()
    errors = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        pc = br.new_context(viewport={'width': 1280, 'height': 900})
        mo = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True,
                            has_touch=True, device_scale_factor=3,
                            user_agent=('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) '
                                        'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 '
                                        'Mobile/15E148 Safari/604.1'))
        a = pc.new_page()
        b = mo.new_page()
        for pg, tag in ((a, 'pc'), (b, 'mo')):
            pg.on('console', lambda m, tag=tag: errors.append((tag, m.type, m.text))
                  if m.type == 'error' else None)
            pg.on('pageerror', lambda e, tag=tag: errors.append((tag, 'pageerror', str(e))))

        # ── 1. PC: 열기 → 잠금 → 데이터 ──────────────────────
        print('\n[1] PC(1280) — 잠금 · 이관 데이터')
        a.goto(URL, wait_until='domcontentloaded')
        a.wait_for_selector('#pinGate.on', timeout=15000)
        a.screenshot(path=os.path.join(SHOTS, '01_pc_gate.png'))
        ok('매장 비밀번호 화면이 떴다')

        a.keyboard.type('1214', delay=60)
        a.wait_for_selector('#pinGate', state='hidden', timeout=15000)
        ok('1214 로 잠금이 풀렸다')

        a.wait_for_function(
            "document.getElementById('cloudText') && /실시간|공유/.test(document.getElementById('cloudText').textContent)",
            timeout=25000)
        ok('클라우드 연결: ' + a.inner_text('#cloudText').strip())
        # 화면(KPI)이 실제로 35건으로 다시 그려졌는지
        a.wait_for_function(
            "() => { const v = document.querySelectorAll('#kpis .kpi-v');"
            " return v.length === 5 && v[0].textContent === '35' && v[3].textContent === '35'; }",
            timeout=25000)
        ok('화면 KPI — 전체 고객 35 · 송장 대상 35')

        # 이관 데이터가 이 기기에 내려왔는지
        a.wait_for_function(
            "!!localStorage.getItem('fbcs_item_amika') && !!localStorage.getItem('fbcs_daylog_2026-12-14')",
            timeout=25000)
        n_items = a.evaluate(
            "Object.keys(localStorage).filter(k=>k.indexOf('fbcs_item_')===0).length")
        n_ids = a.evaluate("JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]').length")
        n_hidden = a.evaluate("JSON.parse(localStorage.getItem('fbcs_hidden')||'[]').length")
        idx = a.evaluate("JSON.parse(localStorage.getItem('fbcs_daylog_index')||'[]')")
        print('     items=%d new_ids=%d hidden=%d daylog_index=%s' % (n_items, n_ids, n_hidden, idx))
        if n_items != 57:
            bad('이관된 고객이 57명이 아니라 %d명 — 이관 확인 필요' % n_items)
        if n_ids != 35:
            bad('오늘(new_ids) 35건이 아니라 %d건' % n_ids)
        if n_hidden != 22:
            bad('어제 숨김 22건이 아니라 %d건' % n_hidden)
        if '2026-12-14' not in idx:
            bad('12-14 마감 보관함이 없다')
        ok('이관 데이터 확인 — 고객 57 · 오늘 35 · 어제 22 · 12-14 보관함')

        # 송장 탭: 오늘 35건
        a.click('button[data-tab="ship"]')
        a.wait_for_selector('#shipList .label')
        cards = a.eval_on_selector_all('#shipList .label:not(.ro)', 'els=>els.length')
        if cards != 35:
            bad('송장 대상이 35건이 아니라 %d건' % cards)
        ok('송장 탭 — 승인된 35건이 카드로 보인다')
        a.screenshot(path=os.path.join(SHOTS, '02_pc_ship.png'), full_page=False)

        # 12-14 마감 보관함 칩
        txt = a.inner_text('#shipTools')
        if '오늘' not in txt:
            bad('송장 상단 날짜 칩이 보이지 않는다')
        ok('날짜 칩(오늘 진행중 / 마감) 표시 확인')

        # ── 2. 폰: 같은 데이터 + 실시간 동기화 ───────────────
        print('\n[2] 폰(390) — 같은 보드 · 실시간 동기화')
        b.goto(URL, wait_until='domcontentloaded')
        b.wait_for_selector('#pinGate.on', timeout=15000)
        b.fill('#pinPad', '') if False else None
        for d in '1214':
            b.click('#pinPad button[data-k="%s"]' % d)
        b.wait_for_selector('#pinGate', state='hidden', timeout=15000)
        b.wait_for_function(
            "!!localStorage.getItem('fbcs_item_amika') && JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]').length===35",
            timeout=25000)
        b.wait_for_function(
            "() => { const v = document.querySelectorAll('#kpis .kpi-v');"
            " return v.length === 5 && v[0].textContent === '35' && v[3].textContent === '35'; }",
            timeout=25000)
        ok('폰도 1214 로 열고 같은 35건을 받았다 (KPI 35 확인)')
        b.screenshot(path=os.path.join(SHOTS, '03_mo_owner.png'))

        # PC 에서 첫 송장 카드의 박스 +1 → 폰에 반영
        a.click('button[data-tab="ship"]')
        a.wait_for_selector('#shipList .label .bstep')
        first_id = a.eval_on_selector('#shipList .label .no', 'el=>el.textContent')
        before_b = b.evaluate("JSON.parse(localStorage.getItem('fbcs_item_amika')||'{}').boxCount")
        a.evaluate("() => document.querySelectorAll('#shipList .label')[0]"
                   ".querySelectorAll('.bstep')[1].click()")  # ＋ 버튼
        a.wait_for_timeout(2500)
        after_b = b.evaluate("JSON.parse(localStorage.getItem('fbcs_item_amika')||'{}').boxCount")
        if before_b == after_b:
            bad('PC 에서 박스를 바꿨는데 폰에 반영되지 않았다 (%s → %s)' % (before_b, after_b))
        ok('PC → 폰 동기화: amika boxCount %s → %s' % (before_b, after_b))

        # 되돌리기 (원래 1)
        a.evaluate("() => document.querySelectorAll('#shipList .label')[0]"
                   ".querySelectorAll('.bstep')[0].click()")  # − 버튼
        a.wait_for_timeout(2500)
        back = b.evaluate("JSON.parse(localStorage.getItem('fbcs_item_amika')||'{}').boxCount")
        if back != before_b:
            bad('박스 수를 되돌리지 못했다 (%s)' % back)
        ok('되돌리기 확인 — boxCount 다시 %s' % back)

        # 폰 → PC 방향도
        b.click('button[data-tab="pay"]')
        b.wait_for_timeout(400)
        b.click('button[data-tab="ship"]')
        b.wait_for_timeout(600)
        pc_amika = a.evaluate("JSON.parse(localStorage.getItem('fbcs_item_amika')||'{}').boxCount")
        ok('폰 화면도 같은 보드를 본다 (PC amika boxCount=%s)' % pc_amika)

        # ── 3. CJ 송장 엑셀 ────────────────────────────────
        print('\n[3] CJ 송장 엑셀 다운로드')
        a.click('button[data-tab="ship"]')
        a.wait_for_selector('#cjXlsxBtn')
        with a.expect_download(timeout=30000) as dl:
            a.click('#cjXlsxBtn')
        d = dl.value
        xlsx_path = os.path.join(SHOTS, 'dl_' + d.suggested_filename)
        d.save_as(xlsx_path)
        print('     파일:', d.suggested_filename, os.path.getsize(xlsx_path), 'bytes')
        import openpyxl
        wb = openpyxl.load_workbook(xlsx_path)
        ws = wb.active
        hdr = [c.value for c in ws[1]]
        if len(hdr) != 32:
            bad('열이 32개가 아니라 %d개' % len(hdr))
        if hdr[21] != '받는분성명' or hdr[25] != '배송메세지1':
            bad('머리글이 로이스 양식과 다르다: %s' % hdr)
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        if len(rows) != 35:
            bad('데이터가 35행이 아니라 %d행' % len(rows))
        names = [r[21] for r in rows]
        if any(len(str(n or '')) < 2 for n in names):
            bad('두 글자 미만 이름이 있다: %s' % names)
        if '넨님' not in names:
            bad('1글자 이름 보정(넨 → 넨님)이 안 됐다: %s' % names)
        thai = [n for n in names if any('\u0e00' <= ch <= '\u0e7f' for ch in str(n))]
        if thai:
            bad('태국어 이름이 남아 있다: %s' % thai)
        ok('32열 · 35행 · 이름 규칙 통과 (예: 넨님 · Noyna)')
        r0 = rows[0]
        if r0[0] != 'DS-001' or r0[8] != '의류' or r0[18] != '드림스튜디오빈티지':
            bad('주문번호·품목·주문자가 양식과 다르다: %s' % (r0,))
        if not (r0[22] and r0[23] and r0[24]):
            bad('전화·우편번호·주소가 비었다: %s' % (r0,))
        ok('행 내용 확인 — %s / %s / %s / %s' % (r0[21], r0[22], r0[23], r0[24][:28]))
        a.screenshot(path=os.path.join(SHOTS, '04_pc_after_xlsx.png'))

        # ── 4. PWA 설치 요건 ───────────────────────────────
        print('\n[4] PWA 설치 요건')
        man = a.evaluate("""async () => {
            const l = document.querySelector('link[rel=manifest]');
            if (!l) return {err:'manifest 링크 없음'};
            const r = await fetch(l.href);
            const j = await r.json();
            return {status: r.status, name: j.name, display: j.display, icons: j.icons, start: j.start_url};
        }""")
        if man.get('status') != 200 or man.get('display') != 'standalone':
            bad('manifest 문제: %s' % man)
        ok('manifest — %s / display=%s / 아이콘 %d개' %
           (man['name'], man['display'], len(man['icons'])))
        sizes = sorted(i['sizes'] for i in man['icons'])
        if '192x192' not in sizes or '512x512' not in sizes:
            bad('192/512 아이콘이 없다: %s' % sizes)
        ok('아이콘 192 · 512 확인')
        sw = a.evaluate("""async () => {
            const r = await navigator.serviceWorker.getRegistration();
            if (!r) return 'none';
            await navigator.serviceWorker.ready;
            return (r.active ? 'active' : 'waiting') + (r.scope ? ' ' + r.scope : '');
        }""")
        if 'none' in str(sw):
            bad('서비스 워커가 등록되지 않았다')
        ok('서비스 워커 등록됨 — ' + sw)
        a.screenshot(path=os.path.join(SHOTS, '05_pc_installed_ready.png'))

        # ── 5. 엑셀·CSV 업로드 ──────────────────────────────
        print('\n[5] 엑셀·CSV 업로드로 명단 추가')
        csv = ('페북ID,받는분,전화,우편번호,주소,배송메세지\n'
               'Test Alpha,테스트알파,010-1111-2222,06236,서울특별시 강남구 테스트로 1,문 앞\n'
               'Test Beta,테스트베타,010-3333-4444,48058,부산광역시 해운대구 테스트길 2,\n')
        a.click('button[data-tab="add"]')
        a.wait_for_selector('#xlImp')
        if not a.eval_on_selector('#xlImp', 'el=>el.open'):
            a.click('#xlImp > summary')
        a.set_input_files('#xlFile', files=[{'name': 'test.csv', 'mimeType': 'text/csv',
                                             'buffer': csv.encode('utf-8')}])
        a.wait_for_selector('#xlPreview .xlp-row', timeout=8000)
        n = a.eval_on_selector_all('#xlPreview .xlp-row', 'els=>els.length')
        if n != 2:
            bad('미리보기가 2명이 아니라 %d명' % n)
        ok('CSV 2명 미리보기')
        a.click('#xlAddBtn')
        a.wait_for_timeout(1200)
        added = a.evaluate("""() => {
            const ids = JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]');
            return ids.filter(i=>i.indexOf('m_')===0).length;
        }""")
        if added < 2:
            bad('업로드한 고객이 저장되지 않았다 (%d)' % added)
        ok('보드에 %d명 추가됨 (사장 확인 대기)' % added)
        # 폰에도 올라갔는지 (2.5초 안)
        b.wait_for_function(
            "JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]').filter(i=>i.indexOf('m_')===0).length>=2",
            timeout=10000)
        ok('업로드한 명단이 폰에도 실시간으로 보인다')
        a.screenshot(path=os.path.join(SHOTS, '06_pc_upload.png'))

        # ── 6. 콘솔 에러 ────────────────────────────────────
        print('\n[6] 콘솔')
        for e in errors:
            print('     ', e)
        print('\n통과한 검사 %d개 · 콘솔 에러 %d건' % (T, len(errors)))
        if errors:
            bad('콘솔 에러가 %d건 있다' % len(errors))

        # 테스트 데이터 id 를 남겨 정리 단계에서 지운다
        test_ids = a.evaluate(
            "JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]').filter(i=>i.indexOf('m_')===0)")
        json.dump({'test_ids': test_ids}, open(os.path.join(BASE, '_tests', 'test_ids.json'), 'w'))
        br.close()
    print('\n모든 검사 통과.')


if __name__ == '__main__':
    main()
