#!/usr/bin/env python3
"""🔧 드림택배 v45 로컬 실전 점검 — 아침포장 카드 🔍 옆 📋 페북 아이디 원탭 복사 버튼

· (1) 버전 v45 · 코드(pc-copy · v45copy · drCopyText · NOID) · v44 이하 기능 유지
· (2) 아침포장 카드: .pc-find 바로 오른쪽에 .pc-copy (DOM 순서 · 30×30 원형 · 같은 줄 가로 정렬)
· (3) 버튼 클릭 → 클립보드에 그 손님의 페이스북 아이디 "정확히 그 문자열만" · 토스트 `📋 복사됨! / คัดลอกแล้ว!` · 카드 접힘/검색 이동 없음(stopPropagation)
· (4) 따옴표·& 들어간 페북 아이디도 이스케이프 그대로 정확히 복사
· (5) 페북 아이디가 없는(틱톡만) 카드에는 📋 버튼 없음
· (6) 클립보드 API 거부 → execCommand('copy') 폴백 · 둘 다 실패 → 실패 토스트
· (7) 한↔태↔영 aria-label · 태국어/영어 토스트
· (8) 사장 3535 ① 택배포장에서도 같은 📋 버튼 · 클릭 복사
· (9) 320px 가로 넘침 0 · 버튼 30×30 유지
· (10) lsSet(서버 저장) 0회 · 콘솔/pageerror 0
· Firebase 등 외부 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀 · 쓰기 0).
"""
import datetime
import http.server
import json
import os
import socketserver
import threading

LIB = ":".join(p for p in ["/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu", "/workspace/.pwlibs/root/usr/lib"] if os.path.isdir(p))
if LIB:
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = '/workspace/work/_dd_v45_1231/local'
os.makedirs(SHOTS, exist_ok=True)
PORT = 8876
URL = 'http://127.0.0.1:%d/index.html' % PORT
BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com', 'google-analytics.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY_D = datetime.datetime.now(KST).date()
d0 = TODAY_D.isoformat()
d1 = (TODAY_D + datetime.timedelta(days=-1)).isoformat()


def sale(sid, no, fb, tt, amount, date, **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': 'unpaid', 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


# 오늘 — 카드에 페북 아이디 있는 손님 · 따옴표/& 섞인 손님 · 틱톡만 있는 손님
CUST = [
    ('Som', 'Somchai K.', 11000, 'unpaid', {'tag': 'none', 'payStatus': 'unpaid', 'delivery': False, 'cs': True, 'note': '미입금'}),
    ('Fon', 'Fon T.', 17000, 'unpaid', {'tag': 'check', 'delivery': True, 'cs': False, 'note': '바트 결제 확인 필요'}),
    ('Pim', 'Pimchanok S.', 13000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': '', 'delivery': False, 'cs': True, 'note': '입금완료'}),
    ('Da', 'Dahwan Buhung', 17000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'keep', 'depositName': 'MOHTUA SUP', 'delivery': False, 'keep': True, 'note': '입금완료 · ฝากเก็บ'}),
    ('Mint', 'Mint S.', 21000, 'unpaid', {'tag': 'check', 'payStatus': 'claim_check', 'delivery': False, 'note': '완료화면 슬립 있음'}),
    ('Jangmi🌹🌹', 'Napa Jang', 23000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'depositName': 'PONGKRAIKI',
                                                'delivery': True, 'cs': True, 'note': '입금확인 카뱅 PONGKRAIKI'}),
    ('Bam', 'Bam C.', 8000, 'paid', {'tag': 'paid', 'delivery': True, 'cs': False, 'note': '입금완료 · 옛 형식'}),
    ('Meaw Meaw', 'Meaw Meaw', 36000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'depositName': 'MEAW MEAW',
                                               'delivery': True, 'cs': True, 'note': '입금확인'}),
    ('Ice', 'Ice N.', 11000, 'unpaid', None),
    ('NookTT', 'Nook "Ja" & Co', 14000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'delivery': True, 'cs': False, 'note': '따옴표·& 포함 페북 아이디'}),
    ('OnlyTik', '-', 9000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'delivery': True, 'cs': False, 'note': '틱톡만 · 페북 없음'}),
]

SALES = []
AI = {}
for i, (tt, fb, amt, paid, ai) in enumerate(CUST):
    sid = 's_v45_%d' % i
    SALES.append(sale(sid, str(i + 1), fb, tt, amt, d0, paid=paid))
    if ai:
        e = dict(ai)
        e['date'] = d0
        AI['fb:' + fb.lower()] = e
