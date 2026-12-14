#!/usr/bin/env python3
"""실서비스 확인 (읽기만) — 메인 전 탭 0건 + 보관함 12/13·12/14 가 라이브에 그대로인지.

    LD_LIBRARY_PATH=/workspace/work/_libs/root/usr/lib/x86_64-linux-gnu \\
      python3 _tests/live_empty_main.py
"""
import os

from playwright.sync_api import sync_playwright

URL = os.environ.get('E2E_URL') or 'https://jiwoncap1516-creator.github.io/dream-delivery/'
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')


def main():
    os.makedirs(SHOTS, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 1280, 'height': 950})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until='load')
        pg.wait_for_timeout(2500)
        for d in '1515':
            pg.click('#pinPad button:has-text("%s")' % d)
            pg.wait_for_timeout(120)
        pg.wait_for_timeout(4500)
        print('연결 상태:', pg.inner_text('#cloudText'))
        counts = {}
        for tab, sel in (('owner', '#addrCard .ticket'), ('ship', '#shipList .label'),
                         ('pay', '#payList .ticket'), ('cs', '#csList .ticket')):
            pg.click('button[data-tab="%s"]' % tab)
            pg.wait_for_timeout(700)
            counts[tab] = pg.eval_on_selector_all(sel, 'els => els.length')
            if tab == 'owner':
                print('  사장 확인:', pg.inner_text('#addrCard').replace('\n', ' ')[:60])
        print('탭별 카드 수:', counts)
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(800)
        days = pg.eval_on_selector_all('#cjDays .aday', 'els => els.map(e => e.innerText.replace(/\\n/g, " "))')
        for d in days:
            print('  보관함:', d)
        chips = pg.eval_on_selector_all('.dl-chip', 'els => els.map(e => [e.innerText.trim(), e.title])')
        print('  날짜 칩:', chips)
        pg.screenshot(path=os.path.join(SHOTS, '22_live_empty_main.png'), full_page=True)
        ok = (not any(counts.values())) and len(days) == 2
        print('\n결과:', 'PASS' if ok else 'FAIL', '· 페이지 오류', len(errs))
        for e in errs[:3]:
            print('   ', e)
        br.close()


if __name__ == '__main__':
    main()
