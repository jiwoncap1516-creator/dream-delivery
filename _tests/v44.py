#!/usr/bin/env python3
"""🔧 드림택배 v44 로컬 실전 점검 — 검색 카드 도장·하단 스샷(정사각 썸네일→v42zoom) · 밝은 민트/스카이 헤더·SVG 아이콘·틱톡(블랙+핑크)/페이스북(블루) 배지 · 한·태 공지 팝업(하루 1회)

· (1) 공지 팝업: 앱 진입 1회 · ko+th 문구 · [확인 / รับทราบ] → 닫힘 · localStorage dd_v44_notice_YYYY-MM-DD · 같은 날 재진입 미노출 · 서버 저장(lsSet) 0
· (2) 검색 카드: sb_ai_tags 를 fb:/tt: 소문자 키로 매칭(대소문자 혼합 키 포함) → stamp-wm(오른쪽 위·-11deg·3px double·.62) + pc-v42(입금완료·발송 알약 · 🏦 카뱅 확인·입금자명 · 정사각 27×27 썸네일)
· (3) 썸네일 탭 → 기존 v42zoom 1장씩 확대(정확히 그 1장 · 캡션) → 닫기
· (4) 지난 날짜(어제) 전환 → 소급 백필(date=어제, 옛 형식 tag/delivery/keep) 도장 노출 · 대소문자 혼합 키도 매칭
· (5) 밝은 헤더 아이콘(SVG 상자) · 틱톡 블랙+핑크 / 페이스북 블루 배지 · 390/320px 가로 넘침 0
· (6) 한↔태↔영 전환 (도장·알약·뱅크·팝업 버튼) · v40/v41/v42 회귀 · 사장 3535 · lsSet 0 · 콘솔/페이지 오류 0
· Firebase 등 외부 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀 · 쓰기 0).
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
SHOTS = '/workspace/work/_dd_v44_1231/local'
os.makedirs(SHOTS, exist_ok=True)
PORT = 8875
URL = 'http://127.0.0.1:%d/index.html' % PORT
BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com', 'google-analytics.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY_D = datetime.datetime.now(KST).date()
d0 = TODAY_D.isoformat()


def D(n):
    return (TODAY_D + datetime.timedelta(days=n)).isoformat()


d1 = D(-1)
d2 = D(-2)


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


PAY1 = png_url((220, 40, 40))     # 빨강 — Napa Jang 입금 스샷
CS1 = png_url((40, 80, 220))      # 파랑 — Meaw CS 1
CS2 = png_url((230, 190, 30))     # 노랑 — Meaw CS 2
PAY2 = png_url((40, 160, 80))     # 초록 — Meaw 입금 스샷 (레거시 단일 문자열 payShot)


def sale(sid, no, fb, tt, amount, date, **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': 'unpaid', 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


# 오늘 — 등급이 섞인 순서 (정렬 확인) — 검색 카드용 손님들
CUST = [
    ('Som', 'Somchai K.', 11000, 'unpaid', {'tag': 'none', 'payStatus': 'unpaid', 'delivery': False, 'cs': True, 'note': '미입금'}),
    ('Fon', 'Fon T.', 17000, 'unpaid', {'tag': 'check', 'delivery': True, 'cs': False, 'note': '바트 결제 확인 필요 — Thai baht transfer'}),
    ('Pim', 'Pimchanok S.', 13000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': '', 'delivery': False, 'cs': True, 'note': '입금완료 · 주소·킵 말 없음'}),
    ('Da', 'Dahwan Buhung', 17000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'keep', 'depositName': 'MOHTUA SUP', 'delivery': False, 'keep': True, 'note': '입금완료 · ฝากเก็บ'}),
    ('Mint', 'Mint S.', 21000, 'unpaid', {'tag': 'check', 'payStatus': 'claim_check', 'delivery': False, 'note': '완료화면 슬립 있음 · 카뱅 입금 없음'}),
    ('Jangmi🌹🌹', 'Napa Jang', 23000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'depositName': 'PONGKRAIKI',
                                                'delivery': True, 'cs': True, 'note': '입금확인 카뱅 PONGKRAIKI 28,000원 · 12-30 #13·16·17'}),
    ('Bam', 'Bam C.', 8000, 'paid', {'tag': 'paid', 'delivery': True, 'cs': False, 'note': '입금완료 · 주소 있음(옛 형식)'}),
    ('Meaw Meaw', 'Meaw Meaw', 36000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'depositName': 'MEAW MEAW',
                                               'payShot': PAY2, 'csShots': [CS1, CS2], 'delivery': True, 'cs': True, 'note': '입금확인 · 스샷 2장'}),
    ('Ice', 'Ice N.', 11000, 'unpaid', None),
]

SALES = []
AI = {}
for i, (tt, fb, amt, paid, ai) in enumerate(CUST):
    sid = 's_v44_%d' % i
    SALES.append(sale(sid, str(i + 1), fb, tt, amt, d0, paid=paid))
    if ai:
        e = dict(ai)
        e['date'] = d0
        AI['fb:' + fb.lower()] = e

# 어제 — 소급 백필된 옛 형식(date=어제 · payStatus/shipIntent 없음 · 대소문자 혼합 키 포함)
YDAY = [
    ('Nok', 'Nok N.', 12000, {'tag': 'paid', 'delivery': True, 'cs': False, 'note': '옛 형식 입금확인 + 주소 있음'}, 'fb:Nok N.'),
    ('Koy', 'Koy K.', 9000, {'tag': 'check', 'delivery': False, 'cs': False, 'note': '바트 확인 필요 12-29'}, 'fb:koy k.'),
    ('June', 'June J.', 15000, {'tag': 'paid', 'keep': True, 'delivery': True, 'cs': False, 'note': 'ฝากเก็บ · 주소 있어도 킵 우선'}, 'fb:june j.'),
]
for i, (tt, fb, amt, ai, key) in enumerate(YDAY):
    sid = 's_v44_y%d' % i
    SALES.append(sale(sid, str(i + 1), fb, tt, amt, d1, paid=('paid' if ai.get('tag') == 'paid' else 'unpaid')))
    e = dict(ai)
    e['date'] = d1
    AI[key] = e

# 그제 — 지난 날짜 보드 하나 더
SALES.append(sale('s_v44_d2', '1', 'Off O.', 'Off', 11000, d2, paid='paid'))
AI['fb:off o.'] = {'tag': 'paid', 'delivery': True, 'cs': False, 'note': '옛 형식', 'date': d2}

KV = [{'_id': 'sb_ai_tags', 'k': 'sb_ai_tags', 'v': json.dumps(AI, ensure_ascii=False), 't': 1798586292980}]

FAKE = {'sales': SALES, 'keep': [], 'kv': KV, 'items': [], 'cs': []}
LOCAL_ITEMS = []

SEED = """(a) => {
  localStorage.clear();
  localStorage.setItem('fbcs_new_ids', JSON.stringify([]));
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
      window.__v44reads = [];
      window.__ls = 0;
      if (window.DDCloud) window.DDCloud.readShopColl = function (shop, coll) {
        window.__v44reads.push(shop + '/' + coll);
        return Promise.resolve(arg[coll] || []);
      };
      if (typeof window.lsSet === 'function') {
        var o = window.lsSet;
        window.lsSet = function () { window.__ls++; return o.apply(this, arguments); };
      }
    }""", FAKE)


def seed_and_login(pg, pin='1515', clear=True):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if clear:
        pg.evaluate(SEED, {'items': LOCAL_ITEMS})
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    stub(pg)
    for ch in pin:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(45)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1200)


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


def notice_state(pg):
    return pg.evaluate("""() => {
      const n = document.getElementById('dV44Notice');
      if (!n) return { open: false };
      const r = n.getBoundingClientRect();
      const btn = n.querySelector('.v44-ok');
      const ko = n.querySelector('.v44-np.ko'); const th = n.querySelector('.v44-np.th');
      return { open: true, text: n.innerText, btn: btn ? btn.innerText.trim() : '', btnRect: btn ? (() => { const b = btn.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; })() : null,
               ko: ko ? ko.innerText : '', th: th ? th.innerText : '', z: getComputedStyle(n).zIndex,
               vw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth };
    }""")


def dismiss_notice(pg):
    if pg.evaluate("!!document.getElementById('dV44Notice')"):
        pg.click('#dV44Notice .v44-ok')
        pg.wait_for_timeout(250)


SEARCH_JS = r"""() => {
  const body = (document.querySelector('#dStaffPackBody') || document.querySelector('#dOwnerPackBody'));
  if (!body) return null;
  const cards = Array.from(body.querySelectorAll('.v40-card'));
  return {
    title: (body.querySelector('.v40-rtitle') || {}).innerText || '',
    n: cards.length,
    cards: cards.map(c => {
      const st = c.querySelector('.stamp-wm');
      const bar = c.querySelector('.pc-v42');
      const nt = Array.from(c.querySelectorAll('.v40-ntag'));
      const cs = e => e ? getComputedStyle(e) : null;
      const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
      return {
        key: c.getAttribute('data-k'), v42: c.getAttribute('data-v42'), hasStamp: c.classList.contains('has-stamp'),
        nm: Array.from(c.querySelectorAll('.v40-nm')).map(e => e.innerText + '|' + cs(e).fontSize + '|' + cs(e).fontWeight),
        ntags: nt.map(e => ({ t: e.innerText.trim(), bg: cs(e).backgroundColor, col: cs(e).color, svg: !!e.querySelector('svg') })),
        stamp: st ? { cls: st.className, text: st.innerText.split(String.fromCharCode(10)).join('|'), op: cs(st).opacity, bw: cs(st).borderTopWidth, bs: cs(st).borderTopStyle,
                      pos: cs(st).position, cssTop: cs(st).top, cssRight: cs(st).right,
                      top: Math.round(st.getBoundingClientRect().top - c.getBoundingClientRect().top),
                      right: Math.round(c.getBoundingClientRect().right - st.getBoundingClientRect().right),
                      tr: cs(st).transform, bFont: st.querySelector('b') ? cs(st.querySelector('b')).fontSize : '', rect: r(st),
                      card: r(c), namesPadR: cs(c.querySelector('.v40-names')).paddingRight } : null,
        bar: bar ? { cls: bar.className, h: Math.round(bar.getBoundingClientRect().height), pill: (bar.querySelector('.v42-wm') || {}).innerText || '',
                     tiny: (bar.querySelector('.v42-tinywm') || {}).innerText || '', bank: (bar.querySelector('.v42-bank') || {}).innerText || '',
                     hint: (bar.querySelector('.zhint') || {}).innerText || '',
                     thumbs: Array.from(bar.querySelectorAll('.v42-thumb')).map(t => ({ src: t.getAttribute('data-src'), cap: t.getAttribute('data-cap'), act: t.getAttribute('data-act'),
                               w: Math.round(t.getBoundingClientRect().width), h: Math.round(t.getBoundingClientRect().height) })) } : null,
        hh: (c.querySelector('.v40-hh') || {}).innerText || '',
        total: (c.querySelector('.v40-total') || {}).innerText || '',
        text: c.innerText
      };
    })
  };
}"""

ZOOM_JS = """() => { const z = document.getElementById('zoom'); const im = document.getElementById('zoomImg');
  return { open: z.classList.contains('open'), src: im.getAttribute('src') || '', cap: document.getElementById('zoomCap').textContent,
           disp: getComputedStyle(z).display, vis: im.getBoundingClientRect().width > 0 }; }"""


def main():
    print('\n[0] 버전 · 코드')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v45', '<meta name="app-version" content="v45" />' in idx)
    ok('index.html <html data-app-version="v45"> · manifest ?v=45 · sw ?v=45',
       'data-app-version="v45"' in idx and 'manifest.webmanifest?v=45' in idx and "sw.js?v=45" in idx)
    ok('sw.js 캐시 = dream-delivery-v45', "const CACHE = 'dream-delivery-v45';" in sw)
    ok('v44 코드 (v40AiMap · v40FindAi · v42StampOf · v42BarOf · v44notice · dd_v44_notice_ · v44-scrim)',
       all(x in idx for x in ('function v40AiMap', 'function v40FindAi', 'function v42StampOf', 'function v42BarOf', 'v44notice', 'dd_v44_notice_', 'v44-scrim')))
    ok('v43 안전 가드 유지 (DDStore.migrate 다른 앱 키 미수정 · OWN_PREFIXES)',
       "var OWN_PREFIXES = ['fbcs_', 'dd_', 'del_', 'ddt_'];" in idx and 'function isOwnKey' in idx)
    ok('v42/v41/v40 기능 유지 (v42StateOf · v41-stick · v40PrefixHit)',
       all(x in idx for x in ('function v42StateOf', '#ddRole.v41-stick', 'function v40PrefixHit')))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'main')
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        pg.evaluate(SEED, {'items': LOCAL_ITEMS})
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        stub(pg)
        for ch in '1515':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
        pg.wait_for_timeout(1200)

        print('\n[1] 한·태 공지 팝업 (하루 1회) — 앱 진입 시 1회')
        ns = notice_state(pg)
        print('   notice:', {k: (v[:90] if isinstance(v, str) else v) for k, v in ns.items()})
        ok('로그인 직후 공지 팝업 열림 · z-index 80 · 가운데 정렬 버튼', ns.get('open') is True and ns.get('z') == '80' and ns.get('btnRect') and ns['btnRect'][2] >= 200, ns)
        ok('한국어 문구 그대로', ns.get('ko') == 'AI 도장(입금완료/발송 · 킵 · 바트 확인)은 1차 참고용입니다. 최종 발송 전 입금자명 · 금액 · 바트 입금 · 주소/킵 여부를 꼭 한 번 더 확인해 주세요!', ns.get('ko'))
        ok('태국어 문구 그대로', ns.get('th') == 'ตราประทับ AI (โอนแล้ว/ส่งเลย · ฝากเก็บ · เช็กบาท) ใช้สำหรับอ้างอิงเบื้องต้นเท่านั้นค่ะ ก่อนแพ็กส่ง กรุณาเช็ก ชื่อผู้โอน · ยอดเงิน · ยอดเงินบาท · ที่อยู่/ฝากถุง อีกครั้งนะคะ', ns.get('th'))
        ok('버튼 = `확인 / รับทราบ`', ns.get('btn') == '확인 / รับทราบ', ns.get('btn'))
        ok('공지 팝업 390px 넘침 0', ns.get('sw', 999) <= 390, ns)
        ok('닫기 전에는 localStorage dd_v44_notice_오늘 없음', pg.evaluate("localStorage.getItem('dd_v44_notice_" + d0 + "')") is None)
        shot(pg, 'v44_notice_ko_390.png')
        pg.click('#dV44Notice .v44-ok')
        pg.wait_for_timeout(350)
        ok('[확인 / รับทราบ] → 팝업 닫힘', notice_state(pg).get('open') is False)
        ok('localStorage dd_v44_notice_오늘 = 1 (기기 안에만)', pg.evaluate("localStorage.getItem('dd_v44_notice_" + d0 + "')") == '1')
        ok('공지 닫기 동안 lsSet(서버 저장) 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))

        print('\n[2] 같은 날 재진입 — 공지 다시 안 뜸 (dd_pin_ok 유지 → 자동 직원 진입)')
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_timeout(1500)
        if pg.locator('#pinGate.on').count():
            stub(pg)
            for ch in '1515':
                pg.click("#pinPad [data-k='%s']" % ch)
                pg.wait_for_timeout(45)
            pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
            pg.wait_for_timeout(900)
        else:
            stub(pg)          # 자동 진입(잠금 유지) → 가짜 읽기 스텁만 다시 설치
            pg.wait_for_timeout(300)
        ok('재진입 시 공지 팝업 없음 (하루 1회)', notice_state(pg).get('open') is False)

        print('\n[3] 헤더 — 밝은 SVG 상자 로고 · 민트 톤 · 날짜바')
        hd = pg.evaluate("""() => {
          const root = document.getElementById('ddRole');
          const logo = root.querySelector('.v35-hd .d-logo');
          const svg = logo ? logo.querySelector('svg') : null;
          const cs = e => e ? getComputedStyle(e) : null;
          const bg = cs(root).backgroundImage || '';
          const seg = root.querySelector('.v35-hd .d-seg b.on');
          return { logoSvg: !!svg, logoBg: logo ? cs(logo).backgroundColor : '', logoTxt: logo ? logo.innerText.trim() : '',
                   rootBg: bg.slice(0, 90), rootColor: cs(root).color, dateBg: cs(root.querySelector('#dDateBar')).backgroundColor,
                   datePos: cs(root.querySelector('#dDateBar')).position, onBg: seg ? cs(seg).backgroundImage.slice(0, 60) : '',
                   lock: (root.querySelector('.v35-hd .d-lock') || {}).innerText || '', lockKids: Array.from(root.querySelector('.v35-hd .d-hd-r').children).map(e => e.className) };
        }""")
        print('   hd:', hd)
        ok('헤더 로고 = 컬러 SVG 상자 (📦 이모지 0)', hd['logoSvg'] is True and hd['logoTxt'] == '', hd)
        ok('페이지 배경 = 민트·스카이 그라디언트 · 날짜줄 불투명', 'gradient' in hd['rootBg'] and hd['dateBg'].startswith('rgb('), hd)
        ok('헤더 오른쪽 순서 유지 (d-seg · d-gear · d-lock) · 🔒', hd['lockKids'] == ['d-seg', 'd-gear', 'd-lock v35-lock'] and hd['lock'] == '🔒', hd['lockKids'])
        shot(pg, 'v44_hub_390.png')

        print('\n[4] 직원 허브 → 📦 아침포장 — 공지 없음 · 밝은 톤 · 상자 SVG 아이콘 · 검색칸 SVG 돋보기')
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_timeout(900)
        if pg.locator('#dStaffPackBody .v35-retry').count():
            pg.click('#dStaffPackBody .v35-retry')      # 재진입 뒤 스텁으로 다시 읽기
            pg.wait_for_timeout(900)
        pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(800)
        hd2 = pg.evaluate("""() => {
          const row = document.querySelector('#dStaffPack > .v40-head');
          const big = row.querySelector('.big');
          const sbox = row.querySelector('.v40-sbox');
          const menu = row.querySelector('.v35-xbtn');
          const cs = e => getComputedStyle(e);
          const rb = big.getBoundingClientRect(), sb = sbox.getBoundingClientRect(), mb = menu.getBoundingClientRect();
          return { titleTxt: big.innerText.trim(), boxSvg: !!big.querySelector('.v44-bico svg'), searchSvg: !!sbox.querySelector('.ico svg'),
                   boxBorder: cs(sbox).borderTopColor, boxBg: cs(sbox).backgroundColor, menuBg: cs(menu).backgroundColor, menuTxt: menu.innerText.trim(),
                   geo: [Math.round(rb.right), Math.round(sb.left), Math.round(sb.right), Math.round(mb.left), Math.round(sb.width)],
                   cards: document.querySelectorAll('#dStaffPackBody .v35-pcard').length };
        }""")
        print('   head:', hd2)
        ok('아침포장 제목 = 상자 SVG + `아침포장`', hd2['titleTxt'] == '아침포장' and hd2['boxSvg'] is True, hd2)
        ok('검색칸 돋보기 SVG · 민트 테두리 · 흰 배경', hd2['searchSvg'] is True and hd2['boxBg'] == 'rgb(255, 255, 255)', hd2)
        ok('메뉴 버튼 민트 그라디언트 · `☰ 메뉴`', hd2['menuTxt'] == '☰ 메뉴' and hd2['menuBg'] == 'rgb(18, 160, 140)', hd2)
        ok('제목 → 검색칸 → 메뉴 자리 유지 · 검색칸 >= 110px', hd2['geo'][0] <= hd2['geo'][1] + 1 and hd2['geo'][2] <= hd2['geo'][3] + 1 and hd2['geo'][4] >= 110, hd2['geo'])
        ok('아침포장 카드 9장 (오늘) · v42 도장/하단줄 그대로', hd2['cards'] == 9, hd2['cards'])
        ov = overflow(pg)
        ok('390px 가로 넘침 0', ov['sw'] <= 390 and len(ov['bad']) == 0, ov)
        shot(pg, 'v44_pack_390.png')

        print('\n[5] 검색 "Napa Jang" — 1명 · 도장(입금완료/발송) · 하단 알약 · 🏦 카뱅 확인 · PONGKRAIKI')
        pg.fill('#v40Q', 'Napa Jang')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=20000)
        pg.wait_for_timeout(600)
        s = pg.evaluate(SEARCH_JS)
        print('   search:', json.dumps(s, ensure_ascii=False)[:900])
        c = s['cards'][0]
        ok('검색 결과 1명 · 카드 1장', s['n'] == 1 and '1명' in s['title'], (s['n'], s['title']))
        ok('맨 위 틱톡 → 페이스북 같은 20px 900', [x.split('|')[0] for x in c['nm']] == ['Jangmi🌹🌹', 'Napa Jang'] and all(x.endswith('|20px|900') for x in c['nm']), c['nm'])
        ok('틱톡 배지 = 블랙+핑크 · 페이스북 배지 = 블루 (SVG 아이콘 포함)',
           c['ntags'][0]['t'] == '틱톡' and c['ntags'][0]['bg'] == 'rgb(23, 24, 29)' and c['ntags'][0]['svg'] and
           c['ntags'][1]['t'] == '페이스북' and c['ntags'][1]['bg'] == 'rgb(24, 119, 242)' and c['ntags'][1]['svg'], c['ntags'])
        ok('검색 카드 도장 = 입금완료|발송 · 오른쪽 위(position absolute · top 9 · right 11) · 3px double · 기울기 · 투명도 .62',
           c['stamp'] and c['stamp']['text'] == '입금완료|발송' and c['stamp']['pos'] == 'absolute' and c['stamp']['cssTop'] == '9px' and c['stamp']['cssRight'] == '11px'
           and c['stamp']['bw'] in ('3px', '3.2px') and c['stamp']['bs'] == 'double' and abs(float(c['stamp']['op']) - 0.62) < 0.01 and 'matrix(' in c['stamp']['tr'], c['stamp'])
        ok('도장 글씨 `발송` 25px · 이름 오른쪽 여백(padding-right 86px)으로 안 가림', c['stamp']['bFont'] == '25px' and c['stamp']['namesPadR'] == '86px', c['stamp'])
        ok('하단 슬림 바 = `✅ 입금완료 · 발송` 알약 · 높이 34 · `🏦 카뱅 확인 · PONGKRAIKI` · 썸네일 0 · 힌트 0',
           c['bar'] and c['bar']['h'] == 34 and c['bar']['pill'] == '✅ 입금완료 · 발송' and '카뱅 확인 · PONGKRAIKI' in ' '.join(c['bar']['bank'].split())
           and len(c['bar']['thumbs']) == 0 and c['bar']['hint'] == '' and 'ship' in c['bar']['cls'], c['bar'])
        ok('검색 카드 data-v42="ship" · has-stamp', c['v42'] == 'ship' and c['hasStamp'] is True, (c['v42'], c['hasStamp']))
        ov2 = overflow(pg)
        ok('검색 결과 390px 가로 넘침 0', ov2['sw'] <= 390 and len(ov2['bad']) == 0, ov2)
        shot(pg, 'v44_search_napa_390.png')

        print('\n[6] 검색 "Meaw Meaw" — 입금/CS 정사각 썸네일 3개(27×27) · 탭 → 1장씩 v42zoom 확대')
        pg.fill('#v40Q', 'Meaw Meaw')
        pg.wait_for_timeout(600)
        s2 = pg.evaluate(SEARCH_JS)
        c2 = s2['cards'][0]
        print('   meaw:', json.dumps(c2['bar'], ensure_ascii=False)[:700], '| stamp:', c2['stamp'])
        th = c2['bar']['thumbs'] if c2['bar'] else []
        ok('Meaw Meaw 1명 · 썸네일 3개 = [입금(PAY2), CS 1/2(CS1), CS 2/2(CS2)] (레거시 단일 문자열 payShot 포함)',
           s2['n'] == 1 and [t['src'] for t in th] == [PAY2, CS1, CS2] and [t['cap'] for t in th] == ['입금 스샷', 'CS 스샷 1/2', 'CS 스샷 2/2'], [t['cap'] for t in th])
        ok('정사각 썸네일 27×27 · data-act=v42zoom · 힌트 `탭 → 1장씩 확대`',
           all(t['w'] == 27 and t['h'] == 27 and t['act'] == 'v42zoom' for t in th) and c2['bar']['hint'] == '탭 → 1장씩 확대', (th, c2['bar']['hint']))
        ok('입금 스샷 있으면 카뱅 알약 숨김 · 알약 `✅ 입금완료 · 발송` · 도장 있음', c2['bar']['bank'] == '' and c2['bar']['pill'] == '✅ 입금완료 · 발송' and c2['stamp'] and c2['stamp']['text'] == '입금완료|발송', c2['bar'])
        ov3 = overflow(pg)
        ok('Meaw 검색 390px 가로 넘침 0', ov3['sw'] <= 390 and len(ov3['bad']) == 0, ov3)
        shot(pg, 'v44_search_meaw_390.png')
        pg.locator('#dStaffPackBody .v40-card .v42-thumb').nth(0).click()
        pg.wait_for_timeout(350)
        z1 = pg.evaluate(ZOOM_JS)
        ok('입금 썸네일 클릭 → 그 1장만 확대(PAY2) · 캡션 `입금 스샷`', z1['open'] and z1['src'] == PAY2 and z1['cap'] == '입금 스샷' and z1['vis'], {k: (v[:50] if isinstance(v, str) else v) for k, v in z1.items()})
        shot(pg, 'v44_zoom_pay_390.png')
        pg.click('#zoomClose')
        pg.wait_for_timeout(250)
        pg.locator('#dStaffPackBody .v40-card .v42-thumb').nth(1).click()
        pg.wait_for_timeout(350)
        z2 = pg.evaluate(ZOOM_JS)
        ok('CS 스샷 1/2 클릭 → 정확히 CS1 · 캡션 `CS 스샷 1/2`', z2['open'] and z2['src'] == CS1 and z2['cap'] == 'CS 스샷 1/2', z2['cap'])
        pg.click('#zoomClose')
        pg.wait_for_timeout(250)
        pg.locator('#dStaffPackBody .v40-card .v42-thumb').nth(2).click()
        pg.wait_for_timeout(350)
        z3 = pg.evaluate(ZOOM_JS)
        ok('CS 스샷 2/2 클릭 → 정확히 CS2 · 캡션 `CS 스샷 2/2`', z3['open'] and z3['src'] == CS2 and z3['cap'] == 'CS 스샷 2/2', z3['cap'])
        pg.click('#zoomClose')
        pg.wait_for_timeout(250)
        ok('확대창 닫힘', pg.evaluate("!document.getElementById('zoom').classList.contains('open')") is True)

        print('\n[7] 검색 카드 등급별 — 킵(주황 도장) · 입금완료(알약만) · 바트/주장확인(작은 점선) · 미확인(도장·바 없음) · 옛 형식(paid+delivery → 발송)')
        byname = {}
        for q in ('Da', 'Pim', 'Fon', 'Mint', 'Som', 'Bam', 'Ice'):
            pg.fill('#v40Q', q)
            pg.wait_for_timeout(550)
            ss = pg.evaluate(SEARCH_JS)
            hit = None
            for x in ss['cards']:
                if any(nm.split('|')[0] in (q, {'Da': 'Dahwan Buhung', 'Pim': 'Pimchanok S.', 'Fon': 'Fon T.', 'Mint': 'Mint S.', 'Som': 'Somchai K.', 'Bam': 'Bam C.', 'Ice': 'Ice N.'}[q]) for nm in x['nm']):
                    hit = x
                    break
            byname[q] = hit
            if hit is None:
                print('   MISS', q, ss['n'], [x['nm'] for x in ss['cards']][:3])
        d_ = byname.get('Da'); p_ = byname.get('Pim'); f_ = byname.get('Fon'); m_ = byname.get('Mint'); s_ = byname.get('Som'); b_ = byname.get('Bam'); i_ = byname.get('Ice')
        ok('Da(킵) — 도장 입금완료|킵(주황) · 알약 `✅ 입금완료 · 킵` · 🏦 카뱅 확인 · MOHTUA SUP',
           d_ and d_['stamp'] and d_['stamp']['text'] == '입금완료|킵' and 'keep' in d_['stamp']['cls'] and d_['bar']['pill'] == '✅ 입금완료 · 킵' and 'MOHTUA SUP' in d_['bar']['bank'], d_ and d_['bar'])
        ok('Pim(입금완료 말 없음) — 도장 없음 · 알약 `✅ 입금완료` · 카뱅 0',
           p_ and p_['stamp'] is None and p_['bar'] and p_['bar']['pill'] == '✅ 입금완료' and p_['bar']['bank'] == '', p_ and (p_['stamp'], p_['bar']))
        ok('Fon(옛 tag check + note 바트) — 작은 점선 도장 `바트 확인` · 작은 줄', f_ and f_['stamp'] and f_['stamp']['text'] == '바트 확인' and 'baht' in f_['stamp']['cls'] and f_['bar']['tiny'] == '바트 확인', f_ and f_['stamp'])
        ok('Mint(입금주장 확인) — 작은 점선 도장 `입금주장 확인`', m_ and m_['stamp'] and m_['stamp']['text'] == '입금주장 확인' and 'claim' in m_['stamp']['cls'], m_ and m_['stamp'])
        ok('Som(미입금)·Ice(AI 없음) — 도장·하단줄 넣지 않음 (빈칸)', s_ and s_['stamp'] is None and s_['bar'] is None and i_ and i_['stamp'] is None and i_['bar'] is None, (s_ and s_['stamp'], i_ and i_['stamp']))
        ok('Bam(옛 형식 tag paid + delivery true) — v42StateOf 폴백으로 `입금완료|발송`', b_ and b_['stamp'] and b_['stamp']['text'] == '입금완료|발송' and b_['bar']['pill'] == '✅ 입금완료 · 발송', b_ and b_['stamp'])
        ok('검색 카드 v40 회귀 — 🧾 구매기록 · 총 N건 · 하단 합계 · 택배비 문구 0',
           p_ and '🧾 구매기록' in p_['hh'] and '총 ' in p_['hh'] and p_['total'].startswith('총 ') and '택배비' not in p_['text'], p_ and (p_['hh'], p_['total']))

        print('\n[8] 지난 날짜(어제) — 소급 백필 옛 형식(date=어제 · 대소문자 혼합 키) 도장 노출')
        pg.fill('#v40Q', '')
        pg.wait_for_timeout(300)
        pg.click('#dYdayBtn')
        pg.wait_for_timeout(1500)
        yd = pg.evaluate("""() => {
          const body = document.getElementById('dStaffPackBody');
          const cards = Array.from(body.querySelectorAll('.v35-pcard'));
          return { lbl: (document.getElementById('dDateLbl') || {}).innerText || '',
                   date: body.getAttribute('data-date') || '',
                   n: cards.length,
                   cards: cards.map(c => ({ key: c.getAttribute('data-key'), v42: c.getAttribute('data-v42'), name: (c.querySelector('.pc-id') || {}).innerText || '',
                     stamp: (c.querySelector('.stamp-wm') || {}).innerText ? c.querySelector('.stamp-wm').innerText.split(String.fromCharCode(10)).join('|') : '',
                     pill: (c.querySelector('.v42-wm') || {}).innerText || '', tiny: (c.querySelector('.v42-tinywm') || {}).innerText || '' })),
                   text: body.innerText };
        }""")
        print('   yday:', json.dumps(yd, ensure_ascii=False)[:900])
        ykeys = {x['key']: x for x in yd['cards']}
        ok('어제 날짜로 전환 (12/29 등) · 카드 3장', ('/' in yd['lbl']) and yd['n'] == 3, (yd['lbl'], yd['n']))
        nok = ykeys.get('fb:nok n.'); koy = ykeys.get('fb:koy k.'); jun = ykeys.get('fb:june j.')
        ok('Nok — 옛 형식(paid+delivery) → `입금완료|발송` 도장 · 알약 도장 노출 (대소문자 혼합 키 fb:Nok N. 매칭)',
           nok and nok['v42'] == 'ship' and nok['stamp'] == '입금완료|발송' and nok['pill'] == '✅ 입금완료 · 발송', nok)
        ok('Koy — 옛 tag check + note 바트 → `바트 확인` 도장', koy and koy['v42'] == 'baht' and koy['stamp'] == '바트 확인' and koy['tiny'] == '바트 확인', koy)
        ok('June — 주소 있어도 keep 우선 → `입금완료|킵` 도장', jun and jun['v42'] == 'keep' and jun['stamp'] == '입금완료|킵', jun)
        ov4 = overflow(pg)
        ok('어제 보드 390px 가로 넘침 0', ov4['sw'] <= 390 and len(ov4['bad']) == 0, ov4)
        shot(pg, 'v44_yday_stamps_390.png')
        pg.click('#dTodayBtn')
        pg.wait_for_timeout(1200)
        ok('오늘 버튼 → 오늘 복귀', ('/' in pg.evaluate("(document.getElementById('dDateLbl')||{}).innerText||''")))

        print('\n[9] 한국어 → ไทย — 도장·알약·뱅크·팝업 버튼 자동 전환')
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(800)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
        pg.fill('#v40Q', 'Napa Jang')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=20000)
        pg.wait_for_timeout(600)
        st = pg.evaluate(SEARCH_JS)
        ct = st['cards'][0]
        print('   th:', json.dumps({'stamp': ct['stamp'] and ct['stamp']['text'], 'bar': ct['bar'] and (ct['bar']['pill'], ct['bar']['bank'])}, ensure_ascii=False))
        ok('태국어: 도장 = โอนแล้ว|ส่งเลย · 알약 `✅ โอนแล้ว · ส่งเลย` · `🏦 เช็ก KakaoBank · PONGKRAIKI`',
           ct['stamp'] and ct['stamp']['text'] == 'โอนแล้ว|ส่งเลย' and ct['bar']['pill'] == '✅ โอนแล้ว · ส่งเลย' and 'เช็ก KakaoBank · PONGKRAIKI' in ' '.join(ct['bar']['bank'].split()), (ct['stamp'], ct['bar']))
        ok('태국어: 배지 문구 ติ๊กต็อก / Facebook (기존 용어)', ct['ntags'][0]['t'] == 'ติ๊กต็อก' and ct['ntags'][1]['t'] == 'Facebook', [x['t'] for x in ct['ntags']])
        pg.fill('#v40Q', 'Meaw Meaw')
        pg.wait_for_timeout(600)
        sm = pg.evaluate(SEARCH_JS)['cards'][0]
        ok('태국어: 썸네일 캡션 สลิปโอนเงิน / แชท CS 1/2 · 2/2 · 힌트 태국어',
           [t['cap'] for t in sm['bar']['thumbs']] == ['สลิปโอนเงิน', 'แชท CS 1/2', 'แชท CS 2/2'] and 'แตะ' in sm['bar']['hint'], (sm['bar']['thumbs'], sm['bar']['hint']))
        ovt = overflow(pg)
        ok('태국어 검색 390px 가로 넘침 0', ovt['sw'] <= 390 and len(ovt['bad']) == 0, ovt)
        shot(pg, 'v44_search_th_390.png')
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(400)
        pg.click('.d-seg b[data-l="en"]')
        pg.wait_for_timeout(800)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(500)
        pg.fill('#v40Q', 'Napa Jang')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=20000)
        pg.wait_for_timeout(500)
        ce = pg.evaluate(SEARCH_JS)['cards'][0]
        ok('영어: 도장 = PAID|SHIP · 알약 `✅ PAID · SHIP` · `🏦 KBank check · PONGKRAIKI`',
           ce['stamp'] and ce['stamp']['text'] == 'PAID|SHIP' and ce['bar']['pill'] == '✅ PAID · SHIP' and 'KBank check · PONGKRAIKI' in ' '.join(ce['bar']['bank'].split()), (ce['stamp'], ce['bar']))
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(300)
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(800)

        print('\n[10] 사장 모드 3535 — ① 택배포장 검색 카드도 같은 v44 · 사장 검색칸')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)
        for ch in '3535':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_timeout(900)
        if pg.locator('#dV44Notice').count():
            pg.click('#dV44Notice .v44-ok')
            pg.wait_for_timeout(250)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_selector('#dOwnerMain #dOwnerPackBody .v35-pcard, #dOwnerMain #dOwnerPackBody .v35-packempty', timeout=20000)
        pg.wait_for_timeout(700)
        pg.fill('#v40Q', 'Meaw Meaw')
        pg.wait_for_selector('#dOwnerPackBody .v40-card', timeout=20000)
        pg.wait_for_timeout(600)
        so = pg.evaluate(SEARCH_JS)
        co = so['cards'][0] if so and so['cards'] else None
        ok('사장 ① 택배포장 검색 카드 — 도장·썸네일 3개·뱅크 없음', bool(co) and co['stamp'] and co['stamp']['text'] == '입금완료|발송' and len(co['bar']['thumbs']) == 3, co and co['bar'])
        ovo = overflow(pg)
        ok('사장 검색 390px 가로 넘침 0', ovo['sw'] <= 390 and len(ovo['bad']) == 0, ovo)
        shot(pg, 'v44_owner_search_390.png')

        print('\n[11] 320px — 가로 넘침 0 · 도장·배지 안 겹침 · 썸네일 25px')
        ctx2 = mkctx(br, 320, 720)
        pg2 = ctx2.new_page()
        attach(pg2, '320')
        seed_and_login(pg2, '1515')
        ok('320px: 공지 팝업 열림 · 넘침 0', notice_state(pg2).get('open') is True and notice_state(pg2).get('sw', 999) <= 320, notice_state(pg2).get('sw'))
        shot(pg2, 'v44_notice_320.png')
        dismiss_notice(pg2)
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg2.wait_for_timeout(700)
        pg2.fill('#v40Q', 'Meaw Meaw')
        pg2.wait_for_selector('#dStaffPackBody .v40-card', timeout=20000)
        pg2.wait_for_timeout(600)
        o320 = overflow(pg2)
        ok('320px: 검색 카드 가로 넘침 0', o320['sw'] <= 320 and len(o320['bad']) == 0, o320)
        s320 = pg2.evaluate(SEARCH_JS)['cards'][0]
        ok('320px: 도장·알약·썸네일 3개(25×25) 유지', s320['stamp'] and s320['stamp']['text'] == '입금완료|발송' and len(s320['bar']['thumbs']) == 3 and s320['bar']['thumbs'][0]['w'] == 25, s320['bar']['thumbs'][:1])
        shot(pg2, 'v44_search_320.png')
        ctx2.close()

        print('\n[12] 저장 0 · 오류 0')
        ok('lsSet(서버 저장) 0회 — 공지 flag 도 서버로 안 감', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))
        ok('readShopColl 는 읽기만 (sales·keep·items·cs·kv)',
           pg.evaluate("window.__v44reads.filter(x => /write|set|update/i.test(x)).length") == 0)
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
