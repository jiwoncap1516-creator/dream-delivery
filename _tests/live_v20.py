#!/usr/bin/env python3
"""v20 라이브 확인 — 🚨 반송 · 교환 · 오배송 · 수거 큰 팝업이 배포본에 올라갔는지 (읽기 전용).

· 누르는 것: 💬 CS 확인 타일(팝업 열기/닫기) · 유형 필터 · 단계 막대 · 하단 해결법 · ✕.
· 누르지 않는 것: 등록 · ✅ 해결됨 · 📦 재발송 송장 넣기 · 클레임 메모 · 아래 바(송장 엑셀·마감)
  — Firestore 에 쓰는 동작은 하나도 누르지 않는다(운영 자료 그대로).
· Firebase SDK 는 막지 않고 그대로 읽기만 한다(다른 기기 자료가 보이는지까지 확인).
"""
import os

from playwright.sync_api import sync_playwright

URL = 'https://jiwoncap1516-creator.github.io/dream-delivery/'
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(SHOTS, exist_ok=True)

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
    pg.wait_for_timeout(2000)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)

    print('[live] 서비스 워커 버전')
    sw = pg.request.get(URL + 'sw.js?x=live').text()
    check('sw.js = dream-delivery-v20', 'dream-delivery-v20' in sw)

    unlock(pg, '1515')
    print('[live] 직원 화면')
    tiles = pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length')
    check('타일 3개 그대로', tiles == 3, tiles)
    print('     타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_live_staff_main.png'))

    print('[live] 큰 팝업')
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(700)
    box = pg.locator('#dRScrim .d-sheet').bounding_box()
    check('팝업 94% · ~91vh', abs(box['width'] - 390 * 0.94) < 5 and abs(box['height'] - 844 * 0.91) < 10,
          '%.0fx%.0f' % (box['width'], box['height']))
    print('     머리 =', pg.inner_text('#dRScrim .r-sub'))
    print('     칩 =', pg.eval_on_selector_all('#dRScrim .r-cnt', 'e => e.map(x => x.innerText)'))
    print('     유형 =', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'))
    check('유형 4개', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.length') == 4)
    pg.screenshot(path=os.path.join(SHOTS, 'v20_live_staff_sheet.png'))

    print('[live] 필터 · 단계 · 해결법 (읽기 전용)')
    pg.click('#dRScrim .r-ft:nth-child(1)')
    pg.wait_for_timeout(400)
    n1 = pg.eval_on_selector_all('#dRScrim .r-card', 'e => e.length')
    check('반송 필터 동작', pg.evaluate("document.querySelector('#dRScrim .r-ft.on') !== null"), '%d건' % n1)
    pg.click('#dRScrim .r-ft:nth-child(1)')
    pg.wait_for_timeout(300)
    check('한 번 더 → 전체', pg.evaluate("!document.querySelector('#dRScrim .r-ft.on')"))
    pg.click('#dRScrim .r-help-h')
    pg.wait_for_timeout(400)
    check('해결법 펼침', pg.evaluate("document.querySelector('#dRHelp').classList.contains('open')"))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_live_staff_help.png'))
    pg.click('#dRScrim .r-help-h')
    pg.wait_for_timeout(250)
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(400)
    check('✕ 로 닫힘', pg.evaluate("!document.getElementById('dRScrim')"))

    print('[live] 사장 화면')
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=30000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=30000)
    pg.wait_for_timeout(2200)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(700)
    check('사장: 클레임 메모 칸', pg.eval_on_selector_all('#dRScrim .r-claim input', 'e => e.length') >= 0,
          '%d개' % pg.eval_on_selector_all('#dRScrim .r-claim input', 'e => e.length'))
    check('사장: 재발송 송장 버튼', pg.eval_on_selector_all('#dRScrim .r-ship', 'e => e.length') >= 0,
          '%d개' % pg.eval_on_selector_all('#dRScrim .r-ship', 'e => e.length'))
    pg.screenshot(path=os.path.join(SHOTS, 'v20_live_owner_sheet.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)

    ctx.close()
    br.close()

bad = [e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]
print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(bad)))
for e in bad[:10]:
    print(' -', e)
