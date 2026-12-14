#!/usr/bin/env python3
"""실서비스 확인 (읽기만) — 지금 보드가 '오늘 송장 0건 + 12-14/12-13 보관함'인지 화면에서 본다.

비밀번호 1214 로 들어가 Firestore 를 읽기만 하고, 저장·승인·출력 버튼은 누르지 않는다.
    E2E_URL=https://jiwoncap1516-creator.github.io/dream-delivery/ python3 _tests/live_readonly_check.py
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
        # 비밀번호 1214
        for d in '1214':
            pg.click('#pinPad button:has-text("%s")' % d)
            pg.wait_for_timeout(120)
        pg.wait_for_timeout(3500)
        txt = pg.inner_text('#cloudText')
        print('연결 상태:', txt)
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(800)
        print('송장 목록:', pg.inner_text('#shipList').replace('\n', ' ')[:80])
        chips = pg.eval_on_selector_all('.dl-chip', 'els => els.map(e => [e.innerText.trim(), e.title])')
        for c in chips:
            print('  칩:', c)
        bar = pg.eval_on_selector('#shipTop', 'el => el.innerText.replace(/\\n/g, " | ")[:300]') if pg.query_selector('#shipTop') else '(shipTop 없음)'
        print('상단 줄:', bar)
        # 보관함 날짜 목록
        try:
            pg.evaluate("document.querySelector('[data-act=cjDays]')") if False else None
        except Exception:
            pass
        pg.screenshot(path=os.path.join(SHOTS, '14_live_ship_after_clear.png'), full_page=True)
        print('page errors:', errs)
        br.close()


if __name__ == '__main__':
    main()
