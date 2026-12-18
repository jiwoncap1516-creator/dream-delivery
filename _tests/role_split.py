#!/usr/bin/env python3
"""직원(1515)·사장(3535) 화면 — 로컬(index.html) 점검.

· Firebase 요청은 전부 막아(abort) 이 기기(localStorage)만으로 돌린다.
  → 운영 Firestore 는 읽지도 쓰지도 않는다. 테스트 고객은 localStorage 에만 생긴다.
· 390 / 320px · 한/태/영 · 카드 펼침 · 입력/등록 · CJ 송장 엑셀 · 사장 확인 ·
  콘솔 오류 0건을 확인하고 스크린샷을 남긴다.
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8799
os.makedirs(SHOTS, exist_ok=True)

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr')


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True)
    def route(r):
        u = r.request.url
        if any(b in u for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def unlock(pg, pin):
    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(400)


errs = []
with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ── 1) 직원 390px ─────────────────────────────────────
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
    pg.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error' else None)
    unlock(pg, '1515')

    print('[staff] role =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    print('[staff] 타일 수 =', pg.eval_on_selector_all('#ddRole .d-tile', 'els => els.length'))
    print('[staff] 타일 글자 =', pg.eval_on_selector_all('#ddRole .d-tile', 'els => els.map(e => e.innerText.replace(/\\n/g,"|"))'))
    print('[staff] 열린 목록 =', pg.evaluate("document.querySelector('#ddRole .d-list.show') && document.querySelector('#ddRole .d-list.show').getAttribute('data-board')"))
    print('[staff] 사장 기능 숨김 =', pg.evaluate("""
      () => ({
        review: !!document.querySelector('#ddRole .d-board'),
        gear: !!document.querySelector('#ddRole .d-gear'),
        modes: !!document.querySelector('#ddRole .d-modes'),
        settingsVisible: !document.getElementById('ddSettings').hidden
      })"""))
    print('[staff] 상단 한 줄 =', pg.inner_text('#ddRole .d-hd').replace('\n', ' | '))
    print('[staff] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'els => els.map(e => e.innerText.trim())'))
    print('[staff] 언어 버튼 =', pg.eval_on_selector_all('#ddRole .d-seg b', 'els => els.map(e => e.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_390_top.png'))

    # 새 고객 등록 (이 기기만)
    pg.fill('#dFb', 'ZZ직원테스트')
    pg.fill('#dRaw', '프린야\n010-1234-5678\n경기도 고양시 일산서구 중앙대로 1568 3층 401호\n농막이에요 지번으로 꼭 부탁드려요')
    pg.set_input_files('#dFile', os.path.join(BASE, '_tests', 'mid_photo.jpg'))
    pg.wait_for_function("() => document.querySelectorAll('#dShots img').length >= 1", timeout=20000)
    pg.click('#dAddBtn')
    pg.wait_for_timeout(1200)
    print('[staff] 등록 뒤 발송 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=ship] .tn').textContent"))
    print('[staff] 등록 뒤 사진 미리보기 비었나 =', pg.evaluate("document.querySelectorAll('#dShots img').length === 0"))
    pg.click('#ddRole .d-tile[data-board=ship]')
    pg.wait_for_timeout(300)
    print('[staff] 발송 카드 수 =', pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length'))
    print('[staff] 보드 전환 때 첫 카드 접힘(v17) =', pg.evaluate("!document.querySelector('#ddRole .d-who.open .d-who-body')"))
    # 카드 한 장 펼치기 (v17: 목록만 열리고 카드는 눌러야 펼침)
    pg.locator('#ddRole .d-list.show .d-who-head').first.click()
    pg.wait_for_timeout(300)
    # 접었다 펴기
    pg.locator('#ddRole .d-list.show .d-who-head').first.click()
    pg.wait_for_timeout(250)
    print('[staff] 한 번 누르면 접힘 =', pg.evaluate("!document.querySelector('#ddRole .d-who.open')"))
    pg.locator('#ddRole .d-list.show .d-who-head').first.click()
    pg.wait_for_timeout(250)
    print('[staff] 카드 펼침 =', pg.evaluate("!!document.querySelector('#ddRole .d-who.open .d-who-body')"),
          '| AI 정리 줄 =', pg.eval_on_selector_all('#ddRole .d-who.open .d-ai dt', 'e => e.map(x => x.innerText)'))
    print('[staff] 카드 버튼 =', pg.eval_on_selector_all('#ddRole .d-who.open .d-wacts button', 'e => e.map(x => x.innerText.trim())'))
    print('[staff] 추천 답장 =', pg.evaluate("!!document.querySelector('#ddRole .d-who.open .d-reply-th')"),
          '| 복사·페북 =', pg.eval_on_selector_all('#ddRole .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_390_card.png'))

    # 송장 대상 표시 → 사장 확인 대기로 (ownerAt=null)
    pg.locator('#ddRole .d-who.open .d-wacts .pri').first.click()
    pg.wait_for_timeout(800)
    print('[staff] 송장 대상 뒤 저장값 =', pg.evaluate("""
      () => { const ids = JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]');
              const it = JSON.parse(localStorage.getItem('fbcs_item_'+ids[ids.length-1])||'{}');
              return {approved: it.approved, ownerAt: it.ownerAt, name: it.name, zip: it.zip,
                      addr: (it.address||'').slice(0,24), form: !!localStorage.getItem('fbcs_item_'+ids[ids.length-1])}; }"""))

    # CJ 송장 엑셀 — 아직 사장 확인 전이라 "송장 대상 없음" 이 정상 (확인은 사장 몫)
    pg.click('#ddRole .d-bar .second')
    pg.wait_for_timeout(500)
    print('[staff] 확인 전 CJ 엑셀 토스트 =', pg.inner_text('#toast'))

    # 기존 앱 화면(.wrap)이 가려졌나
    print('[staff] 기존 화면 숨김 =', pg.evaluate("getComputedStyle(document.querySelector('.wrap')).display"))

    # ── 킵 요청: 두 번째 고객 → 📦 보류 → 킵 보드 → ✅ 킵 해제 ──
    pg.fill('#dFb', 'ZZ킵고객')
    pg.fill('#dRaw', '나야\n010-2222-3333\n서울 동대문구 장한로 24 101동 903호')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(900)
    if pg.evaluate("!document.querySelector('#ddRole .d-list.show[data-board=ship]')"):
        pg.click('#ddRole .d-tile[data-board=ship]')
    pg.wait_for_timeout(350)
    pg.locator('#ddRole .d-list.show .d-who-head').first.click()   # v17: 카드는 눌러야 펼침
    pg.wait_for_timeout(300)
    print('[staff keep] 새 고객 카드 이름 =', pg.evaluate("(document.querySelector('#ddRole .d-who.open .d-who-n')||{}).innerText"))
    pg.locator('#ddRole .d-who.open .d-wacts .sec').first.click()  # 📦 보류
    pg.wait_for_timeout(700)
    print('[staff keep] 킵 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=keep] .tn').textContent"),
          '| 발송 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=ship] .tn').textContent"))
    pg.click('#ddRole .d-tile[data-board=keep]')
    pg.wait_for_timeout(300)
    pg.locator('#ddRole .d-list.show .d-who-head').first.click()   # v17: 카드는 눌러야 펼침
    pg.wait_for_timeout(300)
    print('[staff keep] 카드 =', pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length'),
          '| 버튼 =', pg.eval_on_selector_all('#ddRole .d-list.show .d-wacts button', 'e => e.map(x => x.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_390_keep.png'))
    pg.locator('#ddRole .d-list.show .d-wacts .pri').first.click()  # ✅ 킵 해제
    pg.wait_for_timeout(700)
    print('[staff keep] 해제 뒤 킵 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=keep] .tn').textContent"),
          '| 발송 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=ship] .tn').textContent"))

    # ── CS 보드: csNeed 고객을 넣고 ✅ 답장 완료 ─────────────────
    pg.evaluate("""() => {
        const id = 'm_cstest';
        const rec = {id: id, kind: 'manual', fb: 'ZZ씨에스', name: '', phone: '010-5555-6666',
          zip: '', address: '', msg: '', raw: '가디건 색상이 사진과 달라요. 교환되나요?',
          csNeed: true, cs: 'todo', issue: '교환 문의', csAt: new Date().toISOString(),
          photos: [], addrImgs: [], addrThumbs: [], approved: false, hold: false};
        localStorage.setItem('fbcs_item_' + id, JSON.stringify(rec));
        const ids = JSON.parse(localStorage.getItem('fbcs_new_ids') || '[]');
        if (ids.indexOf(id) < 0) ids.push(id);
        localStorage.setItem('fbcs_new_ids', JSON.stringify(ids));
    }""")
    pg.reload()
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(900)
    print('[staff cs] CS 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=cs] .tn').textContent"))
    # v20: 💬 CS 확인 타일 = 큰 팝업 → '답장 대기' 칩이 기존 CS 손님 목록을 연다
    pg.click('#ddRole .d-tile[data-board=cs]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
    pg.wait_for_timeout(300)
    # v21: 💬 CS 확인 팝업의 '답장 대기' 탭이 기존 CS 손님 목록이다
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(450)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()   # v17: 카드는 눌러야 펼침
    pg.wait_for_timeout(300)
    print('[staff cs] 카드 =', pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length'),
          '| 버튼 =', pg.eval_on_selector_all('#dRScrim #dRReply .d-wacts button', 'e => e.map(x => x.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_390_cs.png'))
    pg.locator('#dRScrim #dRReply .d-wacts .pri').first.click()   # ✅ 답장 완료
    pg.wait_for_timeout(500)
    pg.click('#dRScrim .r-x')                                    # 팝업 닫기 (v21)
    pg.wait_for_timeout(300)
    pg.wait_for_timeout(700)
    print('[staff cs] 답장 완료 뒤 타일 =', pg.evaluate("document.querySelector('#ddRole .d-tile[data-board=cs] .tn').textContent"))

    # 직원 아래 버튼: ✅ 오늘 송장 등록 완료 (사장 확인 전이라 0건 안내가 정상)
    pg.click('#ddRole .d-bar .primary')
    pg.wait_for_timeout(500)
    print('[staff] 오늘 송장 등록 완료 토스트 =', pg.inner_text('#toast')[:60])

    # 320px 넘침
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(500)
    print('[staff 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'),
          'clientWidth =', pg.evaluate('document.documentElement.clientWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_320.png'))

    # 태국어 / 영어
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    print('[staff th] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile .tl', 'e => e.map(x => x.innerText)'),
          '| 역할 =', pg.inner_text('#ddRole .d-role'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_staff_390_th.png'))
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(700)
    print('[staff en] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'))
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(500)

    # ── 2) 사장 3535 (같은 기기 · 잠금 → 3535) ────────────
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(600)
    print('[owner] role =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    print('[owner] 모드 탭 =', pg.eval_on_selector_all('#ddRole .d-mode', 'e => e.map(x => x.innerText.replace(/\\n/g,"/"))'))
    print('[owner] 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText)'))
    print('[owner] 검수 카드 =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'))
    print('[owner] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'))
    print('[owner] 3보드 타일(접힘) =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'),
          '| 목록 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))
    print('[owner] 검수 카드 내용 =', pg.evaluate("""() => {
        const c = document.querySelector('#ddRole .d-ord');
        if (!c) return null;
        const q = c.querySelector('.d-quote') || c.querySelector('.a-raw');
        return {head: c.querySelector('.d-ord-top').innerText.replace(/\\n/g,'|'),
                src: q ? q.innerText.slice(0,40) : '(접힘)',
                kv: Array.from(c.querySelectorAll('.d-kv dd')).map(d => d.innerText.replace(/\\n/g,' ')),
                acts: Array.from(c.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()),
                photo: !!c.querySelector('.d-thumb img')};}"""))
    pg.screenshot(path=os.path.join(SHOTS, 'role_owner_390_top.png'))

    # 사진 크게 보기 (썸네일 → #zoom → ESC)
    if pg.evaluate("!!document.querySelector('#ddRole .d-ord .d-thumb img')"):
        pg.locator('#ddRole .d-ord .d-thumb img').first.click()
        pg.wait_for_timeout(500)
        print('[owner] 사진 확대 =', pg.evaluate("document.getElementById('zoom').classList.contains('open')"))
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(400)

    # ✏️ 수정 → 저장
    pg.locator('#ddRole .d-ord .d-acts .mini').first.click()
    pg.wait_for_timeout(300)
    print('[owner] 수정 칸 =', pg.eval_on_selector_all('#ddRole .d-ed input[data-f]', 'e => e.map(x => x.getAttribute("data-f"))'))
    pg.fill('#ddRole .d-ed input[data-f="zip"]', '10500')
    pg.click('#ddRole .d-ed-btns .save')
    pg.wait_for_timeout(700)
    print('[owner] 수정 반영 =', pg.evaluate("""() => {
        const ids = JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]');
        const it = JSON.parse(localStorage.getItem('fbcs_item_'+ids[ids.length-1])||'{}');
        return {zip: it.zip, src: it.roadSrc};}"""))

    # 행안부 붙여넣기 → 적용 → 저장
    pg.locator('#ddRole .d-ord .d-acts .mini').first.click()
    pg.wait_for_timeout(300)
    pg.fill('#ddRole .d-ed input[data-f="juso"]', '(03172) 서울특별시 종로구 세종대로 209')
    pg.locator('#ddRole .d-ed [data-act="juso-apply"]').first.click()
    pg.wait_for_timeout(600)
    print('[owner] 행안부 적용 뒤 칸 =', pg.evaluate("""() => ({
        zip: document.querySelector('#ddRole .d-ed input[data-f=\"zip\"]').value,
        addr: document.querySelector('#ddRole .d-ed input[data-f=\"address\"]').value})"""))
    pg.locator('#ddRole .d-ed-btns .save').first.click()
    pg.wait_for_timeout(700)

    # ✅ 확인 → 송장 대상
    pg.locator('#ddRole .d-ord .d-acts .ok').first.click()
    pg.wait_for_timeout(800)
    print('[owner] 확인 뒤 저장값 =', pg.evaluate("""() => {
        const ids = JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]');
        const it = JSON.parse(localStorage.getItem('fbcs_item_'+ids[ids.length-1])||'{}');
        return {approved: it.approved, ownerAt: !!it.ownerAt, phone: it.phone, msg: it.msg};}"""))
    print('[owner] 칩(확인 뒤) =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText)'))
    print('[owner] 검수 카드(확인 뒤) =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'))

    # 📄 CJ 송장 접수 — 확인한 건으로 엑셀이 나오는지 (+ 오늘 보관함으로 이동)
    with pg.expect_download(timeout=25000) as dl:
        pg.click('#ddRole .d-bar .primary')
    d = dl.value
    print('[owner] CJ 엑셀 파일 =', d.suggested_filename)
    pg.wait_for_timeout(1200)
    print('[owner] 출력 뒤 토스트 =', pg.inner_text('#toast'))
    print('[owner] 출력 뒤 보관함 =', pg.evaluate("JSON.parse(localStorage.getItem('fbcs_daylog_index')||'[]')"),
          '| 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText)'))

    # 서브 탭: CS · 입금 · 보관함
    for sub in ('cs', 'pay', 'arch'):
        pg.click('#ddRole .d-subs button[data-sub="%s"]' % sub)
        pg.wait_for_timeout(420)
        print('[owner sub %s] 카드 =' % sub, pg.eval_on_selector_all('#ddRole #dOwnerPane .d-card, #ddRole #dOwnerPane .d-day', 'e => e.length'),
              '| 빈 안내 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .d-empty', 'e => e.length'),
              '| 서브 줄 숨김 =', pg.evaluate("document.getElementById('dSubs').hidden"))
        if sub == 'arch':
            pg.screenshot(path=os.path.join(SHOTS, 'role_owner_390_arch.png'))
        pg.locator('#ddRole .d-sub-h .back').first.click()
        pg.wait_for_timeout(320)

    # AI 테스트 탭
    pg.click('#ddRole .d-mode[data-view="ai"]')
    pg.wait_for_timeout(2500)
    print('[owner ai] AI 화면 붙었나 =', pg.evaluate("!!document.querySelector('#dAiHost #mode-ai') && !document.querySelector('#mode-ai').hidden"))
    print('[owner ai] AI 제목 =', pg.evaluate("(document.querySelector('#aiTitle')||{}).textContent"))
    print('[owner ai] 단계 =', pg.eval_on_selector_all('#aiStages .aip-sec, #aiStages > div', 'e => e.length'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_owner_390_ai.png'))
    pg.click('#ddRole .d-mode[data-view="work"]')
    pg.wait_for_timeout(500)
    print('[owner ai→work] 검수 보드 복귀 =', pg.evaluate("!!document.querySelector('#ddRole .d-board') && !document.querySelector('#ddRole .d-bar').hidden"))

    # 설정 열기
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(400)
    print('[owner] 설정 열림 =', pg.evaluate("!document.getElementById('ddSettings').hidden"),
          '| 지금 역할 =', pg.evaluate("(document.getElementById('ddRoleNow')||{}).textContent"),
          '| 사장 비번 칸 =', pg.evaluate("!!document.getElementById('ddOwPinSave')"))
    pg.screenshot(path=os.path.join(SHOTS, 'role_owner_390_settings.png'))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)

    # 사장 320px
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(400)
    print('[owner 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_owner_320.png'))

    # 사장 태국어 / 영어
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(800)
    print('[owner th] 모드 =', pg.eval_on_selector_all('#ddRole .d-mode b', 'e => e.map(x => x.innerText)'),
          '| 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'),
          '| 역할 =', pg.inner_text('#ddRole .d-role'))
    pg.screenshot(path=os.path.join(SHOTS, 'role_owner_390_th.png'))
    pg.click('#ddRole .d-subs button[data-sub="pay"]')
    pg.wait_for_timeout(400)
    print('[owner th pay] 카드 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .d-card', 'e => e.length'))
    pg.locator('#ddRole .d-sub-h .back').first.click()
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(800)
    print('[owner en] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'),
          '| 검수 제목 =', pg.inner_text('#ddRole .d-sec-h'))
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(500)
    ctx.close()

    # ── 3) 새 기기: 1515 로 바로 (기억) ───────────────────
    ctx2 = mkctx(br, 390, 844)
    pg2 = ctx2.new_page()
    pg2.on('pageerror', lambda e: errs.append('pageerror2: %s' % e))
    unlock(pg2, '1515')
    pg2.reload()
    pg2.wait_for_timeout(2500)
    print('[기억] 새로고침 뒤 게이트 없이 =', pg2.evaluate("document.getElementById('pinGate').hidden"),
          '| 역할 =', pg2.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    # 오답 거부
    pg2.click('#ddRole .d-seg b[data-l="ko"]')
    ctx2.close()

    # 오답
    ctx3 = mkctx(br, 390, 844)
    pg3 = ctx3.new_page()
    pg3.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg3.wait_for_selector('#pinGate.on', timeout=20000)
    pg3.keyboard.type('9999', delay=25)
    pg3.wait_for_timeout(1200)
    print('[오답] 잠금 유지 =', pg3.evaluate("!document.getElementById('pinGate').hidden"),
          '| 안내 =', pg3.inner_text('#pinMsg'))
    print('[오답] 잠금 화면에 숫자 힌트 =', pg3.evaluate("""
      () => { const b = document.querySelector('.pin-card').innerText;
              return /1515|3535/.test(b); }"""))
    ctx3.close()

    # ── 4) 예전 기기(역할 없이 잠금만 풀어 둔 기기) → 한 번 더 번호를 넣게 ──
    ctx4 = mkctx(br, 390, 844)
    pg4 = ctx4.new_page()
    pg4.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg4.wait_for_selector('#pinGate.on', timeout=20000)
    pg4.evaluate("""() => {
        localStorage.setItem('dd_pin_ok', 'old-hash');
        localStorage.removeItem('dd_role');
    }""")
    pg4.reload()
    pg4.wait_for_selector('#pinGate.on', timeout=20000)
    print('[예전 기기] 다시 잠금 =', pg4.is_visible('#pinGate'),
          '| dd_pin_ok =', pg4.evaluate("localStorage.getItem('dd_pin_ok')"))
    pg4.keyboard.type('3535', delay=25)
    pg4.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg4.wait_for_timeout(900)
    print('[예전 기기] 3535 넣으니 =', pg4.evaluate("document.documentElement.getAttribute('data-dd-role')"),
          '| 저장된 역할 =', pg4.evaluate("localStorage.getItem('dd_role')"))
    pg4.reload()
    pg4.wait_for_timeout(2500)
    print('[예전 기기] 새로고침 뒤 =', pg4.evaluate("document.documentElement.getAttribute('data-dd-role')"),
          '| 게이트 =', pg4.evaluate("document.getElementById('pinGate').hidden ? '숨김' : '보임'"))
    ctx4.close()
    br.close()

print('\n콘솔/페이지 오류 %d건' % len(errs))
for e in errs[:12]:
    print(' -', e)
