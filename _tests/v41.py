#!/usr/bin/env python3
"""🔧 드림택배 v41 로컬 점검 — 📅 날짜줄 + 🔍 검색줄 상단 슬림 고정 · 검색 결과 최근 구매일 최신순 정렬

· (1) 직원 ① 아침포장 · 사장 ① 택배포장 화면에서 날짜줄(.dd-datebar)과 검색줄(.v40-head / .v40-orow)이
      상단에 sticky 로 묶여 고정되는지 (불투명 배경 · 얇은 경계선 · z-index 순서 · 넘침 0 · 390/320px)
· (2) 검색 결과(`검색 결과 N명` + `× 닫기`)가 상단 고정 영역에 가리지 않는지 (스크롤 깊은 상태에서 검색)
· (3) 검색 결과 정렬 — 최근 구매일 최신순 → 이름 앞부분(startsWith) → 이름순 (예: `da` 검색)
· (4) 검색 카드 최근 구매일 칩 (최근 12월 30일 / 구매기록 없음)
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
SHOTS = '/workspace/work/_dd_v41_1230/local'
os.makedirs(SHOTS, exist_ok=True)
PORT = 8872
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

d0 = D(0)        # 오늘 — 아침포장 카드 묶음 (10명)
d1 = D(-1)       # 어제 — `da` 검색 정렬 검증용 손님들 · 라미
d3 = D(-3)       # 라미 1건
d8 = D(-8)       # Da Oldie (오래된 구매)
d17 = D(-17)     # 라미 keep(킵) 문서에만 있는 1건


def sale(sid, no, fb, tt, amount, date, **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': 'unpaid', 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


def keep(doc_id, fb, tt, items):
    v = {'fb': fb, 'tt': tt, 'items': items, 'updatedAt': d17 + 'T10:00:00.000Z'}
    return {'_id': doc_id, 'k': 'fb:' + fb.lower(), 'v': json.dumps(v, ensure_ascii=False)}


def keep_item(sale_id, no, amount, date, fb, tt, **kw):
    it = {'saleId': sale_id, 'no': no, 'amount': amount, 'date': date, 'seller': 's1', 'sellerName': '',
          'paid': 'unpaid', 'tt': tt, 'fb': fb, 'refundAmount': 0, 'canceled': False, 'editedAt': '', 'memo': ''}
    it.update(kw)
    return it


RAMI_FB = 'Rami Chanthal'
RAMI_TT = '라미🦋'

# 오늘 — 아침포장 카드 10장 (스크롤이 길어야 고정이 보인다). 이름에 `da` 가 없어야 한다.
TODAY_CUSTOMERS = [
    ('Adam Vanda', 'wanderer', 25000), ('Na Eun', 'NAEun02', 14000),
    ('Sunan P.', 'sunny01', 12000), ('Ploy K.', 'ployk', 9000),
    ('Kanya M.', 'kanya_m', 15000), ('Mint S.', 'mint_s', 21000),
    ('Bam C.', 'bamc', 8000), ('Fon T.', 'font', 17000),
    ('Ice N.', 'icen', 11000), ('Nam J.', 'namj', 13000),
]
SALES = [sale('s_t%d' % i, str(i + 1), fb, tt, amt, d0) for i, (fb, tt, amt) in enumerate(TODAY_CUSTOMERS)]
# 어제 — `da` 검색 정렬 손님들 (같은 날짜 안에서 이름 앞부분 일치 우선 · 이름순)
SALES += [
    sale('s_y_daisy', '11', 'Daisy Bloom', '', 30000, d1),          # prefix (Daisy)
    sale('s_y_dana', '12', 'Dana Li', '', 20000, d1),               # prefix (Dana)
    sale('s_y_noda', '13', 'Noda Chan', 'noda88', 15000, d1),       # contains only
    sale('s_y_mali', '14', 'Mali S.', 'dada_shop', 18000, d1),      # prefix via TikTok
    sale('s_y_r1', '18', RAMI_FB, RAMI_TT, 20000, d1),
    sale('s_y_r2', '20', RAMI_FB, RAMI_TT, 20000, d1),
    sale('s_y_r3', '24', RAMI_FB, RAMI_TT, 5000, d1),
    # 제외돼야 하는 손님 (취소 · 전액환불) — 이름에 `da` 가 있어도 나오면 안 된다
    sale('s_x', '90', 'Cancelled Da', 'cda', 90000, d1, canceled=True, canceledAt=d1 + 'T12:00:00Z'),
    sale('s_r', '91', 'Refunded Da', 'rda', 90000, d1, refundAmount=90000),
    # 라미 다른 날짜
    sale('s_r_d3', '5', RAMI_FB, RAMI_TT, 5000, d3),
    # Da Oldie — 8일 전 (prefix 지만 날짜가 오래돼 아래)
    sale('s_old', '3', 'Da Oldie', '', 12000, d8),
]
KEEP = [
    keep('fb%3Arami', RAMI_FB, RAMI_TT, [
        keep_item('sk_17', '37', 8000, d17, RAMI_FB, RAMI_TT),
        keep_item('s_y_r1', '18', 20000, d1, RAMI_FB, RAMI_TT),   # 판매 문서와 같은 건 — 두 번 세면 안 됨
    ]),
]


def item_obj(iid, fb, tt, name, phone, addr, added_at, photos=None, addr_imgs=None):
    return {'id': iid, 'kind': 'addr' if not addr_imgs else 'manual', 'fb': fb, 'tt': tt, 'name': name,
            'phone': phone, 'zip': '10001', 'address': addr, 'msg': '외국인사진필수', 'raw': '',
            'amount': None, 'paid': None, 'approved': False, 'hold': False, 'csNeed': False, 'cs': 'todo',
            'note': '', 'photos': photos or [], 'addrImgs': addr_imgs or [], 'addrThumbs': [],
            'boxCount': 1, 'addedAt': added_at}


RAMI_IT1 = item_obj('rami1', RAMI_FB, RAMI_TT, '라미', '010-1111-2222', '경기도 평택시 라미로 1',
                    D(-6) + 'T00:30:00.000Z', photos=[{'kind': 'addr', 'src': PH1}], addr_imgs=[PH2])
NAEUN_IT = item_obj('naeun', 'Na Eun', 'NAEun02', '나은', '010-7777-3333', '부산광역시 해운대구 비밀주소로 99',
                    d0 + 'T00:10:00.000Z', addr_imgs=[PH5])
# 구매기록이 아예 없는 손님 (items 에만 존재) — `da` 검색에서 맨 아래
GHOST_IT = item_obj('dagh1', 'Da Ghost', '', '고스트', '010-9999-0000', '경기도 평택시 고스트로 7',
                    D(-2) + 'T00:10:00.000Z')
CS_RAMI = {'id': 'cs_rami', 'kind': 'cs', 'fb': RAMI_FB, 'tt': RAMI_TT, 'name': '', 'phone': '', 'zip': '',
           'address': '', 'amount': None, 'paid': None, 'issue': '주소 확인', 'raw': '', 'photos': [{'kind': 'cs', 'src': PH4}],
           'csNeed': True, 'cs': 'todo', 'csAt': D(-4) + 'T21:00:00+09:00', 'csDoneAt': None, 'note': ''}

FAKE = {
    'sales': SALES,
    'keep': KEEP,
    'kv': [],
    'items': [{'_id': 'rami1', 'd': json.dumps(RAMI_IT1, ensure_ascii=False)},
              {'_id': 'naeun', 'd': json.dumps(NAEUN_IT, ensure_ascii=False)},
              {'_id': 'dagh1', 'd': json.dumps(GHOST_IT, ensure_ascii=False)}],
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
}
"""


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
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:600]) if extra and not val else ''))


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
                return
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


