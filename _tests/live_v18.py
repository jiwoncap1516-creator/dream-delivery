#!/usr/bin/env python3
"""v18 라이브 확인 — 💬 페북 채팅 열기가 배포본에서 드림 페이지 인박스로 가는지 (읽기 전용).

· 누르는 것: 타일 열기 · 카드 펼치기 · 💬 페북 채팅 열기 · 설정 열기/닫기.
· 누르지 않는 것: 상태 버튼 · 아래 바(송장 엑셀·마감) · 설정 저장 — Firestore 에 쓰는 동작 없음.
· business.facebook.com 은 실제로 열지 않고 가짜 200 으로 받아 **요청된 주소만** 적는다.
"""
import os

from playwright.sync_api import sync_playwright

URL = 'https://jiwoncap1516-creator.github.io/dream-delivery/'
ASSET = '314307355090791'
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(SHOTS, exist_ok=True)

FB_HITS = []
errs = []
ok = []


def check(label, cond, detail=''):
    ok.append(bool(cond))
    print(('  ✅ ' if cond else '  ❌ ') + label + ((' — ' + str(detail)) if detail else ''))


def unlock(pg, pin):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=45000)
    pg.wait_for_timeout(1800)


def open_cs(pg):
    if not pg.evaluate("!!document.querySelector('#ddRole .d-list.show[data-board=cs]')"):
        pg.click('#ddRole .d-tile[data-board="cs"]')
        pg.wait_for_timeout(700)
    n = pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length')
    print('     CS 카드 %d장' % n)
    if not pg.evaluate("!!document.querySelector('#ddRole .d-who.open')"):
        pg.locator('#ddRole .d-list.show .d-who-head').first.click()
        pg.wait_for_timeout(700)
    return n


def click_fb(pg, ctx):
    before = len(FB_HITS)
    pages_before = len(ctx.pages)
    pg.click('#ddRole .d-who.open .b-fb')
    pg.wait_for_timeout(1500)
    new = [u for u in [p.url for p in ctx.pages[pages_before:]] if u.startswith('http')]
    hit = FB_HITS[before:] or new
    toast = pg.inner_text('#toast') if pg.query_selector('#toast') else ''
    return (hit[0] if hit else None), toast


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='https://jiwoncap1516-creator.github.io')

    def route(r):
        u = r.request.url
        if 'business.facebook.com' in u:
            FB_HITS.append(u)
            r.fulfill(status=200, content_type='text/html; charset=utf-8',
                      body='<html><head><title>FB stub</title></head><body>stub</body></html>')
            return
        r.continue_()
    ctx.route('**/*', route)

    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)

    sw = pg.request.get(URL + 'sw.js').text()
    ver = [l for l in sw.split('\n') if 'const CACHE' in l][0]
    print('[live] sw =', ver.strip()[:50])
    check('배포본 sw = dream-delivery-v18', 'dream-delivery-v18' in ver, ver.strip()[:60])

    unlock(pg, '1515')
    print('[live staff] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"),
          '| 연결 =', pg.inner_text('#ddRole .cloudbar').replace('\n', ' '))
    check('새 기기 — fbcs_fbpage 없음', pg.evaluate("!localStorage.getItem('fbcs_fbpage')"))
    n = open_cs(pg)
    if n == 0:
        raise SystemExit('CS 카드가 없어 확인할 수 없습니다')
    url, toast = click_fb(pg, ctx)
    print('[live staff] 페북 채팅 열기 →', url, '| 토스트 =', toast)
    check('기본 드림 페이지 asset_id 로 열림',
          url == 'https://business.facebook.com/latest/inbox/all?asset_id=' + ASSET, url)
    pg.screenshot(path=os.path.join(SHOTS, 'live_v18_staff_fb.png'))

    # 다른 카드도 같은 주소인지 (threadId 없는 손님들)
    n2 = pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length')
    if n2 > 1:
        pg.locator('#ddRole .d-list.show .d-who-head').nth(1).click()
        pg.wait_for_timeout(700)
        url2, _ = click_fb(pg, ctx)
        print('[live staff] 둘째 카드 →', url2)
        check('둘째 카드도 드림 페이지 인박스', (url2 or '').startswith('https://business.facebook.com/latest/inbox/all?asset_id=' + ASSET), url2)

    # 사장 화면 설정 표시(열기만)
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_timeout(1800)
    print('[live owner] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(700)
    state = pg.inner_text('#ddFbPageState')
    print('[live owner] 설정 페북 페이지 =', state)
    check('설정에 기본 드림 페이지 표시', ASSET in state, state)
    pg.screenshot(path=os.path.join(SHOTS, 'live_v18_owner_settings.png'))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)

    n = open_cs(pg)
    if n:
        url3, toast3 = click_fb(pg, ctx)
        print('[live owner] 페북 채팅 열기 →', url3, '| 토스트 =', toast3)
        check('사장 화면도 드림 페이지 인박스',
              (url3 or '').startswith('https://business.facebook.com/latest/inbox/all?asset_id=' + ASSET), url3)
        pg.screenshot(path=os.path.join(SHOTS, 'live_v18_owner_card.png'))
    br.close()

print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(errs)))
for e in errs[:10]:
    print(' -', e)
print('\nFB 로 가려던 주소 %d건:' % len(FB_HITS))
for u in FB_HITS:
    print('  ', u)
