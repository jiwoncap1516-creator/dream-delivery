#!/usr/bin/env python3
"""🔧 드림택배 v26 — 🗑️ 삭제 · ↩️ 복구의 fbcs_hidden 서버 동기화 + 사장 PIN 변경 dd_pin_ok

발견된 버그 (12-19 오전 지운 7건 누락과 같은 원인)
  1. role.js 의 카드 `🗑️ 삭제`(del-item) · `↩️ 복구`(undo) 가
     `localStorage.setItem('fbcs_hidden', ...)` 를 직접 불러 Firestore 로 안 올라갔다.
     → v26 부터 `drSetHidden()` → `lsSet('fbcs_hidden', ...)` 경유(기기 저장 + cloudPush → shops/dream-delivery/kv/fbcs_hidden).
  2. cloud.js changePin 사장님 비밀번호 변경 때 dd_pin_ok 가 옛 사장 해시 그대로라
     새로고침하면 잠금 화면으로 떨어졌다(옛 조건 dd_pin_ok === CL.pinHash 가 늘 거짓).
     → v26 부터 dd_pin_ok(지금 이 기기를 연 해시) === 옛 ownerHash 이면 새 해시로 바꾼다.

· 운영 Firestore(`shops/dream-delivery/**`)는 읽지도 쓰지도 않는다.
  Firebase SDK 모듈(www.gstatic.com/firebasejs/11.6.1)을 이 테스트 안에서 가짜 모듈로 바꿔 끼워
  cloud.js 의 cloudPush → setDoc 호출을 그대로 관찰한다 (가짜 쓰기는 window.__fakeFs 에만 쌓인다).
· 행안부(juso) · OpenAI 요청은 가로채 막는다.
"""
import hashlib
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8831
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com', 'juso.go.kr', 'api.openai.com')

H1515 = hashlib.sha256(b'ddpw:1515').hexdigest()
H3535 = hashlib.sha256(b'ddpw:3535').hexdigest()
H4646 = hashlib.sha256(b'ddpw:4646').hexdigest()
H1516 = hashlib.sha256(b'ddpw:1516').hexdigest()

# ── 가짜 Firebase SDK (모듈) ─────────────────────────────────────────────
# cloud.js 가 dynamic import 로 부르는 세 모듈. 쓰기는 window.__fakeFs.writes 에만 기록.
APP_JS = r"""
const apps = [];
export function getApps() { return apps; }
export function getApp() { return apps[0]; }
export function initializeApp(c) { const a = { name: '[DEFAULT]', options: c }; apps.push(a); return a; }
"""

AUTH_JS = r"""
export function getAuth(app) { return { app: app, currentUser: { uid: 'mock-user' } }; }
export function signInAnonymously(auth) { return Promise.resolve({ user: { uid: 'mock-user' } }); }
"""

FS_JS = r"""
const CFG_KEY = 'fake_cfg';
function cfg() { try { return JSON.parse(sessionStorage.getItem(CFG_KEY) || '{}'); } catch (e) { return {}; } }
function fsbox() {
  if (!window.__fakeFs) window.__fakeFs = { writes: [], deletes: [], listeners: 0 };
  return window.__fakeFs;
}
export function getFirestore(app) { return { __db: 1, app: app }; }
export function doc(db) { return { path: Array.prototype.slice.call(arguments, 1).join('/') }; }
export function collection(db) { return { path: Array.prototype.slice.call(arguments, 1).join('/') }; }
export function getDoc(ref) {
  if (ref.path === 'shops/dream-delivery/config/main') {
    const c = cfg();
    return Promise.resolve({ exists: () => true, data: () => ({ pinHash: c.pinHash, ownerPinHash: c.ownerPinHash }) });
  }
  return Promise.resolve({ exists: () => false, data: () => ({}) });
}
export function setDoc(ref, data) {
  fsbox().writes.push({ path: ref.path, data: JSON.parse(JSON.stringify(data)) });
  if (ref.path === 'shops/dream-delivery/config/main') {
    const c = cfg();
    Object.assign(c, data);
    sessionStorage.setItem(CFG_KEY, JSON.stringify(c));
  }
  return Promise.resolve();
}
export function deleteDoc(ref) { fsbox().deletes.push(ref.path); return Promise.resolve(); }
export function onSnapshot(target, cb) {
  fsbox().listeners++;
  const q = { docs: [], exists: () => false, data: () => ({}), forEach: () => {} };
  setTimeout(function () { try { cb(q); } catch (e) {} }, 0);
  return function () {};
}
"""

