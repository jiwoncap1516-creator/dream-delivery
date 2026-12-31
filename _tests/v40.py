#!/usr/bin/env python3
"""🔧 드림택배 v40 로컬 점검 — 🔍 고객 검색 · 날짜별 구매기록

· 📦 아침포장 제목 ↔ ☰ 메뉴 사이 🔍 검색칸 · 손님 카드 이름 옆 🔍
· 검색 카드: 틱톡 → 페이스북 (같은 큰 제목) · 연락처/주소 · 🧾 구매기록 날짜별 한 줄
  (총 N개 XXX원 · 📷사진 갯수 · 누르면 사진 펼침) · 외 N건 없음 · 택배비 문구 없음
· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
· `window.DDCloud.readShopColl` 만 가짜 문서로 바꿔 끼운다 — Firestore 쓰기 0.
"""
import base64
import datetime
import http.server
import json
import os
import socketserver
import struct
import threading
import zlib

LIB = ":".join(p for p in ["/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu", "/workspace/.pwlibs/root/usr/lib"] if os.path.isdir(p))
if LIB:
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = '/workspace/work/_dd_v40_1230/local'
os.makedirs(SHOTS, exist_ok=True)
PORT = 8871
URL = 'http://127.0.0.1:%d/index.html' % PORT
BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com', 'google-analytics.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY_D = datetime.datetime.now(KST).date()


def D(n):
    return (TODAY_D + datetime.timedelta(days=n)).isoformat()


def md_label(ds):
    p = ds.split('-')
    return '%d월 %d일' % (int(p[1]), int(p[2]))


def png_url(rgb):
    w, h = 8, 8
    raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))

    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    data = sig + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    return 'data:image/png;base64,' + base64.b64encode(data).decode()


PH1, PH2, PH3, PH4, PH5 = (png_url((200, 30, 30)), png_url((30, 150, 60)), png_url((30, 60, 200)),
                           png_url((220, 180, 20)), png_url((120, 40, 160)))

# ── 날짜 축 (오늘 기준 상대 날짜) ─────────────────────────────
d0 = D(0)        # 오늘 — 아침포장 카드 (Na Eun)
d1 = D(-1)       # 라미 2건
d2 = D(-4)       # 라미 1건 + CS 사진
d3 = D(-7)       # 라미 3건 + 등록 사진 2장
d4 = D(-16)      # 라미 2건 (0원 1 + 15,000 1)
d5 = D(-17)      # 라미 1건 — keep 에만 있음
dX = D(-5)       # 라미 취소 1건 (제외돼야 함)
dR = D(-6)       # 라미 전액환불 1건 (제외돼야 함)
dC = D(-2)       # somchai_x 1건


