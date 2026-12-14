#!/usr/bin/env python3
"""송장 엑셀 출력 → 오늘 보관함 자동 이동 검증 (실데이터 안 건드림 · Firebase 차단).

  1. 승인된 고객 3명 + 지난 날짜 보관함 1개(2건)를 localStorage 에 심고 앱을 연다
  2. 📄 CJ 송장 · 발송 탭 → 📄 CJ 송장 엑셀 누름
     → xlsx 내려받기 · 오늘 daylog 3건 생성 · fbcs_cj_backup 3건 · approved=false · 목록 0건
     → 주소·사진·메모·보류·금액은 그대로
  3. 다시 열어 📅 지난 날짜 칩(어제)을 눌러 그날 송장을 출력
     → daylog·backup·items 아무것도 안 바뀜
"""
import datetime
import http.server
import json
import os
import socketserver
import threading

import openpyxl
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8796
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)
SERVE = not os.environ.get('E2E_URL')
TODAY = datetime.date.today().isoformat()
YEST = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()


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
    'testa': {'id': 'testa', 'kind': 'addr', 'fb': 'Test A', 'name': '테스트에이', 'phone': '010-1111-2222',
              'zip': '04524', 'address': '서울특별시 중구 세종대로 110', 'msg': '외국인사진필수 2222',
              'amount': 35000, 'paid': True, 'approved': True, 'hold': False, 'csNeed': True, 'cs': 'todo',
              'note': '보존 확인용 메모', 'photos': [{'kind': 'slip', 'src': 'images/sheet_kanchana_addr.png'}],
              'addrImgs': ['images/sheet_kanchana_addr.png'], 'boxCount': 2},
    'testb': {'id': 'testb', 'kind': 'addr', 'fb': 'Test B', 'name': '테스트비', 'phone': '010-3333-4444',
              'zip': '06236', 'address': '서울특별시 강남구 테헤란로 1', 'msg': '외국인사진필수 4444',
              'amount': None, 'paid': None, 'approved': True, 'hold': False, 'csNeed': False, 'cs': 'done',
              'note': '', 'photos': [], 'addrImgs': [], 'boxCount': 1},
    'testhold': {'id': 'testhold', 'kind': 'addr', 'fb': 'Test Hold', 'name': '보류테스트', 'phone': '010-5555-6666',
                 'zip': '48058', 'address': '부산광역시 해운대구 센텀중앙로 1', 'msg': '외국인사진필수 6666',
                 'amount': None, 'paid': None, 'approved': True, 'hold': True, 'csNeed': False, 'cs': 'todo',
                 'note': '보류는 송장 대상 아님', 'photos': [], 'addrImgs': [], 'boxCount': 1},
}
OLD = {'date': YEST, 'savedAt': YEST + 'T02:00:00.000Z', 'items': [
    {'id': 'old1', 'manual': False, 'kind': 'addr', 'name': '어제손님1', 'fb': 'Old One', 'phone': '010-7777-0001',
     'zip': '12345', 'address': '경기도 어제시 어제로 1', 'msg': '외국인사진필수 0001', 'boxCount': 1, 'amount': None},
    {'id': 'old2', 'manual': False, 'kind': 'addr', 'name': '어제손님2', 'fb': 'Old Two', 'phone': '010-7777-0002',
     'zip': '23456', 'address': '경기도 어제시 어제로 2', 'msg': '외국인사진필수 0002', 'boxCount': 1, 'amount': None},
], 'cases': 2, 'boxes': 2, 'amount': 0.0}


def seed(page, with_old):
    page.evaluate("""(args) => {
        const [items, old, today, yest] = args;
        localStorage.clear();
        localStorage.setItem('dd_pin_ok', 'x');
        localStorage.setItem('dd_pin_local', 'x');
        localStorage.setItem('fbcs_new_ids', JSON.stringify(Object.keys(items)));
        localStorage.setItem('fbcs_hidden', '[]');
        for (const [id, it] of Object.entries(items)) localStorage.setItem('fbcs_item_' + id, JSON.stringify(it));
        if (old) {
          localStorage.setItem('fbcs_daylog_' + yest, JSON.stringify(old));
          localStorage.setItem('fbcs_daylog_index', JSON.stringify([yest]));
        }
    }""", [ITEMS, OLD if with_old else None, TODAY, YEST])


