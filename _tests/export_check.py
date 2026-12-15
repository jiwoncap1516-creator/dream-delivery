#!/usr/bin/env python3
"""로컬 확인 — 사장 확인 ✅ 뒤 새 탭 구조에서도 CJ 송장 엑셀이 그대로 나오는지 (오프라인)."""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8802), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1280, 'height': 950}, accept_downloads=True)
    pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:200]))
    pg.goto('http://127.0.0.1:8802/', wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('1515', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(1200)

    pg.fill('#addFb', 'ZZ엑셀확인')
    pg.fill('#addRaw', '프린야\n010-1234-5678\n경기도 고양시 일산서구 중앙로 1568 3층\n외국인사진필수')
    pg.click('#addBtn')
    pg.wait_for_timeout(1500)
    pg.evaluate("""() => {
        const c = Array.from(document.querySelectorAll('#addrCard .bcard'))
          .find(x => (x.querySelector('.bcfb b')||{}).textContent === 'ZZ엑셀확인');
        c.querySelector('.bcact.ok').click();
    }""")
    pg.wait_for_timeout(1500)
    print('tab after confirm:', pg.evaluate('document.querySelector("#tabs .active").dataset.tab'))
    with pg.expect_download(timeout=30000) as dl:
        pg.click('#cjXlsxBtn')
    d = dl.value
    path = os.path.join(SHOTS, 'mf_xl_' + d.suggested_filename)
    d.save_as(path)
    import openpyxl
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    hdr = [c.value for c in ws[1]]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    print('file', d.suggested_filename, 'cols', len(hdr), 'rows', len(rows))
    print('row0', rows[0][0], rows[0][21], rows[0][22], rows[0][23], rows[0][24])
    ok = len(hdr) == 32 and len(rows) == 1 and rows[0][21] == '프린야'
    print('EXPORT OK' if ok else 'EXPORT FAIL')
    # 엑셀을 내면 자동으로 오늘 보관함으로 이동 (로컬)
    pg.wait_for_timeout(1200)
    print('ship cards after export:', pg.eval_on_selector_all('#shipList .label', 'e=>e.length'),
          '| daylog index:', pg.evaluate("localStorage.getItem('fbcs_daylog_index')"))
    # 재검수 → 메인 보드로 이동 + 편집 열림
    pg.click('button[data-tab="arch"]')
    pg.wait_for_timeout(500)
    print('arch days:', pg.inner_text('#cjDays').replace('\n', ' | ')[:120])
    b.close()
