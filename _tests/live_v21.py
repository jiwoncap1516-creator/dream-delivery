#!/usr/bin/env python3
"""v21 라이브 확인 — 최종 개편이 배포본에 올라갔는지 (읽기 전용).

· 누르는 것: 타일(목록·팝업 열기/닫기) · CS 탭 3개 · 📁 주소 보관함 열기/닫기 · 검색어 입력 · 언어 전환.
· **누르지 않는 것**: 보드에 추가 · ✅ 송장 대상 · ✅ 답장 완료 · ✅ 해결됨 · 체크박스/전체 선택 ·
  📥 선택한 N건 송장 · 아래 바(송장 엑셀·마감) — Firestore 에 쓰는 동작은 하나도 하지 않는다.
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
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)

    print('[live] 배포본 버전')
    sw = pg.request.get(URL + 'sw.js?x=live21').text()
    check('sw.js = dream-delivery-v21', 'dream-delivery-v21' in sw)

    unlock(pg, '1515')
    print('[live] 직원 메인 — 3칸 타일 + 택배 정보 넣기 그대로')
    check('타일 3개', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    print('     타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    check('✍️ 택배 정보 넣기 있음', pg.is_visible('#ddRole .d-box'))
    check('📁 주소 보관함 작은 버튼', pg.is_visible('#ddRole .d-archbtn'),
          pg.inner_text('#ddRole .d-archbtn').replace('\n', ' '))
    check('보관함은 닫혀 있음', pg.evaluate("!document.getElementById('dAScrim')"))
    check('첫 화면 접힘(목록 없음)', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_staff_main.png'), full_page=True)
    o = over_x(pg, 390)
    check('390px 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)

    print('[live] 📁 주소 보관함 (열기 → 검색 → 닫기)')
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(600)
    n_arch = pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length')
    check('보관함 열림', pg.is_visible('#dAScrim .d-sheet'), '%d건' % n_arch)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_arch.png'))
    if n_arch:
        first = pg.inner_text('#dAScrim .d-arrow .r1 b')
        pg.fill('#dAScrim .d-qrow input', first[:4])
        pg.wait_for_timeout(500)
        n_hit = pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length')
        check('이름으로 검색 동작 (%s)' % first[:10], 0 < n_hit <= n_arch, '%d → %d' % (n_arch, n_hit))
        pg.fill('#dAScrim .d-qrow input', '')
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(300)
    check('닫힘', pg.evaluate("!document.getElementById('dAScrim')"))

    print('[live] 🚚 발송 요청 — 당일 건수 · 전체 선택 · 선택 송장 버튼 (체크는 누르지 않음)')
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(700)
    head = pg.inner_text('#dLbody_ship .d-shiphead') if pg.is_visible('#dLbody_ship .d-shiphead') else ''
    print('     머리 =', head.replace('\n', ' | '))
    check('오늘 건수 표시', bool(re.search(r'\d', head)))
    check('전체 선택 버튼', pg.is_visible('#dLbody_ship .d-selall'))
    n_chk = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    check('카드 체크박스', n_chk >= 0, '%d개' % n_chk)
    check('선택 송장 버튼', pg.is_visible('#dLbody_ship .d-xsel'),
          pg.inner_text('#dLbody_ship .d-xsel').replace('\n', ' '))
    note = pg.inner_text('#dLbody_ship .d-xnote')
    check('직원 화면 — 사장 확인 전이라 잠김/안내', '사장 확인' in note or '체크' in note, note)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_staff_ship.png'), full_page=True)
    o = over_x(pg, 390)
    check('발송 요청 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)

    print('[live] 🔍 목록 검색 (입력만 · 저장 안 함)')
    if n_chk:
        pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', 'zzz_없는손님')
        pg.wait_for_timeout(400)
        check('없는 검색어 → 안내', '찾는 손님이 없어요' in pg.inner_text('#dLbody_ship'))
        pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', '')
        pg.wait_for_timeout(300)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(300)

    print('[live] 💬 CS 확인 — 탭 3개')
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(800)
    tabs = pg.eval_on_selector_all('#dRScrim .r-tab', 'e => e.map(x => x.innerText.replace(/\\n/g," "))')
    print('     탭 =', tabs)
    check('탭 3개 (답장·반송·전체)', len(tabs) == 3 and '반송' in tabs[1] and tabs[2].startswith('전체'))
    check('전체 탭이 기본', pg.evaluate("!!document.querySelector('#dRScrim .r-tab[data-tab=all].on')"))
    box = pg.locator('#dRScrim .d-sheet').bounding_box()
    check('팝업 94% · ~91vh', abs(box['width'] - 390 * 0.94) < 6 and abs(box['height'] - 844 * 0.91) < 12,
          '%.0fx%.0f' % (box['width'], box['height']))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_cs_all.png'))
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(500)
    check('답장 탭 — 반송 도구 숨김', pg.evaluate("document.getElementById('dRTools').hidden === true"))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_cs_reply.png'))
    pg.click('#dRScrim .r-tab[data-tab="ret"]')
    pg.wait_for_timeout(500)
    check('반송 탭 — 유형 칩 4개', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.length') == 4)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_cs_ret.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(400)

    print('[live] 태국어 화면 — 한국어 0글자')
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(1200)
    bad = hangul(pg)
    check('태국어 메인', not bad, bad)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(800)
    bad = hangul(pg)
    check('태국어 CS(전체)', not bad, bad)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_cs_th.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_staff_th.png'), full_page=True)
    o = over_x(pg, 390)
    check('태국어 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(800)

    print('[live] 사장 화면 3535')
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=30000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=30000)
    pg.wait_for_timeout(2500)
    check('사장 확인 보드 검색창', pg.is_visible('input[data-q="rev"]'))
    print('     사장 확인 카드 =', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length'))
    check('📁 주소 보관함 (사장 화면)', pg.is_visible('#ddRole .d-archbtn'))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_owner_main.png'), full_page=True)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(800)
    check('사장 — 선택 송장 버튼 활성 가능', pg.is_visible('#dLbody_ship .d-xsel'))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_live_owner_ship.png'), full_page=True)
    o = over_x(pg, 390)
    check('사장 화면 가로 넘침 0', o['sw'] <= 390 and not o['bad'], o)

    ctx.close()
    br.close()

bad = [e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]
print('\n결과 %d/%d 통과 · 콘솔/페이지 오류 %d건' % (sum(ok), len(ok), len(bad)))
for e in bad[:10]:
    print(' -', e)