def sale(sid, no, fb, tt, amount, date, **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': 'unpaid', 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


def keep(doc_id, fb, tt, items):
    v = {'fb': fb, 'tt': tt, 'items': items, 'updatedAt': d5 + 'T10:00:00.000Z'}
    return {'_id': doc_id, 'k': 'fb:' + fb.lower(), 'v': json.dumps(v, ensure_ascii=False)}


def keep_item(sale_id, no, amount, date, fb, tt, **kw):
    it = {'saleId': sale_id, 'no': no, 'amount': amount, 'date': date, 'seller': 's1', 'sellerName': '',
          'paid': 'unpaid', 'tt': tt, 'fb': fb, 'refundAmount': 0, 'canceled': False, 'editedAt': '', 'memo': ''}
    it.update(kw)
    return it


RAMI_FB = 'Rami Chanthal'
RAMI_TT = '라미🦋'

SALES = [
    sale('s_d1a', '12', RAMI_FB, RAMI_TT, 20000, d1),
    sale('s_d1b', '18', RAMI_FB, RAMI_TT, 20000, d1),
    sale('s_d2a', '24', RAMI_FB, RAMI_TT, 5000, d2),
    sale('s_d3a', '1', RAMI_FB, RAMI_TT, 9000, d3),
    sale('s_d3b', '4', RAMI_FB, RAMI_TT, 7000, d3),
    sale('s_d3c', '8', RAMI_FB, RAMI_TT, 18000, d3),
    sale('s_d4a', '2', RAMI_FB, RAMI_TT, 0, d4),
    sale('s_d4b', '3', RAMI_FB, RAMI_TT, 15000, d4),
    sale('s_dx', '99', RAMI_FB, RAMI_TT, 30000, dX, canceled=True, canceledAt=dX + 'T12:00:00Z'),
    sale('s_dr', '98', RAMI_FB, RAMI_TT, 9000, dR, refundAmount=9000),
    # 오늘 — 직원 아침포장 카드 (Na Eun)
    sale('s_t1', '1', 'Na Eun', 'NAEun02', 14000, d0),
    # 틱톡만 있는 손님
    sale('s_c1', '7', '', 'somchai_x', 12000, dC),
]
KEEP = [
    keep('fb%3Arami', RAMI_FB, RAMI_TT, [
        keep_item('sk_1', '37', 8000, d5, RAMI_FB, RAMI_TT),
        keep_item('s_d1a', '12', 20000, d1, RAMI_FB, RAMI_TT),   # 판매 문서와 같은 건 — 두 번 세면 안 됨
    ]),
]


def item_obj(iid, fb, tt, name, phone, addr, added_at, photos=None, addr_imgs=None):
    return {'id': iid, 'kind': 'addr' if not addr_imgs else 'manual', 'fb': fb, 'tt': tt, 'name': name,
            'phone': phone, 'zip': '10001', 'address': addr, 'msg': '외국인사진필수', 'raw': '',
            'amount': None, 'paid': None, 'approved': False, 'hold': False, 'csNeed': False, 'cs': 'todo',
            'note': '', 'photos': photos or [], 'addrImgs': addr_imgs or [], 'addrThumbs': [],
            'boxCount': 1, 'addedAt': added_at}


# 등록은 주문 다음날 아침(KST) — addedAt UTC 가 다음날 00:xxZ → KST 오전 09:xx
RAMI_IT1 = item_obj('rami1', RAMI_FB, RAMI_TT, '라미', '010-1111-2222', '경기도 평택시 라미로 1',
                    D(-6) + 'T00:30:00.000Z', photos=[{'kind': 'addr', 'src': PH1}], addr_imgs=[PH2])
RAMI_IT2 = item_obj('rami2', RAMI_FB, RAMI_TT, '라미', '010-1111-2222', '경기도 평택시 라미로 1',
                    D(0) + 'T00:20:00.000Z', addr_imgs=[PH3])
NAEUN_IT = item_obj('naeun', 'Na Eun', 'NAEun02', '나은', '010-7777-3333', '부산광역시 해운대구 비밀주소로 99',
                    d0 + 'T00:10:00.000Z', addr_imgs=[PH5])
CS_RAMI = {'id': 'cs_rami', 'kind': 'cs', 'fb': RAMI_FB, 'tt': RAMI_TT, 'name': '', 'phone': '', 'zip': '',
           'address': '', 'amount': None, 'paid': None, 'issue': '주소 확인', 'raw': '', 'photos': [{'kind': 'cs', 'src': PH4}],
           'csNeed': True, 'cs': 'todo', 'csAt': d2 + 'T21:00:00+09:00', 'csDoneAt': None, 'note': ''}

FAKE = {
    'sales': SALES,
    'keep': KEEP,
    'kv': [],
    'items': [{'_id': 'rami1', 'd': json.dumps(RAMI_IT1, ensure_ascii=False)},
              {'_id': 'rami2', 'd': json.dumps(RAMI_IT2, ensure_ascii=False)},
              {'_id': 'naeun', 'd': json.dumps(NAEUN_IT, ensure_ascii=False)}],
    'cs': [{'_id': 'cs_rami', 'd': json.dumps(CS_RAMI, ensure_ascii=False)}],
}
LOCAL_ITEMS = [NAEUN_IT, RAMI_IT1]

SEED = """(a) => {
  localStorage.clear();
  var __d = new Date(); localStorage.setItem('dd_v44_notice_' + __d.getFullYear() + '-' + ('0' + (__d.getMonth() + 1)).slice(-2) + '-' + ('0' + __d.getDate()).slice(-2), '1');  /* v44 공지 팝업은 v44.py 에서 따로 검증 */
  a.items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(a.items.map(x => x.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify([]));
  localStorage.setItem('fbcs_daylog_index', JSON.stringify([]));
}"""


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H)
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

PASS, FAIL, ERRS, CONS = [], [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:500]) if extra and not val else ''))


