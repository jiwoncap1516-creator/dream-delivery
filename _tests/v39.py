#!/usr/bin/env python3
"""🔧 드림택배 v39 로컬 점검 — 주소 2차 검수 오타 보정 오보정 수정 (DS-016 윤아)

· 원인: _src/role.js drSecondPass (1) 시·군·구 오타 보정이
  - 시·도 이름 `서울시`(DR_CITIES 에 없음)를 `서산시`로 1글자 오타 보정 → 시·도 보완으로 `충청남도`까지 붙음
    (`서울시 금천구 독산동 152-10` → `충청남도 서산시 금천구 독산동 152-10`)
  - 시 이름 뒤 하위 구 이름(`수원시 영통구`·`청주시 흥덕구`·`청원구`·`안산시 단원구`)을
    다른 지역 구(`영도구`·`대덕구`·`노원구`)로 바꿈
· 수정: 시·도 이름(DR_PROV_WORDS)은 오타 후보에서 제외 + 앞에 이미 시·군·구 이름이 나온 뒤 토큰은 건드리지 않음
· 확인: 실제 운영 카드 원문 8건(윤아 포함)이 그대로 유지 · 기존 오타 보정(`순전시`→`순천시`)·시·도 보완은 그대로.
· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
"""
import http.server
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8819
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com')


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H)
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:400]) if extra and not val else ''))


def grab(src, a, b):
    i = src.find(a)
    j = src.find(b, i)
    assert i >= 0 and j > i, (a, b)
    return src[i:j]


RUN_JS = r"""
([tables, fn, cases]) => {
  const out = [];
  for (const c of cases) {
    const state = { address: c[0], phone: '010-0000-0000' };
    const calls = [];
    const drFind = () => ({ ...state, id: 'x', _src: 'x' });
    const all = () => [];
    const nowISO = () => 'now';
    const drSave = (id, patch) => { calls.push(patch); Object.assign(state, patch); };
    const drPhotos = () => [];
    const R = (k) => k;
    const block = tables + '\n' + fn +
      '\nreturn {drSecondPass};';
    const api = new Function('drFind','all','nowISO','drSave','drPhotos','R', block)(
      drFind, all, nowISO, drSave, drPhotos, R);
    api.drSecondPass('x', undefined);
    const ai2 = calls.length ? (calls[calls.length - 1].ai2 || null) : null;
    out.push({ after: state.address, fixed: (ai2 && ai2.fixed) || {} });
  }
  return out;
}
"""

# [원래 주소, 기대 주소]  — 실제 운영 카드(2026-12-25~26 라이브) 원문 기준
CASES = [
    # DS-016 윤아 (aiRead 원문 · 2026-12-25 00:28 자동 보정 전)
    ('서울시 금천구 독산동 152-10', '서울시 금천구 독산동 152-10'),
    # 같은 버그로 이미 바뀐 다른 운영 카드의 원래(aiRead·raw) 주소
    ('경기도 안산시 단원구 선부동 1078 주공아파트 1201 동 705 호', '경기도 안산시 단원구 선부동 1078 주공아파트 1201 동 705 호'),
    ('충북 청주시 흥덕구 풍산로33번길38-1, 3층', '충북 청주시 흥덕구 풍산로33번길38-1, 3층'),
    ('충청북도 청주시 흥덕구 오송읍 만수2길 10, 303호', '충청북도 청주시 흥덕구 오송읍 만수2길 10, 303호'),
    ('경기도 수원시 영통구 이의동 1336-1 광교엘포트아이파크 A동 A1520호', '경기도 수원시 영통구 이의동 1336-1 광교엘포트아이파크 A동 A1520호'),
    ('충청북도 청주시 청원구 내수읍 은곡4길 6, 105동 709호', '충청북도 청주시 청원구 내수읍 은곡4길 6, 105동 709호'),
    ('충북 청주시 청원구 율봉로152번길 14, 301호', '충북 청주시 청원구 율봉로152번길 14, 301호'),
    ('서울시 마포구 성산동 261-27 402호', '서울시 마포구 성산동 261-27 402호'),
    # DS-016 정정 주소 (사장 확인값)
    ('서울특별시 금천구 가산로 50 이사벨관광호텔', '서울특별시 금천구 가산로 50 이사벨관광호텔'),
    # 시·도 약어 그대로 유지
    ('부산시 해운대구 우동 1-2', '부산시 해운대구 우동 1-2'),
    ('대구시 수성구 범어동 1', '대구시 수성구 범어동 1'),
    # 기존 동작 유지 — 1글자 오타 보정(시·도 없음) + 시·도 보완
    ('순전시 상월로 387-9', '전라남도 순천시 상월로 387-9'),
    ('성남시 분당구 정자동 1', '경기도 성남시 분당구 정자동 1'),
    # 정상 주소 그대로
    ('전라남도 순천시 중앙로 112 3층', '전라남도 순천시 중앙로 112 3층'),
]


