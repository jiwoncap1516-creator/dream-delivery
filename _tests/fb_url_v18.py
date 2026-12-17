#!/usr/bin/env python3
"""v18 — 💬 페북 채팅 열기 주소가 드림 페이지 인박스(asset_id 314307355090791)로 가는지.

· Firebase 요청은 전부 막아(abort) 이 기기(localStorage)만으로 돌린다 → 운영 Firestore 는 읽지도 쓰지도 않는다.
· business.facebook.com 은 실제로 열지 않고 가짜 200 으로 받아, **요청된 주소만** 적는다.
· 확인: 설정 비었을 때 기본 asset_id / threadId 있으면 selected_item_id / 설정값이 있으면 그 값 /
  설정 화면 표시 · 안내문 · 콘솔 오류 0건.
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8805
os.makedirs(SHOTS, exist_ok=True)

DEFAULT_ASSET = '314307355090791'
BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr')

FB_HITS = []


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
    {id:'v18a', fb:'Natthanan B.', name:'난타난', phone:'010-1111-2222', zip:'12645',
     address:'경기도 여주시 세종로 123 2층 401호', msg:'외국인사진필수',
     raw:'어제 주문한 가디건 색이 사진이랑 달라요. 교환되고 사이즈는 M으로 보내주세요.', issue:'색상 불일치 · 교환 요청',
     csNeed:true, cs:'todo', csAt:now, approved:false, hold:false, paid:true, amount:24000,
     photos:[], addrImgs:[], addrThumbs:[]},
    {id:'v18b', fb:'Kanya S.', name:'칸야', phone:'010-3333-4444', zip:'02628',
     address:'서울 동대문구 장한로 24 101동 903호', msg:'외국인사진필수',
     raw:'주소를 이사 간 곳으로 바꿔 주세요.', issue:'주소 변경 요청',
     csNeed:true, cs:'todo', csAt:now, approved:false, hold:false, paid:true, amount:18000,
     threadId:'t_1234567890123456', photos:[], addrImgs:[], addrThumbs:[]}
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', '[]');
}"""


def mkctx(br, w=390, h=844):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'],
                          origin='http://127.0.0.1:%d' % PORT)

    def route(r):
        u = r.request.url
        if 'business.facebook.com' in u:
            FB_HITS.append(u)
            r.fulfill(status=200, content_type='text/html; charset=utf-8',
                      body='<html><head><title>FB stub</title></head><body>stub</body></html>')
            return
        if any(b in u for b in BLOCK):
            r.abort()
            return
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


LAST_CARD = [None]


def close_sheet(pg):
    if pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(250)


def open_card(pg, fb):
    """CS 타일 → 그 페북 ID 카드만 펼치기 (다른 카드는 접는다)"""
    # v21: 💬 CS 확인 타일 = 큰 팝업 → '답장 대기' 탭 안에 CS 카드가 있다
    if not pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#ddRole .d-tile[data-board="cs"]')
        pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
        pg.wait_for_timeout(300)
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(450)
    heads = pg.locator('#dRScrim #dRReply .d-who')
    n = heads.count()
    for i in range(n):
        card = heads.nth(i)
        if fb in card.inner_text():
            if 'open' not in (card.get_attribute('class') or ''):
                card.locator('.d-who-head').click()
                pg.wait_for_timeout(450)
            assert 'open' in (card.get_attribute('class') or ''), '%s 카드가 열리지 않았습니다' % fb
            LAST_CARD[0] = card
            return card
    raise SystemExit('카드를 찾지 못했습니다: %s' % fb)


def click_fb(pg, ctx, card=None):
    """💬 페북 채팅 열기 → 새 창 주소"""
    card = card or LAST_CARD[0]
    assert card is not None, '먼저 카드를 열어야 합니다'
    before = len(FB_HITS)
    pages_before = len(ctx.pages)
    card.locator('.d-acts2 .b-fb').first.click()
    pg.wait_for_timeout(1200)
    new = [u for u in [p.url for p in ctx.pages[pages_before:]] if u.startswith('http')]
    hit = FB_HITS[before:] or new
    toast = pg.inner_text('#toast') if pg.query_selector('#toast') else ''
    return (hit[0] if hit else None), toast


errs = []
ok = []