FAKE_MOD = {
    'firebase-app.js': APP_JS,
    'firebase-auth.js': AUTH_JS,
    'firebase-firestore.js': FS_JS,
}

SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const now = new Date();
  const p = n => ('0' + n).slice(-2);
  const dstr = d => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  const today = dstr(now);
  const iso = (d, hm) => d + 'T' + hm + ':00+09:00';
  const IMG = 'images/sheet_kanchana_addr.png';
  const items = [
    /* 👀 사장 확인 — 사진+글이 있는 건 */
    { id: 'r1', manual: true, fb: 'ห้อย. กด', name: 'ห้อย. กด', phone: '010-4247-5335', zip: '54325',
      address: '전북특별자치도 김제시 중앙5길 48 호남빌2 402호', msg: '',
      raw: 'ห้อย. กด\n01042475335\n김제시 중앙5길48 호남빌2 402 [요촌동60-20]', issue: '',
      approved: false, hold: false, ownerAt: null, paid: false, amount: 21000, boxCount: 1,
      roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '13:41') },
    /* 👀 사장 확인 — 🗑️ 삭제 대상 */
    { id: 'r2', manual: true, fb: 'Mit', name: 'มิตร', phone: '010-3333-4444', zip: '15417',
      address: '경기도 안산시 단원구 고잔동 530-2 2층', msg: '',
      raw: 'มิตร\n010-3333-4444\n경기 안산시 단원구 고잔동 530-2 2층', issue: '',
      approved: false, hold: false, ownerAt: null, paid: null, amount: 31000, boxCount: 1,
      roadSrc: 'parse', photos: [], addrImgs: [], addrThumbs: [], addedAt: iso(today, '13:50') },
    /* 🚚 발송 요청 — 사장 확인·입금 완료된 송장 대상 (직원 카드 삭제 대상) */
    { id: 's1', manual: true, fb: '기유라', name: '기유라', phone: '010-6492-6068', zip: '58452',
      address: '전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1, 영암삼호힐스2차아파트 203동 1202호', msg: '',
      raw: '기유라\n010 6492 6068\n전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1', issue: '',
      approved: true, hold: false, ownerAt: iso(today, '11:20'), paid: true, amount: 32000, boxCount: 1,
      roadSrc: 'owner', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:00') }
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify([]));
  window.__dates = { today: today };
}
"""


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
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True, locale='ko-KR',
                         timezone_id='Asia/Seoul', service_workers='block')
    ctx.add_init_script("""() => {
      if (!sessionStorage.getItem('fake_cfg')) {
        sessionStorage.setItem('fake_cfg', JSON.stringify({ pinHash: '%s', ownerPinHash: '%s' }));
      }
      if (!window.__fakeFs) window.__fakeFs = { writes: [], deletes: [], listeners: 0 };
    }""" % (H1515, H3535))

    def route(r):
        u = r.request.url
        if '/firebasejs/11.6.1/' in u:
            name = u.rsplit('/', 1)[-1].split('?')[0]
            body = FAKE_MOD.get(name)
            if body is not None:
                r.fulfill(status=200, content_type='text/javascript; charset=utf-8',
                          headers={'access-control-allow-origin': '*'}, body=body)
                return
            r.abort()
            return
        if any(b in u for b in BLOCK) or 'gstatic.com' in u:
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


def unlock(pg, pin, seed=True):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if seed:
        pg.evaluate(SEED)
    pg.wait_for_function("window.DDCloud && DDCloud.state && (DDCloud.state() === 'locked' || DDCloud.state() === 'live')", timeout=25000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(700)


def writes(pg):
    return pg.evaluate("window.__fakeFs ? window.__fakeFs.writes.slice() : []")


def clear_writes(pg):
    pg.evaluate("window.__fakeFs.writes.length = 0")


def hidden(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('fbcs_hidden') || '[]')")


def kv_writes(pg):
    return [w for w in writes(pg) if w['path'] == 'shops/dream-delivery/kv/fbcs_hidden']


print('[0] 빌드 산출물 정적 점검 (index.html)')
html = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
ok('role.js 안에 직접 localStorage.setItem(\'fbcs_hidden\') 는 drSetHidden 대체 한 곳만 남음',
   html.count("localStorage.setItem('fbcs_hidden'") == 1 and 'function drSetHidden' in html,
   html.count("localStorage.setItem('fbcs_hidden'"))
ok("drSetHidden → lsSet('fbcs_hidden') 경유 (호출 2곳 · 정의 1곳)", html.count("drSetHidden(hid);") == 2 and
   html.count("function drSetHidden(hid)") == 1 and "lsSet('fbcs_hidden', raw)" in html,
   (html.count("drSetHidden(hid);"), html.count("function drSetHidden(hid)")))
ok('cloud.js lsSet = lsPut + cloudPush', 'window.lsSet = function (k, v) {' in html and 'cloudPush(k, String(v));' in html)
ok('cloud.js 사장 PIN 변경 — 새 조건(dd_pin_ok === prevOwner)', 'okNow === prevOwner' in html)
sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
ok("sw.js CACHE = dream-delivery-v26+ (v27 에서 버전만 올라감)", any(("const CACHE = 'dream-delivery-v%d'" % n) in sw for n in range(26, 40)))

with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════════
    # A — 사장님 3535 · 가짜 Firestore 로 cloudPush(setDoc) 관찰
    # ══════════════════════════════════════════════════════════════════
    print('\n[A] 사장님 3535 — 🗑️ 삭제 → kv/fbcs_hidden 서버 저장(setDoc) → ↩️ 복구')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    attach_err(pg, 'owner390')
    unlock(pg, '3535')
    st = pg.evaluate("({ state: DDCloud.state(), role: document.querySelector('#ddRole').getAttribute('data-role') })")
    ok('가짜 Firestore 연결 = live · 사장님 모드', st['state'] == 'live' and st['role'] == 'owner', st)
    ok('가짜 SDK onSnapshot 구독 4개(items·cs·daylog·kv)', pg.evaluate("window.__fakeFs.listeners") >= 4,
       pg.evaluate("window.__fakeFs.listeners"))

    # lsSet 경유 확인용 래퍼
    pg.evaluate("""() => {
      window.__lsKeys = [];
      var orig = window.lsSet;
      window.lsSet = function (k) { window.__lsKeys.push(k); return orig.apply(this, arguments); };
    }""")

    ok('👀 사장 확인 카드 2장', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)
    clear_writes(pg)

    print('\n[A1] 🗑️ 삭제 (한 번 더 누르기)')
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] [data-act="del-item"]').click()
    pg.wait_for_timeout(250)
    ok('첫 누름 — 아직 안 지움 · 저장 호출 0', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2 and not writes(pg),
       writes(pg))
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] [data-act="del-item"]').click()
    pg.wait_for_timeout(500)
    ok('두 번째 누름 → 카드 사라짐 (1장)', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    ok('기기 저장 fbcs_hidden 에 r2', 'r2' in hidden(pg), hidden(pg))
    ok("lsSet('fbcs_hidden') 경유", 'fbcs_hidden' in pg.evaluate("window.__lsKeys"), pg.evaluate("window.__lsKeys"))
    kw = kv_writes(pg)
    ok('Firestore setDoc → shops/dream-delivery/kv/fbcs_hidden 1회', len(kw) == 1, kw)
    if kw:
        w = kw[0]
        ok('kv 문서 내용 {k:"fbcs_hidden", v:기기값과 동일, t, by}',
           w['data'].get('k') == 'fbcs_hidden' and w['data'].get('v') == json.dumps(hidden(pg), separators=(',', ':')) and
           isinstance(w['data'].get('t'), (int, float)) and w['data'].get('t') > 0 and w['data'].get('by'),
           {k: (str(v)[:60] if k != 'v' else v[:80]) for k, v in w['data'].items()})
        ok('서버 문서 v 안에 r2', 'r2' in json.loads(w['data'].get('v', '[]')))

    print('\n[A2] ↩️ 복구 (보드 위 복구 줄)')
    ok('복구 줄 = 방금 지운 Mit + ↩️ 복구', pg.is_visible('#dUndo') and 'มิตร' in pg.inner_text('#dUndo'))
    clear_writes(pg)
    pg.click('#dUndo .u')
    pg.wait_for_timeout(500)
    ok('카드 다시 2장', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)
    ok('기기 fbcs_hidden 에서 r2 빠짐', 'r2' not in hidden(pg), hidden(pg))
    kw = kv_writes(pg)
    ok('복구도 lsSet → kv/fbcs_hidden setDoc 1회', len(kw) == 1 and
       json.loads(kw[0]['data'].get('v', '[]')) == hidden(pg) and 'r2' not in json.loads(kw[0]['data'].get('v', '[]')), kw)

    # ══════════════════════════════════════════════════════════════════
    print('\n[A3] 👑 사장님 비밀번호 변경 → dd_pin_ok 갱신 → 새로고침해도 안 잠김')
    pg.locator('#ddRole [data-act="gear"]').click()
    pg.wait_for_timeout(400)
    ok('⚙️ 설정 열림', pg.is_visible('#ddSettings'))
    pg.fill('#ddOwPin1', '4646')
    pg.fill('#ddOwPin2', '4646')
    clear_writes(pg)
    pg.click('#ddOwPinSave')
    pg.wait_for_timeout(700)
    st = pg.evaluate("({ ok: localStorage.getItem('dd_pin_ok'), own: localStorage.getItem('dd_pin_owner_local')," +
                     " staff: localStorage.getItem('dd_pin_local'), role: localStorage.getItem('dd_role')," +
                     " msg: (document.getElementById('ddOwPinMsg')||{}).textContent || ''," +
                     " cfg: JSON.parse(sessionStorage.getItem('fake_cfg')||'{}') })")
    ok('dd_pin_owner_local = 새 해시(4646)', st['own'] == H4646, st['own'])
    ok('dd_pin_ok = 새 해시(4646) — 옛 해시(3535) 아님', st['ok'] == H4646 and st['ok'] != H3535, st['ok'])
    ok('firestore config/main ownerPinHash = 새 해시', st['cfg'].get('ownerPinHash') == H4646, st['cfg'])
    ok('설정 안내 = 바꿨어요', '바꿨어요' in st['msg'], st['msg'])
    ok('매장 PIN(pinHash) 은 그대로 1515', st['cfg'].get('pinHash') == H1515, st['cfg'])

    # 온라인 부팅과 같은 판정: dd_pin_ok === pinHash || dd_pin_ok === ownerPinHash
    ok('온라인 부팅 판정 통과 (dd_pin_ok === 새 ownerHash)', st['ok'] == st['cfg'].get('ownerPinHash'))

    print('\n[A4] 새로고침 — 잠금 화면 없이 사장님 모드로 바로')
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_timeout(1500)
    pg.wait_for_function("window.DDCloud && DDCloud.state && DDCloud.state() === 'live'", timeout=20000)
    after = pg.evaluate("({ gate: document.getElementById('pinGate').classList.contains('on')," +
                        " role: document.querySelector('#ddRole') && document.querySelector('#ddRole').getAttribute('data-role')," +
                        " hiddenRole: document.getElementById('ddRole').hidden, ok: localStorage.getItem('dd_pin_ok')," +
                        " state: DDCloud.state() })")
    ok('새로고침 뒤 잠금 화면 안 뜸 (dd_pin_ok 유지)', after['gate'] is False and after['ok'] == H4646, after)
    ok('사장님 모드 · 실시간 연결 유지', after['role'] == 'owner' and after['hiddenRole'] is False and after['state'] == 'live', after)

    print('\n[A5] 사장이 매장 PIN(1515→1516)을 바꿔도 dd_pin_ok(사장) 는 그대로')
    pg.locator('#ddRole [data-act="gear"]').click()
    pg.wait_for_timeout(400)
    pg.fill('#ddPin1', '1516')
    pg.fill('#ddPin2', '1516')
    pg.click('#ddPinSave')
    pg.wait_for_timeout(700)
    st2 = pg.evaluate("({ ok: localStorage.getItem('dd_pin_ok'), staff: localStorage.getItem('dd_pin_local')," +
                      " cfg: JSON.parse(sessionStorage.getItem('fake_cfg')||'{}') })")
    ok('매장 PIN 새 해시(1516) 저장', st2['staff'] == H1516 and st2['cfg'].get('pinHash') == H1516, st2)
    ok('dd_pin_ok 는 사장 해시(4646) 그대로', st2['ok'] == H4646, st2['ok'])
    pg.screenshot(path=os.path.join(SHOTS, 'v26_owner_settings_390.png'))
    ok('콘솔/페이지 오류 0 (owner)', True)
    ctx.close()

    # ══════════════════════════════════════════════════════════════════
    print('\n[B] 직원 1515 — 🚚 발송 요청 카드 🗑️ 삭제 → kv/fbcs_hidden 서버 저장')
    ctx2 = mkctx(br, 390, 844)
    ps = ctx2.new_page()
    attach_err(ps, 'staff390')
    unlock(ps, '1515')
    st = ps.evaluate("({ state: DDCloud.state(), role: document.querySelector('#ddRole').getAttribute('data-role') })")
    ok('직원 모드 · live', st['state'] == 'live' and st['role'] == 'staff', st)
    ps.click('#ddRole #dStaffTabs [data-board="ship"]')   # v30 탭(발송 요청)
    ps.wait_for_timeout(600)
    ok('🚚 발송 요청에 s1 카드', ps.eval_on_selector_all('#dLbody_ship .d-who[data-id="s1"]', 'e => e.length') == 1)
    ps.locator('#dLbody_ship .d-who[data-id="s1"] .d-who-head').click()
    ps.wait_for_timeout(500)
    ok('카드 펼침 · 🗑️ 삭제 버튼 있음', ps.locator('#dLbody_ship .d-who[data-id="s1"] [data-act="del-item"]').count() == 1)
    clear_writes(ps)
    ps.locator('#dLbody_ship .d-who[data-id="s1"] [data-act="del-item"]').click()
    ps.wait_for_timeout(250)
    ps.locator('#dLbody_ship .d-who[data-id="s1"] [data-act="del-item"]').click()
    ps.wait_for_timeout(600)
    ok('직원 삭제 → 기기 fbcs_hidden 에 s1', 's1' in hidden(ps), hidden(ps))
    kw = kv_writes(ps)
    ok('직원 삭제도 Firestore kv/fbcs_hidden setDoc', len(kw) == 1 and 's1' in json.loads(kw[0]['data'].get('v', '[]')), kw)
    ok('카드 목록에서 사라짐', ps.eval_on_selector_all('#dLbody_ship .d-who[data-id="s1"]', 'e => e.length') == 0)
    ctx2.close()
    br.close()

print('\n콘솔/페이지 오류: %d건' % len(ERRS))
for e in ERRS[:10]:
    print('  -', e)
print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
if FAIL or ERRS:
    for f in FAIL:
        print('  ❌', f)
    raise SystemExit(1)
print('모두 통과 ✅')