def main():
    print('\n[0] v39 버전 · 캐시')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v39', '<meta name="app-version" content="v39" />' in idx)
    ok('index.html <html data-app-version="v39">', 'data-app-version="v39"' in idx)
    ok('sw.js 캐시 = dream-delivery-v39', "const CACHE = 'dream-delivery-v39';" in sw)
    ok('v38 기능 유지 (직원 3버튼 허브 · startHub)', 'dStaffHub' in idx and 'startHub' in idx)

    tables = grab(idx, 'var DR_PROV = {};', '/* 사진이 흔들렸는가')
    fn = grab(idx, 'function drSecondPass(id, blur) {', '/* 사진 흐름까지 포함한 2차 검수')
    ok('빌드본에 v39 수정 들어감 (시·도 이름 제외 + seenCity)', 'DR_PROV_WORDS.indexOf(bare) < 0' in fn and 'var seenCity = false;' in fn)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')

        def route(r):
            if any(b in r.request.url for b in BLOCK):
                r.abort()
            else:
                r.continue_()
        ctx.route('**/*', route)
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: ERRS.append('pageerror: %s' % e))

        def oncon(m):
            if m.type == 'error' and 'ERR_FAILED' not in m.text and 'ERR_ABORTED' not in m.text:
                ERRS.append('console: %s' % m.text[:200])
        pg.on('console', oncon)
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        ok('로컬 페이지 열림 (잠금 화면) · meta app-version = v39',
           pg.evaluate("(document.querySelector('meta[name=\"app-version\"]')||{}).content||''") == 'v39')

        print('\n[1] 2차 검수 drSecondPass — 운영 원문 14건')
        res = pg.evaluate(RUN_JS, [tables, fn, [list(c) for c in CASES]])
        for i, ((src, exp), r) in enumerate(zip(CASES, res)):
            should_typo = (i == 11)   # 순전시→순천시 (기존 동작 유지) 만 오타 보정이 남는다
            ok('%s → %s' % (src[:26], exp[:26]),
               r['after'] == exp and (bool(r['fixed'].get('typo')) == should_typo),
               'after=%s fixed=%s' % (r['after'], r['fixed']))
        ok('윤아 원문은 1글자 오타 보정 안 됨', res[0]['after'] == '서울시 금천구 독산동 152-10' and res[0]['fixed'] == {}, res[0])
        ok('기존 오타 보정(순전시→순천시) + 시·도 보완 유지', res[11]['after'] == '전라남도 순천시 상월로 387-9'
           and res[11]['fixed'].get('typo') == {'a': '순전시', 'b': '순천시'}, res[11])
        ok('기존 시·도 보완 유지 (성남시 → 경기도 성남시)', res[12]['after'] == '경기도 성남시 분당구 정자동 1' and res[12]['fixed'].get('prov') == '경기도', res[12])

        ok('페이지 오류 0', len(ERRS) == 0, ERRS[:5])
        br.close()

    print('\n===== v39 로컬 결과: %d PASS · %d FAIL =====' % (len(PASS), len(FAIL)))
    if FAIL:
        print('FAILED:')
        for x in FAIL:
            print('  -', x)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
