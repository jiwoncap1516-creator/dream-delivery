#!/usr/bin/env python3
"""배포본(v16) 확인 — 직원(1515)·사장(3535) 화면, 읽기만.

· 실제 Firebase 를 그대로 쓴다. **쓰기(:commit) 요청이 0건인지 세어 본다** —
  확인(✅)·송장 엑셀·마감 같은 저장 동작은 이 스크립트에서 절대 누르지 않는다.
· 보관함(12-13 · 12-14)과 AI 테스트(ai_dispatch/latest)는 읽기만 한다.
"""
import os

from playwright.sync_api import sync_playwright

URL = 'https://jiwoncap1516-creator.github.io/dream-delivery/'
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
os.makedirs(SHOTS, exist_ok=True)

errs, commits, netfail = [], [], []


def watch(pg):
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
    pg.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error'
          else None)
    pg.on('request', lambda r: commits.append(r.url[:110]) if ':commit' in r.url else None)
    pg.on('response', lambda r: netfail.append('%s %s' % (r.status, r.url[:90]))
          if r.status >= 400 and 'firestore' in r.url or r.status >= 500 else None)


def unlock(pg, pin):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type(pin, delay=35)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=40000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=40000)
    pg.wait_for_timeout(3500)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    pg = ctx.new_page()
    watch(pg)

    # ── 직원 1515 ────────────────────────────────────────
    unlock(pg, '1515')
    print('[live staff] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"),
          '| 타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    print('[live staff] 상단 =', pg.inner_text('#ddRole .d-hd').replace('\n', ' | '))
    print('[live staff] 연결 줄 =', pg.inner_text('#cloudBar'))
    print('[live staff] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'))
    print('[live staff] 사장 기능 =', pg.evaluate("""() => ({gear: !!document.querySelector('#ddRole .d-gear'),
        board: !!document.querySelector('#ddRole .d-board'), modes: !!document.querySelector('#ddRole .d-modes')})"""))
    print('[live staff] 기존 .wrap =', pg.evaluate("getComputedStyle(document.querySelector('.wrap')).display"))
    pg.screenshot(path=os.path.join(SHOTS, 'live_staff_390.png'))

    # 보드 열어 보기 (읽기만 — 카드 펼침만)
    for b in ('cs', 'keep', 'ship'):
        pg.click('#ddRole .d-tile[data-board=%s]' % b)
        pg.wait_for_timeout(250)
        print('[live staff %s] 카드 =' % b, pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length'),
              '| 빈 안내 =', pg.eval_on_selector_all('#ddRole .d-list.show .d-empty', 'e => e.length'))

    # 언어 (한 → 태 → 영 → 한)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(900)
    print('[live staff th] =', pg.inner_text('#ddRole .d-hd').replace('\n', ' | '),
          '|', pg.eval_on_selector_all('#ddRole .d-tile .tl', 'e => e.map(x => x.innerText)'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_staff_390_th.png'))
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(700)

    # ── 사장 3535 ────────────────────────────────────────
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=30000)
    pg.keyboard.type('3535', delay=35)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=30000)
    pg.wait_for_timeout(3000)
    print('[live owner] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    print('[live owner] 모드 =', pg.eval_on_selector_all('#ddRole .d-mode', 'e => e.map(x => x.innerText.replace(/\\n/g,"/"))'))
    print('[live owner] 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'))
    print('[live owner] 검수 카드 =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'),
          '| 빈 안내 =', pg.eval_on_selector_all('#ddRole .d-board .d-empty', 'e => e.map(x => x.innerText)'))
    print('[live owner] 아래 버튼 =', pg.eval_on_selector_all('#ddRole .d-bar button', 'e => e.map(x => x.innerText.trim())'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_owner_390.png'))

    # 보관함 — 실제 12-13 · 12-14 (읽기만, 복구는 누르지 않음)
    pg.click('#ddRole .d-subs button[data-sub="arch"]')
    pg.wait_for_timeout(1500)
    print('[live owner arch] 날짜 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .d-day-h', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'))
    if pg.eval_on_selector_all('#ddRole #dOwnerPane .d-day-h', 'e => e.length'):
        pg.locator('#ddRole #dOwnerPane .d-day-h').first.click()
        pg.wait_for_timeout(500)
        print('[live owner arch] 펼친 줄 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .d-day-b .row', 'e => e.length'),
              '| 복구 버튼 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .rest', 'e => e.map(x => x.innerText.trim())'))
        pg.screenshot(path=os.path.join(SHOTS, 'live_owner_390_arch.png'))
    pg.locator('#ddRole .d-sub-h .back').first.click()
    pg.wait_for_timeout(400)

    # CS · 입금 (읽기만)
    for sub in ('cs', 'pay'):
        pg.click('#ddRole .d-subs button[data-sub="%s"]' % sub)
        pg.wait_for_timeout(900)
        print('[live owner %s] 카드 =' % sub, pg.eval_on_selector_all('#ddRole #dOwnerPane .d-card', 'e => e.length'),
              '| 빈 안내 =', pg.eval_on_selector_all('#ddRole #dOwnerPane .d-empty', 'e => e.map(x => x.innerText)'))
        pg.locator('#ddRole .d-sub-h .back').first.click()
        pg.wait_for_timeout(400)

    # AI 테스트 (읽기 전용 · ai_dispatch/latest)
    pg.click('#ddRole .d-mode[data-view="ai"]')
    pg.wait_for_timeout(6000)
    print('[live owner ai] 제목 =', pg.evaluate("(document.querySelector('#aiTitle')||{}).textContent"),
          '| 안내 =', pg.evaluate("(document.querySelector('#aiMsg')||{}).textContent")[:70])
    print('[live owner ai] 단계 카드 =', pg.eval_on_selector_all('#aiStages > *', 'e => e.map(x => (x.className||"") + ":" + x.innerText.slice(0,26).replace(/\\n/g," "))'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_owner_390_ai.png'))
    pg.click('#ddRole .d-mode[data-view="work"]')
    pg.wait_for_timeout(600)

    # 설정(읽기만 — 저장 버튼 누르지 않음)
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(700)
    print('[live owner] 설정 =', pg.evaluate("!document.getElementById('ddSettings').hidden"),
          '| 역할 =', pg.evaluate("(document.getElementById('ddRoleNow')||{}).textContent"),
          '| 사장 비번칸 =', pg.evaluate("!!document.getElementById('ddOwPinSave')"),
          '| 잠금 버튼 =', pg.evaluate("!!document.getElementById('ddLockBtn')"))
    pg.screenshot(path=os.path.join(SHOTS, 'live_owner_390_settings.png'))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)

    # 320px
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(700)
    print('[live owner 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'),
          'clientWidth =', pg.evaluate('document.documentElement.clientWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_owner_320.png'))
    print('[live] 서비스워커 =', pg.evaluate("navigator.serviceWorker.controller ? 'controlled' : 'none'"))

    # ── 새 기기에서 3535 → 바로 사장 ──────────────────────
    ctx2 = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    pg2 = ctx2.new_page()
    watch(pg2)
    unlock(pg2, '3535')
    print('[live new 3535] 역할 =', pg2.evaluate("document.documentElement.getAttribute('data-dd-role')"),
          '| 검수 카드 =', pg2.eval_on_selector_all('#' + 'ddRole .d-ord', 'e => e.length'))
    ctx2.close()
    br.close()

print('\n[쓰기 요청 :commit] %d건' % len(commits))
for c in commits[:5]:
    print(' -', c)
print('[콘솔/페이지 오류] %d건' % len(errs))
for e in errs[:8]:
    print(' -', e[:160])
print('[4xx/5xx] %d건' % len(netfail))
for n in netfail[:6]:
    print(' -', n)