# 상단 고정줄 상태 읽기 (직원: #dStaffPack > .v40-head · 사장: #dOwnerMain > .v40-orow)
STICK_JS = r"""() => {
  const root = document.getElementById('ddRole');
  const db = document.getElementById('dDateBar');
  const row = root.querySelector('#dStaffPack > .v40-head, #dOwnerMain > .v40-orow');
  if (!db || !row) return { missing: true };
  const cs = e => getComputedStyle(e);
  const rb = db.getBoundingClientRect(), rwb = row.getBoundingClientRect();
  // 고정줄 안쪽(가운데) 점에 실제로 맨 위에 있는 요소 — 뒤 카드가 비치면 이 값이 카드가 된다
  const atDb = document.elementFromPoint(Math.round(window.innerWidth / 2), Math.max(4, Math.round(rb.top + rb.height / 2)));
  const atRow = document.elementFromPoint(Math.round(window.innerWidth / 2), Math.round(rwb.top + rwb.height / 2));
  const inBox = (el, box) => !!(el && box && (el === box || box.contains(el)));
  const bar = root.querySelector('.d-bar');
  return {
    stickClass: root.classList.contains('v41-stick'),
    scrollY: Math.round(window.scrollY),
    dbPos: cs(db).position, dbTop: cs(db).top, dbZ: cs(db).zIndex, dbBg: cs(db).backgroundColor, dbBd: cs(db).borderBottomWidth + ' ' + cs(db).borderBottomColor,
    rowPos: cs(row).position, rowTop: cs(row).top, rowZ: cs(row).zIndex, rowBg: cs(row).backgroundColor, rowBd: cs(row).borderBottomWidth + ' ' + cs(row).borderBottomColor,
    dbHi: Math.round(rb.height), rowHi: Math.round(rwb.height),
    dbRect: [Math.round(rb.top), Math.round(rb.bottom), Math.round(rb.left), Math.round(rb.right)],
    rowRect: [Math.round(rwb.top), Math.round(rwb.bottom), Math.round(rwb.left), Math.round(rwb.right)],
    dbTopElInside: inBox(atDb, db), rowTopElInside: inBox(atRow, row),
    dbTopTag: atDb ? (atDb.className || atDb.tagName).toString().slice(0, 40) : '',
    rowTopTag: atRow ? (atRow.className || atRow.tagName).toString().slice(0, 40) : '',
    barZ: bar ? cs(bar).zIndex : '', calZ: (document.getElementById('dCalBox') ? cs(document.getElementById('dCalBox')).zIndex : ''),
    docH: document.documentElement.scrollHeight, vh: window.innerHeight
  };
}"""

