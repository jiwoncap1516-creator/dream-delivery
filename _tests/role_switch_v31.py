#!/usr/bin/env python3
"""🔐 드림택배 v31 — 상단 자물쇠(사장↔직원 1탭 전환 · 드림 정산과 같은 UX) + 사장님 📦 아침 포장 보드 로컬 점검

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`, `shops/dream-sales/**`)는 읽지도 쓰지도 않는다.
· `window.DDCloud.readShopColl` 만 가짜 문서(드림 정산 sales/keep/kv)로 바꿔 끼운다.
· 확인 항목
  A. 직원(1515) 상단 모드 줄 = `🔒 직원 모드 — …` + `🔑 사장님` 버튼 · 기존 헤더 🔒 없음
     · `🔑 사장님` 클릭 → PIN 게이트(사장님 비밀번호 4자리) · 틀린 번호 → 「비밀번호가 달라요」 · 3535 → 사장님 모드 즉시
     · 📦 아침 포장을 보다가 들어오면 사장님도 그 보드 그대로 (같은 카드 · 같은 워터마크)
     · 사장님 → `🔒 잠금` 1탭 → 직원 모드 즉시 (dd_role staff · 새로고침해도 직원 · 게이트 안 뜸)
  B. 사장님(3535) 화면 — 탭 3개(📦 아침 포장 · 🏢 실제 작업 · 🤖 AI 테스트)
     · 실제 작업 = 기존 그대로 (칩 3개 · 타일 3개 · 👀 사장 확인 · 서브 탭 · 아래 바)
     · 🤖 AI 테스트 = 기존 그대로 (#dAiHost · #mode-ai)
     · 📦 아침 포장 = 직원과 같은 보드 (카드 9장 · 워터마크 · AI 큰 체크 토글 · 저장/새로고침 유지)
  C. 직원 화면에서 다른 탭을 보다가 사장님으로 들어오면 → 사장님 기본 화면(실제 작업)
  D. 390px · 320px 가로 넘침 0 · 글자 잘림 0 · 한/태/영 사전 키 동일 · 태국어·영어 화면 한국어 0
  E. 콘솔/페이지 오류 0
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
PORT = 8841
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
        sale('s_1797980000001_x', OLD, '99', 'Old Closed', 'OldTT', 9000),
    ]
    keep = [
        {'k': 'fb:ivy keep', 'v': json.dumps({'fb': 'Ivy Keep', 'tt': 'IvyTT', 'items': [
            {'saleId': 's_keep_only_1', 'no': '50', 'amount': 7000, 'date': YEST, 'paid': 'unpaid',
             'fb': 'Ivy Keep', 'tt': 'IvyTT', 'seller': 's1'}]}, ensure_ascii=False)},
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
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:400]) if extra and not val else ''))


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


def inject_fake(pg, data=None):
    pg.evaluate("""(arg) => {
      window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); };
    }""", FAKE if data is None else data)


def unlock(pg, pin='1515', seed=True):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if seed:
        pg.evaluate(SEED)
    inject_fake(pg)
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


def role_state(pg):
    return pg.evaluate("""() => ({
      role: document.documentElement.getAttribute('data-dd-role') || '',
      ddRole: localStorage.getItem('dd_role') || '',
      txt: (document.getElementById('dRoleTxt') || {}).innerText || '',
      btn: (document.getElementById('dRoleBtn') || {}).innerText || '',
      barOwn: !!document.querySelector('#dRoleBar.own'),
      gate: !!document.querySelector('#pinGate.on'),
      pinSub: (document.getElementById('pinSub') || {}).innerText || '',
      pinMsg: (document.getElementById('pinMsg') || {}).innerText || '',
      staffTabs: document.querySelectorAll('#dStaffTabs .p30-tab').length,
      ownerPack: !!document.getElementById('dOwnerPack'),
      ownerPackVis: !!(document.getElementById('dOwnerPack') && !document.getElementById('dOwnerPack').hidden),
      ownerPackCards: document.querySelectorAll('#dOwnerPack .p30-card').length,
      staffPackCards: document.querySelectorAll('#dStaffPack .p30-card').length,
      modes: Array.from(document.querySelectorAll('#ddRole .d-mode')).map(e => ({ view: e.getAttribute('data-view'), on: e.classList.contains('on'), txt: e.innerText.replace(/\\n/g, ' ') })),
      gear: !!document.querySelector('#ddRole .d-gear'),
      oldLock: !!document.querySelector('#ddRole .d-lock'),
      tiles: document.querySelectorAll('#ddRole .d-tile').length,
      chips: document.querySelectorAll('#ddRole .d-chip').length,
      subs: document.querySelectorAll('#ddRole #dSubs button').length,
      pane: !!document.getElementById('dOwnerPane') && !document.getElementById('dOwnerPane').hidden && !!document.querySelector('#dOwnerPane .d-board'),
      aiHost: !!document.getElementById('dAiHost') && !document.getElementById('dAiHost').hidden,
      aiMode: !!document.querySelector('#dAiHost #mode-ai'),
      bar: Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(e => e.innerText.replace(/\\n/g, ' '))
    })""")


def cards(pg, host):
    return pg.evaluate("""(host) => Array.from(document.querySelectorAll(host + ' .p30-card')).map(c => ({
      key: c.getAttribute('data-key'), mode: c.getAttribute('data-mode'),
      name: (c.querySelector('.p30-name') || {}).innerText || '',
      wm: (c.querySelector('.p30-wm span') || {}).innerText || '',
      state: (c.querySelector('.p30-state') || {}).innerText || '',
      pay: c.querySelector('.p30-chk.pay').classList.contains('on'),
      ship: c.querySelector('.p30-chk.ship').classList.contains('on'),
      cs: c.querySelector('.p30-chk.cs').classList.contains('on'),
      packed: c.querySelector('.p30-pack').classList.contains('packed')
    }))""", host)


def type_pin(pg, pin):
    for ch in pin:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(70)


def after_reload(pg):
    """오프라인 재시작(새로고침) 뒤 — 가짜 DDCloud 다시 심고 보드 자료 다시 읽기"""
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1300)
    inject_fake(pg)
    pg.wait_for_timeout(150)
    pg.evaluate("() => { const b = document.querySelector('#ddRole .p30-retry'); if (b) b.click(); }")
    pg.wait_for_timeout(1000)


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════════ A · 390px 직원 1515 → 상단 🔑 사장님 → 3535 → 사장님 ══════════════
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, '390staff')
        unlock(pg, '1515')

        print('\n[A] 직원 1515 상단 모드 줄')
        st = role_state(pg)
        print('   staff rolebar:', st['txt'], '|', st['btn'])
        ok('직원 모드 줄 = `🔒 직원 모드 — 📦 아침 포장 · CS · 발송 요청` · 버튼 `🔑 사장님`',
           '직원 모드' in st['txt'] and '아침 포장' in st['txt'] and st['btn'].strip() == '🔑 사장님' and not st['barOwn'], st)
        ok('직원 헤더에 옛 🔒(.d-lock) 없음 · ⚙️ 없음 · 탭 4개 · 아침 포장 보드 9장',
           (not st['oldLock']) and (not st['gear']) and st['staffTabs'] == 4 and st['staffPackCards'] == 9, st)
        ok('사장님 전용 화면 없음 (d-mode 0 · d-tile 0 · dOwnerPack 없음)',
           len(st['modes']) == 0 and st['tiles'] == 0 and not st['ownerPack'], st)
        ov = over_x(pg)
        ok('직원 390px 가로 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_staff_pack_390.png'))

        print('\n[A-2] 직원 → 🔑 사장님 → PIN 게이트')
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(500)
        g1 = role_state(pg)
        print('   gate:', g1['gate'], '|', g1['pinSub'])
        ok('🔑 사장님 클릭 → PIN 게이트 열림 · 안내 `사장님 비밀번호 4자리` · 뒤에는 직원 화면 그대로',
           g1['gate'] and g1['pinSub'].strip() == '사장님 비밀번호 4자리' and g1['role'] == 'staff', g1)

        type_pin(pg, '1111')
        pg.wait_for_timeout(500)
        g2 = role_state(pg)
        ok('틀린 번호 1111 → 「비밀번호가 달라요」 · 게이트 유지 · 역할 그대로 직원',
           g2['gate'] and '비밀번호가 달라요' in g2['pinMsg'] and g2['role'] == 'staff', g2)

        type_pin(pg, '3535')
        pg.wait_for_timeout(1200)
        o1 = role_state(pg)
        print('   after 3535:', o1['role'], o1['txt'], '|', o1['btn'], '| modes:', o1['modes'])
        ok('3535 입력 → 게이트 닫힘 · 사장님 모드 즉시 ([data-dd-role=owner] · dd_role owner)',
           (not o1['gate']) and o1['role'] == 'owner' and o1['ddRole'] == 'owner', o1)
        ok('사장님 모드 줄 = `🔓 사장님 모드 — 택배 최종 확인 · 송장 승인` · 버튼 `🔒 잠금` · ⚙️ 있음',
           '사장님 모드' in o1['txt'] and '택배 최종 확인' in o1['txt'] and o1['btn'].strip() == '🔒 잠금' and o1['barOwn'] and o1['gear'], o1)

        print('\n[A-3] 아침 포장을 보다가 사장님으로 → 같은 📦 아침 포장 보드로 바로')
        ok('사장님 첫 화면 = 📦 아침 포장 (d-mode pack 활성 · dOwnerPack 보임 · 카드 9장) · 직원 보드와 같은 카드',
           o1['ownerPackVis'] and o1['ownerPackCards'] == 9 and [m['on'] for m in o1['modes']] == [True, False, False],
           o1)
        ok('사장님 탭 3개 — 📦 아침 포장 · 🏢 실제 작업 · 🤖 AI 테스트',
           len(o1['modes']) == 3 and '아침 포장' in o1['modes'][0]['txt'] and '실제 작업' in o1['modes'][1]['txt'] and 'AI 테스트' in o1['modes'][2]['txt'], o1['modes'])
        pc_o = cards(pg, '#dOwnerPack')
        ok('사장님 아침 포장 보드 = 직원과 같은 자료 (Anna·Bobby·Chai… 9명 · 워터마크 발송/킵요청 · Anna 13,000원)',
           pc_o[0]['key'] == 'fb:anna pack' and pc_o[0]['wm'] == '발송' and any(x['wm'] == '킵요청' for x in pc_o) and len(pc_o) == 9,
           pc_o[:2])
        summ_o = pg.inner_text('#dOwnerPack .p30-sum')
        ok('사장님 보드 요약 = 아침 포장 9명 · 상품 13개 · 총 236,000원', summ_o == '아침 포장 9명 · 상품 13개 · 총 236,000원', summ_o)

        # 사장님 보드에서도 AI 큰 체크 토글 → 저장
        pg.click('#dOwnerPack .p30-card[data-key="fb:chai keep"] .p30-chk.ship')
        pg.wait_for_timeout(400)
        c1 = [x for x in cards(pg, '#dOwnerPack') if x['key'] == 'fb:chai keep'][0]
        saved = pg.evaluate("Object.keys(localStorage).filter(k => k.indexOf('fbcs_p30|') === 0)")
        ok('사장님 보드에서 Chai 발송요청 ON → 워터마크 `킵요청`→`발송` · fbcs_p30 저장',
           c1['ship'] and c1['mode'] == 'ship' and c1['wm'] == '발송' and len(saved) >= 1, (c1, saved))
        pg.click('#dOwnerPack .p30-card[data-key="fb:chai keep"] .p30-chk.ship')
        pg.wait_for_timeout(400)
        c2 = [x for x in cards(pg, '#dOwnerPack') if x['key'] == 'fb:chai keep'][0]
        ok('다시 누르면 원복 (킵요청)', (not c2['ship']) and c2['wm'] == '킵요청', c2)

        print('\n[A-4] 사장님 → 🔒 잠금 1탭 → 직원 모드 즉시')
        pin_ok_before = pg.evaluate("localStorage.getItem('dd_pin_ok') || ''")
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(1200)
        s2 = role_state(pg)
        print('   after lock:', s2['role'], '|', s2['txt'], '|', s2['btn'], '| sponsored gate?', s2['gate'])
        ok('🔒 잠금 1탭 → 게이트 없이 직원 모드 즉시 ([data-dd-role=staff] · dd_role staff · 탭 4개)',
           (not s2['gate']) and s2['role'] == 'staff' and s2['ddRole'] == 'staff' and s2['staffTabs'] == 4 and s2['staffPackCards'] == 9, s2)
        ok('직원 모드 줄 복귀 (`🔒 직원 모드` · `🔑 사장님`) · 사장님 보드 사라짐',
           '직원 모드' in s2['txt'] and s2['btn'].strip() == '🔑 사장님' and (not s2['ownerPack']) and len(s2['modes']) == 0, s2)
        pin_ok_after = pg.evaluate("localStorage.getItem('dd_pin_ok') || ''")
        ok('dd_pin_ok 가 사장님 해시 → 직원 해시로 바뀜 (새로고침해도 직원)',
           bool(pin_ok_after) and pin_ok_after != pin_ok_before, (pin_ok_before[:8], pin_ok_after[:8]))
        ok('아래 바 = 직원 바 (오늘 송장 등록 완료 · CJ 송장 엑셀)',
           len(s2['bar']) == 2 and '오늘 송장 등록 완료' in s2['bar'][0] and 'CJ 송장 엑셀' in s2['bar'][1], s2['bar'])

        print('\n[A-5] 새로고침 → 직원 유지 (게이트 안 뜸)')
        pg.reload(wait_until='domcontentloaded')
        after_reload(pg)
        s3 = role_state(pg)
        ok('새로고침 뒤 게이트 없이 직원 모드 유지 · 탭 4개 · 아침 포장 보드 9장',
           (not s3['gate']) and s3['role'] == 'staff' and s3['staffTabs'] == 4 and s3['staffPackCards'] == 9, s3)

        print('\n[B] 사장님 → 실제 작업 · 🤖 AI 테스트 회귀 0')
        # 직원으로 로그인된 상태에서 🔑 사장님 → 3535 (아침 포장 탭을 보고 있었으므로 사장님도 pack)
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(400)
        type_pin(pg, '3535')
        pg.wait_for_timeout(1200)
        o2 = role_state(pg)
        ok('다시 3535 → 사장님 · 📦 아침 포장 보드', o2['role'] == 'owner' and o2['ownerPackVis'] and o2['ownerPackCards'] == 9, o2)

        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(700)
        w1 = role_state(pg)
        print('   owner work:', {k: w1[k] for k in ('chips', 'tiles', 'subs', 'pane', 'ownerPackVis', 'bar')})
        ok('🏢 실제 작업 = 기존 그대로 — 칩 3개 · 타일 3개 · 서브 탭 3개 · 👀 사장 확인 보드 · 아침 포장 숨김',
           w1['chips'] == 3 and w1['tiles'] == 3 and w1['subs'] == 3 and w1['pane'] and (not w1['ownerPackVis']), w1)
        ok('사장님 아래 바 = 엑셀파일생성+공유 · 오늘 마감',
           len(w1['bar']) == 2 and '엑셀파일생성' in w1['bar'][0] and '오늘 마감' in w1['bar'][1], w1['bar'])
        chk = pg.evaluate("""() => ({
          review: document.querySelector('#dOwnerPane .d-board b') ? document.querySelector('#dOwnerPane .d-board b').innerText : '',
          cards: document.querySelectorAll('#dOwnerPane .d-ord').length,
          confirmBtns: document.querySelectorAll('#dOwnerPane [data-act="owner-ok"]').length,
          tileTxt: Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, ' '))
        })""")
        print('   review:', chk)
        ok('👀 사장 확인 — 검수 카드 있고 `✅ 확인 처리` 버튼 있음 (택배 최종 확인 권한 그대로)',
           '사장 확인' in chk['review'] and chk['cards'] >= 1 and chk['confirmBtns'] >= 1, chk)
        ok('타일 3개 = CS 확인 · 킵 요청 · 발송 요청', len(chk['tileTxt']) == 3 and all(k in ' '.join(chk['tileTxt']) for k in ('CS 확인', '킵 요청', '발송 요청')), chk['tileTxt'])

        # 사장님 전용 검수 — ✅ 확인 처리 1건 → 사장 확인 −1 · 송장 대상 +1 → ↩️ 복구
        before_ok = pg.evaluate("""() => Object.fromEntries(Array.from(document.querySelectorAll('#dChips .d-chip')).map(c => [c.innerText.trim().replace(/^\\d+\\s*/, ''), parseInt(c.querySelector('b').innerText, 10)]))""")
        id_ok = pg.evaluate("document.querySelector('#dOwnerPane [data-act=\"owner-ok\"]').getAttribute('data-id')")
        pg.click('#dOwnerPane [data-act="owner-ok"]')
        pg.wait_for_timeout(700)
        after_ok = pg.evaluate("""() => Object.fromEntries(Array.from(document.querySelectorAll('#dChips .d-chip')).map(c => [c.innerText.trim().replace(/^\\d+\\s*/, ''), parseInt(c.querySelector('b').innerText, 10)]))""")
        ok('`✅ 확인 처리` 클릭 → 사장 확인 −1 · 송장 대상 +1 (사장님만 되는 택배 최종 확인)',
           sum(before_ok.values()) > 0 and after_ok.get('사장 확인 대기') == before_ok.get('사장 확인 대기') - 1 and after_ok.get('송장 대상') == before_ok.get('송장 대상') + 1,
           (before_ok, after_ok, id_ok))
        # ↩️ 복구로 되돌리기 (카드가 보드 밖으로 나갔으므로 보드 위 복구 줄)
        pg.click('#dUndoWrap [data-act="undo-one"]')
        pg.wait_for_timeout(700)
        undo_ok = pg.evaluate("""() => Object.fromEntries(Array.from(document.querySelectorAll('#dChips .d-chip')).map(c => [c.innerText.trim().replace(/^\\d+\\s*/, ''), parseInt(c.querySelector('b').innerText, 10)]))""")
        ok('↩️ 복구 → 사장 확인·송장 대상 원래대로', undo_ok == before_ok, undo_ok)

        # CS 타일 → 큰 팝업
        pg.click('#ddRole .d-tile[data-board="cs"]')
        pg.wait_for_timeout(900)
        ok('💬 CS 타일 → 큰 팝업(#dRScrim .d-sheet.csx) 열림 (기존 그대로)', pg.evaluate("!!document.querySelector('#dRScrim .d-sheet.csx')"))
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(500)

        # 🤖 AI 테스트
        pg.click('#ddRole .d-mode[data-view="ai"]')
        pg.wait_for_timeout(800)
        a1 = role_state(pg)
        ok('🤖 AI 테스트 탭 → #dAiHost 보임 · #mode-ai 안으로 (기존 그대로)',
           a1['aiHost'] and a1['aiMode'] and a1['modes'][2]['on'], a1)
        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(500)

        # ⚙️ 설정
        pg.click('#ddRole .d-gear')
        pg.wait_for_timeout(500)
        ok('⚙️ 설정 열림 · 지금 역할 = 사장님 모드', pg.evaluate("!!document.getElementById('ddSettings') && !document.getElementById('ddSettings').hidden && (document.getElementById('ddRoleNow') || {}).innerText === '사장님 모드'"))
        pg.click('#ddSetClose')
        pg.wait_for_timeout(400)

        # 사장님 보드 → 다시 아침 포장 탭 → 새로고침 유지
        pg.click('#ddRole .d-mode[data-view="pack"]')
        pg.wait_for_timeout(1000)
        p2 = role_state(pg)
        ok('📦 아침 포장 탭 다시 클릭 → 보드 9장 · 탭 활성', p2['ownerPackVis'] and p2['ownerPackCards'] == 9 and p2['modes'][0]['on'], p2)
        pg.reload(wait_until='domcontentloaded')
        after_reload(pg)
        p3 = role_state(pg)
        ok('사장님 새로고침 → 게이트 없이 사장님 유지 · 보던 📦 아침 포장 보드 그대로',
           p3['role'] == 'owner' and p3['ownerPackVis'] and p3['ownerPackCards'] == 9, p3)

        print('\n[C] 직원이 다른 탭을 보다가 사장님으로 → 사장님 기본 화면(실제 작업)')
        pg.click('#dRoleBtn')   # 🔒 잠금 → 직원
        pg.wait_for_timeout(1000)
        pg.click('#dStaffTabs [data-board="input"]')
        pg.wait_for_timeout(500)
        pg.click('#dRoleBtn')   # 🔑 사장님 (아침 포장이 아닌 택배 입력 탭에서)
        pg.wait_for_timeout(400)
        type_pin(pg, '3535')
        pg.wait_for_timeout(1200)
        c3 = role_state(pg)
        ok('택배 입력 탭에서 🔑 사장님 → 3535 → 사장님 실제 작업 화면 (아침 포장 아님)',
           c3['role'] == 'owner' and c3['modes'][1]['on'] and c3['pane'] and c3['tiles'] == 3, c3)

        print('\n[D] 한·태·영')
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

        pg.click('#ddRole .d-seg b[data-l="th"]')
        pg.wait_for_timeout(900)
        th = role_state(pg)
        bad_th = pg.evaluate("""() => {
          const t = (document.getElementById('dRoleBar') || {}).innerText || '';
          return /[\\uAC00-\\uD7A3]/.test(t);
        }""")
        ok('태국어 — 모드 줄 태국어 · 한국어 0 · 탭 태국어',
           (not bad_th) and 'โหมดเจ้าของ' in th['txt'] and 'ล็อก' in th['btn'], (th['txt'], th['btn']))
        thm = pg.evaluate("Array.from(document.querySelectorAll('#ddRole .d-mode b')).map(e => e.innerText)")
        ok('태국어 — 사장님 탭 3개 태국어 (한국어 0)', len(thm) == 3 and not any('\uac00' <= ch <= '\ud7a3' for x in thm for ch in x), thm)
        ovt = over_x(pg)
        ok('태국어 390px 넘침 0', ovt['sw'] <= ovt['w'] and not ovt['bad'], ovt)
        pg.evaluate("window.scrollTo(0,0)")
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_owner_th_390.png'))

        pg.click('#ddRole .d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        en = role_state(pg)
        bad_en = pg.evaluate("() => /[\\uAC00-\\uD7A3]/.test((document.getElementById('dRoleBar') || {}).innerText || '')")
        ok('영어 — 모드 줄 영어 · 한국어 0 · 잠금 버튼 Lock',
           (not bad_en) and 'Owner mode' in en['txt'] and 'Lock' in en['btn'], (en['txt'], en['btn']))
        pg.click('#ddRole .d-seg b[data-l="ko"]')
        pg.wait_for_timeout(800)

        print('\n[D-2] 390px 사장님 넘침 · 잘림 · 스크린샷')
        pg.click('#ddRole .d-mode[data-view="pack"]')
        pg.wait_for_timeout(1000)
        ov2 = over_x(pg)
        ok('사장님 아침 포장 390px 가로 넘침 0', ov2['sw'] <= ov2['w'] and not ov2['bad'], ov2)
        cl = clipped(pg, ['#dRoleTxt', '#dRoleBtn', '#ddRole .d-mode', '#ddRole .d-mode b', '#ddRole .d-mode span',
                          '.p30-sum', '.p30-chip', '.p30-name', '.p30-amt', '.p30-state', '.p30-pack', '.p30-keep'])
        ok('사장님 390px 글자 잘림 0 (모드 줄 · 탭 3개 · 보드)', not cl, cl)
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_owner_pack_390.png'))

        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(700)
        ov3 = over_x(pg)
        ok('사장님 실제 작업 390px 가로 넘침 0', ov3['sw'] <= ov3['w'] and not ov3['bad'], ov3)
        cl3 = clipped(pg, ['#dRoleTxt', '#dRoleBtn', '#ddRole .d-mode', '#ddRole .d-mode b', '#ddRole .d-mode span'])
        ok('사장님 실제 작업 390px 모드 줄·탭 글자 잘림 0', not cl3, cl3)
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_owner_work_390.png'))
        ctx.close()

        # ══════════════ 320px ══════════════
        print('\n[D-3] 320px — 직원 · 사장')
        ctx = mkctx(br, 320, 800)
        pg = ctx.new_page()
        attach_err(pg, '320')
        unlock(pg, '1515')
        ov = over_x(pg)
        ok('320px 직원 가로 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        cl = clipped(pg, ['#dRoleTxt', '#dRoleBtn', '#ddRole .d-hd-t h1', '#ddRole .d-hd-s'])
        ok('320px 직원 모드 줄·헤더 글자 잘림 0', not cl, cl)
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_staff_320.png'))
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(400)
        type_pin(pg, '3535')
        pg.wait_for_timeout(1200)
        ov = over_x(pg)
        ok('320px 사장님(아침 포장) 가로 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        cl = clipped(pg, ['#dRoleTxt', '#dRoleBtn', '#ddRole .d-mode', '#ddRole .d-mode b', '#ddRole .d-mode span',
                          '.p30-sum', '.p30-chip', '.p30-name', '.p30-amt', '.p30-state'])
        ok('320px 사장님 모드 줄·탭 3개·보드 글자 잘림 0', not cl, cl)
        pg.evaluate("window.scrollTo(0,0)")
        pg.screenshot(path=os.path.join(SHOTS, 'v31_local_owner_320.png'))
        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(600)
        ov = over_x(pg)
        cl = clipped(pg, ['#dRoleTxt', '#dRoleBtn', '#ddRole .d-mode', '#ddRole .d-mode b', '#ddRole .d-mode span'])
        ok('320px 사장님 실제 작업 넘침 0 · 모드 줄·탭 잘림 0', ov['sw'] <= ov['w'] and not ov['bad'] and not cl, (ov, cl))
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
