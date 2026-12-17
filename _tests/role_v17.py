#!/usr/bin/env python3
"""직원(1515)·사장(3535) 화면 v17 — 접힘 첫 화면 · 추천 답장 · 복사 · 페북 채팅 · 피클.

· Firebase 요청은 전부 막아(abort) 이 기기(localStorage)만으로 돌린다.
  → 운영 Firestore 는 읽지도 쓰지도 않는다(보관함 57건·오늘 CS/킵/발송 13건 그대로).
· 확인: 390/320px · 한/태/영 · 1515/3535 · 접힘·펼침 · 복사 · 페북 채팅 주소 ·
  사장 한국어 뜻 · 🤖 피클 답변 시키기 · 콘솔 오류 0건.
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8801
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

SEED = r"""() => {
  const now = new Date().toISOString();
  const items = [
    {id:'v17a', fb:'Natthanan B.', name:'난타난', phone:'010-1111-2222', zip:'12645',
     address:'경기도 여주시 세종로 123 2층 401호', msg:'외국인사진필수',
     raw:'어제 주문한 가디건 색이 사진이랑 달라요. 교환되고 사이즈는 M으로 보내주세요.',
     issue:'색상 불일치 · 교환 요청', csNeed:true, cs:'todo', csAt:now,
     approved:false, hold:false, paid:true, amount:24000, photos:[], addrImgs:[], addrThumbs:[]},
    {id:'v17b', fb:'Kanya S.', name:'칸야', phone:'010-3333-4444', zip:'02628',
     address:'서울 동대문구 장한로 24 101동 903호', msg:'외국인사진필수',
     raw:'주소를 이사 간 곳으로 바꿔 주세요.', issue:'주소 변경 요청', csNeed:true, cs:'todo', csAt:now,
     approved:false, hold:false, paid:true, amount:18000, photos:[], addrImgs:[], addrThumbs:[]},
    {id:'v17c', fb:'Nattaya P.', name:'나타야', phone:'010-5555-6666', zip:'35229',
     address:'대전 서구 둔산로 100 705호', msg:'외국인사진필수',
     raw:'다음 주에 다른 옷이랑 같이 보내주세요. 12/18 이후로 부탁해요.', issue:'합배송 킵 요청',
     csNeed:true, cs:'todo', csAt:now, approved:false, hold:true, holdAt:now, paid:true, amount:12000,
     photos:[], addrImgs:[], addrThumbs:[]},
    {id:'v17d', fb:'Siriporn K.', name:'시리폰', phone:'010-7777-8888', zip:'10020',
     address:'경기 김포시 김포한강로 7 1204호', msg:'외국인사진필수',
     raw:'입금했다고 말만 있고 캡처는 아직이에요.', issue:'입금 캡처 확인 필요',
     csNeed:true, cs:'todo', csAt:now, approved:false, hold:false, paid:false, amount:22000,
     photos:[], addrImgs:[], addrThumbs:[]}
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', '[]');
}"""


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'],
                          origin='http://127.0.0.1:%d' % PORT)

    def route(r):
        u = r.request.url
        if any(b in u for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def open_cs_list(pg):
    """v21: 💬 CS 확인 타일 → 큰 팝업 → '답장 대기' 탭 (예전 CS 손님 목록이 그 안에 있다)."""
    if not pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#ddRole .d-tile[data-board="cs"]')
        pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
        pg.wait_for_timeout(300)
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(450)


def close_sheet(pg):
    if pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(300)


def unlock(pg, pin, seed=False):
    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    if seed:
        pg.evaluate(SEED)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(500)


errs = []
clip = lambda pg: pg.evaluate('navigator.clipboard.readText()')
with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ── 직원 1515 · 390px ────────────────────────────────
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        # 막아 둔 Firebase·juso 요청의 ERR_FAILED 는 이 테스트의 인위적 차단이라 뺀다
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)
    unlock(pg, '1515', seed=True)

    print('[staff] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    print('[staff] 첫 화면 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"),
          '| 열린 카드 =', pg.evaluate("document.querySelectorAll('#dRScrim .d-who.open').length"))
    print('[staff] 안내 한 줄 =', pg.inner_text('#ddRole .d-hint'), '| 보임 =', pg.is_visible('#ddRole .d-hint'))
    print('[staff] "5분마다" 문구 =', pg.evaluate("/5분마다|새 메시지 확인/.test(document.body.innerText)"))
    print('[staff] 첫 카드 보임 =', pg.evaluate("document.querySelectorAll('#ddRole .d-who').length"))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_staff_390_clean.png'))

    # 타일 → 목록 / 같은 타일 다시 → 접힘
    open_cs_list(pg)
    print('[staff] CS 타일(팝업→답장 대기) 열기 =', pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length'),
          '| 안내 숨김 =', pg.evaluate("document.querySelector('#ddRole .d-hint').hidden"))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    print('[staff] 목록 ✕ → 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"),
          '| 안내 보임 =', pg.is_visible('#ddRole .d-hint'))

    # 목록 ✕ 로 닫기
    open_cs_list(pg)
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    print('[staff] ✕ 닫기 =', pg.evaluate("!document.querySelector('#dRScrim')"))

    # 카드 펼침 — 추천 답장
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[staff] 카드 펼침 =', pg.evaluate("!!document.querySelector('#dRScrim .d-who.open .d-who-body')"))
    print('[staff] 추천 답장 =', pg.inner_text('#dRScrim .d-who.open .d-reply-th'),
          '| 수정 가능 =', pg.evaluate("document.querySelector('.d-who.open .d-reply-th').isContentEditable"))
    print('[staff] 한국어 뜻 없음 =', pg.evaluate("!document.querySelector('#dRScrim .d-who.open .d-reply-ko')"))
    print('[staff] 큰 버튼 =', pg.eval_on_selector_all('#dRScrim .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'))
    print('[staff] 피클 버튼 없음 =', pg.evaluate("!document.querySelector('#dRScrim .d-who.open .d-pkl')"))
    print('[staff] 상태 버튼 =', pg.eval_on_selector_all('#dRScrim .d-who.open .d-wacts button', 'e => e.map(x => x.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_staff_390_card.png'))

    # 복사
    pg.click('#dRScrim .d-who.open .b-copy')
    pg.wait_for_timeout(600)
    got = clip(pg)
    print('[staff] 복사된 글 =', got, '| 답장과 같음 =', got.strip() == pg.inner_text('#dRScrim .d-who.open .d-reply-th').strip())
    print('[staff] 복사 버튼 표시 =', pg.inner_text('#dRScrim .d-who.open .b-copy .t'), '| 토스트 =', pg.inner_text('#toast'))

    # 문구 고치기 → 다시 열어도 남나
    pg.evaluate("""() => { const p = document.querySelector('.d-who.open .d-reply-th');
        p.focus(); p.textContent = 'สวัสดีค่ะ จะเปลี่ยนไซซ์ M ให้และส่งใหม่พรุ่งนี้ค่ะ';
        p.dispatchEvent(new Event('input', {bubbles:true})); }""")
    pg.wait_for_timeout(400)
    pg.click('#dRScrim .d-who.open .b-copy')
    pg.wait_for_timeout(500)
    print('[staff] 고친 문구 복사 =', clip(pg))
    pg.click('#dRScrim .d-who.open .d-who-head')
    pg.wait_for_timeout(250)
    pg.locator('#ddRole .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[staff] 다시 열어도 고친 문구 =', pg.inner_text('#dRScrim .d-who.open .d-reply-th'))

    # 페북 채팅 열기
    pages_before = len(ctx.pages)
    pg.click('#dRScrim .d-who.open .b-fb')
    pg.wait_for_timeout(900)
    urls = [u.url for u in ctx.pages][pages_before:]
    print('[staff] 페북 채팅 새 창 =', urls, '| 토스트 =', pg.inner_text('#toast'))

    # 320px
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(500)
    print('[staff 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'),
          'clientWidth =', pg.evaluate('document.documentElement.clientWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_staff_320_card.png'))

    # 태국어 / 영어 (팝업이 떠 있으면 언어 단추가 가려지므로 닫고 바꾼 뒤 다시 연다)
    close_sheet(pg)
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[staff th] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile .tl', 'e => e.map(x => x.innerText)'),
          '| 버튼 =', pg.eval_on_selector_all('#dRScrim .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'),
          '| 답장 라벨 =', pg.inner_text('#dRScrim .d-who.open .d-rh'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_staff_390_th.png'))
    close_sheet(pg)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(700)
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[staff en] 버튼 =', pg.eval_on_selector_all('#dRScrim .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'),
          '| 안내 =', pg.inner_text('#ddRole .d-hint'))
    close_sheet(pg)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(500)

    # 킵 · 발송 보드 (팝업이 열려 있으면 닫고)
    if pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(300)
    for b in ('keep', 'ship'):
        pg.click('#ddRole .d-tile[data-board="%s"]' % b)
        pg.wait_for_timeout(350)
        print('[staff %s] 카드 =' % b, pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length'),
              '| 답장 =', pg.evaluate("!!document.querySelector('#ddRole .d-list.show .d-reply-th')"))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_staff_390_ship.png'))

    # ── 사장 3535 (같은 기기) ────────────────────────────
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(700)
    print('[owner] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    print('[owner] 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"),
          '| 안내 =', pg.inner_text('#ddRole .d-hint'))
    print('[owner] 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText)'),
          '| 검수 보드 =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_owner_390_clean.png'))

    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[owner] 추천 답장 =', pg.inner_text('#dRScrim .d-who.open .d-reply-th'))
    print('[owner] 한국어 뜻 =', pg.inner_text('#dRScrim .d-who.open .d-reply-ko'))
    print('[owner] 버튼 =', pg.eval_on_selector_all('#dRScrim .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'),
          '| 피클 =', pg.inner_text('#dRScrim .d-who.open .d-pkl'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_owner_390_card.png'))

    pg.click('#dRScrim .d-who.open .b-copy')
    pg.wait_for_timeout(500)
    print('[owner] 복사 =', clip(pg))

    pg.click('#dRScrim .d-who.open .d-pkl')
    pg.wait_for_timeout(700)
    pk = clip(pg)
    print('[owner] 피클 복사문 =', pk.replace('\n', ' / '))
    print('[owner] 피클 안내 =', pg.evaluate("!!document.querySelector('#dRScrim .d-who.open .d-pkl-note')"),
          '| 안내 글 =', pg.inner_text('#dRScrim .d-who.open .d-pkl-note b'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_owner_390_pkl.png'))

    # 페북 페이지 번호 없이 열기
    pb = len(ctx.pages)
    pg.click('#dRScrim .d-who.open .b-fb')
    pg.wait_for_timeout(900)
    print('[owner] 페북(번호 없음) =', [u.url for u in ctx.pages][pb:])

    # ⚙️ 설정 → 페이지 번호 저장 → 다시 열기 (팝업은 닫고 — 뒤 카드 내용은 다시 열어 확인)
    close_sheet(pg)
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(400)
    print('[owner] 설정 페이지번호 칸 =', pg.evaluate("!!document.getElementById('ddFbPage')"),
          '| 지금 값 =', pg.input_value('#ddFbPage'))
    pg.fill('#ddFbPage', '109876543210')
    pg.click('#ddFbPageSave')
    pg.wait_for_timeout(500)
    print('[owner] 저장 안내 =', pg.inner_text('#ddFbPageMsg'), '| 저장값 =', pg.evaluate("localStorage.getItem('fbcs_fbpage')"))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    pb = len(ctx.pages)
    pg.click('#dRScrim .d-who.open .b-fb')
    pg.wait_for_timeout(900)
    print('[owner] 페북(번호 있음) =', [u.url for u in ctx.pages][pb:])

    # 사장 320px · 태국어 · 영어
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(500)
    print('[owner 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_owner_320_card.png'))
    pg.set_viewport_size({'width': 390, 'height': 844})
    close_sheet(pg)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[owner th] 피클 =', pg.inner_text('#dRScrim .d-who.open .d-pkl'),
          '| 뜻 =', pg.inner_text('#dRScrim .d-who.open .d-reply-ko'))
    pg.screenshot(path=os.path.join(SHOTS, 'v17_owner_390_th.png'))
    close_sheet(pg)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(700)
    open_cs_list(pg)
    pg.locator('#dRScrim #dRReply .d-who-head').first.click()
    pg.wait_for_timeout(350)
    print('[owner en] 피클 =', pg.inner_text('#dRScrim .d-who.open .d-pkl'))
    close_sheet(pg)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(500)

    # 기존 사장 확인 보드·아래 바 그대로
    print('[owner] 아래 바 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'))
    print('[owner] 서브 탭 =', pg.eval_on_selector_all('#ddRole .d-subs button', 'e => e.map(x => x.innerText.trim())'))
    print('[owner] 검수 카드 =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'))
    pg.click('#ddRole .d-mode[data-view="ai"]')
    pg.wait_for_timeout(1800)
    print('[owner] AI 탭 =', pg.evaluate("!!document.querySelector('#dAiHost #mode-ai')"),
          '| 타일 숨김 =', pg.evaluate("document.getElementById('dOTiles').hidden"))
    pg.click('#ddRole .d-mode[data-view="work"]')
    pg.wait_for_timeout(400)
    ctx.close()
    br.close()

print('\n콘솔/페이지 오류 %d건' % len(errs))
for e in errs[:12]:
    print(' -', e)