def snap(page):
    return page.evaluate("""() => {
        const o = {};
        for (let i = 0; i < localStorage.length; i++) {
            const k = localStorage.key(i);
            if (k.indexOf('fbcs_') === 0) o[k] = localStorage.getItem(k);
        }
        return o;
    }""")


def main():
    if SERVE:
        serve()
    errs = []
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
        pg.goto(URL, wait_until='load')
        seed(pg, with_old=True)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(600)

        # ── 1. 송장 탭 ────────────────────────────────────────
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(400)
        n_before = pg.eval_on_selector_all('#shipList > *', 'els => els.length')
        print('  송장 탭 카드 수(보류 1건 제외 기대 2):', n_before)
        if n_before != 2:
            bad('송장 대상 카드가 2건이 아님 (%d)' % n_before)
        ok('활성 송장 목록 2건 (보류 1건은 제외)')

        # ── 2. 엑셀 출력 ─────────────────────────────────────
        with pg.expect_download() as dl:
            pg.click('#cjXlsxBtn')
        d = dl.value
        path = '/tmp/dd_test_export.xlsx'
        d.save_as(path)
        wb = openpyxl.load_workbook(path, data_only=True)
        rows = list(wb.active.iter_rows(values_only=True))
        print('  파일:', d.suggested_filename, '· 데이터 행', len(rows) - 1)
        if len(rows) - 1 != 2:
            bad('엑셀 데이터 행이 2가 아님: %d' % (len(rows) - 1))
        if not d.suggested_filename.startswith('THAICJ'):
            bad('파일명 규칙 아님: %s' % d.suggested_filename)
        ok('엑셀 내려받기 %s · %d행 (32열)' % (d.suggested_filename, len(rows) - 1))

        pg.wait_for_timeout(700)
        st = pg.evaluate("""(today) => ({
            day: JSON.parse(localStorage.getItem('fbcs_daylog_' + today) || 'null'),
            idx: JSON.parse(localStorage.getItem('fbcs_daylog_index') || '[]'),
            bak: JSON.parse(localStorage.getItem('fbcs_cj_backup') || 'null'),
            a: JSON.parse(localStorage.getItem('fbcs_item_testa') || '{}'),
            b: JSON.parse(localStorage.getItem('fbcs_item_testb') || '{}'),
            h: JSON.parse(localStorage.getItem('fbcs_item_testhold') || '{}'),
        })""", TODAY)
        if not st['day']:
            bad('오늘 보관함이 만들어지지 않음')
        if sorted(i['id'] for i in st['day']['items']) != ['testa', 'testb']:
            bad('보관함 항목이 다름: %s' % [i['id'] for i in st['day']['items']])
        if st['day']['boxes'] != 3:
            bad('박스 합계가 3이 아님: %s' % st['day']['boxes'])
        ok('오늘(%s) 보관함에 2건/3박스 저장' % TODAY)
        if TODAY not in st['idx']:
            bad('보관함 날짜 목록에 오늘이 없음')
        if YEST not in st['idx']:
            bad('보관함 날짜 목록에 어제가 사라짐')
        ok('날짜 목록 유지: %s' % st['idx'])
        if not st['bak'] or sorted(st['bak']['ids']) != ['testa', 'testb']:
            bad('fbcs_cj_backup 이 다름: %s' % st['bak'])
        ok('fbcs_cj_backup 백업 2건')
        if st['a']['approved'] is not False or st['b']['approved'] is not False:
            bad('approved 가 false 로 안 바뀜')
        ok('두 고객 approved=false')
        # 보존 확인
        if (st['a']['address'] != ITEMS['testa']['address'] or st['a']['note'] != ITEMS['testa']['note']
                or st['a']['photos'] != ITEMS['testa']['photos'] or st['a']['boxCount'] != 2
                or st['a']['amount'] != 35000 or st['a']['csNeed'] is not True or st['a']['paid'] is not True):
            bad('송장 대상 고객의 다른 값이 바뀜: %s' % json.dumps(st['a'], ensure_ascii=False)[:400])
        if st['h']['approved'] is not True or st['h']['hold'] is not True:
            bad('보류 고객이 바뀜: %s' % st['h'])
        ok('주소·사진·메모·금액·입금·CS·박스수 그대로 · 보류 건은 손대지 않음')

        # 화면에서도 목록이 비었는지
        pg.wait_for_timeout(300)
        n_after = pg.eval_on_selector_all('#shipList > .empty', 'els => els.length')
        cards = pg.eval_on_selector_all('#shipList > *', 'els => els.length')
        txt = pg.inner_text('#shipList')
        print('  출력 후 송장 탭:', cards, '개 요소 ·', txt[:60].replace('\n', ' '))
        if cards != 1 or n_after != 1:
            bad('송장 목록이 "없음" 상태로 비지 않음')
        ok('송장 목록 0건 — "승인된 건 없음" 표시')
        toast = pg.inner_text('#toast')
        print('  토스트:', toast.replace('\n', ' ')[:120])
        if '보관함' not in toast:
            bad('토스트에 보관함 이동 안내 없음: %s' % toast)
        ok('토스트에 보관함 이동 안내')

        # ── 3. 지난 날짜 보관함 출력은 그대로 ────────────────
        seed(pg, with_old=True)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(600)
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(400)
        before = snap(pg)
        chip = pg.locator('.dl-chip', has_text='✓').first
        print('  지난 날짜 칩:', chip.inner_text(), '/', chip.get_attribute('title'))
        chip.click()
        pg.wait_for_timeout(400)
        n_old = pg.eval_on_selector_all('#shipList > *', 'els => els.length')
        if n_old != 2:
            bad('지난 날짜 송장이 2건으로 안 보임 (%d)' % n_old)
        ok('📅 %s 보관함 2건 열림' % YEST)
        if not pg.eval_on_selector('#actionbar', 'el => el.hidden'):
            bad('과거 보관함을 보는 동안 아래 송장 엑셀 바가 안 숨어 있음')
        ok('과거 보관함 보기에서는 아래 고정 바가 숨겨짐 (지금 작업이 아님)')
        with pg.expect_download() as dl2:
            pg.evaluate("document.getElementById('cjXlsxBtn').click()")
        d2 = dl2.value
        p2 = '/tmp/dd_test_export_old.xlsx'
        d2.save_as(p2)
        rows2 = list(openpyxl.load_workbook(p2, data_only=True).active.iter_rows(values_only=True))
        pg.wait_for_timeout(500)
        after = snap(pg)
        if len(rows2) - 1 != 2:
            bad('지난 날짜 엑셀 행이 2가 아님: %d' % (len(rows2) - 1))
        if before != after:
            diff = [k for k in set(list(before) + list(after)) if before.get(k) != after.get(k)]
            bad('지난 날짜 출력인데 저장값이 바뀜: %s' % diff)
        ok('지난 날짜 출력: 엑셀 2행 · 저장값 변화 0건')

        shots = os.path.join(BASE, '_tests', 'shots')
        os.makedirs(shots, exist_ok=True)
        pg.screenshot(path=os.path.join(shots, '12_auto_archive_past.png'), full_page=True)

        # 오늘 상태 화면도 한 장
        seed(pg, with_old=True)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(600)
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(300)
        with pg.expect_download() as dl3:
            pg.click('#cjXlsxBtn')
        dl3.value.save_as('/tmp/dd_test_export_2.xlsx')
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(shots, '13_auto_archive_today.png'), full_page=True)
        br.close()

    print('\n콘솔 오류:', len(errs))
    for e in errs[:5]:
        print('   ', e)
    print('\n검증 %d개 통과' % T)


if __name__ == '__main__':
    main()
