#!/usr/bin/env python3
"""v22 라이브 확인 — 직원(1515) 선택 송장 규칙 + 카드 ✏️ 수정 · 🗑️ 삭제 (배포본 · 390px)

· 누르는 것: 타일(목록 열기/닫기) · 카드 펼치기 · 카드 체크박스 · 언어 전환.
  체크박스는 화면 표시(SEL)만 바꾸고 **저장하지 않는다** (Firestore 쓰기 없음).
· **누르지 않는 것**: 📥 선택한 N건 송장 엑셀 · ✅ 송장 대상 · ✏️ 수정 저장 · 🗑️ 삭제 확정 ·
  보드에 추가 · 아래 바 — 자료를 바꾸는 동작은 하나도 하지 않는다.
· Firebase 는 막지 않고 그대로 읽는다(다른 기기의 진짜 자료가 보이는지까지 확인).
"""
import os
import re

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


def hangul(pg):
    return pg.evaluate("""() => {
      const root = document.querySelector('#ddRole');
      const DATA = '.d-who-a,.d-who-n,.d-msg,.d-ai,.d-reply,.d-quote,.d-kv,.d-ed,.d-amt,.d-issue,'
        + '.r-name,.r-meta,.d-arrow,.d-badge,.d-seg,[contenteditable],.d-srcmet,.d-thumb';
      const bad = [];
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walk.nextNode())) {
        const t = (n.textContent || '').trim();
        if (!/[\\uAC00-\\uD7A3]/.test(t)) continue;
        const el = n.parentElement;
        if (el && el.closest(DATA)) continue;
        bad.push(t.slice(0, 30));
      }
      root.querySelectorAll('input[placeholder],button[aria-label]').forEach(e => {
        const t = e.getAttribute('placeholder') || e.getAttribute('aria-label') || '';
        if (/[\\uAC00-\\uD7A3]/.test(t)) bad.push('@' + t.slice(0, 30));
      });
      return bad.slice(0, 6);
    }""")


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
    sw = pg.request.get(URL + 'sw.js?x=live22').text()
    check('sw.js = dream-delivery-v22', 'dream-delivery-v22' in sw)

    unlock(pg, '1515')
    print('[live] 직원 메인')
    check('타일 3개', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    print('     타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    check('첫 화면 접힘', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))

    print('[live] 🚚 발송 요청 — 검수 배지 · 체크에 따른 버튼 상태 (엑셀은 누르지 않음)')
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(900)
    head = pg.inner_text('#dLbody_ship .d-shiphead')
    print('     머리 =', head.replace('\n', ' | '))
    n_chk = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    print('     카드 =', n_chk)
    n_own = pg.eval_on_selector_all('#dLbody_ship .d-badge.own', 'e => e.length')
    n_wait = pg.eval_on_selector_all('#dLbody_ship .d-badge.wait', 'e => e.length')
    print('     배지 = 검수 완료 %d · 검수 전 %d' % (n_own, n_wait))
    check('검수 상태 배지가 카드마다 있음', (n_own + n_wait) == n_chk, '%d/%d' % (n_own + n_wait, n_chk))
    check('아무것도 체크 안 했을 때 버튼 잠김',
          pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is not None,
          pg.inner_text('#dLbody_ship .d-xnote').replace('\n', ' '))

    # 검수 완료된 카드 하나를 체크 → 버튼 활성
    if n_own:
        pg.locator('#dLbody_ship .d-pick', has=pg.locator('.d-badge.own')).first.locator('.d-chk').click()
        pg.wait_for_timeout(400)
        check('검수 완료 건을 체크하면 버튼 활성 (disabled 해제)',
              pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is None,
              pg.inner_text('#dLbody_ship .d-xsel').replace('\n', ' '))
        note = pg.inner_text('#dLbody_ship .d-xnote')
        check('안내가 잠금이 아니라 정상 안내', ('잠' not in note) and ('검수' in note or '보관함' in note), note)
        print('     안내 =', note)
        # 같은 카드를 다시 눌러 체크 해제 (화면 표시만 되돌린다)
        pg.locator('#dLbody_ship .d-pick', has=pg.locator('.d-badge.own')).first.locator('.d-chk').click()
        pg.wait_for_timeout(300)

    # 검수 전 카드만 체크 → 잠금 + 이유
    if n_wait:
        pg.locator('#dLbody_ship .d-pick', has=pg.locator('.d-badge.wait')).first.locator('.d-chk').click()
        pg.wait_for_timeout(400)
        check('검수 전 건만 체크하면 잠김 (disabled)',
              pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is not None)
        note2 = pg.inner_text('#dLbody_ship .d-xnote')
        check('잠금 이유 = 사장님/피클 검수 완료된 건만', '피클' in note2, note2)
        pg.locator('#dLbody_ship .d-pick', has=pg.locator('.d-badge.wait')).first.locator('.d-chk').click()
        pg.wait_for_timeout(300)

    print('[live] 카드 안 ✏️ 수정 · 🗑️ 삭제 (열어 보기만)')
    if n_chk:
        pg.locator('#dLbody_ship .d-pick .d-who-head').first.click()
        pg.wait_for_timeout(400)
        check('펼친 카드에 ✏️ 수정', pg.is_visible('#dLbody_ship .d-who.open [data-act="edit"]'))
        check('펼친 카드에 🗑️ 삭제', pg.is_visible('#dLbody_ship .d-who.open [data-act="del-item"]'))
        pg.locator('#dLbody_ship .d-pick .d-who-head').first.click()
        pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(SHOTS, 'v22_live_staff_ship.png'), full_page=True)
    o = over_x(pg, 390)
    check('발송 요청 390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)

    print('[live] 태국어 — 한국어 0글자')
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(1200)
    bad = hangul(pg)
    check('태국어 발송 요청', not bad, bad)
    check('버튼 문구 태국어', 'เลือก' in pg.inner_text('#dLbody_ship .d-xsel'),
          pg.inner_text('#dLbody_ship .d-xsel').replace('\n', ' '))
    pg.screenshot(path=os.path.join(SHOTS, 'v22_live_staff_th_ship.png'), full_page=True)
    o = over_x(pg, 390)
    check('태국어 390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(800)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(400)

    print('[live] 사장 3535 — 카드 ✏️ 수정 · 🗑️ 삭제')
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=30000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=30000)
    pg.wait_for_timeout(2500)
    n_rev = pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length')
    print('     사장 확인 카드 =', n_rev)
    if n_rev:
        check('사장 확인 카드에 ✏️ 수정 · 🗑️ 삭제',
              pg.is_visible('#dLbody_rev .d-ord [data-act="edit"]') and
              pg.is_visible('#dLbody_rev .d-ord [data-act="del-item"]'))
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(800)
    n_oship = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    print('     사장 발송 요청 카드 =', n_oship)
    if n_oship:
        check('사장 화면 선택 송장 버튼 있음', pg.is_visible('#dLbody_ship .d-xsel'))
        pg.locator('#dLbody_ship .d-pick .d-who-head').first.click()
        pg.wait_for_timeout(400)
        check('사장 발송 카드도 ✏️ 수정 · 🗑️ 삭제',
              pg.is_visible('#dLbody_ship .d-who.open [data-act="edit"]') and
              pg.is_visible('#dLbody_ship .d-who.open [data-act="del-item"]'))
    pg.screenshot(path=os.path.join(SHOTS, 'v22_live_owner_ship.png'), full_page=True)
    o = over_x(pg, 390)
    check('사장 화면 390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)

    ctx.close()
    br.close()

bad = [e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]
print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(bad)))
for e in bad[:10]:
    print(' -', e)