RESULT_JS = r"""() => {
  const body = (document.querySelector('#dStaffPackBody') || document.querySelector('#dOwnerPackBody'));
  if (!body) return null;
  const root = document.getElementById('ddRole');
  const db = document.getElementById('dDateBar');
  const row = root.querySelector('#dStaffPack > .v40-head, #dOwnerMain > .v40-orow');
  const sb = (db ? db.offsetHeight : 0) + (row ? row.offsetHeight : 0);
  const rhead = body.querySelector('.v40-rhead');
  const rclose = body.querySelector('.v40-rclose');
  const cards = Array.from(body.querySelectorAll('.v40-card'));
  const rc = rclose ? rclose.getBoundingClientRect() : null;
  const atClose = rc ? document.elementFromPoint(Math.round(rc.left + rc.width / 2), Math.round(rc.top + rc.height / 2)) : null;
  return {
    sb: sb, scrollY: Math.round(window.scrollY),
    title: rhead ? rhead.querySelector('.v40-rtitle').innerText : '',
    rheadRect: rhead ? [Math.round(rhead.getBoundingClientRect().top), Math.round(rhead.getBoundingClientRect().bottom)] : null,
    firstCardTop: cards.length ? Math.round(cards[0].getBoundingClientRect().top) : null,
    closeRect: rc ? [Math.round(rc.top), Math.round(rc.bottom)] : null,
    closeOnTop: !!(atClose && (atClose === rclose || rclose.contains(atClose))),
    closeTag: atClose ? (atClose.className || atClose.tagName).toString().slice(0, 40) : '',
    order: cards.map(c => ({
      last: c.getAttribute('data-last') || '',
      k: c.getAttribute('data-k') || '',
      nm: Array.from(c.querySelectorAll('.v40-nm')).map(e => e.innerText),
      chip: (c.querySelector('.v40-hlast') || {}).innerText || '',
      days: Array.from(c.querySelectorAll('.v40-day')).map(d => (d.querySelector('.v40-dd') || {}).innerText || ''),
      dayDates: Array.from(c.querySelectorAll('.v40-day')).map(d => d.getAttribute('data-d') || ''),
      text: c.innerText
    }))
  };
}"""