AI['tt:onlytik'] = {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'delivery': True, 'cs': False, 'note': '틱톡만', 'date': d0}

SALES.append(sale('s_v45_y0', '1', 'Nok N.', 'Nok', 12000, d1, paid='paid'))
AI['fb:nok n.'] = {'tag': 'paid', 'delivery': True, 'cs': False, 'note': '옛 형식', 'date': d1}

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
    try:
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='http://127.0.0.1:%d' % PORT)
    except Exception:
        pass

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
      window.__v45reads = [];
      window.__ls = 0;
      if (window.DDCloud) window.DDCloud.readShopColl = function (shop, coll) {
        window.__v45reads.push(shop + '/' + coll);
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
    pg.wait_for_timeout(1000)


def dismiss_notice(pg):
    if pg.evaluate("!!document.getElementById('dV44Notice')"):
        pg.click('#dV44Notice .v44-ok')
        pg.wait_for_timeout(250)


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


PACK_JS = r"""() => {
  const body = (document.querySelector('#dStaffPackBody') || document.querySelector('#dOwnerPackBody'));
  if (!body) return null;
  const cs = e => e ? getComputedStyle(e) : null;
  const r = e => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height), Math.round(b.right), Math.round(b.bottom)]; };
  const cards = Array.from(body.querySelectorAll('.v35-pcard'));
  return {
    n: cards.length,
    cards: cards.map(c => {
      const fb = c.querySelector('.pc-fbpill b');
      const find = c.querySelector('.pc-find');
      const copy = c.querySelector('.pc-copy');
      const badges = Array.from(c.querySelectorAll('.pc-badges > *')).map(e => (e.className || e.tagName) + ':' + (e.innerText || '').trim().slice(0, 24));
      return {
        key: c.getAttribute('data-key'),
        tt: (c.querySelector('.pc-id') || {}).innerText || '',
        fb: fb ? fb.innerText : '',
        find: find ? { act: find.getAttribute('data-act'), q: find.getAttribute('data-q'), aria: find.getAttribute('aria-label'), rect: r(find), fs: cs(find).fontSize, br: cs(find).borderRadius } : null,
        copy: copy ? { act: copy.getAttribute('data-act'), q: copy.getAttribute('data-q'), aria: copy.getAttribute('aria-label'), txt: copy.innerText, rect: r(copy),
                       fs: cs(copy).fontSize, br: cs(copy).borderRadius, border: cs(copy).borderTopWidth + ' ' + cs(copy).borderTopStyle, bg: cs(copy).backgroundColor, tag: copy.tagName } : null,
        adj: (find && copy) ? (find.nextElementSibling === copy) : null,
        badges: badges
      };
    })
  };
}"""


def click_copy(pg, fb):
    """fb 문자열로 그 카드의 .pc-copy 를 실제 클릭한다."""
    res = pg.evaluate("""(fb) => {
      const body = (document.querySelector('#dStaffPackBody') || document.querySelector('#dOwnerPackBody'));
      const cards = Array.from(body.querySelectorAll('.v35-pcard'));
      for (const c of cards) {
        const b = c.querySelector('.pc-fbpill b');
        if (b && b.innerText === fb) {
          const btn = c.querySelector('.pc-copy');
          if (!btn) return 'no-btn';
          window.__lastCopyEl = btn;
          return 'ok';
        }
      }
      return 'no-card';
    }""", fb)
    if res != 'ok':
        return res
    pg.evaluate("() => window.__lastCopyEl.scrollIntoView({ block: 'center' })")
    pg.wait_for_timeout(120)
    box = pg.evaluate("(() => { const b = window.__lastCopyEl.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; })()")
    pg.mouse.click(box['x'], box['y'])
    pg.wait_for_timeout(250)
    return 'ok'


def toast_state(pg):
    return pg.evaluate("() => { const t = document.getElementById('toast'); return { txt: (t || {}).textContent || '', show: !!(t && t.classList.contains('show')) }; }")


def read_clip(pg):
    return pg.evaluate("() => navigator.clipboard.readText()")


def main():
    print('\n[0] 버전 · 코드')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v45', '<meta name="app-version" content="v45" />' in idx)
    ok('index.html <html data-app-version="v45"> · manifest ?v=45 · sw ?v=45',
       'data-app-version="v45"' in idx and 'manifest.webmanifest?v=45' in idx and "sw.js?v=45" in idx)
    ok('sw.js 캐시 = dream-delivery-v45', "const CACHE = 'dream-delivery-v45';" in sw)
    ok('v45 코드 (pc-copy · v45copy · data-act="v45copy" · v45_copy_aria · NOID)',
       all(x in idx for x in ('.pc-copy', 'v45copy', 'data-act="v45copy"', 'v45_copy_aria')))
    ok('v44 이하 유지 (v40AiMap · v42StampOf · v44notice · v43 안전 가드)',
       all(x in idx for x in ('function v40AiMap', 'function v42StampOf', 'v44notice', "var OWN_PREFIXES = ['fbcs_', 'dd_', 'del_', 'ddt_'];", 'function isOwnKey')))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'main')
        seed_and_login(pg, '1515')
        dismiss_notice(pg)
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_timeout(900)
        if pg.locator('#dStaffPackBody .v35-retry').count():
            pg.click('#dStaffPackBody .v35-retry')
            pg.wait_for_timeout(900)
        pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(800)
        p = pg.evaluate(PACK_JS)
        print('   cards:', [(c['tt'], c['fb'], bool(c['copy'])) for c in p['cards']])
        ok('오늘 아침포장 카드 11장', p['n'] == 11, p['n'])

        print('\n[1] 🔍 바로 옆(우측) 📋 — 위치 · DOM 순서 · 같은 30×30 원형')
        napa = next(c for c in p['cards'] if c['fb'] == 'Napa Jang')
        ok('Napa Jang 카드 — .pc-find · .pc-copy 있음 · .pc-copy 가 .pc-find 의 바로 다음 형제(DOM 순서)',
           napa['find'] and napa['copy'] and napa['adj'] is True, (napa['find'], napa['copy'], napa['adj']))
        ok('📋 = data-act "v45copy" · data-q "Napa Jang" · 글자 📋 · aria-label "페이스북 아이디 복사" · <button>',
           napa['copy']['act'] == 'v45copy' and napa['copy']['q'] == 'Napa Jang' and napa['copy']['txt'] == '📋'
           and napa['copy']['aria'] == '페이스북 아이디 복사' and napa['copy']['tag'] == 'BUTTON', napa['copy'])
        ok('📋 크기 = 🔍 와 동일 30×30 · border-radius 50% · 🔍 의 오른쪽에 나란히 · 같은 높이(세로 중심 차 ≤ 1px)',
           napa['copy']['rect'][2] == 30 and napa['copy']['rect'][3] == 30 and napa['find']['rect'][2] == 30 and napa['find']['rect'][3] == 30
           and napa['copy']['br'] == '50%' and '50%' in napa['find']['br']
           and napa['copy']['rect'][0] >= napa['find']['rect'][4]
           and abs((napa['copy']['rect'][1] + 15) - (napa['find']['rect'][1] + 15)) <= 1,
           (napa['find']['rect'], napa['copy']['rect'], napa['copy']['br']))
        ok('배지 줄 순서 = 개수 · 페북 · 🔍 · 📋 · 입금상태', [b.split(':')[0].split(' ')[0] for b in napa['badges']] == ['pc-cnt', 'pc-fbpill', 'pc-find', 'pc-copy', 'pc-state'], napa['badges'])
        fb_cards = [c for c in p['cards'] if c['fb']]
        ok('페북 아이디 있는 카드 10장 전부 📋 버튼 있음 (data-q = 페북 아이디 정확히)', len(fb_cards) == 10 and all(c['copy'] and c['copy']['q'] == c['fb'] for c in fb_cards), [(c['fb'], c['copy'] and c['copy']['q']) for c in fb_cards])
        only = next(c for c in p['cards'] if c['tt'] == 'OnlyTik')
        ok('틱톡만 있는 카드(페북 없음) — 🔍 는 있고 📋 는 없음', only['find'] is not None and only['copy'] is None, only)
        ov = overflow(pg)
        ok('390px 가로 넘침 0 (📋 추가 후에도)', ov['sw'] <= 390 and len(ov['bad']) == 0, ov)
        shot(pg, 'v45_pack_390.png')

        print('\n[2] 실제 클릭 → 클립보드에 페북 아이디만 정확히 · 토스트 · 카드 오작동 없음')
        pg.evaluate("() => navigator.clipboard.writeText('__BEFORE__')")
        before_cnt = pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard').length")
        r1 = click_copy(pg, 'Napa Jang')
        t1 = toast_state(pg)
        cl1 = read_clip(pg)
        print('   click:', r1, '| toast:', t1, '| clip:', repr(cl1))
        ok('Napa Jang 📋 클릭 → 클립보드 = "Napa Jang" (정확히 그 문자열만)', r1 == 'ok' and cl1 == 'Napa Jang', (r1, cl1))
        ok('토스트 `📋 복사됨! / คัดลอกแล้ว!` 표시', t1['show'] and t1['txt'] == '📋 복사됨! / คัดลอกแล้ว!', t1)
        st_after = pg.evaluate("""() => ({ pack: !document.getElementById('dStaffPack').hidden, results: document.querySelectorAll('#dStaffPackBody .v40-card').length,
            q: (document.getElementById('v40Q') || {}).value || '', cards: document.querySelectorAll('#dStaffPackBody .v35-pcard').length,
            sameKey: (document.querySelector('#dStaffPackBody .v35-pcard[data-key]') || {}).getAttribute ? document.querySelector('#dStaffPackBody .v35-pcard').getAttribute('data-key') : '' })""")
        ok('카드 그대로 (접힘·검색 이동 없음 · 검색칸 빈칸 유지 · 카드 수 그대로 · 결과 화면 안 뜸)',
           st_after['pack'] is True and st_after['results'] == 0 and st_after['q'] == '' and st_after['cards'] == before_cnt, st_after)
        ok('클릭 1회당 lsSet(서버 저장) 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))

        print('\n[3] 따옴표·& 들어간 페북 아이디 — 이스케이프 그대로 정확히 복사')
        nook = next(c for c in p['cards'] if c['tt'] == 'NookTT')
        ok('data-q 속성 = Nook "Ja" & Co 원문 그대로', nook['copy'] and nook['copy']['q'] == 'Nook "Ja" & Co', nook['copy'])
        pg.evaluate("() => navigator.clipboard.writeText('__BEFORE__')")
        r2 = click_copy(pg, 'Nook "Ja" & Co')
        cl2 = read_clip(pg)
        ok('클릭 → 클립보드 = Nook "Ja" & Co 그대로', r2 == 'ok' and cl2 == 'Nook "Ja" & Co', (r2, cl2))

        print('\n[4] 클립보드 API 거부 → execCommand("copy") 폴백 · 둘 다 실패 → 실패 토스트')
        pg.evaluate("""() => {
          window.__origW = navigator.clipboard.writeText.bind(navigator.clipboard);
          navigator.clipboard.writeText = function () { return Promise.reject(new Error('blocked')); };
          window.__execCalls = [];
          var oe = document.execCommand.bind(document);
          document.execCommand = function (cmd) { window.__execCalls.push(cmd); return oe(cmd); };
        }""")
        pg.evaluate("() => navigator.clipboard.writeText('__KEEP__').catch(() => {})")
        r3 = click_copy(pg, 'Pimchanok S.')
        pg.wait_for_timeout(350)
        t3 = toast_state(pg)
        ex = pg.evaluate("window.__execCalls.slice()")
        print('   fallback:', r3, ex, t3)
        ok('writeText 거부 → execCommand("copy") 호출 · 성공 토스트', r3 == 'ok' and 'copy' in ex and t3['txt'] == '📋 복사됨! / คัดลอกแล้ว!', (ex, t3))
        pg.evaluate("""() => { document.execCommand = function () { return false; }; }""")
        r4 = click_copy(pg, 'Pimchanok S.')
        pg.wait_for_timeout(400)
        t4 = toast_state(pg)
        ok('둘 다 실패 → 실패 안내 토스트 (복사됨 아님)', r4 == 'ok' and t4['show'] and '복사가 막혔어요' in t4['txt'], t4)
        pg.evaluate("""() => { navigator.clipboard.writeText = window.__origW; }""")

        print('\n[5] 한 ↔ 태 ↔ 영 — aria-label · 토스트')
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(900)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
        pth = pg.evaluate(PACK_JS)
        nth = next(c for c in pth['cards'] if c['fb'] == 'Napa Jang')
        ok('태국어: aria-label "คัดลอกชื่อ Facebook" · data-q 그대로 · 30×30', nth['copy'] and nth['copy']['aria'] == 'คัดลอกชื่อ Facebook' and nth['copy']['q'] == 'Napa Jang' and nth['copy']['rect'][2] == 30, nth['copy'])
        pg.evaluate("() => navigator.clipboard.writeText('__BEFORE__')")
        r5 = click_copy(pg, 'Napa Jang')
        t5 = toast_state(pg)
        ok('태국어: 클릭 → 클립보드 "Napa Jang" · 토스트 `📋 복사됨! / คัดลอกแล้ว!`', r5 == 'ok' and read_clip(pg) == 'Napa Jang' and t5['txt'] == '📋 복사됨! / คัดลอกแล้ว!', (r5, t5))
        pg.click('.d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
        pen = pg.evaluate(PACK_JS)
        nen = next(c for c in pen['cards'] if c['fb'] == 'Napa Jang')
        ok('영어: aria-label "Copy Facebook ID"', nen['copy'] and nen['copy']['aria'] == 'Copy Facebook ID', nen['copy'])
        pg.evaluate("() => navigator.clipboard.writeText('__BEFORE__')")
        r6 = click_copy(pg, 'Napa Jang')
        t6 = toast_state(pg)
        ok('영어: 클릭 → 클립보드 "Napa Jang" · 토스트 `📋 Copied!`', r6 == 'ok' and read_clip(pg) == 'Napa Jang' and t6['txt'] == '📋 Copied!', (r6, t6))
        shot(pg, 'v45_pack_en_390.png')
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(800)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(500)

        print('\n[6] 사장 모드 3535 — ① 택배포장 카드에도 같은 📋 · 클릭 복사')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)
        for ch in '3535':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_timeout(900)
        if pg.evaluate("!!document.getElementById('dV44Notice')"):
            pg.click('#dV44Notice .v44-ok')
            pg.wait_for_timeout(250)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_selector('#dOwnerMain #dOwnerPackBody .v35-pcard, #dOwnerMain #dOwnerPackBody .v35-packempty', timeout=20000)
        pg.wait_for_timeout(700)
        po = pg.evaluate(PACK_JS)
        napa_o = next((c for c in po['cards'] if c['fb'] == 'Napa Jang'), None)
        ok('사장 ① 택배포장 — Napa Jang 카드 📋 (🔍 바로 다음 · 30×30 · data-q="Napa Jang")',
           bool(napa_o) and napa_o['copy'] is not None and napa_o['adj'] is True and napa_o['copy']['q'] == 'Napa Jang' and napa_o['copy']['rect'][2] == 30, napa_o and napa_o['copy'])
        pg.evaluate("() => navigator.clipboard.writeText('__BEFORE__')")
        r7 = click_copy(pg, 'Napa Jang')
        ok('사장 카드 📋 클릭 → 클립보드 "Napa Jang" · 토스트', r7 == 'ok' and read_clip(pg) == 'Napa Jang' and toast_state(pg)['txt'] == '📋 복사됨! / คัดลอกแล้ว!', (r7, toast_state(pg)))
        ovo = overflow(pg)
        ok('사장 보드 390px 가로 넘침 0', ovo['sw'] <= 390 and len(ovo['bad']) == 0, ovo)
        shot(pg, 'v45_owner_pack_390.png')

        print('\n[7] 320px — 가로 넘침 0 · 📋 30×30 · 클릭 복사')
        ctx2 = mkctx(br, 320, 720)
        pg2 = ctx2.new_page()
        attach(pg2, '320')
        seed_and_login(pg2, '1515')
        dismiss_notice(pg2)
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg2.wait_for_timeout(700)
        p320 = pg2.evaluate(PACK_JS)
        n320 = next(c for c in p320['cards'] if c['fb'] == 'Napa Jang')
        ok('320px: 📋 30×30 유지 · 🔍 다음 형제', n320['copy']['rect'][2] == 30 and n320['adj'] is True, n320['copy']['rect'])
        o320 = overflow(pg2)
        ok('320px: 가로 넘침 0', o320['sw'] <= 320 and len(o320['bad']) == 0, o320)
        r8 = click_copy(pg2, 'Napa Jang')
        ok('320px: 클릭 → 클립보드 "Napa Jang" · 토스트', r8 == 'ok' and read_clip(pg2) == 'Napa Jang' and toast_state(pg2)['txt'] == '📋 복사됨! / คัดลอกแล้ว!', (r8, toast_state(pg2)))
        shot(pg2, 'v45_pack_320.png')
        ctx2.close()

        print('\n[8] 저장 0 · 오류 0')
        ok('lsSet(서버 저장) 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))
        ok('readShopColl 는 읽기만', pg.evaluate("window.__v45reads.filter(x => /write|set|update/i.test(x)).length") == 0)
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