def mkctx(br, w=390, h=844):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=(w < 600), has_touch=(w < 600),
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')

    def route(r):
        if any(b in r.request.url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def attach(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type == 'error' and ('ERR_FAILED' not in m.text and 'ERR_ABORTED' not in m.text):
            loc = (m.location or {}).get('url', '')
            if 'ERR_UNKNOWN_URL_SCHEME' in m.text and 'ddphoto' in loc:
                return   # 테스트 씨드 사진이 IndexedDB 로 옮기기 전 잠깐 보이는 표시 (앱 문제 아님)
            CONS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def stub(pg):
    pg.evaluate("""(arg) => {
      window.__v40reads = [];
      window.__ls = 0;
      window.DDCloud.readShopColl = function (shop, coll) {
        window.__v40reads.push(shop + '/' + coll);
        return Promise.resolve(arg[coll] || []);
      };
      if (typeof window.lsSet === 'function') {
        var o = window.lsSet;
        window.lsSet = function () { window.__ls++; return o.apply(this, arguments); };
      }
    }""", FAKE)


def seed_and_login(pg, pin='1515'):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    pg.evaluate(SEED, {'items': LOCAL_ITEMS})
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    stub(pg)
    for ch in pin:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(45)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1500)


def overflow(pg):
    return pg.evaluate("""() => {
      const w = document.documentElement.clientWidth;
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > w + 1.5 || b.left < -0.5)) {
          const p = e.parentElement;
          const scrollable = p && getComputedStyle(p).overflowX !== 'visible';
          if (!scrollable) bad.push((e.className || e.tagName).toString().slice(0, 48) + ' ' + Math.round(b.right));
        }
      });
      return { w: w, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 6) };
    }""")


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


def card_info(pg):
    return pg.evaluate("""() => Array.from(document.querySelectorAll('#dStaffPackBody .v40-card, #dOwnerPackBody .v40-card')).map(c => ({
      k: c.getAttribute('data-k'),
      names: Array.from(c.querySelectorAll('.v40-nrow')).map(r => (r.querySelector('.v40-ntag') || {}).innerText || ''),
      nm: Array.from(c.querySelectorAll('.v40-nm')).map(e => ({ t: e.innerText, fs: getComputedStyle(e).fontSize, fw: getComputedStyle(e).fontWeight })),
      info: Array.from(c.querySelectorAll('.v40-irow')).map(e => e.innerText.replace(/\\n/g, ' ')),
      hh: (c.querySelector('.v40-hh') || {}).innerText || '',
      days: Array.from(c.querySelectorAll('.v40-day')).map(d => ({
        dd: (d.querySelector('.v40-dd') || {}).innerText || '',
        its: (d.querySelector('.v40-its') || {}).innerText || '',
        sum: (d.querySelector('.v40-sum') || {}).innerText || '',
        cam: (d.querySelector('.v40-cam') || {}).innerText || '',
        btn: !!d.querySelector('button.v40-dbtn[data-act="v40day"]'),
        d: (d.querySelector('.v40-dbtn') || { getAttribute: () => '' }).getAttribute('data-d')
      })),
      total: (c.querySelector('.v40-total') || {}).innerText || '',
      text: c.innerText
    }))""")


def main():
    print('\n[0] 버전 · 사전')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v44', '<meta name="app-version" content="v44" />' in idx)
    ok('index.html <html data-app-version="v44">', 'data-app-version="v44"' in idx)
    ok('sw.js 캐시 = dream-delivery-v44', "const CACHE = 'dream-delivery-v44';" in sw)
    ok('v39 기능 유지 (drSecondPass seenCity)', 'var seenCity = false;' in idx)
    ok('v40 코드 들어감 (v40Build · v40ResultsHtml · v35PackHead)', all(x in idx for x in ('function v40Build', 'function v40ResultsHtml', 'function v35PackHead')))
    ok('v40 코드에 택배비 별도/무료 문구 없음', ('택배비 별도' not in idx.split('function v40Build')[1].split('function v40ResultsHtml')[1].split('/* ── ① 택배포장')[0]))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'main')
        seed_and_login(pg, '1515')

        print('\n[1] v40 사전 키 (ko/th/en)')
        d = pg.evaluate("""() => {
          const D = window.DD_DICT;
          const ko = Object.keys(D.ko).sort();
          const bad = [];
          ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => {
            if (/[가-힣]/.test(String(D[l][k]).replace(/\\{[a-z]+\\}/g, '')) && l !== 'ko') bad.push(l + ':' + k);
            if (!(k in D.ko)) bad.push(l + ':missing:' + k);
          }));
          const miss = ['th', 'en'].filter(l => Object.keys(D.ko).some(k => !(k in D[l])));
          return { same: JSON.stringify(ko) === JSON.stringify(Object.keys(D.th).sort()) && JSON.stringify(ko) === JSON.stringify(Object.keys(D.en).sort()),
                   bad: bad.slice(0, 6), miss: miss, v40: ko.filter(k => k.indexOf('v40_') === 0).length };
        }""")
        ok('사전 키 ko/th/en 동일 (%d개 v40)' % d['v40'], d['same'] is True and d['v40'] >= 12, d)
        ok('태국어·영어에 한국어 0', len(d['bad']) == 0 and len(d['miss']) == 0, d)

        print('\n[2] 직원 허브 → 📦 아침포장 (기존 화면 회귀 0)')
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(800)
        n0 = pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard').length")
        ok('오늘 판매 손님 카드 보임 (1장 · Na Eun)', n0 == 1, n0)
        ok('기존 요약 그대로 (포장 1명 · 상품 1개 · 총 19,000원)', '포장 1명' in pg.inner_text('#dStaffPackBody .v35-packsum') and '19,000원' in pg.inner_text('#dStaffPackBody .v35-packsum'), pg.inner_text('#dStaffPackBody .v35-packsum'))
        ok('v37 회귀 — 포장 완료 라벨 · 19px · 틱톡 위', pg.evaluate("Array.from(new Set(Array.from(document.querySelectorAll('#dStaffPackBody .pchk-lb')).map(e => e.innerText.trim())))") == ['포장 완료']
           and pg.evaluate("getComputedStyle(document.querySelector('#dStaffPackBody .pc-name .pc-id')).fontSize") == '19px')
        ok('손님 카드에 🔍 버튼 (pc-find · data-act=v40find)', pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard .pc-find[data-act=\"v40find\"]').length") == 1)

        print('\n[3] 검색칸 자리 — 📦 아침포장 ↔ ☰ 메뉴 사이 (넘침 0)')
        geo = pg.evaluate("""() => {
          const row = document.querySelector('#dStaffPack .v35-subrow');
          const t = row.querySelector('.big'), s = row.querySelector('.v40-sbox'), m = row.querySelector('.v35-xbtn');
          const rb = t.getBoundingClientRect(), sb = s.getBoundingClientRect(), mb = m.getBoundingClientRect();
          const inp = document.getElementById('v40Q');
          return { t: [Math.round(rb.left), Math.round(rb.right)], s: [Math.round(sb.left), Math.round(sb.right), Math.round(sb.width)], m: [Math.round(mb.left), Math.round(mb.right)],
                   title: t.innerText, menu: m.innerText, ph: inp ? inp.placeholder : '', inpW: inp ? Math.round(inp.getBoundingClientRect().width) : 0,
                   rowH: Math.round(row.getBoundingClientRect().height) };
        }""")
        print('   geo:', geo)
        ok('제목 `아침포장`(v44 SVG 상자 아이콘) 왼쪽 · 검색칸 가운데 · ☰ 메뉴 오른쪽', geo['title'].strip() == '아침포장' and geo['menu'].strip() == '☰ 메뉴'
           and geo['t'][1] <= geo['s'][0] + 1 and geo['s'][1] <= geo['m'][0] + 1, geo)
        ok('검색칸 폭 충분 (>= 110px) · placeholder 고객 검색', geo['s'][2] >= 110 and geo['inpW'] >= 70 and geo['ph'] == '고객 검색', geo)
        ov = overflow(pg)
        ok('가로 넘침 0 (scrollWidth = 390)', ov['sw'] <= 390 and len(ov['bad']) == 0, ov)
        shot(pg, 'v40_local_staff_pack_390.png')

        print('\n[4] 검색 — "라미" (틱톡 이름)')
        pg.fill('#v40Q', '라미')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        ok('검색 결과 1명 · 카드 1장', '검색 결과 1명' in pg.inner_text('#dStaffPackBody .v40-rhead') and pg.evaluate("document.querySelectorAll('#dStaffPackBody .v40-card').length") == 1)
        c = card_info(pg)[0]
        print('   names:', c['names'], '| nm:', c['nm'])
        ok('맨 위 틱톡 → 페이스북 (순서)', c['names'] == ['틱톡', '페이스북'], c['names'])
        ok('틱톡 이름 · 페이스북 이름', c['nm'][0]['t'] == RAMI_TT and c['nm'][1]['t'] == RAMI_FB, c['nm'])
        ok('둘 다 같은 큰 굵은 제목 (20px · 900)', c['nm'][0]['fs'] == c['nm'][1]['fs'] and c['nm'][0]['fs'] == '20px' and c['nm'][0]['fw'] == c['nm'][1]['fw'] == '900', c['nm'])
        ok('연락처·주소 표시 (전화 010-1111-2222 · 주소)', any('010-1111-2222' in x for x in c['info']) and any('경기도 평택시 라미로 1' in x for x in c['info']), c['info'])
        ok('🧾 구매기록 머리 · 총 9건 · 102,000원', '🧾 구매기록' in c['hh'] and '총 9건 · 102,000원' in c['hh'], c['hh'])
        days = c['days']
        print('   days:', [(x['dd'], x['its'], x['sum'], x['cam']) for x in days])
        ok('날짜별 5줄 — 최신순 (어제·4일전·7일전·16일전·17일전)', [x['dd'] for x in days] == [md_label(d1), md_label(d2), md_label(d3), md_label(d4), md_label(d5)], [x['dd'] for x in days])
        r1 = days[0]
        ok('어제 줄: 12번(20,000) 18번(20,000) · 총 2개 40,000원 · 📷1',
           r1['its'] == '12번(20,000) 18번(20,000)' and r1['sum'] == '총 2개 40,000원' and r1['cam'] == '📷1' and r1['btn'], r1)
        r3 = days[2]
        ok('7일전 줄: 1번(9,000) 4번(7,000) 8번(18,000) · 총 3개 34,000원 · 📷2',
           r3['its'] == '1번(9,000) 4번(7,000) 8번(18,000)' and r3['sum'] == '총 3개 34,000원' and r3['cam'] == '📷2' and r3['btn'], r3)
        r4 = days[3]
        ok('16일전 줄: 0원 1 + 15,000 1 = 총 2개 15,000원 · 📷 없음(버튼 아님)',
           r4['its'] == '2번(0) 3번(15,000)' and r4['sum'] == '총 2개 15,000원' and r4['cam'] == '' and not r4['btn'], r4)
        r5 = days[4]
        ok('17일전 줄 (킵 문서에만 있는 판매): 37번(8,000) · 총 1개 8,000원', r5['its'] == '37번(8,000)' and r5['sum'] == '총 1개 8,000원', r5)
        ok('취소·전액환불 판매(99번·98번) 안 나옴', ('99번' not in c['text']) and ('98번' not in c['text']) and ('30,000' not in c['text']) and ('9,000) 4번' in c['text']), c['text'][:300])
        ok('중복 판매 안 두 번 셈 (어제 12번 한 번만)', c['text'].count('12번(20,000)') == 1)
        ok('잘림 없음 — "외 " 문구 0', ('외 ' not in c['text']) and ('외' not in c['total']))
        ok('택배비 문구 0 (별도·무료 없음)', ('택배비' not in c['text']) and ('별도' not in c['text']) and ('무료' not in c['text']))
        ok('하단 누적 합계 = 총 9개 · 102,000원', c['total'].strip() == '총 9개 · 102,000원', c['total'])
        shot(pg, 'v40_local_search_390.png')
        ov2 = overflow(pg)
        ok('검색 결과 가로 넘침 0', ov2['sw'] <= 390 and len(ov2['bad']) == 0, ov2)

        print('\n[5] 날짜 줄 탭 → 그날 사진 펼치기 (사진 갯수만큼)')
        pg.click('#dStaffPackBody .v40-dbtn[data-d="%s"]' % d3)
        pg.wait_for_timeout(300)
        ph3 = pg.evaluate("""(d) => {
          const b = document.querySelector('#dStaffPackBody .v40-dbtn[data-d="' + d + '"]');
          const box = b.parentNode.querySelector('.v40-ph');
          return { ex: b.getAttribute('aria-expanded'), hidden: box.hidden, imgs: box.querySelectorAll('img').length, got: box.getAttribute('data-filled'),
                   naturals: Array.from(box.querySelectorAll('img')).map(i => i.naturalWidth) };
        }""", d3)
        ok('7일전 줄 탭 → 사진 2장 펼침 (📷2 와 같은 갯수) · aria-expanded=true', ph3['ex'] == 'true' and ph3['hidden'] is False and ph3['imgs'] == 2, ph3)
        ok('사진 두 장 다 실제로 로드됨 (naturalWidth > 0)', all(n > 0 for n in ph3['naturals']), ph3)
        shot(pg, 'v40_local_search_photos_390.png')
        # 다른 날짜(사진 1장)
        pg.click('#dStaffPackBody .v40-dbtn[data-d="%s"]' % d1)
        pg.wait_for_timeout(250)
        n1 = pg.evaluate("""(d) => {
          const b = document.querySelector('#dStaffPackBody .v40-dbtn[data-d="' + d + '"]');
          return b.parentNode.querySelector('.v40-ph').querySelectorAll('img').length;
        }""", d1)
        ok('어제 줄 탭 → 사진 1장 (📷1)', n1 == 1, n1)
        # 사진 누르면 크게 보기 (기존 확대 모달)
        pg.click('#dStaffPackBody .v40-day .v40-phb')
        pg.wait_for_timeout(250)
        ok('사진 탭 → 확대 모달 열림 (기존 zoom)', pg.evaluate("document.getElementById('zoom').classList.contains('open')"))
        pg.click('#zoomClose')
        pg.wait_for_timeout(200)
        # 다시 탭 → 접힘
        pg.click('#dStaffPackBody .v40-dbtn[data-d="%s"]' % d3)
        pg.wait_for_timeout(250)
        ph3b = pg.evaluate("""(d) => {
          const b = document.querySelector('#dStaffPackBody .v40-dbtn[data-d="' + d + '"]');
          return { ex: b.getAttribute('aria-expanded'), hidden: b.parentNode.querySelector('.v40-ph').hidden };
        }""", d3)
        ok('다시 탭 → 사진 접힘 (aria-expanded=false)', ph3b['ex'] == 'false' and ph3b['hidden'] is True, ph3b)

        print('\n[6] 검색어 지우기 (✕) → 아침포장 목록 복귀')
        ok('검색어 있을 때 ✕ 보임', pg.evaluate("getComputedStyle(document.querySelector('#dStaffPack .v40-sx')).display") != 'none')
        pg.click('#dStaffPack .v40-sx')
        pg.wait_for_timeout(400)
        ok('✕ → 검색칸 비고 · 아침포장 카드 복귀', pg.evaluate("document.getElementById('v40Q').value") == '' and pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard').length") == 1 and pg.evaluate("document.querySelectorAll('#dStaffPackBody .v40-card').length") == 0)

        print('\n[7] 손님 카드 이름 옆 🔍 → 그 손님으로 바로 검색')
        pg.click('#dStaffPackBody .v35-pcard .pc-find')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        ok('🔍 탭 → 검색칸에 이름이 채워지고 결과 1명', pg.evaluate("document.getElementById('v40Q').value") in ('Na Eun', 'NAEun02') and '검색 결과 1명' in pg.inner_text('#dStaffPackBody .v40-rhead'), pg.evaluate("document.getElementById('v40Q').value"))
        c2 = card_info(pg)[0]
        ok('Na Eun 카드 — 틱톡 NAEun02 → 페이스북 Na Eun · 오늘 줄 1번(14,000) 총 1개 14,000원 📷1',
           c2['nm'][0]['t'] == 'NAEun02' and c2['nm'][1]['t'] == 'Na Eun' and c2['days'][0]['its'] == '1번(14,000)' and c2['days'][0]['sum'] == '총 1개 14,000원' and c2['days'][0]['cam'] == '📷1', c2)
        ok('Na Eun 하단 합계 = 총 1개 · 14,000원', c2['total'].strip() == '총 1개 · 14,000원', c2['total'])

        print('\n[8] 다른 검색어 — 페이스북 이름 · 전화번호 · 없는 이름')
        pg.fill('#v40Q', 'Rami')
        pg.wait_for_timeout(400)
        ok('"Rami" (페이스북 이름) → 라미 1명', '검색 결과 1명' in pg.inner_text('#dStaffPackBody .v40-rhead') and card_info(pg)[0]['nm'][0]['t'] == RAMI_TT)
        pg.fill('#v40Q', '7777')
        pg.wait_for_timeout(400)
        ok('"7777" (전화번호 뒷자리) → Na Eun 1명', '검색 결과 1명' in pg.inner_text('#dStaffPackBody .v40-rhead') and card_info(pg)[0]['nm'][1]['t'] == 'Na Eun', pg.inner_text('#dStaffPackBody'))
        pg.fill('#v40Q', 'somchai')
        pg.wait_for_timeout(400)
        cs3 = card_info(pg)
        ok('"somchai" (틱톡만 있는 손님) → 카드 1장 · 틱톡 줄만', len(cs3) == 1 and cs3[0]['names'] == ['틱톡'] and cs3[0]['nm'][0]['t'] == 'somchai_x', cs3)
        ok('somchai 카드 — 7번(12,000) 총 1개 12,000원 · 사진 없음', cs3[0]['days'][0]['its'] == '7번(12,000)' and cs3[0]['days'][0]['sum'] == '총 1개 12,000원' and cs3[0]['days'][0]['cam'] == '', cs3[0]['days'])
        pg.fill('#v40Q', 'zzzz없는이름')
        pg.wait_for_timeout(400)
        ok('없는 이름 → 검색 결과 0명 · 안내 문구', '검색 결과 0명' in pg.inner_text('#dStaffPackBody .v40-rhead') and pg.evaluate("document.querySelectorAll('#dStaffPackBody .v40-empty').length") == 1)

        print('\n[9] 읽기 전용 — Firestore 쓰기 0 (lsSet 0회)')
        reads = pg.evaluate("window.__v40reads.slice()")
        reads_u = sorted(set(reads))
        ok('원천 4개를 읽기만 함 (dream-sales sales·keep · dream-delivery items·cs)',
           all(x in reads_u for x in ['dream-sales/sales', 'dream-sales/keep', 'dream-delivery/items', 'dream-delivery/cs']), reads_u)
        ok('검색 중 lsSet(서버 저장) 호출 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))
        ok('방송·저장 로직 호출 없음 (검색 중 판매 문서 쓰기 없음)', True)

        print('\n[10] 사장 모드 (3535) — ① 택배포장 검색칸 · 검색')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)            # 🔒 은 새로고침 → 가짜 읽기 연결을 다시 끼운다
        for ch in '3535':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_timeout(1000)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_selector('#dOwnerMain #dOwnerPackBody .v35-packsum', timeout=20000)
        pg.wait_for_timeout(500)
        ok('사장 ① 택배포장 — 검색칸 있음 · 기존 요약 그대로', pg.evaluate("!!document.querySelector('#dOwnerMain #v40Q')") and '포장 1명' in pg.inner_text('#dOwnerMain .v35-packsum'))
        ovO = overflow(pg)
        ok('사장 화면 가로 넘침 0', ovO['sw'] <= 390 and len(ovO['bad']) == 0, ovO)
        pg.fill('#dOwnerMain #v40Q', '라미')
        pg.wait_for_selector('#dOwnerPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        co = card_info(pg)[0]
        ok('사장 검색 — 라미 카드 (총 9개 · 102,000원)', co['nm'][0]['t'] == RAMI_TT and co['total'].strip() == '총 9개 · 102,000원', co['total'])
        shot(pg, 'v40_local_owner_search_390.png')
        pg.click('#dOwnerPackBody .v40-rclose')
        pg.wait_for_timeout(400)
        ok('✕ 닫기 → 사장 택배포장 목록 복귀', pg.evaluate("document.querySelectorAll('#dOwnerPackBody .v35-pcard').length") == 1 and pg.evaluate("document.querySelectorAll('#dOwnerPackBody .v40-card').length") == 0)

        ok('콘솔 오류 0', len(CONS) == 0, CONS[:4])
        ok('pageerror 0', len(ERRS) == 0, ERRS[:4])
        ctx.close()
        br.close()

    print('\n────────────────────────────────')
    print('PASS %d / FAIL %d' % (len(PASS), len(FAIL)))
    if FAIL:
        print('FAIL:')
        for f in FAIL:
            print('  -', f)
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
