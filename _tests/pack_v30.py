#!/usr/bin/env python3
"""📦 드림택배 v30 — 아침 포장 통합 보드 로컬 점검

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`, `shops/dream-sales/**`)는 읽지도 쓰지도 않는다.
· `window.DDCloud.readShopColl` 만 가짜 문서(드림 정산 sales/keep/kv)로 바꿔 끼운다.
· 확인 항목
  A. 직원 1515 첫 화면 = 📦 아침 포장 통합 보드 (탭 4개 · 요약 · 필터 칩 5개 · 안내 1줄 · 큰 카드)
     · 드림 정산 당일 고객 분류표 규칙 (오늘 판매 + 마감 안 된 날의 미포장 + 킵 장부 / 마감된 날·packed 제외)
     · sb_ai_tags 연동 (paid · check · delivery · cs) + 기본값 (주소 있는 손님 발송 · hold 면 킵 · 열린 CS)
  B. 카드 워터마크 (발송 청록 / 킵요청 앰버 · overflow:hidden · pointer-events:none)
  C. 🤖 AI 큰 체크 3줄 토글 (입금확인 · 발송요청 → 워터마크 실시간 교체 · CS필요) · 저장(로컬) · 새로고침 유지
  D. 필터 칩 5개 (전체 / AI 체크완료 / 확인필요 / 발송요청 / CS필요) — 보이는 카드 · 개수
  E. 하단 ✅ 포장완료 토글 · 📦 킵 토글 (발송요청 OFF + 워터마크 + 앰버 활성)
  F. 기존 v29 회귀 — 🚚 발송 요청 보드 · ✍️ 택배 입력란(별도 탭 · 입력값 유지) · 💬 CS 확인 큰 팝업
     · 사장 3535 화면(실제 작업 / 🤖 AI 테스트) 그대로
  G. 390px · 320px 가로 넘침 0 · 잘림 0 · 한/태/영 사전 키 동일 · 태국어·영어 화면 한국어 0
  H. 빈 목록 · 불러오기 실패 → 다시 불러오기
"""
import datetime
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8840
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
YEST = (NOW - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
OLD = (NOW - datetime.timedelta(days=2)).strftime('%Y-%m-%d')


def sale(sid, date, no, fb, tt, amount, paid='unpaid', extra=None):
    rec = {'id': sid, 'seller': 's1', 'paid': paid, 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    if extra:
        rec.update(extra)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


def build_fake():
    sales = [
        sale('s_1797990000001_a', YEST, '1', 'Anna Pack', 'AnnaTT', 0),
        sale('s_1797990000002_b', YEST, '2', 'Bobby Pack', 'BobbyTT', 9000),
        sale('s_1797990000003_c', YEST, '10', 'Chai Keep', 'ChaiTT', 8000),
        sale('s_1797990000004_d', YEST, '41', 'Dada Big', 'DadaTT', 60000),
        sale('s_1797990000005_e', YEST, '5', 'Echo Hold', 'EchoTT', 10000),
        sale('s_1797990000006_f', YEST, '6', 'Fon CS', 'FonTT', 10000),
        sale('s_1797990000007_g', YEST, '7', 'Gina Paid', 'GinaTT', 10000),
        sale('s_1797990000008_h', YEST, '9', 'Hana Check', 'HanaTT', 10000),
        sale('s_1797990000009_a', YEST, '68', 'Anna Pack', 'AnnaTT', 8000),
        sale('s_1797990000010_b', YEST, '8', 'Bobby Pack', 'BobbyTT', 7000),
        sale('s_1797990000011_c', YEST, '70', 'Chai Keep', 'ChaiTT', 12000),
        sale('s_1797990000012_d', YEST, '65', 'Dada Big', 'DadaTT', 45000),
        # 마감된 날(daylog index 포함) — 오늘 분류표에 나오면 안 된다
        sale('s_1797980000001_x', OLD, '99', 'Old Closed', 'OldTT', 9000),
        sale('s_1797980000002_y', OLD, '98', 'Old Packed', 'OldP', 9000, extra={'packed': True, 'done': True}),
    ]
    keep = [
        # 판매표에 없는 킵 장부 상품 (마감 안 된 날 = 어제) → 이 손님도 카드로 나와야 한다
        {'k': 'fb:ivy keep', 'v': json.dumps({'fb': 'Ivy Keep', 'tt': 'IvyTT', 'items': [
            {'saleId': 's_keep_only_1', 'no': '50', 'amount': 7000, 'date': YEST, 'paid': 'unpaid',
             'fb': 'Ivy Keep', 'tt': 'IvyTT', 'seller': 's1'}]}, ensure_ascii=False)},
        # 마감된 날의 킵 상품 → 빠져야 한다
        {'k': 'fb:old closed', 'v': json.dumps({'fb': 'Old Closed', 'tt': 'OldTT', 'items': [
            {'saleId': 's_old_keep_1', 'no': '97', 'amount': 5000, 'date': OLD, 'paid': 'unpaid',
             'fb': 'Old Closed', 'tt': 'OldTT', 'seller': 's1'}]}, ensure_ascii=False)},
    ]
    kv = [
        {'k': 'sb_daylog_index', 'v': json.dumps([OLD])},
        {'k': 'sb_cls_index', 'v': json.dumps([])},
        {'k': 'sb_ai_tags', 'v': json.dumps({
            'fb:anna pack': {'tag': 'paid', 'delivery': True, 'note': 'test'},
            'fb:gina paid': {'tag': 'paid', 'note': 'test'},
            'fb:hana check': {'tag': 'check', 'note': 'test'},
            'fb:fon cs': {'tag': 'none', 'cs': True, 'note': 'test'},
        }, ensure_ascii=False)},
        {'k': 'sb_hold_by_fb', 'v': json.dumps({'fb:echo hold': {'at': '2026-12-22T10:00:00Z'}})},
    ]
    return {'sales': sales, 'keep': keep, 'kv': kv}


FAKE = build_fake()

# 드림택배 쪽 기존 자료 (주소 있는 손님 → 발송요청 기본값 / 열린 CS)
SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const items = [
    { id: 'it_bobby', fb: 'Bobby Pack', name: 'Bobby', phone: '010-1111-2222', zip: '10001',
      address: '서울시 어딘가 1', msg: '', raw: '', approved: true, ownerAt: '2026-12-17T09:10:00+09:00', hold: false, csNeed: false,
      cs: 'todo', addedAt: '2026-12-22T10:00:00+09:00' },
    { id: 'it_dada', fb: 'Dada Big', name: 'Dada', phone: '010-2222-3333', zip: '10002',
      address: '부산시 어딘가 2', msg: '', raw: '', approved: false, hold: false, csNeed: false,
      cs: 'todo', addedAt: '2026-12-22T10:00:00+09:00' }
  ];
  items.forEach(c => localStorage.setItem('fbcs_item_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(c => c.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  const cs = { id: 'cs_hana', kind: 'cs', fb: 'Hana Check', name: '', phone: '', zip: '', address: '',
    amount: 10000, paid: null, issue: '주소 확인 부탁', raw: '', photos: [], csNeed: true, cs: 'todo',
    csAt: '2026-12-22T10:00:00+09:00', csDoneAt: null, note: 'test' };
  localStorage.setItem('fbcs_cs_cs_hana', JSON.stringify(cs));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(['cs_hana']));
}"""


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H)
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=(w < 600), has_touch=(w < 600),
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul',
                         service_workers='block')

    def route(r):
        if any(b in r.request.url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def attach_err(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        ERRS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def unlock(pg, pin='1515', seed=True, fake=None, mode='ok'):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if seed:
        pg.evaluate(SEED)
    data = FAKE if fake is None else fake
    pg.evaluate("""(arg) => {
      window.__p30calls = 0;
      window.DDCloud.readShopColl = function (shop, coll) {
        window.__p30calls++;
        if (arg.mode === 'err') return Promise.resolve(null);
        if (arg.mode === 'fail_then_ok' && window.__p30calls <= 3) return Promise.resolve(null);
        if (arg.mode === 'empty') return Promise.resolve([]);
        return Promise.resolve(arg.data[coll] || []);
      };
    }""", {'data': data, 'mode': mode})
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1200)


def over_x(pg):
    return pg.evaluate("""() => {
      const w = document.documentElement.clientWidth;
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > w + 1.5 || b.left < -0.5)) {
          const p = e.parentElement;
          const scrollable = p && getComputedStyle(p).overflowX !== 'visible';
          if (!scrollable) bad.push((e.className || e.tagName).toString().slice(0, 48) + ' ' + Math.round(b.right));
        }
      });
      return { w: w, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 6) };
    }""")


def clipped(pg, sels):
    return pg.evaluate("""(sels) => {
      const out = [];
      sels.forEach(sel => document.querySelectorAll(sel).forEach(e => {
        const cs = getComputedStyle(e);
        if (cs.display === 'none' || e.offsetWidth === 0) return;
        if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible' && cs.textOverflow !== 'ellipsis')
          out.push(sel + ' "' + (e.innerText || '').replace(/\\n/g, ' ').slice(0, 30) + '"');
        if (e.scrollHeight > e.clientHeight + 1 && cs.overflowY === 'hidden' && !e.querySelector('.p30-wm'))
          out.push(sel + ' H "' + (e.innerText || '').replace(/\\n/g, ' ').slice(0, 30) + '"');
      }));
      return out.slice(0, 8);
    }""", sels)


def card(pg, key):
    return '.p30-card[data-key="%s"]' % key


def cards(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('.p30-card')).map(c => ({
      key: c.getAttribute('data-key'), mode: c.getAttribute('data-mode'),
      name: (c.querySelector('.p30-name') || {}).innerText || '',
      amt: (c.querySelector('.p30-amt') || {}).innerText || '',
      wm: (c.querySelector('.p30-wm span') || {}).innerText || '',
      wmFs: (c.querySelector('.p30-wm span') ? parseFloat(getComputedStyle(c.querySelector('.p30-wm span')).fontSize) : 0),
      wmColor: (c.querySelector('.p30-wm span') ? getComputedStyle(c.querySelector('.p30-wm span')).color : ''),
      state: (c.querySelector('.p30-state') || {}).innerText || '',
      pay: c.querySelector('.p30-chk.pay').classList.contains('on'),
      ship: c.querySelector('.p30-chk.ship').classList.contains('on'),
      cs: c.querySelector('.p30-chk.cs').classList.contains('on'),
      packed: c.querySelector('.p30-pack').classList.contains('packed'),
      packTxt: (c.querySelector('.p30-pack') || {}).innerText || '',
      keepOn: c.querySelector('.p30-keep').classList.contains('on'),
      fee: (c.querySelector('.p30-fee') || {}).innerText || '',
      items: Array.from(c.querySelectorAll('.p30-item')).map(i => i.innerText.replace(/\\n/g, ' '))
    }))""")


