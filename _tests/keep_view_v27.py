#!/usr/bin/env python3
"""드림택배 v27 — 화면 유지 점검 (새로고침·카메라/갤러리 다녀와도 그대로)

지원님 추가 지시(2026-12-21): "모든 앱에서 화면 유지좀 하게해줘 ㅠ 사진올리다 다시하고"
  · PIN(자동 로그인) · 역할 · 열린 보드 탭(STAB·OTAB·OSUB) · CS 확인 모달 + 상태 탭 + 보고 있던 손님
  · 입력값(#dFb · #dRaw · 검색어 · 반송 빠른등록 · ✏️ 수정 칸) · 올리던 사진(IndexedDB dd_pending_v1)
  이 `location.reload()` 뒤에도 그대로 돌아오는지 Playwright 로 확인한다 (이 기기 저장만 · Firebase 차단).
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8847
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT
IMG = os.path.join(BASE, 'images', 'sheet_priyarat_addr.png')
IMG2 = os.path.join(BASE, 'images', 'sheet_pischu_addr.png')

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr', 'api.openai.com')

SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  try { indexedDB.deleteDatabase('dd_pending_v1'); } catch (e) {}
  const cs = [
    { id: 'cs_a', kind: 'cs', fb: 'Tanyalut Toei', issue: '수요일 저녁 입금 예정 (테스트)', raw: '',
      amount: 17000, paid: null, photos: [], csNeed: true, cs: 'todo', csAt: '2026-12-14T17:50:00+09:00', csDoneAt: null },
    { id: 'cs_b', kind: 'cs', fb: 'Urai Kh', issue: '슬립 확인 필요 (테스트)', raw: '', amount: 28000, paid: null,
      photos: [], csNeed: true, cs: 'todo', csAt: '2026-12-14T17:57:00+09:00', csDoneAt: null },
    { id: 'cs_h', kind: 'cs', fb: 'Sunisa Jh', issue: '미입금 (테스트)', raw: '', amount: 133000, paid: '미입금', photos: [],
      csNeed: true, cs: 'todo', csAt: '2026-12-16T18:11:00+09:00', csDoneAt: null,
      csHold: true, csHoldReason: '입금 확인 후', csHoldNote: '아침에', csHoldAt: '2026-12-21T18:00:00+09:00' }
  ];
  cs.forEach(c => localStorage.setItem('fbcs_cs_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(cs.map(c => c.id)));
  const it = { id: 'sh1', manual: true, fb: '기유라', name: '기유라', phone: '010-1111-2222', zip: '58452',
    address: '전남 영암군 삼호읍 용앙리 1', msg: '', raw: '', issue: '', photos: [],
    approved: true, hold: false, ownerAt: '2026-12-21T11:20:00+09:00', paid: true, amount: 32000, boxCount: 1,
    roadSrc: 'owner', addedAt: '2026-12-21T09:00:00+09:00' };
  localStorage.setItem('fbcs_item_sh1', JSON.stringify(it));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(['sh1']));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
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


def mkctx(br, w=390, h=844):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')

    def route(r):
        u = r.request.url
        if any(b in u for b in BLOCK):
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
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(900)


def reload_keep(pg, tag):
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(900)


def idb_dump(pg):
    return pg.evaluate("""() => new Promise(function (res) {
      var rq = indexedDB.open('dd_pending_v1', 1);
      rq.onerror = function () { res(null); };
      rq.onsuccess = function () {
        var db = rq.result;
        if (!db.objectStoreNames.contains('kv')) { res({}); return; }
        var tx = db.transaction('kv', 'readonly'), st = tx.objectStore('kv'), out = {};
        ['addr', 'slip', 'rpend'].forEach(function (k) {
          var g = st.get(k);
          g.onsuccess = function () { out[k] = Array.isArray(g.result) ? g.result.length : 0; };
        });
        tx.oncomplete = function () { res(out); };
      };
    })""")


def inner(pg, sel):
    return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText.replace(/\\n/g, ' | ') : ''; }", sel)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # A) 직원 1515 — 입력값 · 올리던 사진 · 보드 탭 · CS 모달 · 보류 시트
    # ══════════════════════════════════════════════════════════════
    print('\n[A] 직원 1515 — 사진 올리다 새로고침돼도 그대로')
    ctx = mkctx(br)
    pg = ctx.new_page()
    attach_err(pg, 'staff')
    unlock(pg, '1515')
    pg.click('#dStaffTabs [data-board="input"]')     # v30 — 택배 입력은 별도 탭
    pg.wait_for_timeout(300)
    pg.fill('#dFb', '테스트손님')
    pg.fill('#dRaw', '경기도 평택시 목천로 74-24 1층\n010-1234-5678')
    pg.set_input_files('#dFile', IMG)
    pg.wait_for_function("document.querySelectorAll('#dShots img').length === 1", timeout=8000)
    pg.set_input_files('#dSlipFile', IMG2)
    pg.wait_for_function("document.querySelectorAll('#dSlipShots img').length === 1", timeout=8000)
    pg.wait_for_timeout(500)
    db = idb_dump(pg)
    ok('IndexedDB(dd_pending_v1) 에 주소 사진 1 · 입금 캡처 1 임시저장', db and db.get('addr') == 1 and db.get('slip') == 1, db)

    # 발송 요청 보드 열어 둔 채 새로고침 (탭 유지)
    pg.click('#ddRole #dStaffTabs [data-board="ship"]')
    pg.wait_for_timeout(450)
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_before_reload_staff.png'))
    reload_keep(pg, 'staff1')
    ok('새로고침 → PIN 유지 (잠금 화면 없이 바로 직원 화면)', pg.evaluate("!document.querySelector('#pinGate.on')") and pg.get_attribute('#ddRole', 'data-role') == 'staff')
    ok('입력값 복원 — 페북 아이디 · 주소 글', pg.input_value('#dFb') == '테스트손님' and '목천로 74-24' in pg.input_value('#dRaw'), (pg.input_value('#dFb'), pg.input_value('#dRaw')))
    pg.wait_for_function("document.querySelectorAll('#dShots img').length === 1 && document.querySelectorAll('#dSlipShots img').length === 1", timeout=8000)
    ok('올리던 사진 복원 — 주소 사진 1 · 입금 캡처 1 (IndexedDB)', True)
    ok('열어 둔 보드 탭(발송 요청) 복원', pg.evaluate("document.querySelector('#ddRole #dStaffTabs [data-board=ship]').classList.contains('on') && !!document.querySelector('#dLbody_ship')"))
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_after_reload_staff.png'))

    # CS 모달 열어 두 번째 손님까지 보고 새로고침
    print('\n[A2] CS 확인 모달 보다가 새로고침')
    pg.click('#ddRole #dStaffTabs [data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
    pg.wait_for_timeout(400)
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(350)
    ok('새로고침 전 — CS 보드 2번째 손님 Urai Kh (2 / 2명)', pg.inner_text('.csx-nick') == 'Urai Kh' and '2 / 2명' in inner(pg, '#dRProg'), (pg.inner_text('.csx-nick'), inner(pg, '#dRProg')))
    reload_keep(pg, 'staff2')
    ok('CS 확인 모달 복원 — 답장 대기 탭 · 보고 있던 Urai Kh (2 / 2명)',
       pg.evaluate("!!document.querySelector('#dRScrim .d-sheet.csx')") and
       pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'wait' and
       pg.inner_text('.csx-nick') == 'Urai Kh' and '2 / 2명' in inner(pg, '#dRProg'),
       (pg.inner_text('.csx-nick'), inner(pg, '#dRProg')))
    ok('모달을 열면 뒤 보드 탭은 접힘(설계대로) · 입력값·사진은 그대로',
       pg.input_value('#dFb') == '테스트손님' and pg.evaluate("document.querySelectorAll('#dShots img').length") == 1)
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_after_reload_cs.png'))

    # 보류 시트 + 메모 적다가 새로고침
    print('\n[A3] 보류 시트 열어 메모 적다 새로고침')
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(300)
    pg.click('#dRHs .csx-hs-chip[data-i="3"]')
    pg.wait_for_timeout(200)
    pg.fill('#dRHsMemo', '오후 3시에 다시 확인')
    pg.wait_for_timeout(500)
    reload_keep(pg, 'staff3')
    ok('보류 시트 복원 — 열림 · 고른 사유(내일 다시) · 메모 그대로',
       pg.evaluate("!!document.querySelector('#dRHs .csx-hs')") and
       pg.evaluate("Array.from(document.querySelectorAll('.csx-hs-chip')).findIndex(e => e.classList.contains('on'))") == 3 and
       pg.input_value('#dRHsMemo') == '오후 3시에 다시 확인',
       (pg.evaluate("!!document.querySelector('#dRHs .csx-hs')"), pg.evaluate("!!document.querySelector('#dRHsMemo') && document.querySelector('#dRHsMemo').value")))
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_holdsheet_after_reload.png'))
    pg.click('#dRHs .csx-hs-cancel')
    pg.wait_for_timeout(200)
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    reload_keep(pg, 'staff4')
    ok('닫은 상태도 유지 — 새로고침해도 모달 닫힘 · 입력값·사진은 그대로',
       pg.evaluate("!document.querySelector('#dRScrim')") and pg.input_value('#dFb') == '테스트손님' and
       pg.evaluate("document.querySelectorAll('#dShots img').length") == 1)

    # 반송·교환 빠른등록 칸 + 사진 유지
    print('\n[A4] 반송·교환 빠른등록 칸 + 사진')
    pg.click('#ddRole #dStaffTabs [data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
    pg.wait_for_timeout(300)
    pg.click('#dRTabs .csx-tab[data-tab="ret"]')
    pg.wait_for_timeout(300)
    pg.click('#dRRegBox .r-reg-h')
    pg.wait_for_timeout(200)
    pg.fill('#dRFb', '반송손님')
    pg.fill('#dRMemo', '박스 3')
    pg.set_input_files('#dRFile', IMG)
    pg.wait_for_function("document.querySelectorAll('#dRShots img').length === 1", timeout=8000)
    pg.wait_for_timeout(450)
    db = idb_dump(pg)
    ok('반송 빠른등록 사진 IndexedDB(rpend) 1', db and db.get('rpend') == 1, db)
    reload_keep(pg, 'staff5')
    ok('반송·교환 탭 + 빠른등록 펼침 · 이름/메모 복원',
       pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'ret' and
       pg.evaluate("document.querySelector('#dRRegBox').classList.contains('open')") and
       pg.input_value('#dRFb') == '반송손님' and pg.input_value('#dRMemo') == '박스 3')
    pg.wait_for_function("document.querySelectorAll('#dRShots img').length === 1", timeout=8000)
    ok('반송 빠른등록 사진 복원', True)
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_ret_after_reload.png'))

    # 실제 추가하면 임시저장 비움
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # B) 사장 3535 — 보드 탭 · 서브 탭 · CS 모달 탭 · ✏️ 수정 칸
    # ══════════════════════════════════════════════════════════════
    print('\n[B] 사장 3535 — 열린 보드 · CS 모달 탭 · 수정 칸 유지')
    ctx = mkctx(br)
    pg = ctx.new_page()
    attach_err(pg, 'owner')
    unlock(pg, '3535')
    # 발송 요청 보드 → ✏️ 수정 칸 열어 이름 고치는 중
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(450)
    pg.locator('#dLbody_ship .d-owncard [data-act="edit"]').first.click()
    pg.wait_for_timeout(300)
    pg.fill('#Lbody_ship input[data-f="name"]'.replace('#Lbody_ship', '#dLbody_ship'), '고친이름')
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_owner_edit_before.png'))
    reload_keep(pg, 'owner1')
    ok('사장 — 열어 둔 발송 요청 보드 + ✏️ 수정 칸 + 고치던 이름 복원',
       pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=ship]').classList.contains('on')") and
       pg.evaluate("!!document.querySelector('#dLbody_ship input[data-f=name]')") and
       pg.input_value('#dLbody_ship input[data-f="name"]') == '고친이름',
       pg.evaluate("(document.querySelector('#dLbody_ship input[data-f=name]') || {}).value"))
    # 수정 닫고 → 서브 탭 입금 → 새로고침
    pg.locator('#dLbody_ship [data-act="edit-cancel"]').first.click()
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-subs button[data-sub="pay"]')
    pg.wait_for_timeout(350)
    reload_keep(pg, 'owner2')
    ok('사장 — 서브 탭(💰 입금) 유지', pg.evaluate("!!document.querySelector('#dOwnerPane .d-sub-h')") and '입금' in inner(pg, '#dOwnerPane .d-sub-h'), inner(pg, '#dOwnerPane .d-sub-h'))
    pg.click('#dOwnerPane .back, [data-act="back"]')
    pg.wait_for_timeout(300)
    # CS 모달 → 보류 탭(1명) → 새로고침
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
    pg.wait_for_timeout(350)
    pg.click('#dRTabs .csx-tab[data-tab="hold"]')
    pg.wait_for_timeout(350)
    reload_keep(pg, 'owner3')
    ok('사장 — CS 모달 + 보류 탭 + 그 손님(Sunisa Jh) 복원',
       pg.evaluate("!!document.querySelector('#dRScrim .d-sheet.csx')") and
       pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'hold' and
       pg.inner_text('.csx-nick') == 'Sunisa Jh',
       (pg.inner_text('.csx-nick') if pg.evaluate("!!document.querySelector('.csx-nick')") else 'no nick'))
    pg.screenshot(path=os.path.join(SHOTS, 'v27_keep_owner_after_reload.png'))
    ctx.close()

    # ── 이동 후 첫 손님 추가 → 사진 임시저장 비움
    print('\n[C] 사진 임시저장 비움 — 추가 성공 시')
    ctx = mkctx(br)
    pg = ctx.new_page()
    attach_err(pg, 'staff-clear')
    unlock(pg, '1515')
    pg.click('#dStaffTabs [data-board="input"]')
    pg.wait_for_timeout(300)
    pg.fill('#dFb', '새손님')
    pg.fill('#dRaw', '경기도 평택시 테스트로 1')
    pg.set_input_files('#dFile', IMG)
    pg.wait_for_function("document.querySelectorAll('#dShots img').length === 1", timeout=8000)
    pg.wait_for_timeout(500)
    ok('추가 전 — IndexedDB addr 1', (idb_dump(pg) or {}).get('addr') == 1, idb_dump(pg))
    pg.click('#dAddBtn')
    pg.wait_for_timeout(1200)
    db = idb_dump(pg)
    ok('추가 성공 → 입력칸·임시 사진 비워지고 IndexedDB addr 0',
       pg.input_value('#dFb') == '' and pg.input_value('#dRaw') == '' and
       pg.evaluate("document.querySelectorAll('#dShots img').length") == 0 and db.get('addr') == 0, (db, pg.input_value('#dFb')))
    ctx.close()
    br.close()

httpd.shutdown()

print('\n════════════════════════════════════════')
print('PASS %d · FAIL %d · ERRS %d' % (len(PASS), len(FAIL), len(ERRS)))
for f in FAIL:
    print('  -', f)
if ERRS:
    print('ERRS:', ERRS[:8])
sys.exit(1 if (FAIL or ERRS) else 0)