def main():
    print('\n[0] 버전 · 사전 · 코드')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v44', '<meta name="app-version" content="v44" />' in idx)
    ok('index.html <html data-app-version="v44">', 'data-app-version="v44"' in idx)
    ok('sw.js 캐시 = dream-delivery-v44', "const CACHE = 'dream-delivery-v44';" in sw)
    ok('v41 코드 들어감 (v41-stick CSS · position:sticky · v40PrefixHit · v41RevealHead · v40_last)',
       all(x in idx for x in ('#ddRole.v41-stick', 'position:sticky', 'function v40PrefixHit', 'function v41RevealHead', "v40_last: '최근 {d}'")))
    ok('v40 기능 유지 (v40Build · v40ResultsHtml · v35PackHead)', all(x in idx for x in ('function v40Build', 'function v40ResultsHtml', 'function v35PackHead')))
    ok('v39 기능 유지 (drSecondPass seenCity)', 'var seenCity = false;' in idx)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'main')
        seed_and_login(pg, '1515')

        print('\n[1] v41 사전 키 (ko/th/en)')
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
                   bad: bad.slice(0, 6), miss: miss, v41: ['v40_last', 'v40_nolast'].filter(k => k in D.ko && k in D.th && k in D.en).length };
        }""")
        ok('사전 키 ko/th/en 동일 · v41 키 2개', d['same'] is True and d['v41'] == 2, d)
        ok('태국어·영어에 한국어 0', len(d['bad']) == 0 and len(d['miss']) == 0, d)

        print('\n[2] 직원 허브 → 📦 아침포장 — 날짜줄+검색줄 sticky')
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(700)
        n0 = pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard').length")
        ok('오늘 판매 손님 카드 10장 (스크롤용)', n0 == 10, n0)

        s0 = pg.evaluate(STICK_JS)
        print('   top-state:', {k: s0[k] for k in ('dbPos', 'dbTop', 'dbZ', 'rowPos', 'rowTop', 'rowZ', 'dbHi', 'rowHi', 'dbRect', 'rowRect', 'stickClass')})
        ok('아침포장에 v41-stick 클래스', s0.get('stickClass') is True, s0)
        ok('날짜줄 position: sticky · top 0 · z-index 32', s0['dbPos'] == 'sticky' and s0['dbTop'] == '0px' and s0['dbZ'] == '32', s0)
        ok('검색줄 position: sticky · top 46px · z-index 31', s0['rowPos'] == 'sticky' and s0['rowTop'] == '46px' and s0['rowZ'] == '31', s0)
        ok('날짜줄+검색줄이 한 덩어리 (위로 스크롤 없을 때도 맞닿음 · 얇은 하단 경계선)',
           abs(s0['rowRect'][0] - s0['dbRect'][1]) <= 1 and s0['dbBd'].startswith('1px') and s0['rowBd'].startswith('1px'), s0)
        ok('슬림 높이 (날짜줄 46 + 검색줄 44 = 90px ≤ 96)', s0['dbHi'] + s0['rowHi'] <= 96, (s0['dbHi'], s0['rowHi']))
        ok('불투명 배경 (alpha 1) — 뒤 카드 비침 0', ('rgba(' not in s0['dbBg'] and 'rgba(' not in s0['rowBg']) and s0['dbBg'].startswith('rgb(') and s0['rowBg'].startswith('rgb('), (s0['dbBg'], s0['rowBg']))
        ov = overflow(pg)
        ok('390px 가로 넘침 0', ov['sw'] <= 390 and len(ov['bad']) == 0, ov)
        shot(pg, 'v41_staff_top_390.png')

        print('\n[3] 아래로 스크롤 → 날짜줄+검색줄 상단 고정 · 뒤 카드 가림 확인')
        pg.evaluate("window.scrollTo(0, 700)")
        pg.wait_for_timeout(400)
        s1 = pg.evaluate(STICK_JS)
        print('   scrolled:', {k: s1[k] for k in ('scrollY', 'dbRect', 'rowRect', 'dbTopElInside', 'rowTopElInside', 'dbTopTag', 'rowTopTag', 'docH', 'vh')})
        ok('스크롤 후에도 날짜줄이 맨 위 (top = 0)', s1['scrollY'] > 200 and s1['dbRect'][0] == 0, s1)
        ok('검색줄이 날짜줄 바로 아래 붙어 고정 (row.top = 46 = db.bottom)', s1['rowRect'][0] == 46 and s1['rowRect'][0] == s1['dbRect'][1], s1)
        ok('고정줄 위에 카드가 비치거나 겹치지 않음 (elementFromPoint = 고정줄)',
           s1['dbTopElInside'] is True and s1['rowTopElInside'] is True, (s1['dbTopTag'], s1['rowTopTag']))
        ok('z-index: 날짜줄 32 > 검색줄 31 > 카드 · 아래 고정바(45)보다 아래', s1['dbZ'] == '32' and s1['rowZ'] == '31' and (s1['barZ'] in ('', '45')), s1)
        shot(pg, 'v41_staff_scrolled_390.png')

        # 맨 아래까지 스크롤해도 고정 유지
        pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        pg.wait_for_timeout(300)
        s2 = pg.evaluate(STICK_JS)
        ok('맨 아래까지 스크롤해도 날짜줄+검색줄 고정 유지', s2['dbRect'][0] == 0 and s2['rowRect'][0] == 46, s2)
        lastCard = pg.evaluate("""() => { const cs = document.querySelectorAll('#dStaffPackBody .v35-pcard'); const b = cs[cs.length-1].getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom), window.innerHeight]; }""")
        ok('마지막 카드까지 가려지지 않고 보임 (고정줄 90 아래 · 화면 안)', lastCard[0] >= 90 and lastCard[1] <= lastCard[2], lastCard)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)

        print('\n[4] 달력 팝업은 고정줄보다 위 (z-index 70) — 팝업이 정상으로 덮임')
        pg.click('#dDateBtn')
        pg.wait_for_timeout(300)
        cal = pg.evaluate("""() => {
          const box = document.getElementById('dCalBox'); if (!box) return null;
          const cs = getComputedStyle(box);
          const at = document.elementFromPoint(Math.round(window.innerWidth/2), 5);
          return { z: cs.zIndex, hidden: box.hidden, inside: !!(at && box.contains(at)), tag: at ? (at.className || at.tagName).toString().slice(0,30) : '' };
        }""")
        ok('달력 팝업 z-index 70 > 32 · 고정줄보다 위에 뜸', bool(cal) and cal['z'] == '70' and cal['hidden'] is False and cal['inside'] is True, cal)
        pg.evaluate("document.getElementById('dCalBox').click()")
        pg.wait_for_timeout(300)
        ok('달력 바깥 탭으로 닫힘', pg.evaluate("!document.getElementById('dCalBox') || document.getElementById('dCalBox').hidden") is True)

        print('\n[5] 깊이 스크롤한 상태에서 검색 → 결과 머리·✕ 닫기가 고정줄에 가리지 않음')
        pg.evaluate("window.scrollTo(0, 600)")
        pg.wait_for_timeout(300)
        pg.fill('#v40Q', 'da')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        r = pg.evaluate(RESULT_JS)
        print('   result:', {k: r[k] for k in ('sb', 'scrollY', 'title', 'rheadRect', 'firstCardTop', 'closeRect', 'closeOnTop', 'closeTag')})
        print('   order:', [(x['nm'][0] if x['nm'] else '', x['last'], x['chip']) for x in r['order']])
        ok('검색 결과 7명', r['title'] == '검색 결과 7명' and len(r['order']) == 7, (r['title'], len(r['order'])))
        ok('결과 머리(검색 결과 N명)가 고정줄(90px) 아래로 보임', r['rheadRect'][0] >= 90, r['rheadRect'])
        ok('첫 카드도 고정줄에 가리지 않음', r['firstCardTop'] >= r['rheadRect'][1], (r['firstCardTop'], r['rheadRect']))
        ok('× 닫기 버튼이 고정줄에 가리지 않고 맨 위 (누를 수 있음)', r['closeRect'][0] >= 90 and r['closeOnTop'] is True, (r['closeRect'], r['closeTag']))
        ovs = overflow(pg)
        ok('검색 결과 가로 넘침 0', ovs['sw'] <= 390 and len(ovs['bad']) == 0, ovs)
        shot(pg, 'v41_staff_search_da_390.png')

        print('\n[6] `da` 검색 정렬 — ① 최근 구매일 최신순 ② 이름 앞부분 일치 우선 ③ 이름순')
        want = [
            ('wanderer', d0), ('dada_shop', d1), ('Daisy Bloom', d1), ('Dana Li', d1),
            ('noda88', d1), ('Da Oldie', d8), ('Da Ghost', ''),
        ]
        got = [(x['nm'][0] if x['nm'] else '', x['last']) for x in r['order']]
        ok('정렬 순서 = 최근 구매일 → 앞부분 일치 → 이름순', got == want, got)
        lasts = [x['last'] for x in r['order']]
        ok('최근 구매일 내림차순 (오늘 → 어제 → 8일 전 → 구매 없음 맨 아래)', lasts == sorted(lasts, key=lambda s: s or '0000', reverse=True) and lasts[-1] == '', lasts)
        alltext = ' '.join(x['text'] for x in r['order'])
        ok('취소·전액환불 손님(Cancelled Da · Refunded Da) 안 나옴', ('Cancelled' not in alltext) and ('Refunded' not in alltext) and ('90,000' not in alltext))
        ok('카드 최근 구매일 칩 — 오늘 손님 `최근 %s` · 8일 전 `최근 %s` · 구매 없는 손님 `구매기록 없음`' % (md_label(d0), md_label(d8)),
           r['order'][0]['chip'] == '최근 ' + md_label(d0) and r['order'][5]['chip'] == '최근 ' + md_label(d8) and r['order'][6]['chip'] == '구매기록 없음',
           [x['chip'] for x in r['order']])
        ok('카드 날짜별 줄은 최신순 (첫 줄 = 그 손님 최근 구매일)', r['order'][0]['dayDates'][0] == d0 and r['order'][5]['dayDates'][0] == d8, (r['order'][0]['dayDates'], r['order'][5]['dayDates']))
        ok('구매기록 없는 손님 = 0건 · 0원 · 날짜 줄 없음', r['order'][6]['dayDates'] == [] and '총 0건 · 0원' in r['order'][6]['text'], r['order'][6]['text'][:120])

        print('\n[7] 검색 중 서버 저장(lsSet) 0회 · 결과 스크롤 시에도 고정 유지')
        pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        pg.wait_for_timeout(300)
        s3 = pg.evaluate(STICK_JS)
        ok('검색 결과에서도 스크롤 시 날짜줄+검색줄 고정', s3['dbRect'][0] == 0 and s3['rowRect'][0] == 46, s3)
        ok('검색 중 lsSet(서버 저장) 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))

        print('\n[8] ✕ 닫기 → 아침포장 목록 복귀 · 요약이 고정줄 아래로 보임')
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(400)
        back = pg.evaluate("""() => {
          const body = document.getElementById('dStaffPackBody');
          const sum = body.querySelector('.v35-packsum');
          return { cards: body.querySelectorAll('.v35-pcard').length, results: body.querySelectorAll('.v40-card').length,
                   q: document.getElementById('v40Q').value, sumTop: sum ? Math.round(sum.getBoundingClientRect().top) : -1 };
        }""")
        ok('✕ 닫기 → 검색 비움 · 아침포장 카드 10장 복귀 · 요약이 고정줄(90) 아래', back['q'] == '' and back['cards'] == 10 and back['results'] == 0 and back['sumTop'] >= 90, back)

        print('\n[9] 손님 카드 이름 옆 🔍 → 그 손님 검색 (고정줄 아래로 보임)')
        pg.evaluate("window.scrollTo(0, 500)")
        pg.wait_for_timeout(300)
        pg.click('#dStaffPackBody .v35-pcard .pc-find')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        r2 = pg.evaluate(RESULT_JS)
        ok('🔍 탭 → 검색칸에 이름이 채워지고 결과 1명 · 머리가 고정줄 아래', '검색 결과 1명' in r2['title'] and r2['rheadRect'][0] >= 90, (r2['title'], r2['rheadRect'], r2['scrollY']))
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(300)

        print('\n[10] 키보드 올라온 상태 (390×420) — 검색줄 · 결과 정상')
        pg.set_viewport_size({'width': 390, 'height': 420})
        pg.wait_for_timeout(400)
        pg.evaluate("window.scrollTo(0, 700)")
        pg.wait_for_timeout(300)
        sk = pg.evaluate(STICK_JS)
        ok('키보드 높이(420)에서도 날짜줄+검색줄 고정', sk['dbRect'][0] == 0 and sk['rowRect'][0] == 46, sk)
        sk_ov = overflow(pg)
        ok('키보드 상태 가로 넘침 0', sk_ov['sw'] <= 390 and len(sk_ov['bad']) == 0, sk_ov)
        pg.fill('#v40Q', 'da')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        rk = pg.evaluate(RESULT_JS)
        ok('키보드 상태 검색 — 결과 머리·첫 카드가 고정줄 아래', rk['rheadRect'][0] >= 90 and rk['firstCardTop'] >= rk['rheadRect'][1], (rk['rheadRect'], rk['firstCardTop']))
        shot(pg, 'v41_staff_keyboard_390x420.png')
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(300)
        pg.click('#dStaffPackBody .v35-pcard .pc-find')
        pg.wait_for_timeout(300)
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(300)
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(400)

        print('\n[11] 320px — 넘침 0 · 고정 유지')
        ctx2 = mkctx(br, 320, 720)
        pg2 = ctx2.new_page()
        attach(pg2, '320')
        seed_and_login(pg2, '1515')
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg2.wait_for_timeout(700)
        pg2.evaluate("window.scrollTo(0, 700)")
        pg2.wait_for_timeout(300)
        s320 = pg2.evaluate(STICK_JS)
        ok('320px: 날짜줄+검색줄 고정 · 한 덩어리', s320['dbRect'][0] == 0 and s320['rowRect'][0] == 46 and s320['rowRect'][0] == s320['dbRect'][1], s320)
        ov320 = overflow(pg2)
        ok('320px: 가로 넘침 0', ov320['sw'] <= 320 and len(ov320['bad']) == 0, ov320)
        shot(pg2, 'v41_staff_scrolled_320.png')
        pg2.fill('#v40Q', 'da')
        pg2.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg2.wait_for_timeout(400)
        r320 = pg2.evaluate(RESULT_JS)
        ok('320px: `da` 정렬 동일 · 결과 머리 고정줄 아래 · 넘침 0',
           [x['last'] for x in r320['order']] == [w[1] for w in want] and r320['rheadRect'][0] >= 90 and overflow(pg2)['sw'] <= 320, (r320['rheadRect'], [x['last'] for x in r320['order']]))
        shot(pg2, 'v41_staff_search_da_320.png')
        ctx2.close()

        print('\n[12] 사장 모드 (3535) — ① 택배포장 날짜줄+검색줄 고정 · `da` 정렬')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)
        for ch in '3535':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_timeout(1000)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_selector('#dOwnerMain #dOwnerPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(700)
        so0 = pg.evaluate(STICK_JS)
        print('   owner top:', {k: so0.get(k) for k in ('stickClass', 'dbPos', 'rowPos', 'rowTop', 'dbHi', 'rowHi', 'dbRect', 'rowRect')})
        ok('사장 ① 택배포장: v41-stick · 날짜줄 sticky 0 / 검색줄 sticky 46',
           so0.get('stickClass') is True and so0['dbPos'] == 'sticky' and so0['rowPos'] == 'sticky' and so0['dbTop'] == '0px' and so0['rowTop'] == '46px', so0)
        pg.evaluate("window.scrollTo(0, 700)")
        pg.wait_for_timeout(400)
        so1 = pg.evaluate(STICK_JS)
        ok('사장 스크롤: 날짜줄+검색줄 상단 고정 · 뒤 카드 비침 0', so1['dbRect'][0] == 0 and so1['rowRect'][0] == 46 and so1['rowRect'][0] == so1['dbRect'][1] and so1['dbTopElInside'] and so1['rowTopElInside'], so1)
        ok('사장 z-index 순서 (32·31 · 아래 고정바 45보다 아래)', so1['dbZ'] == '32' and so1['rowZ'] == '31' and so1['barZ'] == '45', so1)
        ovo = overflow(pg)
        ok('사장 화면 가로 넘침 0', ovo['sw'] <= 390 and len(ovo['bad']) == 0, ovo)
        shot(pg, 'v41_owner_scrolled_390.png')
        pg.fill('#dOwnerMain #v40Q', 'da')
        pg.wait_for_selector('#dOwnerPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        ro = pg.evaluate(RESULT_JS)
        ok('사장 `da` 검색 — 결과 머리 고정줄 아래 · 정렬 동일 (7명)',
           ro['rheadRect'][0] >= 90 and ro['firstCardTop'] >= ro['rheadRect'][1] and [x['last'] for x in ro['order']] == [w[1] for w in want] and len(ro['order']) == 7,
           (ro['rheadRect'], [x['last'] for x in ro['order']]))
        shot(pg, 'v41_owner_search_da_390.png')
        pg.click('#dOwnerPackBody .v40-rclose')
        pg.wait_for_timeout(300)

        print('\n[13] 다른 화면에서는 고정 안 함 (사장 ② · 직원 허브)')
        pg.click('#dModes .d-axis.ax2')
        pg.wait_for_timeout(500)
        so2 = pg.evaluate("""() => { const db = document.getElementById('dDateBar'); const root = document.getElementById('ddRole');
          return { stick: root.classList.contains('v41-stick'), pos: getComputedStyle(db).position, z: getComputedStyle(db).zIndex }; }""")
        ok('사장 ② 사장주소확인: 고정 해제 (position static)', so2['stick'] is False and so2['pos'] == 'static', so2)
        # 직원으로 돌아가 허브에서 확인
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)
        for ch in '1515':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="staff"]', timeout=25000)
        pg.wait_for_timeout(700)
        sh = pg.evaluate("""() => { const db = document.getElementById('dDateBar'); const root = document.getElementById('ddRole');
          return { stick: root.classList.contains('v41-stick'), pos: getComputedStyle(db).position, hub: !document.getElementById('dStaffHub').hidden }; }""")
        ok('직원 허브: 고정 해제 (position static)', sh['hub'] is True and sh['stick'] is False and sh['pos'] == 'static', sh)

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
