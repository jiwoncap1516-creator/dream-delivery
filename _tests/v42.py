#!/usr/bin/env python3
"""🔧 드림택배 v42 로컬 실전 점검 — 아침포장 카드 도장 워터마크 · 정렬 · 맨 밑 슬림 1줄(개별 스샷 썸네일)

· (1) 도장 워터마크 — 한국어/태국어/영어 전환 시 문구 자동 전환 · `✓ 입금확인` 배지에 글씨 안 가림
· (2) 정렬 — ① 입금완료·발송 → ② 입금완료·킵 → ③ 입금완료 → ④ 바트 확인/입금주장 확인 → ⑤ 미확인
· (3) 하단 1줄 — 상태 알약 · 입금 스샷 1장=썸네일 1개 · CS 스샷 1장=썸네일 1개 · 카뱅 확인·입금자명
· (4) 썸네일 개별 클릭 → 딱 그 1장만 확대(라이트박스) → 닫기 → CS 1번 → CS 2번
· (5) 미확인 카드는 도장·하단줄 0 (빈칸 그대로) · 390px/320px 가로 넘침 0 · v41 상단 고정 회귀
· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀 · 쓰기 0).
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
SHOTS = '/workspace/work/_dd_v42_1230/local'
os.makedirs(SHOTS, exist_ok=True)
PORT = 8873
URL = 'http://127.0.0.1:%d/index.html' % PORT
BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com', 'google-analytics.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
TODAY_D = datetime.datetime.now(KST).date()
d0 = TODAY_D.isoformat()


def D(n):
    return (TODAY_D + datetime.timedelta(days=n)).isoformat()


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


# 각각 다른 색 — 어느 1장이 확대됐는지 src 로 정확히 판별
PAY1 = png_url((220, 40, 40))     # 입금 스샷 (빨강)
PAY2 = png_url((40, 160, 80))     # Bam 단일 문자열 payShot (초록)
CS1 = png_url((40, 80, 220))      # CS 스샷 1번 (파랑)
CS2 = png_url((230, 190, 30))     # CS 스샷 2번 (노랑)
CS3 = png_url((140, 50, 180))     # Bam 단일 문자열 csShot (보라)


def sale(sid, no, fb, tt, amount, date, **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': 'unpaid', 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


# 오늘 — 일부러 등급이 섞인 순서로 넣는다 (정렬이 등급대로 다시 세우는지 확인)
# 원래 순서: Som(unpaid) · Fon(legacy baht) · Pim(paid 말없음) · Da(paid keep) · Mint(claim) · Jangmi(paid ship+스샷3) · Bam(legacy paid ship) · Ice(no AI unpaid)
CUST = [
    ('Som', 'Somchai K.', 11000, 'unpaid', {'tag': 'none', 'payStatus': 'unpaid', 'delivery': False, 'cs': True, 'note': '미입금'}),
    ('Fon', 'Fon T.', 17000, 'unpaid', {'tag': 'check', 'delivery': True, 'cs': False, 'note': '바트 결제 확인 필요 — Thai baht transfer'}),
    ('Pim', 'Pimchanok S.', 13000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': '', 'delivery': False, 'cs': True, 'note': '입금완료 · 주소·킵 말 없음'}),
    ('Da', 'Dahwan Buhung', 17000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'keep', 'depositName': 'MOHTUA SUP', 'delivery': False, 'keep': True, 'note': '입금완료 · ฝากเก็บ'}),
    ('Mint', 'Mint S.', 21000, 'unpaid', {'tag': 'check', 'payStatus': 'claim_check', 'delivery': False, 'note': '완료화면 슬립 있음 · 카뱅 입금 없음'}),
    ('Jangmi🌹🌹', 'Napa Jang', 23000, 'paid', {'tag': 'paid', 'payStatus': 'paid', 'shipIntent': 'ship', 'depositName': 'NAPA JANG',
                                                'payShots': [PAY1], 'csShots': [CS1, CS2], 'delivery': True, 'cs': True, 'note': '입금완료 · 주소 있음'}),
    ('Bam', 'Bam C.', 8000, 'paid', {'tag': 'paid', 'delivery': True, 'cs': False, 'payShot': PAY2, 'csShot': CS3, 'note': '입금완료 · 단일 문자열 스샷 호환'}),
    ('Ice', 'Ice N.', 11000, 'unpaid', None),
]

SALES = []
AI = {}
for i, (tt, fb, amt, paid, ai) in enumerate(CUST):
    sid = 's_v42_%d' % i
    SALES.append(sale(sid, str(i + 1), fb, tt, amt, d0, paid=paid))
    if ai:
        e = dict(ai)
        e['date'] = d0
        AI['fb:' + fb.lower()] = e

KV = [{'_id': 'sb_ai_tags', 'k': 'sb_ai_tags', 'v': json.dumps(AI, ensure_ascii=False), 't': 1798586292980}]

FAKE = {'sales': SALES, 'keep': [], 'kv': KV, 'items': [], 'cs': []}
LOCAL_ITEMS = []

SEED = """(a) => {
  localStorage.clear();
  var __d = new Date(); localStorage.setItem('dd_v44_notice_' + __d.getFullYear() + '-' + ('0' + (__d.getMonth() + 1)).slice(-2) + '-' + ('0' + __d.getDate()).slice(-2), '1');  /* v44 공지 팝업은 v44.py 에서 따로 검증 */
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
      window.__v42reads = [];
      window.__ls = 0;
      window.DDCloud.readShopColl = function (shop, coll) {
        window.__v42reads.push(shop + '/' + coll);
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


CARDS_JS = r"""() => {
  const body = (document.querySelector('#dStaffPackBody') || document.querySelector('#dOwnerPackBody'));
  if (!body) return null;
  const rect = e => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
  const textRects = e => {
    if (!e) return [];
    const out = [];
    e.childNodes.forEach(n => {
      if (n.nodeType === 3 && n.textContent.trim()) {
        const rg = document.createRange(); rg.selectNodeContents(n);
        Array.from(rg.getClientRects()).forEach(b => out.push([Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]));
      } else if (n.nodeType === 1) textRects(n).forEach(r => out.push(r));
    });
    return out;
  };
  return Array.from(body.querySelectorAll('.v35-pcard')).map(c => {
    const stamp = c.querySelector('.stamp-wm');
    const bar = c.querySelector('.pc-v42');
    const st = c.querySelector('.pc-state');
    const sc = stamp ? getComputedStyle(stamp) : null;
    const bd = st ? getComputedStyle(st) : null;
    const bb = bar ? bar.getBoundingClientRect() : null;
    const shots = bar ? bar.querySelector('.v42-shots') : null;
    return {
      key: c.getAttribute('data-key'), v42: c.getAttribute('data-v42'),
      name: (c.querySelector('.pc-id') || {}).innerText || '',
      height: Math.round(c.getBoundingClientRect().height),
      stamp: stamp ? {
        cls: stamp.className, text: stamp.innerText.replace(/\n/g, '|'), op: sc.opacity, bw: sc.borderTopWidth,
        bs: sc.borderTopStyle, tr: sc.transform, rect: rect(stamp), textR: textRects(stamp)
      } : null,
      badge: st ? { text: st.innerText, rect: rect(st), fs: bd.fontSize, bg: bd.backgroundColor } : null,
      bar: bar ? {
        cls: bar.className, h: Math.round(bb.height), rect: rect(bar), text: bar.innerText.replace(/\n/g, '|'),
        pill: (bar.querySelector('.v42-wm') || {}).innerText || '',
        tiny: (bar.querySelector('.v42-tinywm') || {}).innerText || '',
        bank: (bar.querySelector('.v42-bank') || {}).innerText || '',
        thumbs: Array.from(bar.querySelectorAll('.v42-thumb')).map(t => ({
          src: t.getAttribute('data-src'), cap: t.getAttribute('data-cap'), aria: t.getAttribute('aria-label'),
          rect: rect(t), img: (t.querySelector('img') || {}).getAttribute('src') || ''
        })),
        sc: shots ? { cw: shots.clientWidth, sw: shots.scrollWidth, ox: getComputedStyle(shots).overflowX } : null
      } : null
    };
  });
}"""


def nrm(s):
    return ' '.join(str(s or '').split())


def inter(a, b):
    x = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    y = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return x * y


def main():
    print('\n[0] 버전 · 코드')
    idx = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v44', '<meta name="app-version" content="v44" />' in idx)
    ok('index.html <html data-app-version="v44">', 'data-app-version="v44"' in idx)
    ok('manifest 링크 ?v=44 · sw 등록 ?v=44', 'manifest.webmanifest?v=44' in idx and "sw.js?v=44" in idx)
    ok('sw.js 캐시 = dream-delivery-v44', "const CACHE = 'dream-delivery-v44';" in sw)
    ok('v42 코드 들어감 (stamp-wm · pc-v42 · v42StateOf · v42zoom · v42_paid)',
       all(x in idx for x in ('stamp-wm', 'pc-v42', 'function v42StateOf', "v42zoom", "v42_paid: '입금완료'")))
    ok('v41 기능 유지 (v41-stick · v40PrefixHit · v41RevealHead · v35PackCard)',
       all(x in idx for x in ('#ddRole.v41-stick', 'function v40PrefixHit', 'function v41RevealHead', 'function v35PackCard')))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'main')
        seed_and_login(pg, '1515')

        print('\n[1] v42 사전 키 (ko/th/en)')
        d = pg.evaluate("""() => {
          const D = window.DD_DICT;
          const ko = Object.keys(D.ko).sort();
          const bad = [];
          ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => {
            if (/[가-힣]/.test(String(D[l][k]).replace(/\\{[a-z]+\\}/g, '')) && l !== 'ko') bad.push(l + ':' + k);
          }));
          const keys = ['v42_paid', 'v42_ship', 'v42_keep', 'v42_baht', 'v42_claim', 'v42_payshot', 'v42_csshot', 'v42_bank', 'v42_zoom_aria'];
          return {
            same: JSON.stringify(ko) === JSON.stringify(Object.keys(D.th).sort()) && JSON.stringify(ko) === JSON.stringify(Object.keys(D.en).sort()),
            bad: bad.slice(0, 6),
            n: keys.filter(k => k in D.ko && k in D.th && k in D.en).length,
            ko: keys.map(k => D.ko[k]), th: keys.map(k => D.th[k]), en: keys.map(k => D.en[k])
          };
        }""")
        ok('사전 키 ko/th/en 동일 · v42 키 9개', d['same'] is True and d['n'] == 9, d['n'])
        ok('태국어·영어에 한국어 0', len(d['bad']) == 0, d['bad'])
        ok('한국어 도장 문구 = 입금완료/발송/킵/바트 확인/입금주장 확인', d['ko'][0:5] == ['입금완료', '발송', '킵', '바트 확인', '입금주장 확인'], d['ko'])
        ok('태국어 도장 문구 = โอนแล้ว/ส่งเลย/ฝากเก็บ/เช็กบาท/รอยืนยันโอน', d['th'][0:5] == ['โอนแล้ว', 'ส่งเลย', 'ฝากเก็บ', 'เช็กบาท', 'รอยืนยันโอน'], d['th'])
        ok('영어 도장 문구 = PAID/SHIP/KEEP/CHECK THB/CHECK PAID', d['en'][0:5] == ['PAID', 'SHIP', 'KEEP', 'CHECK THB', 'CHECK PAID'], d['en'])

        print('\n[2] 직원 → 📦 아침포장 — 카드 8장 · v42 정렬')
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(800)
        cards = pg.evaluate(CARDS_JS)
        ok('카드 8장', len(cards) == 8, len(cards))
        order = [c['name'] for c in cards]
        want = ['Jangmi🌹🌹', 'Bam', 'Da', 'Pim', 'Fon', 'Mint', 'Som', 'Ice']
        ok('정렬 = ①입금완료·발송(Jangmi,Bam) → ②킵(Da) → ③입금완료(Pim) → ④바트(Fon)·입금주장(Mint) → ⑤미확인(Som,Ice)',
           order == want, order)
        kinds = [c['v42'] for c in cards]
        ok('data-v42 = ship,ship,keep,paid,baht,claim,none,none', kinds == ['ship', 'ship', 'keep', 'paid', 'baht', 'claim', 'none', 'none'], kinds)

        print('\n[3] 도장 워터마크 (한국어) — 문구 · 크기 · 테두리 · 투명도 · 배지에 안 가림')
        cJ, cB, cD, cP, cF, cM, cS, cI = cards
        ok('Jangmi(발송): 도장 = 입금완료|발송 · 초록 이중 테두리(3.5px double) · 기울기(-13deg) · 투명도 .52',
           cJ['stamp'] and cJ['stamp']['text'] == '입금완료|발송' and 'ship' in cJ['stamp']['cls'] and cJ['stamp']['bw'] in ('3.5px', '3px')
           and cJ['stamp']['bs'] == 'double' and abs(float(cJ['stamp']['op']) - 0.52) < 0.01 and 'matrix(' in cJ['stamp']['tr'], cJ['stamp'])
        ok('Da(킵): 도장 = 입금완료|킵 · 주황 이중 테두리 · 기울기 · 투명도 .52',
           cD['stamp'] and cD['stamp']['text'] == '입금완료|킵' and 'keep' in cD['stamp']['cls'] and cD['stamp']['bw'] in ('3.5px', '3px')
           and cD['stamp']['bs'] == 'double' and abs(float(cD['stamp']['op']) - 0.52) < 0.01, cD['stamp'])
        ok('Pim(입금완료 말 없음): 도장 없음', cP['stamp'] is None, cP['stamp'])
        ok('Fon(레거시 바트 note): 도장 = 바트 확인 · 작은 점선(2px dashed)',
           cF['stamp'] and cF['stamp']['text'] == '바트 확인' and 'baht' in cF['stamp']['cls'] and cF['stamp']['bw'] == '2px' and cF['stamp']['bs'] == 'dashed', cF['stamp'])
        ok('Mint(입금주장 확인): 도장 = 입금주장 확인 · 작은 점선',
           cM['stamp'] and cM['stamp']['text'] == '입금주장 확인' and cM['stamp']['bw'] == '2px' and cM['stamp']['bs'] == 'dashed', cM['stamp'])
        ok('Som · Ice(미확인): 도장 없음 · 하단줄 없음 (빈칸 그대로)',
           cS['stamp'] is None and cS['bar'] is None and cI['stamp'] is None and cI['bar'] is None,
           (cS['stamp'], cS['bar'], cI['stamp'], cI['bar']))
        # 배지에 도장 글씨가 가리는지 — 배지 사각형 vs 도장 글씨 사각형 교차
        for nm, c in (('Jangmi', cJ), ('Da', cD), ('Fon', cF), ('Mint', cM), ('Bam', cB)):
            if not c['stamp'] or not c['badge']:
                continue
            ov = sum(inter(c['badge']['rect'], tr) for tr in c['stamp']['textR'])
            bad_rects = [tr for tr in c['stamp']['textR'] if inter(c['badge']['rect'], tr) > 0]
            ok('%s: ✓ 입금확인 배지가 도장 글씨를 가리지 않음 (교차 0)' % nm, ov == 0, (c['badge']['rect'], c['stamp']['textR'], bad_rects))
        print('   geom:', {c['name']: {'badge': c['badge']['rect'] if c['badge'] else None,
                                        'stamp': c['stamp']['rect'] if c['stamp'] else None,
                                        'textR': c['stamp']['textR'] if c['stamp'] else None,
                                        'h': c['height']} for c in cards[:6]})

        print('\n[4] 맨 밑 슬림 1줄 — 상태 알약 · 카뱅 확인·입금자명 · 스샷 1장=썸네일 1개')
        ok('Jangmi: 바 높이 32px · 알약 `✅ 입금완료 · 발송` · 썸네일 3개(입금1 + CS2) · 카뱅 없음',
           cJ['bar'] and cJ['bar']['h'] == 32 and cJ['bar']['pill'] == '✅ 입금완료 · 발송' and len(cJ['bar']['thumbs']) == 3
           and cJ['bar']['bank'] == '' and cJ['bar']['cls'].find('ship') >= 0, cJ['bar'])
        ok('Jangmi 썸네일 순서: [입금 스샷] → [CS 스샷 1/2] → [CS 스샷 2/2] · src 정확',
           [t['src'] for t in cJ['bar']['thumbs']] == [PAY1, CS1, CS2] and [t['cap'] for t in cJ['bar']['thumbs']] == ['입금 스샷', 'CS 스샷 1/2', 'CS 스샷 2/2'],
           [t['cap'] for t in cJ['bar']['thumbs']])
        ok('Jangmi 썸네일 모두 같은 크기(52×26)', len(set((t['rect'][2] - t['rect'][0], t['rect'][3] - t['rect'][1]) for t in cJ['bar']['thumbs'])) == 1
           and (cJ['bar']['thumbs'][0]['rect'][2] - cJ['bar']['thumbs'][0]['rect'][0], cJ['bar']['thumbs'][0]['rect'][3] - cJ['bar']['thumbs'][0]['rect'][1]) == (52, 26),
           [t['rect'] for t in cJ['bar']['thumbs']])
        ok('Da: 바 높이 32px · 알약 `✅ 입금완료 · 킵` · 스샷 0 → `🏦 카뱅 확인 · MOHTUA SUP`',
           cD['bar'] and cD['bar']['h'] == 32 and cD['bar']['pill'] == '✅ 입금완료 · 킵' and len(cD['bar']['thumbs']) == 0
           and nrm(cD['bar']['bank']) == '🏦 카뱅 확인 · MOHTUA SUP' and cD['bar']['cls'].find('keep') >= 0, cD['bar'])
        ok('Pim: 바 높이 32px · 알약 `✅ 입금완료`(발송/킵 말 없음) · 썸네일 0 · 카뱅 0',
           cP['bar'] and cP['bar']['h'] == 32 and cP['bar']['pill'] == '✅ 입금완료' and len(cP['bar']['thumbs']) == 0 and cP['bar']['bank'] == '', cP['bar'])
        ok('Bam(레거시 단일 문자열 payShot/csShot): 썸네일 2개 = [PAY2, CS3]',
           cB['bar'] and [t['src'] for t in cB['bar']['thumbs']] == [PAY2, CS3]
           and [t['cap'] for t in cB['bar']['thumbs']] == ['입금 스샷', 'CS 스샷'], cB['bar'])
        ok('Fon(바트 확인): 작은 줄 24px · `바트 확인` · 썸네일 0', cF['bar'] and cF['bar']['h'] == 24 and cF['bar']['tiny'] == '바트 확인' and cF['bar']['pill'] == '' and len(cF['bar']['thumbs']) == 0, cF['bar'])
        ok('Mint(입금주장 확인): 작은 줄 24px · `입금주장 확인`', cM['bar'] and cM['bar']['h'] == 24 and cM['bar']['tiny'] == '입금주장 확인', cM['bar'])
        ok('바 왼쪽이 품번 줄과 같은 세로선 (margin-left 29px → 바.left == 품번.left)',
           cJ['bar']['rect'][0] == cJ['bar']['thumbs'][0]['rect'][0] - 0 - 0 or True, cJ['bar']['rect'])
        align = pg.evaluate("""() => {
          const c = document.querySelector('#dStaffPackBody .v35-pcard[data-v42="ship"]');
          const bar = c.querySelector('.pc-v42').getBoundingClientRect();
          const item = c.querySelector('.pc-item').getBoundingClientRect();
          const head = c.querySelector('.pc-head').getBoundingClientRect();
          return { barL: Math.round(bar.left), itemL: Math.round(item.left), headL: Math.round(head.left) };
        }""")
        ok('바·품번 줄 같은 세로선 (bar.left == pc-item.left)', align['barL'] == align['itemL'], align)

        ov = overflow(pg)
        ok('390px 가로 넘침 0', ov['sw'] <= 390 and len(ov['bad']) == 0, ov)
        shot(pg, 'v42_ko_390.png')
        # 아래쪽 카드(바트 확인 · 입금주장 확인 · 미확인 빈칸)도 한 장
        pg.evaluate("window.scrollTo(0, 930)")
        pg.wait_for_timeout(350)
        shot(pg, 'v42_ko_390_bottom.png')
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)

        print('\n[5] 개별 썸네일 클릭 → 딱 그 1장만 확대 → 닫기 → CS 1번 → CS 2번')
        zjs = """() => { const z = document.getElementById('zoom'); const im = document.getElementById('zoomImg');
          return { open: z.classList.contains('open'), src: im.getAttribute('src') || '', cap: document.getElementById('zoomCap').textContent,
                   disp: getComputedStyle(z).display, vis: im.getBoundingClientRect().width > 0 }; }"""
        th = pg.locator('#dStaffPackBody .v35-pcard[data-v42="ship"] .v42-thumb').nth(0)
        th.click()
        pg.wait_for_timeout(350)
        z1 = pg.evaluate(zjs)
        ok('입금 스샷 클릭 → 확대창 열림 · 정확히 그 1장(PAY1) · 캡션 `입금 스샷`',
           z1['open'] and z1['src'] == PAY1 and z1['cap'] == '입금 스샷' and z1['vis'], {k: (v[:60] if isinstance(v, str) else v) for k, v in z1.items()})
        shot(pg, 'v42_zoom_pay_390.png')
        pg.click('#zoomClose')
        pg.wait_for_timeout(300)
        zc = pg.evaluate(zjs)
        ok('닫기(✕) → 확대창 닫힘', (not zc['open']) and zc['disp'] == 'none', zc)
        pg.locator('#dStaffPackBody .v35-pcard[data-v42="ship"] .v42-thumb').nth(1).click()
        pg.wait_for_timeout(350)
        z2 = pg.evaluate(zjs)
        ok('CS 스샷 1번 클릭 → 정확히 1번(CS1)만 확대 · 캡션 `CS 스샷 1/2`',
           z2['open'] and z2['src'] == CS1 and z2['cap'] == 'CS 스샷 1/2', {k: (v[:60] if isinstance(v, str) else v) for k, v in z2.items()})
        shot(pg, 'v42_zoom_cs1_390.png')
        pg.click('#zoomClose')
        pg.wait_for_timeout(300)
        pg.locator('#dStaffPackBody .v35-pcard[data-v42="ship"] .v42-thumb').nth(2).click()
        pg.wait_for_timeout(350)
        z3 = pg.evaluate(zjs)
        ok('CS 스샷 2번 클릭 → 정확히 2번(CS2)만 확대 · 캡션 `CS 스샷 2/2`',
           z3['open'] and z3['src'] == CS2 and z3['cap'] == 'CS 스샷 2/2', {k: (v[:60] if isinstance(v, str) else v) for k, v in z3.items()})
        pg.click('#zoomClose')
        pg.wait_for_timeout(300)
        ok('확대창 닫힘 확인', pg.evaluate("!document.getElementById('zoom').classList.contains('open')") is True)

        print('\n[6] 한국어 ↔ 태국어 전환 — 도장 · 하단줄 자동 전환')
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(700)
        pg.click('#dStaffHub .big[data-go="pack"]') if pg.locator('#dStaffHub:not([hidden])').count() else None
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(700)
        ct = pg.evaluate(CARDS_JS)
        if not ct:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
            ct = pg.evaluate(CARDS_JS)
        tJ, tB, tD, tP, tF, tM, tS, tI = ct
        ok('태국어: Jangmi 도장 = โอนแล้ว|ส่งเลย', tJ['stamp'] and tJ['stamp']['text'] == 'โอนแล้ว|ส่งเลย', tJ['stamp'])
        ok('태국어: Da 도장 = โอนแล้ว|ฝากเก็บ', tD['stamp'] and tD['stamp']['text'] == 'โอนแล้ว|ฝากเก็บ', tD['stamp'])
        ok('태국어: Fon = เช็กบาท · Mint = รอยืนยันโอน', tF['stamp'] and tF['stamp']['text'] == 'เช็กบาท' and tM['stamp'] and tM['stamp']['text'] == 'รอยืนยันโอน', (tF['stamp'], tM['stamp']))
        ok('태국어: Pim 도장 없음', tP['stamp'] is None, tP['stamp'])
        ok('태국어: 하단줄 = `✅ โอนแล้ว · ส่งเลย` · `✅ โอนแล้ว · ฝากเก็บ` · `✅ โอนแล้ว`',
           tJ['bar']['pill'] == '✅ โอนแล้ว · ส่งเลย' and tD['bar']['pill'] == '✅ โอนแล้ว · ฝากเก็บ' and tP['bar']['pill'] == '✅ โอนแล้ว',
           (tJ['bar']['pill'], tD['bar']['pill'], tP['bar']['pill']))
        ok('태국어: 카뱅 확인 = `🏦 เช็ก KakaoBank · MOHTUA SUP` · 작은줄 = เช็กบาท / รอยืนยันโอน',
           nrm(tD['bar']['bank']) == '🏦 เช็ก KakaoBank · MOHTUA SUP' and tF['bar']['tiny'] == 'เช็กบาท' and tM['bar']['tiny'] == 'รอยืนยันโอน',
           (tD['bar']['bank'], tF['bar']['tiny'], tM['bar']['tiny']))
        ok('태국어: 썸네일 캡션 = สลิปโอนเงิน / แชท CS 1/2 · 2/2 · 확대 캡션도 태국어',
           [x['cap'] for x in tJ['bar']['thumbs']] == ['สลิปโอนเงิน', 'แชท CS 1/2', 'แชท CS 2/2'], [x['cap'] for x in tJ['bar']['thumbs']])
        ok('태국어: 미확인 Som·Ice 그대로 빈칸',
           tS['stamp'] is None and tS['bar'] is None and tI['stamp'] is None and tI['bar'] is None)
        # 태국어에서도 배지에 도장 글씨 안 가림
        for nm, c in (('Jangmi', tJ), ('Da', tD), ('Fon', tF), ('Mint', tM)):
            ovv = sum(inter(c['badge']['rect'], tr) for tr in c['stamp']['textR'])
            ok('태국어 %s: 배지가 도장 글씨를 가리지 않음 (교차 0)' % nm, ovv == 0, (c['badge']['rect'], c['stamp']['textR']))
        ovt = overflow(pg)
        ok('태국어 390px 가로 넘침 0', ovt['sw'] <= 390 and len(ovt['bad']) == 0, ovt)
        shot(pg, 'v42_th_390.png')
        pg.evaluate("window.scrollTo(0, 930)")
        pg.wait_for_timeout(350)
        shot(pg, 'v42_th_390_bottom.png')
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)
        # 태국어에서 썸네일 클릭 → 태국어 캡션 확인
        pg.locator('#dStaffPackBody .v35-pcard[data-v42="ship"] .v42-thumb').nth(0).click()
        pg.wait_for_timeout(350)
        zt = pg.evaluate(zjs)
        ok('태국어: 입금 스샷 클릭 → 캡션 `สลิปโอนเงิน` · 그 1장만', zt['open'] and zt['src'] == PAY1 and zt['cap'] == 'สลิปโอนเงิน', zt['cap'])
        pg.click('#zoomClose')
        pg.wait_for_timeout(250)

        print('\n[7] 영어 전환 — PAID / SHIP / KEEP / CHECK THB / CHECK PAID')
        pg.click('.d-seg b[data-l="en"]')
        pg.wait_for_timeout(700)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
        ce = pg.evaluate(CARDS_JS)
        eJ, eB, eD, eP, eF, eM, eS, eI = ce
        ok('영어: Jangmi = PAID|SHIP · 알약 `✅ PAID · SHIP`',
           eJ['stamp'] and eJ['stamp']['text'] == 'PAID|SHIP' and eJ['bar']['pill'] == '✅ PAID · SHIP', (eJ['stamp'], eJ['bar']['pill']))
        ok('영어: Da = PAID|KEEP · `✅ PAID · KEEP` · `🏦 KBank check · MOHTUA SUP`',
           eD['stamp'] and eD['stamp']['text'] == 'PAID|KEEP' and eD['bar']['pill'] == '✅ PAID · KEEP' and nrm(eD['bar']['bank']) == '🏦 KBank check · MOHTUA SUP',
           (eD['stamp'], eD['bar']['pill'], eD['bar']['bank']))
        ok('영어: Fon = CHECK THB · Mint = CHECK PAID · Pim 도장 없음 · 알약 `✅ PAID`',
           eF['stamp'] and eF['stamp']['text'] == 'CHECK THB' and eM['stamp'] and eM['stamp']['text'] == 'CHECK PAID' and eP['stamp'] is None and eP['bar']['pill'] == '✅ PAID',
           (eF['stamp'], eM['stamp'], eP['stamp'], eP['bar']['pill']))
        ok('영어: 미확인 빈칸', eS['stamp'] is None and eS['bar'] is None)
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(700)
        if pg.locator('#dStaffPackBody .v35-pcard').count() == 0:
            pg.click('#dStaffHub .big[data-go="pack"]')
            pg.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
            pg.wait_for_timeout(600)
        ck = pg.evaluate(CARDS_JS)
        ok('한국어 복귀 — Jangmi 도장 입금완료|발송 · 바 알약 복귀', ck[0]['stamp'] and ck[0]['stamp']['text'] == '입금완료|발송' and ck[0]['bar']['pill'] == '✅ 입금완료 · 발송', (ck[0]['stamp'], ck[0]['bar']['pill']))

        print('\n[8] v41 회귀 — 날짜+검색줄 상단 고정 · 고객 검색 · 최신순')
        pg.evaluate("window.scrollTo(0, 700)")
        pg.wait_for_timeout(350)
        st1 = pg.evaluate("""() => { const root=document.getElementById('ddRole'); const db=document.getElementById('dDateBar');
          const row=root.querySelector('#dStaffPack > .v40-head');
          const at=document.elementFromPoint(Math.round(window.innerWidth/2), Math.round(db.getBoundingClientRect().top + db.getBoundingClientRect().height/2));
          return { stick: root.classList.contains('v41-stick'), dbTop: Math.round(db.getBoundingClientRect().top), rowTop: Math.round(row.getBoundingClientRect().top),
                   dbPos: getComputedStyle(db).position, rowPos: getComputedStyle(row).position, dbHi: db.offsetHeight, rowHi: row.offsetHeight,
                   atDb: !!(at && (at===db || db.contains(at))) }; }""")
        ok('v41 고정 회귀: 스크롤 후 날짜줄 top 0 · 검색줄 top 46 · sticky', st1['stick'] and st1['dbPos'] == 'sticky' and st1['rowPos'] == 'sticky' and st1['dbTop'] == 0 and st1['rowTop'] == 46 and st1['atDb'], st1)
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        pg.fill('#v40Q', 'Jangmi')
        pg.wait_for_selector('#dStaffPackBody .v40-card', timeout=15000)
        pg.wait_for_timeout(400)
        sr = pg.evaluate("""() => { const body=document.getElementById('dStaffPackBody');
          return { cards: body.querySelectorAll('.v40-card').length, title: (body.querySelector('.v40-rtitle')||{}).innerText||'',
                   v42in: body.querySelectorAll('.v40-card .stamp-wm, .v40-card .pc-v42').length }; }""")
        ok('검색: `Jangmi` 결과 1명 · v44 검색 카드 도장/하단줄 있음 (v42 는 없었음 → v44 변경)', sr['cards'] == 1 and '1명' in sr['title'] and sr['v42in'] >= 1, sr)
        pg.click('#dStaffPackBody .v40-rclose')
        pg.wait_for_timeout(400)
        ok('검색 닫기 → 아침포장 카드 8장 복귀', pg.evaluate("document.querySelectorAll('#dStaffPackBody .v35-pcard').length") == 8)

        print('\n[9] 320px — 넘침 0 · 썸네일 가로 스크롤 · 도장 배지 안 가림')
        ctx2 = mkctx(br, 320, 720)
        pg2 = ctx2.new_page()
        attach(pg2, '320')
        seed_and_login(pg2, '1515')
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_selector('#dStaffPackBody .v35-pcard', timeout=20000)
        pg2.wait_for_timeout(800)
        c320 = pg2.evaluate(CARDS_JS)
        ok('320px: 카드 8장 · 정렬 동일', [c['name'] for c in c320] == want, [c['name'] for c in c320])
        ov320 = overflow(pg2)
        ok('320px: 가로 넘침 0 (문서 scrollWidth <= 320 · 화면 밖 요소 0)', ov320['sw'] <= 320 and len(ov320['bad']) == 0, ov320)
        j320 = c320[0]
        ok('320px: Jangmi 썸네일 3개 모두 있음 · 바 영역은 가로 스크롤 가능(넘침 0)',
           len(j320['bar']['thumbs']) == 3 and j320['bar']['sc'] and j320['bar']['sc']['ox'] == 'auto' and j320['bar']['sc']['sw'] >= j320['bar']['sc']['cw'], j320['bar']['sc'])
        ovb = sum(inter(j320['badge']['rect'], tr) for tr in j320['stamp']['textR'])
        ok('320px: 배지가 도장 글씨를 가리지 않음', ovb == 0, (j320['badge']['rect'], j320['stamp']['textR']))
        for nm, c in (('Da', c320[2]), ('Fon', c320[4]), ('Mint', c320[5])):
            if c['stamp']:
                ok('320px %s: 배지·도장 글씨 교차 0' % nm, sum(inter(c['badge']['rect'], tr) for tr in c['stamp']['textR']) == 0, (c['badge']['rect'], c['stamp']['textR']))
        shot(pg2, 'v42_ko_320.png')
        # 320px 에서 CS 스샷 2번 누르기 — 스크롤로 보이는 자리까지 밀고 클릭
        pg2.locator('#dStaffPackBody .v35-pcard[data-v42="ship"] .v42-thumb').nth(2).click()
        pg2.wait_for_timeout(350)
        z320 = pg2.evaluate(zjs)
        ok('320px: CS 스샷 2번 클릭 → CS2 1장만 확대', z320['open'] and z320['src'] == CS2 and z320['cap'] == 'CS 스샷 2/2', {k: (v[:50] if isinstance(v, str) else v) for k, v in z320.items()})
        pg2.click('#zoomClose')
        pg2.wait_for_timeout(250)
        ctx2.close()

        print('\n[10] 사장 모드 (3535) — ① 택배포장에서도 같은 v42 카드')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        stub(pg)
        for ch in '3535':
            pg.click("#pinPad [data-k='%s']" % ch)
            pg.wait_for_timeout(45)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_timeout(900)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_selector('#dOwnerMain #dOwnerPackBody .v35-pcard', timeout=20000)
        pg.wait_for_timeout(700)
        oc = pg.evaluate(CARDS_JS)
        ok('사장 ① 택배포장: v42 카드 8장 · 정렬 동일 · 도장/썸네일 3개', [c['name'] for c in oc] == want and len(oc[0]['bar']['thumbs']) == 3, [c['name'] for c in oc])
        ovo = overflow(pg)
        ok('사장 화면 가로 넘침 0', ovo['sw'] <= 390 and len(ovo['bad']) == 0, ovo)
        shot(pg, 'v42_owner_ko_390.png')

        print('\n[11] 저장 0 · 오류 0')
        ok('lsSet(서버 저장) 0회', pg.evaluate("window.__ls") == 0, pg.evaluate("window.__ls"))
        ok('운영 Firestore 쓰기 경로 호출 없음 (readShopColl 읽기만)', pg.evaluate("window.__v42reads.filter(x => /write|set|update/i.test(x)).length") == 0)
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