def check(label, cond, detail=''):
    ok.append(bool(cond))
    print(('  ✅ ' if cond else '  ❌ ') + label + ((' — ' + str(detail)) if detail else ''))


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ── ① 직원 1515 · 설정 비어 있음 ────────────────────────
    print('\n[1] 직원 1515 · ⚙️ 설정 비어 있음')
    ctx = mkctx(br)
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
    check('fbcs_fbpage 비어 있음', pg.evaluate("!localStorage.getItem('fbcs_fbpage')"))

    open_card(pg, 'Natthanan B.')
    url, toast = click_fb(pg, ctx)
    print('     threadId 없는 손님 →', url, '| 토스트 =', toast)
    check('기본 = /latest/inbox/all?asset_id=%s' % DEFAULT_ASSET,
          url == 'https://business.facebook.com/latest/inbox/all?asset_id=' + DEFAULT_ASSET, url)
    check('threadId 없을 때 안내 토스트', '페이지 인박스' in toast, toast)
    pg.screenshot(path=os.path.join(SHOTS, 'v18_fb_staff_default.png'))

    # threadId 있는 손님
    open_card(pg, 'Kanya S.')
    url2, toast2 = click_fb(pg, ctx)
    print('     threadId 있는 손님 →', url2, '| 토스트 =', toast2)
    check('threadId 있으면 selected_item_id 붙음',
          url2 == 'https://business.facebook.com/latest/inbox/all?asset_id=%s&selected_item_id=t_1234567890123456' % DEFAULT_ASSET,
          url2)

    # 앱 화면은 그대로(새 창)
    check('앱 화면은 그대로(로컬 주소 유지)', pg.url.startswith('http://127.0.0.1:%d/' % PORT), pg.url)

    # 태국어에서도 주소 동일 (팝업이 떠 있으면 닫고 언어를 바꾼 뒤 카드를 다시 연다)
    if pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(250)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    open_card(pg, 'Kanya S.')          # 언어를 바꾸면 화면이 다시 그려져 카드를 다시 연다
    url5, _ = click_fb(pg, ctx)
    check('태국어 화면에서도 같은 주소',
          url5 == 'https://business.facebook.com/latest/inbox/all?asset_id=%s&selected_item_id=t_1234567890123456' % DEFAULT_ASSET, url5)
    if pg.evaluate("!!document.getElementById('dRScrim')"):
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(250)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(400)

    # ── ② 사장 3535 · 같은 기기 ─────────────────────────────
    print('\n[2] 사장 3535')
    close_sheet(pg)
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(700)
    open_card(pg, 'Natthanan B.')
    uo, tо = click_fb(pg, ctx)
    print('     사장 →', uo, '| 토스트 =', tо)
    check('사장 화면도 기본 asset_id',
          uo == 'https://business.facebook.com/latest/inbox/all?asset_id=' + DEFAULT_ASSET, uo)
    pg.screenshot(path=os.path.join(SHOTS, 'v18_fb_owner_default.png'))

    # ⚙️ 설정 화면 표시
    close_sheet(pg)
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(500)
    state = pg.inner_text('#ddFbPageState')
    note_el = pg.query_selector('.ddnote:has-text("asset_id")')
    note = note_el.inner_text() if note_el else ''
    print('     설정 상태 =', state, '| 칸 =', repr(pg.input_value('#ddFbPage')))
    check('설정 상태에 기본 페이지 표시', DEFAULT_ASSET in state and '기본' in state, state)
    check('설정 칸은 비어 있음(직접 넣은 값 없음)', pg.input_value('#ddFbPage') == '')
    check('안내문에 asset_id', DEFAULT_ASSET in note, note[:90])
    pg.screenshot(path=os.path.join(SHOTS, 'v18_fb_settings.png'))

    # 설정에 다른 번호 → 그 값을 쓴다
    pg.fill('#ddFbPage', '109876543210')
    pg.click('#ddFbPageSave')
    pg.wait_for_timeout(600)
    print('     저장 안내 =', pg.inner_text('#ddFbPageMsg'), '| 저장값 =', pg.evaluate("localStorage.getItem('fbcs_fbpage')"))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(400)
    open_card(pg, 'Kanya S.')
    url3, _ = click_fb(pg, ctx)
    print('     설정값 있음 →', url3)
    check('설정값이 있으면 그 페이지 번호로', url3.startswith('https://business.facebook.com/latest/inbox/all?asset_id=109876543210'), url3)

    # 지우면 다시 기본
    close_sheet(pg)
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(500)
    pg.fill('#ddFbPage', '')
    pg.click('#ddFbPageSave')
    pg.wait_for_timeout(600)
    print('     지운 뒤 안내 =', pg.inner_text('#ddFbPageMsg'), '| 상태 =', pg.inner_text('#ddFbPageState'))
    check('지운 뒤 안내 = 기본 드림 페이지', '기본' in pg.inner_text('#ddFbPageMsg'))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(400)
    open_card(pg, 'Natthanan B.')
    url4, _ = click_fb(pg, ctx)
    print('     지운 뒤 →', url4)
    check('지우면 기본 asset_id 로 돌아감',
          url4 == 'https://business.facebook.com/latest/inbox/all?asset_id=' + DEFAULT_ASSET, url4)

    ctx.close()

    # ── ③ 새 기기(설정 없는 기기) ───────────────────────────
    print('\n[3] 새 기기 (저장된 값 없음 · 사장)')
    ctx2 = mkctx(br)
    pg2 = ctx2.new_page()
    pg2.on('pageerror', lambda e: errs.append('pageerror2: %s' % e))
    pg2.on('console', onconsole)
    unlock(pg2, '3535', seed=True)
    open_card(pg2, 'Kanya S.')
    u6, _ = click_fb(pg2, ctx2)
    check('새 기기에서도 threadId 직행',
          u6 == 'https://business.facebook.com/latest/inbox/all?asset_id=%s&selected_item_id=t_1234567890123456' % DEFAULT_ASSET, u6)
    ctx2.close()
    br.close()

print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(errs)))
for e in errs[:10]:
    print(' -', e)
print('\nFB 로 가려던 주소 %d건:' % len(FB_HITS))
for u in FB_HITS:
    print('  ', u)
