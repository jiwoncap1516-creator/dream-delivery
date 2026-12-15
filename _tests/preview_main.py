#!/usr/bin/env python3
"""로컬 미리보기 — 첫 화면(직원 등록 + 사장 큰 보드)이 제대로 그려지는지 눈으로 확인.

    python3 _tests/preview_main.py

로컬 정적 서버로 index.html 을 열고 1515 로 잠금을 풀어 PC(1280)·폰(390) 스크린샷을 남긴다.
데이터는 실서비스 Firestore 를 읽기만 한다 (고객 추가·수정 없음).
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8793

os.makedirs(SHOTS, exist_ok=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    errs = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for name, vp, mobile in (('pc', {'width': 1280, 'height': 1000}, False),
                                 ('mo', {'width': 390, 'height': 844}, True)):
            ctx = br.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile,
                                 device_scale_factor=2 if mobile else 1)
            pg = ctx.new_page()
            pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
            pg.wait_for_selector('#pinGate.on', timeout=20000)
            pg.keyboard.type('1515', delay=50)
            pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
            pg.wait_for_timeout(2500)
            pg.screenshot(path=os.path.join(SHOTS, 'main_%s_1.png' % name), full_page=True)
            print(name, 'tab=', pg.evaluate('document.querySelector("#tabs .active").dataset.tab'),
                  'cards=', pg.eval_on_selector_all('#addrCard .bcard', 'e=>e.length'),
                  'boardSub=', pg.inner_text('#boardSub'))
            pg.click('button[data-tab="ship"]')
            pg.wait_for_timeout(600)
            pg.screenshot(path=os.path.join(SHOTS, 'main_%s_2_ship.png' % name), full_page=True)
            pg.click('button[data-tab="arch"]')
            pg.wait_for_timeout(600)
            pg.screenshot(path=os.path.join(SHOTS, 'main_%s_3_arch.png' % name), full_page=True)
            ctx.close()
    print('console errors:', errs[:10])


if __name__ == '__main__':
    main()
