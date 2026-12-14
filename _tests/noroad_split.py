#!/usr/bin/env python3
"""도로명없음(지번만) 송장 별도 분리 검증 — 실데이터 안 건드림 · Firebase 차단.

  승인 고객 3명을 localStorage 에 심고 앱을 연다.
    · 세종대로 110 · 테헤란로 1 → 도로명 있음 (일반 일괄)
    · 홍문동 272-24 401호      → 지번만 (도로명없음 · 수동접수)
  📄 CJ 송장 엑셀을 누르면
    ① THAICJ<YYYYMMDD>_<HHMM>.xlsx            ← 일반 2건
    ② THAICJ_도로명없음_<YYYYMMDD>_<HHMM>.xlsx ← 지번 1건
       배송메세지1 = '외국인사진필수 농막 지번으로 꼭 부탁드려요'
    토스트에 '도로명없음 1건 별도 분리' · 카드에 '🖐 도로명없음' 배지.

    python3 _tests/noroad_split.py
"""
import http.server
import json
import os
import socketserver
import threading

import openpyxl
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8797
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)
SERVE = not os.environ.get('E2E_URL')


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


T = 0


def ok(m):
    global T
    T += 1
    print('  ✅ %s' % m)


def bad(m):
    print('  ❌ %s' % m)
    raise SystemExit(1)


ITEMS = {
    'noroa': {'id': 'noroa', 'kind': 'addr', 'fb': 'Test Road A', 'name': '도로명에이', 'phone': '010-1111-2222',
              'zip': '04524', 'address': '서울특별시 중구 세종대로 110', 'msg': '외국인사진필수 2222',
              'amount': 35000, 'paid': True, 'approved': True, 'hold': False, 'csNeed': False, 'cs': 'done',
              'note': '', 'photos': [], 'addrImgs': [], 'boxCount': 1},
    'norob': {'id': 'norob', 'kind': 'addr', 'fb': 'Test Road B', 'name': '도로명비', 'phone': '010-3333-4444',
              'zip': '06236', 'address': '서울특별시 강남구 테헤란로 1', 'msg': '외국인사진필수 4444',
              'amount': None, 'paid': None, 'approved': True, 'hold': False, 'csNeed': False, 'cs': 'done',
              'note': '', 'photos': [], 'addrImgs': [], 'boxCount': 1},
    'noroji': {'id': 'noroji', 'kind': 'addr', 'fb': 'เหนือฟ้า ยังมีฟ้า', 'name': '유리', 'phone': '010-7479-9815',
               'zip': '12631', 'address': '경기도 여주시 홍문동 272-24 401호', 'msg': '외국인사진필수',
               'amount': None, 'paid': None, 'approved': True, 'hold': False, 'csNeed': False, 'cs': 'done',
               'note': '지번만 있는 주소', 'photos': [], 'addrImgs': [], 'boxCount': 1},
    'norohold': {'id': 'norohold', 'kind': 'addr', 'fb': 'Test Hold', 'name': '보류', 'phone': '010-5555-6666',
                 'zip': '48058', 'address': '부산광역시 해운대구 센텀중앙로 1', 'msg': '외국인사진필수 6666',
                 'amount': None, 'paid': None, 'approved': True, 'hold': True, 'csNeed': False, 'cs': 'todo',
                 'note': '보류', 'photos': [], 'addrImgs': [], 'boxCount': 1},
}

NOROAD_MSG = '농막 지번으로 꼭 부탁드려요'


def seed(page):
    page.evaluate("""(items) => {
        localStorage.clear();
        localStorage.setItem('dd_pin_ok', 'x');
        localStorage.setItem('dd_pin_local', 'x');
        localStorage.setItem('fbcs_new_ids', JSON.stringify(Object.keys(items)));
        localStorage.setItem('fbcs_hidden', '[]');
        for (const [id, it] of Object.entries(items)) localStorage.setItem('fbcs_item_' + id, JSON.stringify(it));
    }""", ITEMS)


