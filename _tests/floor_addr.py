#!/usr/bin/env python3
"""태국인 고객 주소 습관 검증 — 지번 뒤에 층수가 붙은 주소.

  '경기도 여주시 홍문동 272-24 층 401 호'  = 272-2 + 4층 401호
  '경기도 여주시 홍문동 272-22층 201호'    = 272-2 + 2층 201호

행안부(juso.go.kr)는 브라우저에서 CORS 로 막히므로, 이 테스트는 그 요청을 가로채
가짜 응답을 준다. 확인하는 것:

  ① 원문(272-24 …)으로 먼저 찾고, 실패하면 지번 끝자리를 뗀 후보(272-2)로 다시 찾는가
  ② 카드 주소·우편번호가 행안부 결과(세종로79번길 18-4 · 12631)로 채워지는가
  ③ 카드에 '지번 끝자리=층수로 봄' 배지가 뜨는가
  ④ 🔍 행안부에서 찾기가 복사하는 검색어가 272-2 인가
  ⑤ 정상 주소는 원문 그대로 먼저 찾고(회귀 없음) 배지가 붙지 않는가

    LD_LIBRARY_PATH=/workspace/work/_libs/root/usr/lib/x86_64-linux-gnu \\
      python3 _tests/floor_addr.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8797
URL = 'http://127.0.0.1:%d/' % PORT

ROAD = '경기도 여주시 세종로79번길 18-4'
ZIP = '12631'
HIT_KW = '경기도 여주시 홍문동 272-2'

T1 = 'ZZ층수테스트'          # 272-24 층 401 호 (층이 지번에 붙은 모양)
T1_TEXT = '유리\n010 7479 9815\n경기도 여주시 홍문동 272-24 층 401 호\n외국인사진필수'
T2 = 'ZZ층수붙임'            # 272-22층 201호 (띄어쓰기 없이 붙은 모양)
T2_TEXT = '유리\n010 7479 9815\n경기도 여주시 홍문동 272-22층 201호\n외국인사진필수'
T3 = 'ZZ정상주소'            # 회귀 확인용 정상 도로명 주소
T3_TEXT = '프린야\n010-1234-5678\n경기도 고양시 일산서구 중앙로 1568 하성프라자 8층\n외국인사진필수'

os.makedirs(SHOTS, exist_ok=True)
T = 0


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def ok(msg):
    global T
    T += 1
    print('  ✅ %s' % msg)


def bad(msg):
    print('  ❌ %s' % msg)
    raise SystemExit(1)


def card(pg, fb):
    return pg.evaluate("""(fb) => {
        const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
        const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === fb);
        if (!c) return null;
        const t = s => (c.querySelector(s) || {}).textContent || '';
        return { id: c.getAttribute('data-id'), addr: t('.bcrow.addr .v'),
                 zip: (c.querySelector('.bcpair .bcell1 .v, .bcpair .bccell:nth-child(1) .v') || {}).textContent || '',
                 stat: Array.from(c.querySelectorAll('.bcstat')).map(e => e.textContent).join(' | ') };
    }""", fb)


def main():
    serve()
    seen = []          # 행안부로 나간 검색어
    made = []
    errs = []

    def mock_juso(route):
        try:
            body = json.loads(route.request.post_data or '{}')
        except Exception:
            body = {}
        kw = (body.get('keyword') or '').strip()
        seen.append(kw)
        if kw == HIT_KW:
            content = [{'rdNm': ROAD + ' ', 'zipCl': ZIP, 'lndnSnTrim': '경기도 여주시 홍문동 272-2 '}]
        elif kw.startswith('경기도 고양시 일산서구 중앙로 1568 하성프라자'):
            content = [{'rdNm': '경기도 고양시 일산서구 중앙로 1568 하성프라자 ', 'zipCl': '10381',
                        'lndnSnTrim': '경기도 고양시 일산서구 장항동 755 '}]
        else:
            content = []
        route.fulfill(status=200, content_type='application/json',
                      body=json.dumps({'results': {'content': content}}, ensure_ascii=False))

    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 1280, 'height': 1000})
        pg = ctx.new_page()
        def on_console(m):
            txt = m.text or ''
            if m.type != 'error':
                return
            # 로컬 검증에서는 Firebase 권한 403 이 정상이고, 행안부는 route 로 가로챈다
            if 'juso' in txt or '403' in txt or 'Failed to load resource' in txt:
                return
            errs.append(txt)
        pg.on('console', on_console)
        pg.route('**/*juso.go.kr*/**', mock_juso)
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        pg.keyboard.type('1515', delay=45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_timeout(2000)

        print('\n[1] 등록 — 올린 글은 그대로, 주소는 행안부로 확인')
        for fb, txt, old in ((T1, T1_TEXT, '272-24'), (T2, T2_TEXT, '272-22')):
            before = len(seen)
            pg.fill('#addFb', fb)
            pg.fill('#addRaw', txt)
            pg.click('#addBtn')
            pg.wait_for_timeout(5000)
            c = card(pg, fb)
            if not c:
                bad('%s 카드가 보드에 없다' % fb)
            made.append(c['id'])
            tries = seen[before:]
            print('     %s 검색어: %s' % (fb, tries))
            if not tries or old not in tries[0]:
                bad('%s 첫 검색어가 원문(%s)이 아니다: %s' % (fb, old, tries))
            if HIT_KW not in tries:
                bad('%s 지번 끝자리 후보(%s)로 다시 찾지 않았다: %s' % (fb, HIT_KW, tries))
            if tries.index(HIT_KW) < 1:
                bad('%s 후보가 원문보다 먼저 나갔다: %s' % (fb, tries))
            ok('%s — 원문(%s) 먼저 → 실패 뒤 %s 로 찾음' % (fb, old, HIT_KW))

            if ROAD not in c['addr']:
                bad('%s 카드 주소가 도로명으로 안 바뀌었다: %r' % (fb, c['addr']))
            if ZIP not in c['zip']:
                bad('%s 카드 우편번호가 없다: %r' % (fb, c['zip']))
            if '층수' not in c['stat']:
                bad('%s 카드에 층수 배지가 없다: %r' % (fb, c['stat']))
            ok('%s → %s · %s · %s' % (fb, c['addr'], c['zip'], c['stat'].split(' | ')[-1]))
        pg.screenshot(path=os.path.join(SHOTS, 'floor_addr_card.png'), full_page=True)

        print('\n[2] 🔍 행안부에서 찾기 — 복사하는 검색어')
        copied = pg.evaluate("""() => {
            window.__copied = null;
            navigator.clipboard.writeText = function(v){ window.__copied = v; return Promise.resolve(); };
            window.open = function(){};
            return true;
        }""")
        pg.evaluate("""(fb) => {
            const cards = Array.from(document.querySelectorAll('#addrCard .bcard'));
            const c = cards.find(x => (x.querySelector('.bcfb b') || {}).textContent === fb);
            c.querySelector('.bcjuso .btn').click();
        }""", T1)
        pg.wait_for_timeout(800)
        cp = pg.evaluate('window.__copied')
        if cp != HIT_KW:
            bad('복사된 검색어가 %r (기대 %r)' % (cp, HIT_KW))
        ok('복사 검색어 = %s (원문 272-24 대신 찾을 수 있는 모습)' % cp)

        print('\n[3] 회귀 — 정상 도로명 주소는 원문 그대로 먼저 찾는다')
        before = len(seen)
        pg.fill('#addFb', T3)
        pg.fill('#addRaw', T3_TEXT)
        pg.click('#addBtn')
        pg.wait_for_timeout(5000)
        c3 = card(pg, T3)
        made.append(c3['id'])
        t3 = seen[before:]
        print('     검색어:', t3)
        if not t3 or not t3[0].startswith('경기도 고양시 일산서구 중앙로 1568 하성프라자'):
            bad('정상 주소의 첫 검색어가 원문이 아니다: %s' % t3)
        c3 = card(pg, T3)
        if '중앙로 1568' not in c3['addr'] or '10381' not in c3['zip']:
            bad('정상 주소 변환이 안 됐다: %r' % c3)
        if '층수' in c3['stat']:
            bad('정상 주소에 층수 배지가 붙었다(오탐): %r' % c3['stat'])
        ok('정상 주소 — 원문 그대로 1번에 찾고 배지 없음 (%s · %s)' % (c3['addr'], c3['zip']))

        print('\n[4] 정리')
        pg.evaluate("""(ids) => {
            ids.forEach(id => { try { localStorage.removeItem('fbcs_item_' + id); } catch (e) {} });
            const nk = 'fbcs_new_ids';
            let arr = [];
            try { arr = JSON.parse(localStorage.getItem(nk) || '[]'); } catch (e) {}
            localStorage.setItem(nk, JSON.stringify(arr.filter(x => ids.indexOf(x) < 0)));
        }""", made)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_timeout(2000)
        left = pg.evaluate("""(ids) => ids.filter(id => document.querySelector('.bcard[data-id="' + id + '"]')).length""", made)
        if left:
            bad('테스트 고객이 남아 있다 (%d)' % left)
        ok('테스트 고객 %d명 정리 (로컬 기기에만 저장)' % len(made))

        if errs:
            print('  ⚠️ 콘솔 오류:', errs[:4])
        else:
            ok('콘솔 오류 0건')

    print('\n검사 %d개 통과' % T)


if __name__ == '__main__':
    main()