def chip_counts(pg):
    return pg.evaluate("""() => Object.fromEntries(Array.from(document.querySelectorAll('.p30-chip')).map(c => [c.getAttribute('data-f'), parseInt(c.querySelector('b').innerText, 10)]))""")


def visible_keys(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('.p30-card')).filter(c => c.offsetParent !== null).map(c => c.getAttribute('data-key'))""")


def click_chip(pg, f):
    pg.click('.p30-chip[data-f="%s"]' % f)
    pg.wait_for_timeout(320)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════════ 390px · 직원 1515 ══════════════
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, '390')
        unlock(pg, '1515')

        print('\n[A] 첫 화면 = 📦 아침 포장 통합 보드')
        tabs = pg.evaluate("Array.from(document.querySelectorAll('#dStaffTabs .p30-tab')).map(e => e.innerText.replace(/\\n/g, ' ').trim())")
        print('   tabs:', tabs)
        ok('탭 4개 — 아침 포장(활성) · CS · 발송 요청 · 택배 입력', len(tabs) == 4 and '아침 포장' in tabs[0] and 'CS' in tabs[1] and '발송 요청' in tabs[2] and '택배 입력' in tabs[3], tabs)
        ok('첫 탭 활성 = 아침 포장', pg.evaluate("document.querySelector('#dStaffTabs .p30-tab.on').getAttribute('data-board')") == 'pack')
        ok('아침 포장 보드 보임 · 발송/입력 목록은 숨김',
           pg.evaluate("!document.getElementById('dStaffPack').hidden && document.getElementById('dStaffLists').hidden && document.getElementById('dStaffInput').hidden"))
        ok('안내 1줄 정확', pg.inner_text('.p30-guide').replace('\n', ' ').strip() == '📝 직원 택배 입력란은 별도 탭 유지 · 발송요청 건 택배정보 AI 자동 수집',
           pg.inner_text('.p30-guide'))
        summ = pg.inner_text('.p30-sum')
        print('   sum:', summ)
        ok('상단 요약 = 아침 포장 9명 · 상품 13개 · 총 236,000원', summ == '아침 포장 9명 · 상품 13개 · 총 236,000원', summ)

        cs0 = cards(pg)
        keys = [c['key'] for c in cs0]
        print('   keys:', keys)
        ok('카드 9장 — 마감된 날(Old Closed/Old Packed) 빠짐 · 킵 장부 Ivy Keep 포함',
           len(cs0) == 9 and 'fb:old closed' not in keys and 'fb:old packed' not in keys and 'fb:ivy keep' in keys, keys)
        ok('카드 순서 = 판매 줄 순서 (Anna → Bobby → Chai …)', keys[:3] == ['fb:anna pack', 'fb:bobby pack', 'fb:chai keep'], keys[:4])
        a = cs0[0]
        ok('Anna — 13,000원 · 총 2개 · #1/#68 · AI 입금완료·발송요청 · 워터마크 발송(ship)',
           a['amt'] == '13,000원' and a['state'] == '🤖 AI 입금완료 · 📦 발송요청' and a['mode'] == 'ship' and a['wm'] == '발송'
           and a['pay'] and a['ship'] and not a['cs'] and any('#1 ' in x and '0원' in x for x in a['items'])
           and any('#68' in x and '8,000원' in x for x in a['items']), a)
        ok('Anna fee = 상품 8,000원 + 택배비 5,000원', a['fee'].replace('\n', ' ') == '상품 8,000원 + 택배비 5,000원', a['fee'])
        b = cs0[1]
        ok('Bobby — 주소 있는 손님 → 발송요청 ON · 미입금 → ⚠️ 입금확인필요 · 워터마크 발송',
           b['ship'] and not b['pay'] and b['mode'] == 'ship' and b['wm'] == '발송' and b['state'] == '⚠️ 입금확인필요 · 📦 발송요청', b)
        c = cs0[2]
        ok('Chai — 주소 없음 → 킵요청(발송요청 OFF) · 워터마크 킵요청(keep) · keep 버튼 활성',
           (not c['ship']) and c['mode'] == 'keep' and c['wm'] == '킵요청' and c['keepOn'] and c['state'] == '⚠️ 입금확인필요', c)
        d = cs0[3]
        ok('Dada — 105,000원(10만 원 이상) → 택배비 무료 · 115,000원? 아니고 105,000원',
           d['amt'] == '105,000원' and '무료' in d['fee'] and d['mode'] == 'ship', d)
        e = cs0[4]
        ok('Echo — sb_hold_by_fb 보류 → 발송요청 OFF(킵요청)', (not e['ship']) and e['mode'] == 'keep', e)
        f = cs0[5]
        ok('Fon — AI 태그 cs:true → 💬 CS필요 ON · ⚠️ 확인필요 알약', f['cs'] and '💬 CS필요' in f['state'] and '확인필요' in f['state'], f)
        g = cs0[6]
        ok('Gina — AI 태그 paid → ✅ 입금확인 ON (주소 없음 → 킵요청)', g['pay'] and g['mode'] == 'keep' and g['state'] == '🤖 AI 입금완료', g)
        h = cs0[7]
        ok('Hana — AI 태그 check → 입금확인 OFF · 드림택배 열린 CS 매칭 → CS필요 ON',
           (not h['pay']) and h['cs'] and h['state'] == '⚠️ 입금확인필요 · 💬 CS필요', h)
        iv = cs0[8]
        ok('Ivy — 킵 장부 상품 7,000원 → 12,000원 카드 (총 1개)', iv['amt'] == '12,000원' and iv['state'] == '⚠️ 입금확인필요', iv)

        print('\n[B] 워터마크 스타일 (발송 청록 / 킵요청 앰버 · overflow hidden · pointer-events none)')
        wm = pg.evaluate("""() => {
          const s = document.querySelector('.p30-card[data-mode="ship"] .p30-wm');
          const k = document.querySelector('.p30-card[data-mode="keep"] .p30-wm');
          const cs = s ? getComputedStyle(s) : null;
          const cardEl = document.querySelector('.p30-card');
          return { pe: cs ? cs.pointerEvents : '', ov: cs ? cs.overflow : '', z: cs ? cs.zIndex : '',
                   cardOv: getComputedStyle(cardEl).overflow,
                   shipCol: getComputedStyle(s.querySelector('span')).color, keepCol: getComputedStyle(k.querySelector('span')).color,
                   shipFs: parseFloat(getComputedStyle(s.querySelector('span')).fontSize),
                   keepFs: parseFloat(getComputedStyle(k.querySelector('span')).fontSize),
                   rot: getComputedStyle(s.querySelector('span')).transform };
        }""")
        print('   wm:', wm)
        ok('워터마크 pointer-events none · overflow hidden · 카드 overflow hidden',
           wm['pe'] == 'none' and wm['ov'] == 'hidden' and wm['cardOv'] == 'hidden' and wm['z'] == '3', wm)
        ok('발송 = 청록 rgba(13,107,96,.2) · 킵요청 = 앰버 rgba(176,111,8,.23)', wm['shipCol'] == 'rgba(13, 107, 96, 0.2)' and wm['keepCol'] == 'rgba(176, 111, 8, 0.23)', wm)
        ok('글자 크기 — 발송 164px · 킵요청 122px', wm['shipFs'] == 164 and wm['keepFs'] == 122, wm)
        ok('대각선 회전(-14°)', wm['rot'] != 'none', wm['rot'])

        print('\n[D] 필터 칩 5개')
        cc = chip_counts(pg)
        print('   chips:', cc)
        ok('칩 = 전체 9 · AI 체크완료 1 · 확인필요 7 · 발송요청 3 · CS필요 2',
           cc == {'all': 9, 'done': 1, 'warn': 7, 'ship': 3, 'cs': 2}, cc)
        click_chip(pg, 'done')
        ok('🤖 AI 체크완료 → Anna 1장', visible_keys(pg) == ['fb:anna pack'], visible_keys(pg))
        click_chip(pg, 'ship')
        ok('📦 발송요청 → Anna · Bobby · Dada 3장', sorted(visible_keys(pg)) == sorted(['fb:anna pack', 'fb:bobby pack', 'fb:dada big']), visible_keys(pg))
        click_chip(pg, 'cs')
        ok('💬 CS필요 → Fon · Hana 2장', sorted(visible_keys(pg)) == sorted(['fb:fon cs', 'fb:hana check']), visible_keys(pg))
        click_chip(pg, 'warn')
        ok('⚠️ 확인필요 → 7장 (Anna·Gina 빠짐)', len(visible_keys(pg)) == 7 and 'fb:anna pack' not in visible_keys(pg) and 'fb:gina paid' not in visible_keys(pg), visible_keys(pg))
        click_chip(pg, 'all')
        ok('전체 → 9장', len(visible_keys(pg)) == 9)

        print('\n[C] 🤖 AI 큰 체크 3줄 토글 + 워터마크 실시간 교체')
        # 1) Chai (keep) → 발송요청 켜기
        pg.click(card(pg, 'fb:chai keep') + ' .p30-chk.ship')
        pg.wait_for_timeout(350)
        c1 = [x for x in cards(pg) if x['key'] == 'fb:chai keep'][0]
        ok('Chai 발송요청 ON → 워터마크 킵요청→발송 · mode ship · pill 에 📦 발송요청',
           c1['ship'] and c1['mode'] == 'ship' and c1['wm'] == '발송' and '📦 발송요청' in c1['state'], c1)
        ok('발송요청 칩 3→4', chip_counts(pg)['ship'] == 4, chip_counts(pg))
        pg.click(card(pg, 'fb:chai keep') + ' .p30-chk.ship')
        pg.wait_for_timeout(350)
        c2 = [x for x in cards(pg) if x['key'] == 'fb:chai keep'][0]
        ok('다시 끄면 → 킵요청 워터마크 복원 · 발송요청 칩 4→3', (not c2['ship']) and c2['wm'] == '킵요청' and chip_counts(pg)['ship'] == 3, c2)

        # 2) Bobby 입금확인 켜기 → AI 체크완료 1→2 · 확인필요 7→6
        pg.click(card(pg, 'fb:bobby pack') + ' .p30-chk.pay')
        pg.wait_for_timeout(350)
        b2 = [x for x in cards(pg) if x['key'] == 'fb:bobby pack'][0]
        cc2 = chip_counts(pg)
        ok('Bobby 입금확인 ON → ✅ 입금확인 · AI 체크완료 1→2 · 확인필요 7→6 · pill 🤖 AI 입금완료 · 📦 발송요청',
           b2['pay'] and cc2['done'] == 2 and cc2['warn'] == 6 and b2['state'] == '🤖 AI 입금완료 · 📦 발송요청', (b2, cc2))
        pg.click(card(pg, 'fb:bobby pack') + ' .p30-chk.pay')
        pg.wait_for_timeout(350)
        b3 = [x for x in cards(pg) if x['key'] == 'fb:bobby pack'][0]
        ok('Bobby 입금확인 다시 OFF → 원복 (chip 1/7)', (not b3['pay']) and chip_counts(pg)['done'] == 1 and chip_counts(pg)['warn'] == 7, b3)

        # 3) Ivy CS필요 켜기 → CS필요 2→3
        pg.click(card(pg, 'fb:ivy keep') + ' .p30-chk.cs')
        pg.wait_for_timeout(350)
        iv2 = [x for x in cards(pg) if x['key'] == 'fb:ivy keep'][0]
        ok('Ivy CS필요 ON → pill 에 💬 CS필요 · CS필요 칩 2→3', iv2['cs'] and '💬 CS필요' in iv2['state'] and chip_counts(pg)['cs'] == 3, iv2)
        pg.click(card(pg, 'fb:ivy keep') + ' .p30-chk.cs')
        pg.wait_for_timeout(350)

        print('\n[E] ✅ 포장완료 · 📦 킵')
        pg.click(card(pg, 'fb:chai keep') + ' .p30-pack')
        pg.wait_for_timeout(350)
        c3 = [x for x in cards(pg) if x['key'] == 'fb:chai keep'][0]
        ok('Chai ✅ 포장완료 → ✅ 포장완료됨 · .packed', c3['packed'] and c3['packTxt'] == '✅ 포장완료됨', c3)
        pg.click(card(pg, 'fb:chai keep') + ' .p30-pack')
        pg.wait_for_timeout(350)
        c4 = [x for x in cards(pg) if x['key'] == 'fb:chai keep'][0]
        ok('다시 누르면 → ✅ 포장완료 복원', (not c4['packed']) and c4['packTxt'] == '✅ 포장완료', c4)

        pg.click(card(pg, 'fb:anna pack') + ' .p30-keep')
        pg.wait_for_timeout(350)
        a1 = [x for x in cards(pg) if x['key'] == 'fb:anna pack'][0]
        ok('Anna 📦 킵 → 발송요청 OFF + 워터마크 발송→킵요청 + 킵 버튼 앰버 활성(.on) + pill 에서 📦 발송요청 빠짐',
           (not a1['ship']) and a1['mode'] == 'keep' and a1['wm'] == '킵요청' and a1['keepOn'] and '발송요청' not in a1['state'], a1)
        ok('발송요청 칩 3→2 · AI 체크완료 1→0', chip_counts(pg)['ship'] == 2 and chip_counts(pg)['done'] == 0, chip_counts(pg))
        pg.click(card(pg, 'fb:anna pack') + ' .p30-keep')
        pg.wait_for_timeout(350)
        a2 = [x for x in cards(pg) if x['key'] == 'fb:anna pack'][0]
        ok('📦 킵 다시 누르면 → 발송 복원', a2['ship'] and a2['mode'] == 'ship' and a2['wm'] == '발송' and not a2['keepOn'], a2)

        print('\n[C-2] 저장(localStorage fbcs_p30…) + 새로고침 유지')
        pg.click(card(pg, 'fb:chai keep') + ' .p30-chk.ship')
        pg.wait_for_timeout(300)
        pg.click(card(pg, 'fb:chai keep') + ' .p30-pack')
        pg.wait_for_timeout(300)
        pg.click(card(pg, 'fb:ivy keep') + ' .p30-chk.cs')
        pg.wait_for_timeout(300)
        click_chip(pg, 'warn')
        saved = pg.evaluate("""() => Object.keys(localStorage).filter(k => k.indexOf('fbcs_p30|') === 0).sort()""")
        print('   saved keys:', saved)
        ok('저장 키 = fbcs_p30|<오늘>|<고객 key> (Chai·Ivy 포함) · 모두 오늘 날짜', len(saved) >= 3 and all(('|' + TODAY + '|') in k for k in saved)
           and any('chai keep' in k for k in saved) and any('ivy keep' in k for k in saved), saved)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_timeout(1500)
        # 새로고침 뒤 — DDCloud stub 은 다시 심어야 읽힌다 (실제 앱은 Firestore)
        pg.evaluate("""(data) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(data[coll] || []); }; }""", FAKE)
        pg.click('#dStaffTabs [data-board="pack"]')
        pg.wait_for_timeout(1200)
        cs5 = cards(pg)
        c5 = [x for x in cs5 if x['key'] == 'fb:chai keep'][0]
        iv5 = [x for x in cs5 if x['key'] == 'fb:ivy keep'][0]
        ok('새로고침 뒤에도 Chai 발송요청 ON + 포장완료됨 유지', c5['ship'] and c5['packed'] and c5['wm'] == '발송', c5)
        ok('새로고침 뒤에도 Ivy CS필요 ON 유지', iv5['cs'], iv5)
        ok('필터(⚠️ 확인필요)도 유지', pg.evaluate("(document.querySelector('.p30-chip.on') || {}).getAttribute ? document.querySelector('.p30-chip.on').getAttribute('data-f') : ''") == 'warn', pg.evaluate("document.querySelector('.p30-chip.on') ? document.querySelector('.p30-chip.on').getAttribute('data-f') : ''"))
        click_chip(pg, 'all')
        # 원복 (다음 검사 위해)
        pg.click(card(pg, 'fb:chai keep') + ' .p30-chk.ship'); pg.wait_for_timeout(250)
        pg.click(card(pg, 'fb:chai keep') + ' .p30-pack'); pg.wait_for_timeout(250)
        pg.click(card(pg, 'fb:ivy keep') + ' .p30-chk.cs'); pg.wait_for_timeout(250)

        print('\n[F] 기존 v29 회귀 — 발송 요청 · 택배 입력 · CS 큰 팝업')
        pg.click('#dStaffTabs [data-board="ship"]')
        pg.wait_for_timeout(500)
        ok('🚚 발송 요청 탭 → v29 보드(#dLbody_ship) 보임 · 아침 포장 숨김',
           pg.evaluate("!document.getElementById('dStaffLists').hidden && document.getElementById('dStaffPack').hidden && !!document.getElementById('dLbody_ship')"))
        ok('발송 요청 보드 — Bobby·Dada 2명 (주소 넣은 손님)', pg.evaluate("document.querySelectorAll('#dLbody_ship .d-who, #dLbody_ship .d-pick').length") >= 2)
        pg.click('#dStaffTabs [data-board="input"]')
        pg.wait_for_timeout(500)
        ok('✍️ 택배 입력 탭 → #dBox 보임 · 보드 숨김',
           pg.evaluate("!document.getElementById('dStaffInput').hidden && document.getElementById('dStaffPack').hidden && !!document.getElementById('dBox')"))
        pg.fill('#dFb', '테스트손님')
        pg.fill('#dRaw', '서울시 목천로 74-24')
        pg.click('#dStaffTabs [data-board="pack"]')
        pg.wait_for_timeout(500)
        ok('아침 포장 탭으로 돌아왔을 때 입력값 유지', pg.evaluate("document.getElementById('dFb').value === '테스트손님' && document.getElementById('dRaw').value.indexOf('목천로') >= 0"))
        pg.click('#dStaffTabs [data-board="input"]')
        pg.wait_for_timeout(300)
        ok('입력 탭으로 다시 오면 입력값 그대로', pg.input_value('#dFb') == '테스트손님')
        pg.fill('#dFb', ''); pg.fill('#dRaw', '')

        pg.click('#dStaffTabs [data-board="cs"]')
        pg.wait_for_timeout(800)
        ok('💬 CS 탭 → 큰 팝업(#dRScrim .d-sheet.csx) 열림 · 하루 CS 1명', pg.evaluate("!!document.querySelector('#dRScrim .d-sheet.csx')") and 'Hana Check' in pg.inner_text('#dRScrim'))
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(500)
        ok('CS 팝업 ✕ 닫기 → 아침 포장 보드 그대로', pg.evaluate("!document.querySelector('#dRScrim') && !document.getElementById('dStaffPack').hidden"))

        ov = over_x(pg)
        ok('390px 가로 넘침 0 · scrollWidth = 390', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        cl = clipped(pg, ['.p30-sum', '.p30-chip', '.p30-guide', '.p30-name', '.p30-amt', '.p30-state', '.p30-cht', '.p30-pack', '.p30-keep', '.p30-tab'])
        ok('390px 글자 잘림 0', not cl, cl)
        pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOTS, 'v30_local_ship_390.png'))
        pg.evaluate("""() => { const c = document.querySelector('.p30-card[data-key="fb:chai keep"], .p30-card[data-mode="keep"]'); if (c) c.scrollIntoView({block:'start'}); }""")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(SHOTS, 'v30_local_keep_390.png'))

        print('\n[G] 한·태·영')
        dmiss = pg.evaluate("""() => {
          const D = window.DD_DICT; if (!D) return ['(사전 없음)'];
          const out = [];
          Object.keys(D.ko).forEach(k => ['th', 'en'].forEach(l => { if (D[l][k] === undefined) out.push(l + ':' + k); }));
          Object.keys(D.th).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
          Object.keys(D.en).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
          return out;
        }""")
        ok('사전 ko/th/en 키 동일 (누락 0)', not dmiss, dmiss[:8])
        hang = pg.evaluate("""() => {
          const D = window.DD_DICT; const bad = [];
          ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => { if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) bad.push(l + ':' + k); }));
          return bad;
        }""")
        ok('태국어·영어 사전 문구에 한국어 0', not hang, hang[:8])
        pg.evaluate("window.scrollTo(0,0)")
        pg.click('#ddRole .d-seg b[data-l="th"]')
        pg.wait_for_timeout(900)
        th = pg.evaluate("document.querySelector('.p30-board').innerText")
        ok('태국어 화면 — 아침 포장 보드 한국어 0 · 탭 태국어', not any('\uac00' <= ch <= '\ud7a3' for ch in th) and 'แพ็คเช้า' in pg.inner_text('#dStaffTabs'), th[:120])
        ovt = over_x(pg)
        ok('태국어 390px 넘침 0', ovt['sw'] <= ovt['w'] and not ovt['bad'], ovt)
        pg.screenshot(path=os.path.join(SHOTS, 'v30_local_th_390.png'))
        pg.click('#ddRole .d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        en = pg.evaluate("document.querySelector('.p30-board').innerText")
        ok('영어 화면 — 한국어 0 · 탭 Morning pack', not any('\uac00' <= ch <= '\ud7a3' for ch in en) and 'Morning pack' in pg.inner_text('#dStaffTabs'), en[:120])
        pg.click('#ddRole .d-seg b[data-l="ko"]')
        pg.wait_for_timeout(700)

        print('\n[F-3] 🤖 AI 엑셀 만들기 내려받기 (v32 · ✍️ 택배 입력 탭 아래 바 · 예전 CJ 송장 엑셀 그대로)')
        try:
            pg.click('#dStaffTabs [data-board="input"]')
            pg.wait_for_timeout(400)
            with pg.expect_download(timeout=20000) as dl:
                pg.click('#ddRole .d-bar [data-act="cj"]')
            dd = dl.value
            fn = dd.suggested_filename
            dd.save_as(os.path.join(SHOTS, 'v30_local_cj.xlsx'))
            ok('🤖 AI 엑셀 만들기 버튼 → .xlsx 내려받기 (THAICJ…)', fn.endswith('.xlsx') and 'THAICJ' in fn, fn)
        except Exception as e:
            ok('🤖 AI 엑셀 만들기 버튼 → .xlsx 내려받기 (THAICJ…)', False, str(e)[:160])
        ctx.close()

        # ══════════════ 320px ══════════════
        print('\n[G-2] 320px')
        ctx = mkctx(br, 320, 800)
        pg = ctx.new_page()
        attach_err(pg, '320')
        unlock(pg, '1515')
        ov = over_x(pg)
        ok('320px 가로 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        cl = clipped(pg, ['.p30-sum', '.p30-chip', '.p30-guide', '.p30-name', '.p30-amt', '.p30-state', '.p30-cht', '.p30-pack', '.p30-keep'])
        ok('320px 글자 잘림 0', not cl, cl)
        wm320 = pg.evaluate("""() => ({
          cols: getComputedStyle(document.getElementById('dStaffTabs')).gridTemplateColumns.split(' ').length,
          shipFs: parseFloat(getComputedStyle(document.querySelector('.p30-card[data-mode="ship"] .p30-wm span')).fontSize),
          keepFs: parseFloat(getComputedStyle(document.querySelector('.p30-card[data-mode="keep"] .p30-wm span')).fontSize)
        })""")
        ok('320px — 탭 2열 · 워터마크 138px / 102px', wm320['cols'] == 2 and wm320['shipFs'] == 138 and wm320['keepFs'] == 102, wm320)
        pg.screenshot(path=os.path.join(SHOTS, 'v30_local_320.png'))
        ctx.close()

        # ══════════════ 사장 3535 화면 그대로 ══════════════
        print('\n[F-2] 사장 3535 — 기존 화면(실제 작업 · 🤖 AI 테스트) 그대로')
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, 'owner')
        unlock(pg, '3535')
        ok('사장 — .d-mode 3개 (v31: 📦 아침 포장 / 실제 작업 / 🤖 AI 테스트) 그대로', pg.evaluate("document.querySelectorAll('#ddRole .d-mode').length") == 3)
        ok('사장 — 보드 타일 3개 (CS 확인 · 킵 요청 · 발송 요청) 그대로', pg.evaluate("document.querySelectorAll('#ddRole .d-tile').length") == 3)
        ok('사장 기본 화면엔 직원 아침 포장 탭(#dStaffTabs) 없음 · v31 사장님 보드(#dOwnerPack)는 숨김',
           pg.evaluate("document.querySelectorAll('#dStaffTabs').length") == 0 and pg.evaluate("document.getElementById('dOwnerPack').hidden"))
        pg.click('#ddRole .d-mode[data-view="pack"]')
        pg.wait_for_timeout(900)
        ok('📦 아침 포장 탭 클릭 → #dOwnerPack 보임 · 카드 9장', pg.evaluate("!document.getElementById('dOwnerPack').hidden && document.querySelectorAll('#dOwnerPack .p30-card').length") == 9)
        pg.click('#ddRole .d-mode[data-view="ai"]')
        pg.wait_for_timeout(700)
        ok('🤖 AI 테스트 탭 클릭 → #dAiHost 보임 · #mode-ai 안으로', pg.evaluate("!document.getElementById('dAiHost').hidden && !!document.querySelector('#dAiHost #mode-ai')"))
        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(500)
        ov = over_x(pg)
        ok('사장 390px 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        ctx.close()

        # ══════════════ 불러오기 실패 → 다시 불러오기 / 빈 목록 ══════════════
        print('\n[H] 불러오기 실패 → 🔄 다시 불러오기 · 빈 목록')
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, 'err')
        unlock(pg, '1515', mode='err')
        ok('실패 → 안내 + 🔄 다시 불러오기 버튼', '불러오지 못했어요' in pg.inner_text('#dStaffPack') and pg.evaluate("!!document.querySelector('#dStaffPack .p30-retry')"), pg.inner_text('#dStaffPack')[:80])
        pg.evaluate("""(data) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(data[coll] || []); }; }""", FAKE)
        pg.click('#dStaffPack .p30-retry')
        pg.wait_for_timeout(1200)
        ok('다시 불러오기 → 카드 9장 정상', len(cards(pg)) == 9, len(cards(pg)))
        ctx.close()

        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, 'empty')
        unlock(pg, '1515', mode='empty')
        ok('빈 목록 → 오늘 포장할 고객이 없어요', '오늘 포장할 고객이 없어요' in pg.inner_text('#dStaffPack'), pg.inner_text('#dStaffPack')[:100])
        ctx.close()

        print('\n=== 콘솔/페이지 오류 %d ===' % len(ERRS))
        for e in ERRS[:10]:
            print('   ', e)
        ok('콘솔/페이지 오류 0', len(ERRS) == 0, ERRS[:4])

        br.close()

    print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
    if FAIL:
        print('실패:', FAIL)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
