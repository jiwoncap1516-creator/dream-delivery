#!/usr/bin/env python3
"""🚀 드림택배 v33 — 상단 📅 날짜 바 · 달력 팝업 · 📁 주소 보관함 날짜별 묶음 · 지난 날짜 보관본 로컬 점검

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`, `shops/dream-sales/**`)는 읽지도 쓰지도 않는다.
· `window.DDCloud.readShopColl` 만 가짜 문서(드림 정산 sales/keep/kv)로 바꿔 끼운다.
· 확인 항목
  0. cloud.js 동기화 수정 단위 검사 (`DDCloud._testApply`) —
     k 필드 없이 문서 id 만 있는 `kv/fbcs_daylog_index`(23:50 자동 마감이 쓴 모양) · 합집합 정렬 ·
     문자열 d 가 없는 `daylog/{날짜}`(최상위 items 모양) · 문자열 d 모양 · 두 번 돌려도 같음(멱등)
  A. 오늘 화면 — 상단 날짜 바 `[📅 MM/DD (요일) ▾] [어제] [오늘]` (오늘 on) · 주소 보관함 날짜별 묶음
     (오늘 펼침 · 이전 날짜 접힘 · 지난 날짜 더 보기) · 11:50 안내 · v32 아침 포장 보드 그대로
  B. 묶음 펼치기/접기 · N건 모두 보기 · 지난 날짜 더 보기
  C. 📅 달력 팝업 — `◀ YYYY년 M월 ▶ ✕` · 요일 7 · 날짜마다 그날 주소 보관 건수 배지 · 오늘/어제 ·
     다른 날짜 [date] [이동] · 이전/다음 달 · 바깥/ESC/✕ 닫힘
  D. 12/19(= TODAY-4) 전환 — 날짜 바 라벨 · 배너 `YYYY/MM/DD (요일) 보관본을 보고 있어요 · 모든 탭이 이 날짜 기준` ·
     탭 숫자 배지 숨김 · 요약 `아침 포장 5명 · 상품 5개 · 총 …원` · 칩 `전체 5` / `📦 MM/DD 보관` ·
     그날 daylog 카드 5장 · 주소 보관함 그날 묶음 펼침 · A4 미리보기 그날 목록 ·
     🚚 발송 요청 탭 = 그날 보관 주소 · ✍️ 택배 입력 = 안내(입력칸 숨김) · 💬 CS = 안내 토스트
  E. 오늘로 ↩️ 복귀 · 어제(기록 없음) → 안내 · 달력에서 기록 없는 날 → 안내 · 빈 daylog 날짜 → 빈 보관본 안내
  F. 사장님 3535 — 날짜 바 · 지난 날짜 = 📦 아침 포장 보관본 · 🏢 실제 작업은 오늘 기준
  G. 새로고침해도 보던 날짜(지난 날짜)·묶음 상태 유지
  H. 한·태·영 사전 키 동일 · 태국어/영어에 한국어 0 · 언어 전환 뒤 날짜 바·달력·배너 번역
  I. 390px · 320px 가로 넘침 0 · 콘솔/페이지 오류 0
"""
import datetime
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8843
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY_D = NOW.date()
TODAY = TODAY_D.strftime('%Y-%m-%d')
WD_KO = ['월', '화', '수', '목', '금', '토', '일']


def wd(d):
    return WD_KO[d.weekday()]


def day(n):
    return (TODAY_D + datetime.timedelta(days=n))


def ds(n):
    return day(n).strftime('%Y-%m-%d')


def md(n):
    d = day(n)
    return '%d/%d' % (d.month, d.day)


def lbl(n):
    return '%s (%s)' % (md(n), wd(day(n)))


def full(n):
    d = day(n)
    return '%04d/%02d/%02d (%s)' % (d.year, d.month, d.day, wd(d))


A, B, C = -4, -5, -7
D_, E, F = -8, -9, -10
G = -11               # 빈 daylog (항목은 있으나 이름·전화·주소가 다 빈 문자열)
NONE_DAY = -2         # daylog 자체가 없는 날

# ── 지난 날짜 daylog (실제 저장 모양 그대로: {date, savedAt, items[], cases, boxes, amount}) ──
DAYS = {
    A: [(c, f, p, a, bx, amt) for (c, f, p, a, bx, amt) in [
        ('라시타', 'Moo Koy', '010-5561-7336', '전북특별자치도 정읍시 수성택지7길 16-27 203호', 1, 32000),
        ('심나은', 'Na Eun', '010-5182-5992', '경기도 용인시 처인구 모현읍 왕산로 14 힐스테이트 215동 403호', 1, 27000),
        ('하늘', 'Jiraporn Niyom', '010-9548-0291', '강원 원주시 천사로 14-1', 2, 45000),
        ('Auei', 'Auei Amfine', '010-3028-6663', '경상북도 김천시 신음1길 33-12 신음빌 201호', 1, 18000),
        ('Nuchj', 'N Nuchjaree Nuch', '010-6801-3036', '전남광주통합특별시 해남군 문내면 관광레저로 85-32', 1, 12000),
    ]],
    B: [('Sukanya', 'Sukanya', '010-8088-8722', '경기 화성시 양감면 정문송산로 159 Room201', 1, 15000),
        ('Jaded', 'Jaded', '010-6701-0636', '경기 화성시 비봉면 삼화리 삼화길 233 1027', 1, 22000),
        ('Pang', 'Amika Kamjai', '010-4427-5659', '전남광주통합특별시 함평군 신광면 함영로 2573', 1, 9000)],
    C: [('그림', '그림', '010-7685-7140', '서울특별시 금천구 시흥대로163길 17-5 허브빌 40', 1, 11000),
        ('빱삐', 'Ariya Theerasan', '010-5194-1574', '충청북도 음성군 대소읍 대금로105번길 5 산수화아파트 104동 301호', 1, 14000)],
    D_: [('Nuchj2', 'N Nuchjaree Nuch', '010-6801-3036', '부산광역시 동래구 명안로77번길 19, 202호', 1, 8000),
         ('', '', '', '', 1, 0)],
    E: [('야니사', 'อาราย ก้อด้าย', '010-5959-2507', '경상북도 영덕군 영덕읍 매정길 328', 1, 16000),
        ('다다', 'Darda', '010-2222-3333', '서울특별시 송파구 올림픽로 300', 1, 25000)],
    F: [('몽', 'Mong', '010-7777-8888', '인천광역시 남동구 예술로 100', 1, 13000)],
    G: [('', '', '', '', 1, 0)] * 3,
}
# 각 날짜 합계 (rows 기준)
def day_sum(n):
    tot = sum(x[5] for x in DAYS[n])
    return tot


def day_rows(n):
    return [x for x in DAYS[n] if (x[0] or x[1] or x[2])]


PAST_TOTAL = sum(len(day_rows(n)) for n in (A, B, C, D_, E, F))
TODAY_ROWS = 3
TOTAL_ROWS = TODAY_ROWS + PAST_TOTAL
N_DAYS = 7            # today + A..F (G 는 주소 0건 → 묶음 없음)
SHOWN = 4             # 기본 노출 묶음 수
REST_DAYS = [C, D_, E, F]   # 정렬: today, A, B, C, D_, E, F → 앞 4개=today,A,B,C
REST_DAYS = [D_, E, F]
REST_N = sum(len(day_rows(n)) for n in REST_DAYS)

