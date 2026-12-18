#!/usr/bin/env python3
"""v23 라이브 확인 — 사진·글 전체 1차 GPT 자동 분석 (배포본 · 390px · 읽기 전용)

· 누르는 것: 타일(목록 열기/닫기) · ✏️ 수정(로컬에서 열기만) · ✕ 취소 · 언어 전환.
· **누르지 않는 것**: 보드에 추가 · 🤖 AI 다시 읽기(과금) · ✅ 확인 · 수정 저장 · 삭제 · 엑셀 · 아래 바.
  → 자료를 바꾸는 동작도, OpenAI 호출도 하나도 하지 않는다.
· Firebase 는 막지 않고 그대로 읽는다(실제 공용 키가 로드되는지까지 확인).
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
    pg.wait_for_timeout(2500)


def over_x(pg, w):
    return pg.evaluate("""(w) => {
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const r = e.getBoundingClientRect();
        if (r.width > 0 && r.right > w + 1.5) bad.push((e.className || e.tagName) + ' ' + Math.round(r.right));
      });
      return {sw: document.documentElement.scrollWidth, bad: bad.slice(0, 4)};
    }""", w)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)

    print('[live] 배포본 버전')
    sw = pg.request.get(URL + 'sw.js?x=live23').text()
    check('sw.js = dream-delivery-v23', 'dream-delivery-v23' in sw)
    html = pg.request.get(URL + 'index.html?x=live23').text()
    check('index.html 에 v23 코드 (drJusoRefine · ai_again · __ddEnsureAiKey)',
          'drJusoRefine' in html and 'e_ai_again' in html and '__ddEnsureAiKey' in html)
    check('index.html 에 옛 숨은 버튼 경로 없음', "#addrCard .bcard[data-id" not in html)

    unlock(pg, '1515')
    print('[live] 직원 390 — 공용 AI 키 로드 (읽기만)')
    klen = pg.evaluate("(window.__ddSharedAiKey || '').length")
    check('공용 OpenAI 키 로드됨 (window.__ddSharedAiKey)', klen > 20, klen)
    check('DD_AI.enabled() = true', pg.evaluate("!!(window.DD_AI && window.DD_AI.enabled())"))
    check('개인 키 없음 (직원 폰과 같은 상태)', pg.evaluate("!localStorage.getItem('dd_openai_key')"))
    check('타일 3개', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    print('     타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    check('첫 화면 접힘', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(900)
    n_chk = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    print('     발송 요청 카드 =', n_chk, '| 머리 =', pg.inner_text('#dLbody_ship .d-shiphead').replace('\n', ' | '))
    o = over_x(pg, 390)
    check('발송 요청 390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)
    pg.screenshot(path=os.path.join(SHOTS, 'v23_live_staff_ship.png'), full_page=True)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(400)

    print('[live] 사장 3535 — 사장 확인 카드 · ✏️ 수정 안 AI 버튼 (열어 보기만)')
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=30000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=30000)
    pg.wait_for_timeout(2500)
    n_rev = pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length')
    print('     사장 확인 카드 =', n_rev)
    check('사장 확인 보드 보임', pg.is_visible('#dLbody_rev'))
    if n_rev:
        pg.locator('#dLbody_rev .d-ord [data-act="edit"]').first.click()
        pg.wait_for_timeout(400)
        lab = pg.inner_text('#dLbody_rev .d-ord .d-ed [data-act="ai"]')
        check('수정 안 AI 버튼 = 🤖 AI 주소 읽기 / 🤖 AI 다시 읽기', ('AI 주소 읽기' in lab) or ('AI 다시 읽기' in lab), lab)
        pg.locator('#dLbody_rev .d-ord .d-ed [data-act="edit-cancel"]').first.click()
        pg.wait_for_timeout(300)
    o = over_x(pg, 390)
    check('사장 화면 390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)
    pg.screenshot(path=os.path.join(SHOTS, 'v23_live_owner_rev.png'), full_page=True)
    ctx.close()
    br.close()

bad = [e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]
print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(bad)))
for e in bad[:10]:
    print(' -', e)
