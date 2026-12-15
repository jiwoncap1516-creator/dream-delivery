#!/usr/bin/env python3
"""한·태·영 세 언어에서 새 문구가 빠짐없이 번역되는지 (키가 그대로 보이지 않는지)."""
import http.server, os, re, socketserver, threading
from playwright.sync_api import sync_playwright
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw): super().__init__(*a, directory=BASE, **kw)
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8801), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
KEYLIKE = re.compile(r'^(tab_|bc_|board_|step_|add_summary|add_tab_hint|next_ship|arch_tab_hint|toast_added_board|toast_approved_ship|mode_work_s|ship_hint)')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1100, 'height': 900})
    pg.goto('http://127.0.0.1:8801/', wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000); pg.keyboard.type('1515', delay=25)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000); pg.wait_for_timeout(1500)
    bad = 0
    for lang in ('ko', 'th', 'en'):
        pg.click('button[data-setlang="%s"]' % lang); pg.wait_for_timeout(400)
        txt = pg.evaluate("""() => {
            const els = document.querySelectorAll('[data-i18n]');
            return Array.from(els).map(e => e.textContent.trim());
        }""")
        leaks = [x for x in txt if KEYLIKE.match(x)]
        print(lang, '문구', len(txt), '· 키가 그대로 보이는 곳', len(leaks), leaks[:5])
        bad += len(leaks)
    b.close()
print('OK' if not bad else 'FAIL')