DAYLOG_INDEX = sorted([ds(A), ds(B), ds(C), ds(D_), ds(E), ds(F), ds(G)], reverse=True)


def seed_daylog(n):
    rows = DAYS[n]
    items = []
    for i, (nm, fb, ph, ad, bx, amt) in enumerate(rows):
        items.append({'id': 'dl_%s_%d' % (ds(n), i), 'manual': True, 'kind': 'manual', 'name': nm, 'fb': fb,
                      'phone': ph, 'zip': '', 'address': ad, 'msg': '외국인사진필수' if ad else '',
                      'boxCount': bx, 'amount': amt})
    rec = {'date': ds(n), 'savedAt': ds(n) + 'T23:50:00.000Z', 'items': items,
           'cases': len(items), 'boxes': len(items), 'amount': sum(x[5] for x in rows)}
    return rec


SEED_JS = r"""() => {
  const D = %s;
  try { localStorage.clear(); } catch (e) {}
  const items = [
    { id: 'it_c1', fb: 'Cust01', name: 'Cust01', phone: '010-1111-0001', zip: '10001',
      address: '서울시 강남구 테스트로 1', msg: '', raw: '', approved: true, ownerAt: '2026-12-17T09:10:00+09:00', hold: false,
      csNeed: false, cs: 'todo', addedAt: '2026-12-22T10:00:00+09:00' },
    { id: 'it_c2', fb: 'Cust02', name: 'Cust02', phone: '010-1111-0002', zip: '10002',
      address: '서울시 송파구 테스트로 2', msg: '', raw: '', approved: false, hold: false,
      csNeed: false, cs: 'todo', addedAt: '2026-12-22T10:05:00+09:00' },
    { id: 'it_c3', fb: 'Cust03', name: 'Cust03', phone: '010-1111-0003', zip: '10003',
      address: '서울시 마포구 테스트로 3', msg: '', raw: '', approved: true, ownerAt: '2026-12-17T09:10:00+09:00', hold: false,
      csNeed: false, cs: 'todo', addedAt: '2026-12-22T10:10:00+09:00' }
  ];
  items.forEach(c => localStorage.setItem('fbcs_item_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(c => c.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify([]));
  localStorage.setItem('fbcs_daylog_index', JSON.stringify(D.index));
  Object.keys(D.logs).forEach(d => localStorage.setItem('fbcs_daylog_' + d, JSON.stringify(D.logs[d])));
}
""" % json.dumps({
    'index': DAYLOG_INDEX,
    'logs': {ds(n): seed_daylog(n) for n in DAYS},
}, ensure_ascii=False)