def main():
    if SERVE:
        serve()
    errs = []
    dls = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
        ctx.route('**/*', lambda route: route.abort()
                  if route.request.url.startswith(('https://www.gstatic.com', 'https://firebase',
                                                   'https://identitytoolkit', 'https://firestore'))
                  else route.continue_())
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
        pg.on('download', lambda d: dls.append(d))
        pg.goto(URL, wait_until='load')
        seed(pg)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(700)

        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(400)
        cards = pg.eval_on_selector_all('#shipList > *', 'els => els.length')
        print('  송장 카드 수(보류 1건 제외 기대 3):', cards)
        if cards != 3:
            bad('송장 카드가 3건이 아님 (%d)' % cards)
        ok('활성 송장 3건 (보류 1건 제외)')

        txt = pg.inner_text('#shipList')
        if '도로명없음' not in txt:
            bad('지번 카드에 도로명없음 배지 없음: %s' % txt[:200].replace('\n', ' '))
        ok('지번(유리) 카드에 🖐 도로명없음 배지')

        # ── 엑셀 출력 ─────────────────────────────────────
        pg.click('#cjXlsxBtn')
        pg.wait_for_timeout(2500)
        print('  내려받은 파일:', [d.suggested_filename for d in dls])
        if len(dls) != 2:
            bad('내려받은 파일이 2개가 아님: %d' % len(dls))

        saved = {}
        for i, d in enumerate(dls):
            path = '/tmp/dd_noroad_%d.xlsx' % i
            d.save_as(path)
            saved[d.suggested_filename] = path

        normal = [f for f in saved if f.startswith('THAICJ') and '도로명없음' not in f]
        noroad = [f for f in saved if '도로명없음' in f]
        if len(normal) != 1 or len(noroad) != 1:
            bad('파일 이름 규칙이 다름: %s' % list(saved))
        ok('일반 %s · 도로명없음 %s' % (normal[0], noroad[0]))
        if not noroad[0].startswith('THAICJ_도로명없음_'):
            bad('도로명없음 파일명 접두사가 다름: %s' % noroad[0])

        wb = openpyxl.load_workbook(saved[normal[0]], data_only=True)
        rows = list(wb.active.iter_rows(values_only=True))
        body = rows[1:]
        print('  일반 파일 행:', len(body), '· 받는분:', [r[21] for r in body])
        if len(body) != 2:
            bad('일반 파일이 2행이 아님: %d' % len(body))
        if any('유리' in str(r[21]) or '홍문동' in str(r[24]) for r in body):
            bad('일반 파일에 지번 건이 섞임: %s' % [r[21] for r in body])
        if any(NOROAD_MSG in str(r[25] or '') for r in body):
            bad('일반 파일에 농막 문구가 들어감: %s' % [r[25] for r in body])
        ok('일반 파일 2건 · 지번·농막 문구 없음 · 32열 %d' % len(rows[0]))

        wb2 = openpyxl.load_workbook(saved[noroad[0]], data_only=True)
        rows2 = list(wb2.active.iter_rows(values_only=True))
        body2 = rows2[1:]
        print('  도로명없음 파일 행:', len(body2), '· 받는분:', [r[21] for r in body2])
        print('  배송메세지1:', [r[25] for r in body2])
        if len(body2) != 1:
            bad('도로명없음 파일이 1행이 아님: %d' % len(body2))
        msg = str(body2[0][25] or '')
        if NOROAD_MSG not in msg:
            bad('배송메세지1 에 농막 문구 없음: %s' % msg)
        if '외국인사진필수' not in msg:
            bad('배송메세지1 에 기존 외국인사진필수 가 빠짐: %s' % msg)
        if '홍문동 272-24' not in str(body2[0][24]):
            bad('주소가 지번 주소가 아님: %s' % body2[0][24])
        ok('도로명없음 파일 1건 · 배송메세지1 = "%s"' % msg)

        toast = pg.inner_text('#toast')
        print('  토스트:', toast.replace('\n', ' ')[:160])
        if '도로명없음 1건 별도 분리' not in toast:
            bad('토스트에 도로명없음 별도 분리 안내 없음: %s' % toast)
        ok('토스트에 "도로명없음 1건 별도 분리"')

        if errs:
            print('  콘솔 에러:', errs[:5])
        br.close()

    print('\n통과 %d개 · 콘솔 에러 %d건' % (T, len(errs)))


if __name__ == '__main__':
    main()
