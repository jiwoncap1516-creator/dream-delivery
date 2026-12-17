#!/usr/bin/env python3
"""🚨 반송 · 교환 · 오배송 · 수거 — 💬 CS 확인 큰 팝업 (v20) 점검.

· Firebase 요청은 전부 막아(abort) 이 기기(localStorage)만으로 돌린다.
  → 운영 Firestore 는 읽지도 쓰지도 않는다(보관함 57건·오늘 보드 그대로).
· 확인: 390px 직원(1515 태국어/한국어)·사장(3535 한국어) · 320px
    타일 ● 중요 배지 · 94% 너비/91vh 시트 · 유형 필터 4개 · 빠른 등록(사진·페북·메모) ·
    단계 막대 한 탭 전환 · 재발송 송장 넣기(사장) · 택배사 클레임 메모 ·
    해결됨 처리/되돌리기 · 하단 해결법 펼침 · 매일 유지(마감·새로 열기) · 콘솔 오류 0건.
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8802
os.makedirs(SHOTS, exist_ok=True)
PHOTO = os.path.join(BASE, '_tests', 'mid_photo.jpg')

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

SEED = r"""() => {
  const now = new Date().toISOString();
  const p = n => ('0' + n).slice(-2);
  const dstr = d => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  const days = n => { const d = new Date(); d.setDate(d.getDate() - n); return dstr(d); };

  /* 기존 3보드 그대로 — 답장 대기 손님 2명 */
  const items = [
    {id:'v20a', fb:'Kanya S.', name:'칸야', phone:'010-3333-4444', zip:'02628',
     address:'서울 동대문구 장한로 24 101동 903호', msg:'외국인사진필수',
     raw:'주소를 이사 간 곳으로 바꿔 주세요.', issue:'주소 변경 요청', csNeed:true, cs:'todo', csAt:now,
     approved:false, hold:false, paid:true, amount:18000, photos:[], addrImgs:[], addrThumbs:[]},
    {id:'v20b', fb:'Nattaya P.', name:'나타야', phone:'010-5555-6666', zip:'35229',
     address:'대전 서구 둔산로 100 705호', msg:'외국인사진필수',
     raw:'다음 주에 같이 보내주세요.', issue:'합배송 킵 요청', csNeed:true, cs:'todo', csAt:now,
     approved:false, hold:true, holdAt:now, paid:true, amount:12000, photos:[], addrImgs:[], addrThumbs:[]}
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', '[]');

  /* 반송 보드 — 기존 CS 문서(fbcs_cs_*)에 rkind · since · rstage · doneAt 만 더한 모양 */
  const cs = [
    {id:'cs_v20_1', kind:'cs', fb:'Kanchana S.', issue:'3번 박스 · 기사님이 안 오셨어요',
     rkind:'pickup', since:days(2), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v20_2', kind:'cs', fb:'Natthanan P.', issue:'주소 오타 · 새 주소 확인 필요',
     rkind:'return', since:days(5), rstage:1, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v20_3', kind:'cs', fb:'Pischu M.', issue:'사이즈 M → L 교환',
     rkind:'change', since:days(1), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v20_4', kind:'cs', fb:'Somchai W.', issue:'옆집에 배송됨 · 사진 있음',
     rkind:'wrong', since:days(2), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v20_5', kind:'cs', fb:'Nok R.', issue:'오늘 접수 · 주소 오타',
     rkind:'return', since:days(0), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]}
  ];
  cs.forEach(r => localStorage.setItem('fbcs_cs_' + r.id, JSON.stringify(r)));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(cs.map(r => r.id)));
}"""


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'],
                          origin='http://127.0.0.1:%d' % PORT)

    def route(r):
        if any(b in r.request.url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def unlock(pg, pin, seed=False):
    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    if seed:
        pg.evaluate(SEED)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(600)


def ok(label, val):
    print(('  ✅ ' if val else '  ❌ ') + label)


errs = []
with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══ 직원 1515 · 390px · 한국어 ═════════════════════════════════
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)
    unlock(pg, '1515', seed=True)

    print('[staff ko] 첫 화면')
    ok('타일 3개 그대로', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    tile = pg.inner_text('#ddRole .d-tile[data-board="cs"]')
    ok('💬 CS 확인 코랄 배지 ● 중요 3 — "%s"' % tile.replace('\n', '|'), '중요 3' in tile)
    ok('첫 화면 접힘', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_main.png'))

    # ── 큰 팝업 열기 ──
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
    pg.wait_for_timeout(400)
    box = pg.locator('#dRScrim .d-sheet').bounding_box()
    vw, vh = 390, 844
    ok('팝업 폭 94%% (%.1f / %.1f)' % (box['width'], vw * 0.94), abs(box['width'] - vw * 0.94) < 4)
    ok('팝업 높이 ~91vh (%.1f / %.1f)' % (box['height'], vh * 0.91), abs(box['height'] - vh * 0.91) < 8)
    ok('타일 on 표시', pg.evaluate("document.querySelector('.d-tile[data-board=cs]').classList.contains('on')"))
    ok('제목 (v21 = 💬 CS 확인)', 'CS 확인' in pg.inner_text('#dRScrim .r-title'))
    tabs21 = pg.eval_on_selector_all('#dRScrim .r-tab', 'e => e.map(x => x.innerText.replace(/\\n/g," "))')
    ok('탭 3개 (답장·반송·전체)', len(tabs21) == 3 and '반송' in tabs21[1])
    print('    탭 =', tabs21)
    pg.click('#dRScrim .r-tab[data-tab="ret"]')     # v21: 반송 탭에서 아래 검사를 한다
    pg.wait_for_timeout(350)
    ok('매일 안내', '매일' in pg.inner_text('#dRScrim .r-keep'))
    print('    머리 줄 =', pg.inner_text('#dRScrim .r-sub'))
    print('    칩 =', pg.eval_on_selector_all('#dRScrim .r-cnt', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'))
    ok('전체 5', '5' in pg.inner_text('#dRScrim .r-cnt:first-child'))
    ok('중요 3', '3' in pg.inner_text('#dRScrim .r-cnt.hot'))
    import datetime
    old5 = (datetime.date.today() - datetime.timedelta(days=5))
    ok('D+2 칩 (%d/%d)' % (old5.month, old5.day),
       pg.eval_on_selector_all('#dRScrim .r-cnt', 'e => e.map(x => x.innerText)')[2].count('%d/%d' % (old5.month, old5.day)) == 1)
    print('    유형 필터 =', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'))
    ok('유형 4개', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.length') == 4)
    ok('중요 카드 상단 고정', pg.evaluate(
        "Array.from(document.querySelectorAll('#dRScrim .r-card')).map(a => a.classList.contains('hot'))"
    )[:1] == [True])
    ok('D+ 배지', 'D+5' in pg.inner_text('#dRScrim .r-card.hot'))
    ok('단계 막대', pg.eval_on_selector_all('#dRScrim .r-card.hot .r-steps button', 'e => e.map(x => x.innerText)')[0:4] == ['반송도착', '재확인중', '재발송 대기', '완료'])
    ok('직원 카드에 재발송/클레임 없음', pg.evaluate(
        "!document.querySelector('#dRScrim .r-ship') && !document.querySelector('#dRScrim .r-claim')"))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_sheet.png'))

    # ── 빠른 등록 (사진 + 페북 + 메모) ──
    ok('등록칸 접혀 있음', pg.evaluate("!document.querySelector('#dRRegBox').classList.contains('open')"))
    pg.click('#dRScrim .r-reg-h')
    pg.wait_for_timeout(300)
    ok('등록칸 펼침', pg.evaluate("document.querySelector('#dRRegBox').classList.contains('open')"))
    ok('사진·페북·메모 칸', pg.evaluate("!!document.getElementById('dRFile') && !!document.getElementById('dRFb') && !!document.getElementById('dRMemo')"))
    pg.set_input_files('#dRFile', PHOTO)
    pg.wait_for_timeout(1400)
    ok('사진 첨부됨', pg.eval_on_selector_all('#dRShots img', 'e => e.length') == 1)
    pg.fill('#dRFb', 'Test Kanya')
    pg.fill('#dRMemo', '테스트 · 반송 새로 등록')
    pg.click('#dRScrim .r-add')
    pg.wait_for_timeout(600)
    n_open = pg.evaluate("localStorage.getItem('fbcs_cs_ids') && JSON.parse(localStorage.getItem('fbcs_cs_ids')).length")
    ok('CS 문서 6건으로 늘어남 (5→%s)' % n_open, n_open == 6)
    newrec = pg.evaluate("""() => {
        const ids = JSON.parse(localStorage.getItem('fbcs_cs_ids'));
        for (const id of ids) {
          const r = JSON.parse(localStorage.getItem('fbcs_cs_' + id) || 'null');
          if (r && r.fb === 'Test Kanya') return r;
        }
        return null;
    }""")
    ok('rkind·since·doneAt·사진 저장', bool(newrec) and newrec['rkind'] == 'return'
       and bool(newrec['since']) and newrec['doneAt'] is None and len(newrec['photos']) == 1)
    ok('전체 6건', '6' in pg.inner_text('#dRScrim .r-cnt:first-child'))
    ok('등록칸 비워짐', pg.input_value('#dRFb') == '' and pg.input_value('#dRMemo') == '')
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_reg.png'))

    # ── 유형 필터 ──
    pg.click('#dRScrim .r-ft:nth-child(2)')          # 교환
    pg.wait_for_timeout(350)
    ok('교환만 1건', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == 1)
    ok('교환 카드', '교환' in pg.inner_text('#dRScrim .r-card'))
    pg.click('#dRScrim .r-ft:nth-child(2)')
    pg.wait_for_timeout(350)
    ok('한 번 더 → 전체로', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == 6)

    # ── 단계 막대 한 탭 전환 ──
    step = pg.locator('#dRScrim .r-card', has_text='Natthanan').locator('.r-steps button').nth(2)
    step.click()
    pg.wait_for_timeout(400)
    st = pg.evaluate("""() => {
        const r = JSON.parse(localStorage.getItem('fbcs_cs_cs_v20_2'));
        return r && r.rstage;
    }""")
    ok('단계 바뀜 (rstage=2 → %s)' % st, st == 2)
    ok('3번째 단계 진하게', pg.evaluate(
        "document.querySelectorAll('#dRScrim .r-card')[0].querySelectorAll('.r-steps button')[2].classList.contains('on')"
    ))

    # ── 페북 채팅 ──
    pb = len(ctx.pages)
    pg.locator('#dRScrim .r-card').first.locator('.r-fb').click()
    pg.wait_for_timeout(900)
    urls = [u.url for u in ctx.pages][pb:]
    ok('페북 인박스 새 창 (asset_id 314307355090791)', bool(urls) and '314307355090791' in urls[0])
    ok('앱 화면은 그대로', pg.evaluate("!!document.getElementById('dRScrim')") and '127.0.0.1' in pg.url)

    # ── 하단 해결법 펼침 ──
    ok('해결법 접힘', pg.evaluate("!document.querySelector('#dRHelp').classList.contains('open')"))
    pg.click('#dRScrim .r-help-h')
    pg.wait_for_timeout(350)
    ok('해결법 펼침', pg.evaluate("document.querySelector('#dRHelp').classList.contains('open')"))
    htxt = pg.inner_text('#dRScrim .r-help-b')
    ok('CJ 조회·1588-1255·오배송 안내', 'trace.cjlogistics.com' in htxt and '1588-1255' in htxt and '오배송' in htxt)
    ok('CJ 링크 주소', pg.eval_on_selector('#dRScrim .r-help-b a[href*="cjlogistics"]', 'e => e.href').startswith('https://trace.cjlogistics.com/'))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_help.png'))
    pg.click('#dRScrim .r-help-h')
    pg.wait_for_timeout(300)

    # ── 해결됨 ──
    before = pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length')
    first_id = pg.eval_on_selector('#dRScrim .r-card', 'e => e.getAttribute("data-id")')
    pg.locator('#dRScrim .r-card').first.locator('.r-done').click()
    pg.wait_for_timeout(500)
    after = pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length')
    ok('해결됨 → 목록 1건 줄어듦 (%d→%d)' % (before, after), after == before - 1)
    ok('doneAt 기록 (%s)' % first_id, bool(pg.evaluate("id => JSON.parse(localStorage.getItem('fbcs_cs_' + id)).doneAt", first_id)))
    ok('해결됨 N건 줄', pg.evaluate("!!document.querySelector('#dRScrim .r-dh')"))
    pg.click('#dRScrim .r-dh')
    pg.wait_for_timeout(350)
    ok('해결됨 목록 펼침', pg.evaluate("!!document.querySelector('#dRScrim .r-dlist .r-card')"))
    pg.click('#dRScrim .r-dlist .r-undo')
    pg.wait_for_timeout(450)
    ok('되돌리기 → 다시 목록', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == before)
    ok('doneAt 지워짐', pg.evaluate("id => JSON.parse(localStorage.getItem('fbcs_cs_' + id)).doneAt", first_id) is None)

    # ── 닫기 · 다시 열기 ──
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(350)
    ok('팝업 닫힘', pg.evaluate("!document.getElementById('dRScrim')"))
    ok('안내 한 줄 복귀', pg.is_visible('#ddRole .d-hint'))
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(400)
    ok('다시 열림', pg.evaluate("!!document.getElementById('dRScrim')"))

    # ── 💬 답장 대기 탭 → 기존 CS 목록 (v21: 팝업 안 탭) ──
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(450)
    ok('답장 대기 탭으로 전환', pg.evaluate(
        "!!document.querySelector('#dRScrim .r-tab[data-tab=reply].on') && document.getElementById('dRTools').hidden"))
    print('    CS 목록 카드 =', pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length'))

    # ── 새로 열어도 그대로 (매일 유지) ──
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_timeout(1200)
    if pg.is_visible('#pinGate.on'):
        pg.keyboard.type('1515', delay=30)
        pg.wait_for_timeout(1200)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(500)
    ok('새로 열어도 6건 그대로', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == 6)

    # ── 320px ──
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(500)
    b2 = pg.locator('#dRScrim .d-sheet').bounding_box()
    ok('320px 팝업 폭 94%% (%.1f)' % b2['width'], abs(b2['width'] - 320 * 0.94) < 4)
    ok('320px 가로 넘침 없음 (scrollWidth %s)' % pg.evaluate('document.documentElement.scrollWidth'),
       pg.evaluate('document.documentElement.scrollWidth') <= 320)
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_320_sheet.png'))

    # ── 태국어 (팝업을 닫고 언어를 바꾼 뒤 다시 연다) ──
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(800)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(500)
    ok('태국어로 다시 열림', pg.evaluate("!!document.getElementById('dRScrim')"))
    th_t = pg.inner_text('#dRScrim .r-title')
    ok('태국어 제목 %s' % th_t, 'ตรวจ CS' in th_t)
    ok('태국어 중요 배지', 'สำคัญ' in pg.inner_text('#dRScrim .r-cnt.hot'))
    ok('태국어 타일 배지', 'สำคัญ' in pg.inner_text('#ddRole .d-tile[data-board="cs"]'))
    ok('태국어 해결됨 버튼', 'แก้เสร็จแล้ว' in pg.inner_text('#dRScrim .r-done'))
    print('    태국어 단계 =', pg.eval_on_selector_all('#dRScrim .r-steps button', 'e => e.map(x => x.innerText)')[:4])
    pg.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_th.png'))

    # ══ 사장 3535 · 390px · 한국어 ═════════════════════════════════
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(900)
    print('[owner ko]')
    pg.click('#ddRole .d-seg b[data-l="ko"]')     # 사장 화면은 한국어로 (플랜: 사장 3535 한국어)
    pg.wait_for_timeout(800)
    ok('사장 화면 타일 배지', '중요' in pg.inner_text('#ddRole .d-tile[data-board="cs"]'))
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
    pg.wait_for_timeout(400)
    ok('사장: 클레임 메모 칸', pg.eval_on_selector_all('#dRScrim .r-claim input', 'e => e.length') == 6)
    ok('사장: 재발송 송장 버튼', pg.eval_on_selector_all('#dRScrim .r-ship', 'e => e.length') == 6)
    pg.screenshot(path=os.path.join(SHOTS, 'v20_owner_390_sheet.png'))

    # 클레임 메모
    card = pg.locator('#dRScrim .r-card', has_text='Natthanan')
    card.locator('.r-claim input').fill('CJ 1588-1255 로 수거 재독촉')
    card.locator('.r-claim input').press('Enter')
    pg.wait_for_timeout(600)
    ok('클레임 메모 저장', pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_v20_2')).claim") == 'CJ 1588-1255 로 수거 재독촉')

    # 재발송 송장 넣기
    n_ord_before = pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length')
    pg.locator('#dRScrim .r-card', has_text='Natthanan').locator('.r-ship').click()
    pg.wait_for_timeout(700)
    resend = pg.evaluate("""() => {
        const ids = JSON.parse(localStorage.getItem('fbcs_new_ids') || '[]');
        for (const id of ids) {
          const r = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
          if (r && r.resendOf === 'cs_v20_2') return r;
        }
        return null;
    }""")
    ok('재발송 고객 복제됨', bool(resend) and resend['approved'] is False and resend['ownerAt'] is None)
    ok('원 주문 연결(resendOf)', bool(resend) and resend['resendOf'] == 'cs_v20_2')
    ok('카드 버튼 "재발송 송장 넣음"', '재발송 송장 넣음' in pg.locator('#dRScrim .r-card', has_text='Natthanan').inner_text())
    ok('사장 확인에 1건 추가 (%d→%d)' % (n_ord_before, pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length')),
       pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length') == n_ord_before + 1)
    pg.screenshot(path=os.path.join(SHOTS, 'v20_owner_390_resend.png'))

    # ── 🌙 오늘 마감 뒤에도 반송 건은 그대로 (매일 유지) ──
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-bar .second')          # 🌙 오늘 마감
    pg.wait_for_timeout(700)
    n_cs = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_ids') || '[]').length")
    ok('마감 뒤에도 CS/반송 문서 그대로 (%s건)' % n_cs, n_cs == 6)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(450)
    ok('마감 뒤에도 팝업 목록 6건', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == 6)
    pg.screenshot(path=os.path.join(SHOTS, 'v20_owner_390_after_close.png'))

    # ── 📄 CJ 송장 엑셀을 내도 반송 건은 그대로 ──
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(250)
    pg.locator('#ddRole .d-ord .ok').first.click()   # ✅ 확인 — 송장으로 보내기
    pg.wait_for_timeout(600)
    try:
        with pg.expect_download(timeout=6000) as dl:
            pg.click('#ddRole .d-bar .primary')     # 📄 CJ 송장 접수
        print('    엑셀 파일 =', dl.value.suggested_filename)
    except Exception as e:
        print('    (엑셀 내려받기 생략:', str(e).split(chr(10))[0], ')')
    pg.wait_for_timeout(900)
    dlg = pg.locator('#ddRole .d-sheet')      # 송장 파일 안내가 떠도 팝업은 닫힌 상태
    ok('송장 엑셀 뒤에도 CS/반송 문서 그대로 (%s건)' % pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_ids') || '[]').length"),
       pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_ids') || '[]').length") == 6)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(450)
    ok('송장 엑셀 뒤에도 팝업 목록 6건', pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length') == 6)

    # ── 사장 320px · 영어 ──
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(400)
    ok('사장 320px 넘침 없음', pg.evaluate('document.documentElement.scrollWidth') <= 320)
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(800)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(500)
    ok('영어 제목', 'CS check' in pg.inner_text('#dRScrim .r-title'))
    ok('영어 해결됨', 'Solved' in pg.inner_text('#dRScrim .r-done'))
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(700)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(500)

    # ── Esc 닫기 ──
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(350)
    ok('Esc 로 닫힘', pg.evaluate("!document.getElementById('dRScrim')"))

    ctx.close()

    # ══ 빈 기기(새로 깐 폰) ════════════════════════════════════════
    ctx2 = mkctx(br, 390, 844)
    pg2 = ctx2.new_page()
    pg2.on('pageerror', lambda e: errs.append('pageerror2: %s' % e))
    pg2.on('console', lambda m: errs.append('console2: %s' % m.text)
           if m.type == 'error' and 'ERR_FAILED' not in m.text and 'ERR_ABORTED' not in m.text else None)
    unlock(pg2, '1515')
    print('[빈 기기]')
    ok('타일에 중요 배지 없음', pg2.evaluate("!document.querySelector('#ddRole .d-tile[data-board=cs] .d-tflag')"))
    pg2.click('#ddRole .d-tile[data-board="cs"]')
    pg2.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
    pg2.wait_for_timeout(350)
    ok('빈 안내 문구', '아직 등록된' in pg2.inner_text('#dRScrim'))
    pg2.click('#dRScrim .r-tab[data-tab="ret"]')
    pg2.wait_for_timeout(350)
    ok('빈 반송 안내', '아직 등록된' in pg2.inner_text('#dRScrim #dRList .r-empty'))
    ok('해결됨 줄 없음', pg2.evaluate("!document.querySelector('#dRScrim .r-dh')"))
    pg2.screenshot(path=os.path.join(SHOTS, 'v20_staff_390_empty.png'))
    ctx2.close()
    br.close()

print('\n콘솔/페이지 오류 %d건' % len(errs))
for e in errs[:12]:
    print(' -', e)