# ── 드림 정산 고객 분류표 (가짜 · 오늘 3명) ─────────────────────────────
def sale(sid, no, fb, tt, amount, paid='unpaid'):
    rec = {'id': sid, 'seller': 's1', 'paid': paid, 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': TODAY}
    return {'_id': sid, 'date': TODAY, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


AI = {'fb:cust01': {'tag': 'paid', 'delivery': True, 'cs': False, 'note': 't'},
      'fb:cust02': {'tag': 'check', 'delivery': False, 'keep': True, 'cs': False, 'note': 't'},
      'fb:cust03': {'tag': 'paid', 'delivery': True, 'cs': False, 'note': 't'}}
FAKE = {
    'sales': [sale('s1', '1', 'Cust01', '-', 9000, 'paid'),
              sale('s2', '2', 'Cust02', '-', 13000, 'unpaid'),
              sale('s3', '3', 'Cust03', '-', 8000, 'paid')],
    'keep': [],
    'kv': [{'k': 'sb_daylog_index', 'v': json.dumps([])},
           {'k': 'sb_cls_index', 'v': json.dumps([])},
           {'k': 'sb_ai_tags', 'v': json.dumps(AI)}, 
           {'k': 'sb_hold_by_fb', 'v': json.dumps({})}]
}
TODAY_SUM = '아침 포장 3명 · 상품 3개 · 총 45,000원'   # 9,000+5,000 + 13,000+5,000 + 8,000+5,000
A_MD_LBL = '📦 %s 보관' % md(A)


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


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=(w < 600), has_touch=(w < 600),
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul',
                         service_workers='block')

    def route(r):
        if any(b in r.request.url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def attach_err(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        ERRS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def over_x(pg):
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


def unlock(pg, pin='1515', seed=True, reload_after=False):
    pg.goto(URL, wait_until='domcontentloaded')
    if not reload_after:
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        if seed:
            pg.evaluate(SEED_JS)
        pg.evaluate("""(arg) => {
          window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); };
        }""", FAKE)
        pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1500)


def datebar(pg):
    return pg.evaluate("""() => {
      const b = document.getElementById('dDateBar');
      return {
        has: !!b,
        lbl: (document.getElementById('dDateLbl') || {}).textContent || '',
        yday: ((document.getElementById('dYdayBtn') || {}).innerText || '').trim(),
        today: ((document.getElementById('dTodayBtn') || {}).innerText || '').trim(),
        yOn: !!(document.getElementById('dYdayBtn') || {}).classList && document.getElementById('dYdayBtn').classList.contains('on'),
        tOn: !!(document.getElementById('dTodayBtn') || {}).classList && document.getElementById('dTodayBtn').classList.contains('on'),
        exp: (document.getElementById('dDateBtn') || {}).getAttribute ? document.getElementById('dDateBtn').getAttribute('aria-expanded') : null,
        past: (() => { const p = document.getElementById('dPastBar'); if (!p) return null;
          return { h: p.offsetHeight, txt: p.innerText.replace(/\\n/g, ' ').trim(), btn: ((p.querySelector('button') || {}).innerText || '').trim() }; })()
      };
    }""")


def arch(pg):
    return pg.evaluate("""() => {
      const s = document.getElementById('dArchSec');
      if (!s) return { has: false };
      const gs = Array.from(s.querySelectorAll('.dd-ag')).map(g => ({
        d: g.getAttribute('data-day'),
        dt: g.querySelector('.dt').innerText.trim(),
        cnt: g.querySelector('.cnt').innerText.replace(/\\s+/g, '').trim(),
        open: g.classList.contains('open'),
        exp: g.querySelector('.dd-agrow').getAttribute('aria-expanded'),
        rows: g.querySelectorAll('.dd-aitem').length,
        more: (g.querySelector('.dd-amore') || {}).innerText ? g.querySelector('.dd-amore').innerText.trim() : '',
        first: (() => { const it = g.querySelector('.dd-aitem'); return it ? it.innerText.replace(/\\n/g, ' | ').trim() : ''; })()
      }));
      return {
        has: true,
        days: (document.getElementById('dArchDays') || {}).innerText || '',
        total: (document.getElementById('dArchTotal') || {}).innerText || '',
        note: (() => { const n = s.querySelector('.dd-note'); return n ? (n.offsetHeight > 0 ? n.innerText.replace(/\\n/g, ' ').trim() : '') : ''; })(),
        groups: gs,
        moreBtn: (() => { const b = s.querySelector('.dd-agmore'); return b ? b.innerText.replace(/\\n/g, ' ').trim() : ''; })(),
        h: s.offsetHeight
      };
    }""")


def cal(pg):
    return pg.evaluate("""() => {
      const b = document.getElementById('dCalBox');
      if (!b || b.hidden) return { open: false };
      const cells = Array.from(b.querySelectorAll('.cal-cell')).filter(c => !c.classList.contains('blank'));
      const has = {};
      cells.forEach(c => { const cc = c.querySelector('.cc'); if (cc) has[c.getAttribute('data-date')] = parseInt(cc.textContent, 10); });
      return {
        open: true,
        ttl: (document.getElementById('dCalTtl') || {}).textContent || '',
        wd: Array.from(b.querySelectorAll('.cal-wd span')).map(x => x.textContent.trim()),
        nCells: cells.length,
        nHas: Object.keys(has).length, has: has,
        today: Array.from(b.querySelectorAll('.cal-cell.today')).map(c => c.getAttribute('data-date')),
        sel: Array.from(b.querySelectorAll('.cal-cell.sel')).map(c => c.getAttribute('data-date')),
        hint: (b.querySelector('.cal-hint') || {}).innerText || '',
        qs: Array.from(b.querySelectorAll('.cal-q')).map(x => x.innerText.trim()),
        go: ((b.querySelector('.cal-go') || {}).innerText || '').trim(),
        other: ((b.querySelector('.cal-pick .olb') || {}).innerText || '').trim(),
        dateVal: (document.getElementById('dCalDate') || {}).value || '',
        card: (() => { const c = b.querySelector('.cal-card'); const r = c.getBoundingClientRect();
          return { w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), left: Math.round(r.left) }; })()
      };
    }""")


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════════ 0. cloud.js 동기화 단위 검사 ══════════════
        print('\n[0] cloud.js fbcs_daylog_index · daylog 동기화 단위 검사 (가짜 스냅샷)')
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, 'sync')
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        r = pg.evaluate("""() => {
          const mk = (id, obj) => ({ id: id, data: () => obj });
          const snap = arr => ({ forEach: fn => arr.forEach(fn) });
          const AP = window.DDCloud._testApply;
          const out = { api: !!AP };
          try { localStorage.clear(); } catch (e) {}

          /* ① k 필드 없이 문서 id 만 있는 fbcs_daylog_index (스케줄러가 쓴 모양) */
          AP.kv(snap([mk('fbcs_daylog_index', { v: JSON.stringify(['2026-12-19', '2026-12-21', '2026-12-20']), t: 1797864858003 })]));
          out.idx1 = JSON.parse(localStorage.getItem('fbcs_daylog_index') || 'null');

          /* ② 두 번 돌려도 그대로 (멱등) */
          const rawBefore = localStorage.getItem('fbcs_daylog_index');
          AP.kv(snap([mk('fbcs_daylog_index', { v: JSON.stringify(['2026-12-19', '2026-12-21', '2026-12-20']), t: 1797864858003 })]));
          out.idem = localStorage.getItem('fbcs_daylog_index') === rawBefore;

          /* ③ 이 기기에만 있던 날짜와 합집합 + 최신순 + 날짜 아닌 값 제거 */
          localStorage.setItem('fbcs_daylog_index', JSON.stringify(['2026-12-22', '2026-12-19']));
          AP.kv(snap([mk('fbcs_daylog_index', { v: JSON.stringify(['2026-12-19', '2026-12-21', 'bad', '2026-12-13']), t: 1797864858004 })]));
          out.idx2 = JSON.parse(localStorage.getItem('fbcs_daylog_index') || 'null');

          /* ④ k 가 있는 kv 문서 (앱이 쓴 모양) 그대로 동작 */
          AP.kv(snap([mk('fbcs_cs_ids', { k: 'fbcs_cs_ids', v: JSON.stringify(['cs1']), t: 1700000000000 })]));
          out.csids = localStorage.getItem('fbcs_cs_ids');

          /* ⑤ d 문자열이 없는 daylog/{날짜} (최상위 items 모양 — 12-20·12-21) */
          AP.coll('daylog', snap([mk('2026-12-21', { date: '2026-12-21', savedAt: 1797864858003, cases: 2, boxes: 2, amount: 5000,
              items: [{ id: 'm1', name: '', fb: '', phone: '', zip: '', address: '', msg: '', boxCount: 1, amount: 0 },
                      { id: 'm2', name: '', fb: '', phone: '', zip: '', address: '', msg: '', boxCount: 1, amount: 0 }] })]));
          const dl21 = localStorage.getItem('fbcs_daylog_2026-12-21');
          out.dl21 = dl21 ? JSON.parse(dl21) : null;

          /* ⑥ d 문자열이 있는 daylog (앱이 쓴 모양) 그대로 */
          const rec = { date: '2026-12-19', savedAt: '2026-12-19T14:50:00.000Z', items: [{ id: 'a', name: '라시타', fb: 'Moo Koy', phone: '010-5561-7336', zip: '', address: '전북', msg: '', boxCount: 1, amount: 32000 }], cases: 1, boxes: 1, amount: 32000 };
          AP.coll('daylog', snap([mk('2026-12-19', { k: 'fbcs_daylog_2026-12-19', d: JSON.stringify(rec), t: 1700000001000, by: 'dev-x' })]));
          out.dl19 = JSON.parse(localStorage.getItem('fbcs_daylog_2026-12-19') || 'null');

          /* ⑦ kv 문서 id 안의 % 인코딩도 원래 키로 (k 없는 옛 kv 문서) */
          AP.kv(snap([mk('fbcs_p30%7C2026-12-23%7Cfb%3Atest', { v: '{"pay":1}', t: 1700000002000 })]));
          out.p30 = localStorage.getItem('fbcs_p30|2026-12-23|fb:test');
          return out;
        }""")
        ok('DDCloud._testApply 노출 (로컬 단위 검사용)', r['api'])
        ok('① k 필드 없는 fbcs_daylog_index → 문서 id 로 읽어 최신순 저장',
           r['idx1'] == ['2026-12-21', '2026-12-20', '2026-12-19'], r['idx1'])
        ok('② 같은 스냅샷 두 번 → 그대로 (멱등)', r['idem'] is True)
        ok('③ 기기 목록 ∪ 서버 목록 합집합 · 최신순 · 날짜 아닌 값 제거',
           r['idx2'] == ['2026-12-22', '2026-12-21', '2026-12-19', '2026-12-13'], r['idx2'])
        ok('④ k 있는 kv 문서도 그대로 (fbcs_cs_ids)', r['csids'] == '["cs1"]', r.get('csids'))
        dl21 = r.get('dl21') or {}
        ok('⑤ 최상위 items 모양 daylog → 앱 모양 {date, savedAt(ISO), items[], cases, boxes, amount} 로 저장',
           dl21.get('date') == '2026-12-21' and len(dl21.get('items') or []) == 2 and dl21.get('cases') == 2 and
           str(dl21.get('savedAt', '')).endswith('Z') and dl21.get('amount') == 5000, dl21)
        dl19 = r.get('dl19') or {}
        ok('⑥ d 문자열 daylog 도 그대로', dl19.get('date') == '2026-12-19' and dl19.get('amount') == 32000 and len(dl19.get('items') or []) == 1, dl19)
        ok('⑦ k 없는 kv 문서 id 의 % 인코딩 → 원래 키로 저장', r.get('p30') == '{"pay":1}', r.get('p30'))
        ctx.close()

        # ══════════════ 390px · 직원 1515 ══════════════
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, '390')
        unlock(pg, '1515')

        print('\n[A] 오늘 화면 — 상단 📅 날짜 바 · 📁 주소 보관함 날짜별 묶음')
        db0 = datebar(pg)
        print('   datebar:', db0['lbl'], '|', db0['yday'], '|', db0['today'], '| tOn', db0['tOn'])
        ok('상단 날짜 바 있음 · `📅 %s ▾` · [어제] [오늘] · 오늘 on' % lbl(0),
           db0['has'] and db0['lbl'] == lbl(0) and db0['yday'] == '어제' and db0['today'] == '오늘' and db0['tOn'] and not db0['yOn'], db0)
        pos = pg.evaluate("""() => {
          const q = s => document.querySelector(s).getBoundingClientRect();
          const rb = document.getElementById('dRoleBar'), dt = document.getElementById('dDateBar'), tb = document.getElementById('dStaffTabs');
          return { rbB: Math.round(rb.getBoundingClientRect().bottom), dtT: Math.round(q('#dDateBar').top), dtB: Math.round(q('#dDateBar').bottom), tbT: Math.round(tb.getBoundingClientRect().top) };
        }""")
        ok('날짜 바 위치 = 모드 줄 아래 ~ 탭 위', pos['dtT'] >= pos['rbB'] - 2 and pos['dtB'] <= pos['tbT'] + 1, pos)
        a0 = arch(pg)
        print('   arch:', a0['days'], '·', a0['total'], '| groups', [(g['dt'], g['cnt'], g['open'], g['rows'], g['more']) for g in a0['groups']])
        ok('📁 주소 보관함 아코디언 — `%d일 · %d건`' % (N_DAYS, TOTAL_ROWS), a0['has'] and a0['days'] == '%d일' % N_DAYS and a0['total'] == str(TOTAL_ROWS), a0)
        g0 = a0['groups'][0]
        ok('오늘 묶음 = `%s (오늘)` %d건 · 펼침 · 주소 2줄 + `%d건 모두 보기 ▸`' % (md(0), TODAY_ROWS, TODAY_ROWS),
           g0['dt'] == '%s (오늘)' % md(0) and g0['cnt'] == '%d건' % TODAY_ROWS and g0['open'] and g0['exp'] == 'true' and g0['rows'] == 2 and g0['more'] == '%d건 모두 보기 ▸' % TODAY_ROWS, g0)
        ok('오늘 묶음 첫 줄 = 우리 자료 (Cust03 · 010-1111-0003 · 서울시 마포구 테스트로 3 · 최근 등록 순)',
           'Cust03' in g0['first'] and '010-1111-0003' in g0['first'] and '서울시 마포구 테스트로 3' in g0['first'], g0['first'])
        rest = a0['groups'][1:]
        ok('이전 날짜 묶음 접힘 (%d개 노출) · 정렬 %s' % (SHOWN - 1, [md(A), md(B), md(C)]),
           len(rest) == SHOWN - 1 and all((not g['open']) and g['exp'] == 'false' for g in rest) and [g['d'] for g in rest] == [ds(A), ds(B), ds(C)],
           [(g['d'], g['open']) for g in rest])
        ok('오늘 묶음 건수 = %d · A 묶음 = %d건 · B = %d건 · C = %d건' % (TODAY_ROWS, len(day_rows(A)), len(day_rows(B)), len(day_rows(C))),
           rest[0]['cnt'] == '%d건' % len(day_rows(A)) and rest[1]['cnt'] == '%d건' % len(day_rows(B)) and rest[2]['cnt'] == '%d건' % len(day_rows(C)), [g['cnt'] for g in rest])
        ok('`지난 날짜 더 보기 · %s · %s · %s (%d건)`' % (md(D_), md(E), md(F), REST_N),
           ('지난 날짜 더 보기' in a0['moreBtn']) and ('%s · %s · %s' % (md(D_), md(E), md(F))) in a0['moreBtn'] and ('(%d건)' % REST_N) in a0['moreBtn'], a0['moreBtn'])
        ok('꼬리 안내 `🌙 밤 11:50에 오늘 주소가 날짜별 보관함으로 옮겨져요`',
           '11:50' in a0['note'] and '날짜별 보관함' in a0['note'], a0['note'])
        summ0 = pg.inner_text('#dStaffPack .p30-sum')
        ok('오늘 아침 포장 보드 v32 그대로 — `%s` · 카드 3장' % TODAY_SUM,
           summ0 == TODAY_SUM and pg.evaluate("document.querySelectorAll('#dStaffPack .p30-card').length") == 3, summ0)
        ok('오늘 화면 — 탭 숫자 배지 그대로 (CS·발송 요청 <b> 있음)', pg.evaluate("document.querySelectorAll('#dStaffTabs .p30-tab b').length") == 2)
        ok('오늘 화면에는 지난 날짜 배너 없음', db0['past']['h'] == 0, db0['past'])
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_today_390.png'), full_page=False)

        print('\n[B] 묶음 펼치기/접기 · 모두 보기 · 지난 날짜 더 보기')
        pg.click('#dAgList .dd-agrow[data-day="%s"]' % ds(A))
        pg.wait_for_timeout(400)
        a1 = arch(pg)
        gA = [g for g in a1['groups'] if g['d'] == ds(A)][0]
        ok('A 묶음 클릭 → 펼침 (aria-expanded=true · 주소 2줄 · 모두 보기) · 오늘 묶음도 그대로 펼침',
           gA['open'] and gA['exp'] == 'true' and gA['rows'] == 2 and '라시타' in gA['first'] and a1['groups'][0]['open'], gA)
        pg.click('#dAgList .dd-ag[data-day="%s"] .dd-amore' % ds(A))
        pg.wait_for_timeout(400)
        gA2 = [g for g in arch(pg)['groups'] if g['d'] == ds(A)][0]
        ok('A 묶음 `%d건 모두 보기 ▸` → %d줄 전부 · 버튼 `접기 ▴`' % (len(day_rows(A)), len(day_rows(A))),
           gA2['rows'] == len(day_rows(A)) and gA2['more'] == '접기 ▴', gA2)
        pg.click('#dAgList .dd-ag[data-day="%s"] .dd-amore' % ds(A))
        pg.wait_for_timeout(300)
        ok('`접기 ▴` → 다시 2줄', [g for g in arch(pg)['groups'] if g['d'] == ds(A)][0]['rows'] == 2)
        pg.click('#dAgList .dd-agrow[data-day="%s"]' % ds(A))
        pg.wait_for_timeout(400)
        ok('A 묶음 다시 클릭 → 접힘', (not [g for g in arch(pg)['groups'] if g['d'] == ds(A)][0]['open']))
        pg.click('#dArchSec .dd-agmore')
        pg.wait_for_timeout(400)
        a2 = arch(pg)
        ok('`지난 날짜 더 보기` → %d일 전부 · 더 보기 버튼 사라짐' % N_DAYS,
           len(a2['groups']) == N_DAYS and a2['moreBtn'] == '' and [g['d'] for g in a2['groups']] == [ds(0), ds(A), ds(B), ds(C), ds(D_), ds(E), ds(F)],
           [g['d'] for g in a2['groups']])

        print('\n[C] 📅 달력 팝업')
        pg.click('#dDateBtn')
        pg.wait_for_timeout(500)
        c0 = cal(pg)
        print('   cal:', c0.get('ttl'), '| cells', c0.get('nCells'), '| has', c0.get('has'))
        ym_ko = '%d년 %d월' % (TODAY_D.year, TODAY_D.month)
        days_in_month = (datetime.date(TODAY_D.year + (TODAY_D.month // 12), (TODAY_D.month % 12) + 1, 1) - datetime.timedelta(days=1)).day
        ok('날짜 바 클릭 → 달력 팝업 열림 · aria-expanded=true', c0['open'] and datebar(pg)['exp'] == 'true')
        ok('제목 `%s` · 요일 7 (일 월 화 수 목 금 토) · 날짜 %d칸' % (ym_ko, days_in_month),
           c0['ttl'] == ym_ko and c0['wd'] == ['일', '월', '화', '수', '목', '금', '토'] and c0['nCells'] == days_in_month, (c0.get('ttl'), c0.get('wd'), c0.get('nCells')))
        exp_has = {ds(0): TODAY_ROWS, ds(A): len(day_rows(A)), ds(B): len(day_rows(B)), ds(C): len(day_rows(C)),
                   ds(D_): len(day_rows(D_)), ds(E): len(day_rows(E)), ds(F): len(day_rows(F))}
        ok('날짜 아래 숫자 = 그날 주소 보관 건수 (%d일 배지)' % N_DAYS,
           c0['nHas'] == N_DAYS and c0['has'] == exp_has, (c0['nHas'], c0['has']))
        ok('오늘 = today 테두리 · 선택 = 오늘 (sel) · 오늘 `%s`' % TODAY, len(c0['today']) == 1 and c0['today'][0] == TODAY and c0['sel'] == [TODAY], (c0['today'], c0['sel']))
        ok('안내 `날짜 아래 숫자 = 그날 주소 보관 건수 · 누르면 그날로 전환`', '주소 보관 건수' in c0['hint'] and '누르면 그날로 전환' in c0['hint'], c0['hint'])
        ok('하단 [오늘] [어제] · `다른 날짜` [date] [이동] · date 값 = 오늘',
           c0['qs'] == ['오늘', '어제'] and c0['other'] == '다른 날짜' and c0['go'] == '이동' and c0['dateVal'] == TODAY, c0)
        ok('달력 카드가 화면 안 가운데 (폭 340 이하)', c0['card']['w'] <= 342 and c0['card']['left'] >= 15 and c0['card']['top'] >= 0, c0['card'])
        ovc = over_x(pg)
        ok('390px 달력 열림 가로 넘침 0', ovc['sw'] <= ovc['w'] and not ovc['bad'], ovc)
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_calendar_390.png'))
        # 이전 달 / 다음 달
        pg.click('#dCalBox .cal-nav[data-act="calprev"]')
        pg.wait_for_timeout(350)
        pm = (TODAY_D.replace(day=1) - datetime.timedelta(days=1))
        cpm = cal(pg)
        ok('◀ 이전 달 → `%d년 %d월` · 배지 0' % (pm.year, pm.month), cpm['ttl'] == '%d년 %d월' % (pm.year, pm.month) and cpm['nHas'] == 0, (cpm.get('ttl'), cpm.get('nHas')))
        pg.click('#dCalBox .cal-nav[data-act="calnext"]')
        pg.click('#dCalBox .cal-nav[data-act="calnext"]')
        pg.wait_for_timeout(350)
        nm = (TODAY_D.replace(day=28) + datetime.timedelta(days=7)).replace(day=1)
        cnm = cal(pg)
        ok('▶ 다음 달 → `%d년 %d월`' % (nm.year, nm.month), cnm['ttl'] == '%d년 %d월' % (nm.year, nm.month), cnm.get('ttl'))
        # ESC 닫힘
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(350)
        ok('ESC → 달력 닫힘 · aria-expanded=false', (not cal(pg)['open']) and datebar(pg)['exp'] == 'false')
        # 바깥 클릭 닫힘
        pg.click('#dDateBtn')
        pg.wait_for_timeout(350)
        pg.mouse.click(8, 300)
        pg.wait_for_timeout(350)
        ok('어두운 바탕 클릭 → 달력 닫힘', not cal(pg)['open'])
        # ✕ 닫힘
        pg.click('#dDateBtn')
        pg.wait_for_timeout(350)
        pg.click('#dCalBox .cal-x')
        pg.wait_for_timeout(350)
        ok('✕ → 달력 닫힘', not cal(pg)['open'])

        print('\n[D] %s 보관본으로 전환 (시안 컷 3)' % md(A))
        pg.click('#dDateBtn')
        pg.wait_for_timeout(400)
        pg.click('#dCalBox .cal-cell[data-date="%s"]' % ds(A))
        pg.wait_for_timeout(700)
        dbA = datebar(pg)
        print('   datebar:', dbA['lbl'], '| past:', dbA['past']['txt'])
        ok('날짜 클릭 → 팝업 닫힘 · 날짜 바 `📅 %s ▾` · 오늘/어제 강조 꺼짐' % lbl(A),
           (not cal(pg)['open']) and dbA['lbl'] == lbl(A) and (not dbA['tOn']) and (not dbA['yOn']), dbA)
        ok('배너 `📅 %s 보관본을 보고 있어요 · 모든 탭이 이 날짜 기준` + `오늘로 ↩️`' % full(A),
           dbA['past']['h'] > 0 and full(A) in dbA['past']['txt'] and '보관본을 보고 있어요 · 모든 탭이 이 날짜 기준' in dbA['past']['txt'] and dbA['past']['btn'] == '오늘로 ↩️', dbA['past'])
        ok('탭 숫자 배지 숨김 (CS · 발송 요청 <b> 0개)', pg.evaluate("document.querySelectorAll('#dStaffTabs .p30-tab b').length") == 0)
        ok('탭 4개 그대로 · 📦 아침 포장 활성', pg.evaluate("document.querySelectorAll('#dStaffTabs .p30-tab').length") == 4 and pg.evaluate("document.querySelector('#dStaffTabs .p30-tab.on').getAttribute('data-board')") == 'pack')
        sA = pg.inner_text('#dStaffPack .p30-sum')
        nA = len(day_rows(A))
        expA = '아침 포장 %d명 · 상품 %d개 · 총 %s원' % (nA, len(DAYS[A]), format(day_sum(A), ','))
        print('   sum:', sA, '| exp:', expA)
        ok('요약 = 그날 daylog `%s`' % expA, sA == expA, sA)
        chipsA = pg.evaluate("Array.from(document.querySelectorAll('#dStaffPack .p30-chip')).map(e => e.innerText.replace(/\\n/g, ' ').trim())")
        ok('칩 = `전체 %d` · `%s`' % (nA, A_MD_LBL), chipsA == ['전체 %d' % nA, A_MD_LBL], chipsA)
        cardsA = pg.evaluate("""() => Array.from(document.querySelectorAll('#dStaffPack .p30-card')).map(c => ({
          name: (c.querySelector('.p30-name') || {}).innerText || '', amt: (c.querySelector('.p30-amt') || {}).innerText || '',
          cnt: (c.querySelector('.p30-cnt') || {}).innerText || '', src: (c.querySelector('.p30-src') || {}).innerText || '',
          st: (c.querySelector('.p30-state') || {}).innerText || '', addr: (c.querySelector('.dd-paddr') || {}).innerText || '',
          btns: c.querySelectorAll('button').length }))""")
        print('   cards:', [(c['name'].replace('\n', ' '), c['amt'], c['st']) for c in cardsA[:2]])
        ok('그날 카드 %d장 — 읽기 전용 버튼 0 · `라시타 Moo Koy` 32,000원 · `📦 %s 보관` · 주소' % (len(day_rows(A)), md(A)),
           len(cardsA) == nA and all(c['btns'] == 0 for c in cardsA) and '라시타' in cardsA[0]['name'] and 'Moo Koy' in cardsA[0]['name'] and
           '32,000' in cardsA[0]['amt'] and (A_MD_LBL in cardsA[0]['st']) and '정읍시' in cardsA[0]['addr'] and '010-5561-7336' in cardsA[0]['src'], cardsA[0])
        aA = arch(pg)
        gA_open = [g for g in aA['groups'] if g['d'] == ds(A)][0]
        g0A = aA['groups'][0]
        ok('주소 보관함 — A 묶음만 펼침 · 오늘 묶음 접힘 · `11:50` 안내 숨김',
           gA_open['open'] and g0A['d'] == ds(0) and (not g0A['open']) and aA['note'] == '', (gA_open['open'], g0A['open'], aA['note']))
        ok('하단 바 = 🖨️ A4 출력 · 공유 1개', pg.evaluate("Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(b => b.innerText.trim())") == ['🖨️ A4 출력 · 공유'])
        ovp = over_x(pg)
        ok('390px 지난 날짜 보관본 가로 넘침 0', ovp['sw'] <= ovp['w'] and not ovp['bad'], ovp)
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_past_390.png'))
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_past_390_full.png'), full_page=True)

        print('\n[D-2] 지난 날짜 A4 미리보기 (그날 목록)')
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=10000)
        pg.wait_for_timeout(700)
        a4 = pg.evaluate("""() => {
          const sc = document.getElementById('dA4Scrim'); if (!sc) return null;
          const f = sc.querySelector('.a4-fig');
          return { open: true, mod: (() => { const r = sc.querySelector('.a4-modal').getBoundingClientRect(); return { top: Math.round(r.top) }; })(),
            pbB: (() => { const p = document.getElementById('dPastBar'); const r = p.getBoundingClientRect(); return Math.round(r.bottom); })(),
            cap: (f.querySelector('.a4-cap-t') || {}).textContent || '', title: (f.querySelector('.a4sh-title') || {}).textContent || '',
            sum: (f.querySelector('.a4sh-sum') || {}).textContent || '',
            rows: Array.from(f.querySelectorAll('tbody tr')).map(tr => Array.from(tr.children).map(td => td.textContent.trim())),
            heads: Array.from(f.querySelectorAll('thead th')).map(th => th.textContent.trim()) };
        }""")
        print('   a4:', a4['title'], '|', a4['sum'], '| rows', len(a4['rows']))
        ok('A4 미리보기 열림 — 묶음 1/1 · 그날 날짜 · 5줄 · 첫 줄은 `Moo Koy` 32,000 · 입금 `—` · 상태 `📦 보관`',
           a4['cap'] == '묶음 1/1 · %s' % ds(A) and len(a4['rows']) == nA and a4['rows'][0][0] == 'Moo Koy' and a4['rows'][0][2] == '32,000' and
           a4['rows'][0][3] == '—' and a4['rows'][0][4] == '📦 보관' and a4['heads'] == ['고객', '상품번호', '합계', '입금', '발송/킵요청'], a4['rows'][0] if a4['rows'] else a4)
        ok('요약 `고객 %d명 · 상품 %d건 · 합계 %s원 · 📦 %s 보관본`' % (nA, nA, format(day_sum(A), ','), md(A)), a4['sum'] == '고객 %d명 · 상품 %d건 · 합계 %s원 · 📦 %s 보관본' % (nA, nA, format(day_sum(A), ','), md(A)), a4['sum'])
        ok('A4 미리보기는 배너 아래에서 시작 (배너 보임)', a4['mod']['top'] >= a4['pbB'], (a4['mod'], a4['pbB']))
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_timeout(400)
        ok('A4 다시 누르면 닫힘', pg.evaluate("!document.getElementById('dA4Scrim')"))

        print('\n[D-3] 지난 날짜 — 🚚 발송 요청 · ✍️ 택배 입력 · 💬 CS 탭')
        pg.click('#dStaffTabs [data-board="ship"]')
        pg.wait_for_timeout(500)
        sh = pg.evaluate("""() => { const l = document.querySelector('#dStaffLists .d-list.show'); if (!l) return null;
          return { title: (l.querySelector('.d-list-h b') || {}).innerText || '', n: (l.querySelector('.d-list-h i') || {}).innerText || '',
                   cards: l.querySelectorAll('.dd-pcard').length, first: (l.querySelector('.p30-name') || {}).innerText || '',
                   bars: document.querySelectorAll('#ddRole .d-bar').length }; }""")
        ok('🚚 발송 요청 탭 = `📦 %s 보관 주소` · 5건 · 카드 5장 · 아래 바 숨김' % lbl(A),
           sh and sh['title'] == '📦 %s 보관 주소' % lbl(A) and sh['n'] == '%d건' % nA and sh['cards'] == nA and ('라시타' in sh['first']) and sh['bars'] == 0, sh)
        pg.click('#dStaffTabs [data-board="input"]')
        pg.wait_for_timeout(500)
        inp = pg.evaluate("""() => ({ note: (() => { const n = document.getElementById('dPastInputNote'); return n && n.offsetHeight > 0 ? n.innerText.trim() : ''; })(),
          boxHidden: (() => { const b = document.getElementById('dBox'); return !b || b.hidden || b.offsetHeight === 0; })(),
          bars: Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(b => b.innerText.trim()),
          archHidden: (() => { const a = document.getElementById('dStaffArch'); return !a || a.offsetHeight === 0; })() })""")
        ok('✍️ 택배 입력 탭 = 안내 `📅 지난 날짜 보관본에서는 택배 입력을 할 수 없어요 — …` · 입력칸 숨김 · 아래 바 2버튼',
           '지난 날짜 보관본에서는 택배 입력을 할 수 없어요' in inp['note'] and inp['boxHidden'] and inp['bars'] == ['✅ 오늘 송장 등록 완료', '🤖 AI 엑셀 만들기'] and inp['archHidden'], inp)
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_past_input_390.png'))
        pg.click('#dStaffTabs [data-board="cs"]')
        pg.wait_for_timeout(500)
        csx = pg.evaluate("({ scrim: !!document.getElementById('dRScrim'), toast: (document.getElementById('toast') || {}).innerText || '' })")
        ok('💬 CS 탭 = 안내 토스트 `지난 날짜 보관본에는 CS 기록이 없어요` · 팝업 안 열림', csx['scrim'] is False and 'CS 기록이 없어요' in csx['toast'], csx)
        pg.click('#dStaffTabs [data-board="pack"]')
        pg.wait_for_timeout(500)

        print('\n[E] 오늘로 복귀 · 기록 없는 날 · 빈 daylog 날짜')
        pg.click('#dPastBar [data-act="date-today"]')
        pg.wait_for_timeout(700)
        dbT = datebar(pg)
        ok('`오늘로 ↩️` → 배너 사라짐 · 날짜 바 `%s` · 오늘 on' % lbl(0), dbT['past']['h'] == 0 and dbT['lbl'] == lbl(0) and dbT['tOn'], dbT)
        ok('오늘 화면 복귀 — 요약 `%s` · 탭 배지 2개 다시 보임' % TODAY_SUM,
           pg.inner_text('#dStaffPack .p30-sum') == TODAY_SUM and pg.evaluate("document.querySelectorAll('#dStaffTabs .p30-tab b').length") == 2)
        ok('오늘 화면 복귀 — 보관함 오늘 묶음 펼침 · `11:50` 안내 다시 보임',
           arch(pg)['groups'][0]['open'] and '11:50' in arch(pg)['note'])
        # 어제 버튼 (어제 날짜에는 daylog 없음)
        pg.click('#dYdayBtn')
        pg.wait_for_timeout(500)
        t1 = pg.evaluate("(document.getElementById('toast') || {}).innerText || ''")
        ok('`어제` 버튼 → `%s에는 보관된 기록이 없어요` 토스트 · 날짜 바 그대로' % lbl(-1),
           ('%s에는 보관된 기록이 없어요' % lbl(-1)) in t1 and datebar(pg)['lbl'] == lbl(0), t1)
        # 달력에서 (기록 없는 날) 클릭
        pg.click('#dDateBtn')
        pg.wait_for_timeout(350)
        if ds(NONE_DAY).startswith('%d-%02d' % (TODAY_D.year, TODAY_D.month)):
            pg.click('#dCalBox .cal-cell[data-date="%s"]' % ds(NONE_DAY))
            pg.wait_for_timeout(400)
            t2 = pg.evaluate("(document.getElementById('toast') || {}).innerText || ''")
            ok('기록 없는 날(%s) 클릭 → `%s에는 보관된 기록이 없어요` · 날짜 유지' % (md(NONE_DAY), lbl(NONE_DAY)),
               ('%s에는 보관된 기록이 없어요' % lbl(NONE_DAY)) in t2 and datebar(pg)['lbl'] == lbl(0), t2)
        else:
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(300)
            ok('기록 없는 날 클릭 검사 건너뜀 (월 경계)', True)
        if not cal(pg)['open']:
            pg.click('#dDateBtn')
            pg.wait_for_timeout(350)
        # 다른 날짜 [date] [이동] → 빈 daylog 날짜 G
        pg.evaluate("""(v) => { const i = document.getElementById('dCalDate'); i.value = v; }""", ds(G))
        pg.click('#dCalBox .cal-go')
        pg.wait_for_timeout(700)
        dbG = datebar(pg)
        empG = pg.inner_text('#dStaffPack')
        ok('다른 날짜 [%s] [이동] → 그 날짜 보관본 · `%s에는 보관된 주소가 없어요`' % (ds(G), lbl(G)),
           dbG['lbl'] == lbl(G) and dbG['past']['h'] > 0 and ('%s에는 보관된 주소가 없어요' % lbl(G)) in empG, (dbG['lbl'], empG[:120]))
        ok('빈 보관본 요약 = `아침 포장 0명 · 상품 0개 · 총 0원`', '아침 포장 0명 · 상품 0개 · 총 0원' in empG, empG[:120])
        pg.click('#dPastBar [data-act="date-today"]')
        pg.wait_for_timeout(500)

        print('\n[F] 사장님 3535 — 날짜 바 · 지난 날짜 📦 아침 포장 보관본 · 🏢 실제 작업은 오늘')
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(500)
        pg.keyboard.type('3535', delay=60)
        pg.wait_for_timeout(1600)
        o0 = datebar(pg)
        ok('3535 → 사장님 모드 · 날짜 바 그대로 (📅 %s)' % lbl(0), pg.evaluate("document.documentElement.getAttribute('data-dd-role')") == 'owner' and o0['has'] and o0['lbl'] == lbl(0), o0)
        ok('사장님 📦 아침 포장 화면 — 오늘 보드 3장', pg.evaluate("document.querySelectorAll('#dOwnerPack .p30-card').length") == 3)
        pg.click('#dDateBtn')
        pg.wait_for_timeout(350)
        pg.click('#dCalBox .cal-cell[data-date="%s"]' % ds(A))
        pg.wait_for_timeout(700)
        oA = pg.evaluate("""() => ({
          ov: document.querySelector('#dModes .d-mode.on').getAttribute('data-view'),
          packVis: !!document.getElementById('dOwnerPack') && document.getElementById('dOwnerPack').offsetHeight > 0,
          cards: document.querySelectorAll('#dOwnerPack .dd-pcard').length,
          sum: (document.querySelector('#dOwnerPack .p30-sum') || {}).innerText || '',
          past: (document.getElementById('dPastBar') || {}).offsetHeight || 0
        })""")
        ok('사장님 지난 날짜 선택 → 📦 아침 포장 보관본 (카드 %d장 · 요약 `아침 포장 %d명 …`) · 배너' % (nA, nA),
           oA['ov'] == 'pack' and oA['packVis'] and oA['cards'] == nA and ('아침 포장 %d명' % nA) in oA['sum'] and oA['past'] > 0, oA)
        pg.screenshot(path=os.path.join(SHOTS, 'v33_local_owner_past_390.png'))
        pg.click('#dModes .d-mode[data-view="work"]')
        pg.wait_for_timeout(700)
        oW = pg.evaluate("""() => ({ ov: document.querySelector('#dModes .d-mode.on').getAttribute('data-view'),
          toast: (document.getElementById('toast') || {}).innerText || '', lbl: document.getElementById('dDateLbl').textContent,
          past: document.getElementById('dPastBar').offsetHeight, board: !!document.querySelector('#dOwnerPane .d-board') })""")
        ok('🏢 실제 작업 클릭 → 오늘 기준으로 복귀 + 안내 `🏢 실제 작업은 오늘 기준이에요` · 사장 확인 보드 그대로',
           oW['ov'] == 'work' and oW['lbl'] == lbl(0) and oW['past'] == 0 and oW['board'] and '실제 작업은 오늘 기준' in oW['toast'], oW)
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(1400)
        ok('🔒 잠금 1탭 → 직원 · 날짜 바 그대로', pg.evaluate("document.documentElement.getAttribute('data-dd-role')") == 'staff' and datebar(pg)['lbl'] == lbl(0))

        print('\n[G] 새로고침해도 보던 날짜·묶음 상태 유지')
        pg.click('#dDateBtn')
        pg.wait_for_timeout(350)
        pg.click('#dCalBox .cal-cell[data-date="%s"]' % ds(A))
        pg.wait_for_timeout(600)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
        pg.wait_for_timeout(1800)
        pg.evaluate("""(arg) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); }; }""", FAKE)
        gReload = datebar(pg)
        ok('지난 날짜 보관본 보다가 새로고침 → 그 날짜 그대로 (%s) · 배너 그대로' % lbl(A),
           gReload['lbl'] == lbl(A) and gReload['past']['h'] > 0 and ('아침 포장 %d명' % nA) in pg.inner_text('#dStaffPack .p30-sum'), gReload)
        pg.click('#dPastBar [data-act="date-today"]')
        pg.wait_for_timeout(500)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
        pg.wait_for_timeout(1500)
        pg.evaluate("""(arg) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); }; }""", FAKE)
        ok('오늘로 돌아온 뒤 새로고침 → 오늘 화면', datebar(pg)['lbl'] == lbl(0) and datebar(pg)['tOn'])

        print('\n[H] 한·태·영 사전 · 언어 전환')
        dmiss = pg.evaluate("""() => {
          const D = window.DD_DICT; if (!D) return ['(사전 없음)'];
          const out = [];
          Object.keys(D.ko).forEach(k => ['th', 'en'].forEach(l => { if (D[l][k] === undefined) out.push(l + ':' + k); }));
          Object.keys(D.th).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
          Object.keys(D.en).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
          return out;
        }""")
        ok('사전 ko/th/en 키 동일 (누락 0)', not dmiss, dmiss[:8])
        hang = pg.evaluate("""() => {
          const D = window.DD_DICT; const bad = [];
          ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => { if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) bad.push(l + ':' + k); }));
          return bad;
        }""")
        ok('태국어·영어 사전 문구에 한국어 0', not hang, hang[:8])
        pg.click('#ddRole .d-seg b[data-l="th"]')
        pg.wait_for_timeout(900)
        th = pg.evaluate("""() => ({ y: document.getElementById('dYdayBtn').innerText.trim(), t: document.getElementById('dTodayBtn').innerText.trim(),
          arch: document.querySelector('#dArchSec .dd-arch-h .t').innerText.trim(), note: (document.querySelector('#dArchSec .dd-note') || {}).innerText || '',
          bar: document.getElementById('dDateBar').innerText.replace(/\\n/g, ' ').trim() })""")
        ok('태국어 — [เมื่อวาน] [วันนี้] · คลังที่อยู่ · 시간 23:50 안내', th['y'] == 'เมื่อวาน' and th['t'] == 'วันนี้' and 'คลังที่อยู่' in th['arch'] and '23:50' in th['note'] and not any('\uac00' <= ch <= '\ud7a3' for ch in th['bar']), th)
        pg.click('#dDateBtn')
        pg.wait_for_timeout(500)
        cth = cal(pg)
        ok('태국어 달력 — `เดือน %d ปี %d` · 요일 7 태국어 · 오늘/어제 · วันอื่น/ไป' % (TODAY_D.month, TODAY_D.year),
           cth['ttl'] == 'เดือน %d ปี %d' % (TODAY_D.month, TODAY_D.year) and cth['wd'] == ['อา', 'จ', 'อ', 'พ', 'พฤ', 'ศ', 'ส'] and
           cth['qs'] == ['วันนี้', 'เมื่อวาน'] and cth['other'] == 'วันอื่น' and cth['go'] == 'ไป' and not any('\uac00' <= ch <= '\ud7a3' for ch in cth['hint']), cth)
        pg.click('#dCalBox .cal-cell[data-date="%s"]' % ds(A))
        pg.wait_for_timeout(600)
        pth = pg.evaluate("""() => ({ banner: document.getElementById('dPastBar').innerText.replace(/\\n/g, ' ').trim(),
          btn: document.querySelector('#dPastBar button').innerText.trim(),
          card: document.querySelector('#dStaffPack .p30-state').innerText.trim() })""")
        ok('태국어 배너 · `กลับวันนี้ ↩️` · 카드 `📦 เก็บไว้ %s`' % md(A),
           'กำลังดูสำเนาที่เก็บไว้' in pth['banner'] and pth['btn'] == 'กลับวันนี้ ↩️' and pth['card'] == '📦 เก็บไว้ %s' % md(A) and not any('\uac00' <= ch <= '\ud7a3' for ch in pth['banner']), pth)
        ovth = over_x(pg)
        ok('태국어 390px 지난 날짜 보관본 넘침 0', ovth['sw'] <= ovth['w'] and not ovth['bad'], ovth)
        pg.click('#ddRole .d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        en = pg.evaluate("""() => ({ y: document.getElementById('dYdayBtn').innerText.trim(), t: document.getElementById('dTodayBtn').innerText.trim(),
          banner: document.getElementById('dPastBar').innerText.replace(/\\n/g, ' ').trim(), btn: document.querySelector('#dPastBar button').innerText.trim(),
          arch: document.querySelector('#dArchSec .dd-arch-h .t').innerText.trim() })""")
        ok('영어 — [Yesterday] [Today] · `Viewing the archived copy · all tabs use this date` · `Today ↩️` · 📁 Address archive',
           en['y'] == 'Yesterday' and en['t'] == 'Today' and 'Viewing the archived copy' in en['banner'] and en['btn'] == 'Today ↩️' and en['arch'] == '📁 Address archive' and not any('\uac00' <= ch <= '\ud7a3' for ch in en['banner']), en)
        pg.click('#dDateBtn')
        pg.wait_for_timeout(500)
        cen = cal(pg)
        ok('영어 달력 — `%d-%d` · Su..Sa · Today/Yesterday · Go' % (TODAY_D.year, TODAY_D.month),
           cen['ttl'] == '%d-%d' % (TODAY_D.year, TODAY_D.month) and cen['wd'] == ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'] and cen['qs'] == ['Today', 'Yesterday'] and cen['go'] == 'Go', cen)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(300)
        pg.click('#dPastBar [data-act="date-today"]')
        pg.wait_for_timeout(500)
        pg.click('#ddRole .d-seg b[data-l="ko"]')
        pg.wait_for_timeout(900)
        ok('한국어 복귀 — 날짜 바 `%s`' % lbl(0), datebar(pg)['lbl'] == lbl(0) and datebar(pg)['today'] == '오늘')
        ctx.close()

        # ══════════════ 320px ══════════════
        print('\n[I] 320px')
        ctx2 = mkctx(br, 320, 800)
        p2 = ctx2.new_page()
        attach_err(p2, '320')
        unlock(p2, '1515')
        ov1 = over_x(p2)
        ok('320px 오늘 화면 가로 넘침 0', ov1['sw'] <= ov1['w'] and not ov1['bad'], ov1)
        p2.screenshot(path=os.path.join(SHOTS, 'v33_local_today_320.png'))
        p2.click('#dDateBtn')
        p2.wait_for_timeout(500)
        ov2 = over_x(p2)
        ok('320px 달력 열림 가로 넘침 0', ov2['sw'] <= ov2['w'] and not ov2['bad'], ov2)
        p2.screenshot(path=os.path.join(SHOTS, 'v33_local_calendar_320.png'))
        p2.click('#dCalBox .cal-cell[data-date="%s"]' % ds(A))
        p2.wait_for_timeout(600)
        ov3 = over_x(p2)
        ok('320px 지난 날짜 보관본 가로 넘침 0', ov3['sw'] <= ov3['w'] and not ov3['bad'], ov3)
        p2.screenshot(path=os.path.join(SHOTS, 'v33_local_past_320.png'))
        ctx2.close()

        br.close()

    httpd.shutdown()
    print('\n오류 %d · 통과 %d · 실패 %d' % (len(ERRS), len(PASS), len(FAIL)))
    if ERRS:
        print('ERRS:', ERRS[:10])
    if FAIL:
        print('FAILS:')
        for f in FAIL:
            print('  -', f)
    return 0 if (not FAIL and not ERRS) else 1


if __name__ == '__main__':
    raise SystemExit(main())
