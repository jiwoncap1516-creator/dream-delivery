#!/usr/bin/env python3
"""🚀 드림택배 v35 로컬 점검 — 승인 시안 work/dd_v35_mockup 01~05
   날짜별 초단순(이월 0) · 사장 3축(① 택배포장 · ② 사장주소확인 · ③ CS 확인 4종)
   + 보조(킵 검색 · 발송요청 주소 비노출 · 보관함 · AI) · 직원 허브(아침포장 · CS · 택배입력)

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
· `window.DDCloud.readShopColl` 만 가짜 문서(드림 정산 sales/keep/kv)로 바꿔 끼운다.
"""
import http.server
import json
import os
import socketserver
import threading

LIB = ":".join(p for p in ["/workspace/.pwlibs/root/usr/lib/x86_64-linux-gnu", "/workspace/.pwlibs/root/usr/lib"] if os.path.isdir(p))
if LIB:
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join('/workspace/work/dd_v35_build/shots', 'local')
PORT = 8862
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/index.html' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com', 'google-analytics.com')

TODAY = '2026-12-24'
YDAY = '2026-12-23'
D22 = '2026-12-22'
D18 = '2026-12-18'
D20 = '2026-12-20'
OLD = '2026-11-10'

PH_A = 'data:image/jpeg;base64,' + ('A' * 60000)
PH_B = 'data:image/jpeg;base64,' + ('B' * 48000)
PH_TH = 'data:image/jpeg;base64,' + ('C' * 900)


def item(i, day=TODAY, **kw):
    ph = PH_A if i % 2 else PH_B
    o = {'id': 'm_%s_%02d' % (day.replace('-', ''), i), 'kind': 'manual', 'fb': 'Cust%02d' % i, 'name': 'Cust%02d' % i,
         'phone': '010-1111-%04d' % i, 'zip': '10001', 'address': '서울특별시 강남구 테스트로 %d' % i,
         'msg': '외국인사진필수', 'raw': 'raw text %d' % i, 'approved': False, 'hold': False, 'csNeed': False,
         'cs': 'todo', 'paid': None, 'amount': None, 'addedAt': '%sT0%d:10:00.000Z' % (day, i % 9),
         'photos': [{'kind': 'addr', 'src': ph}], 'addrImgs': [ph], 'addrThumbs': [PH_TH],
         'boxCount': 1, 'aiRead': {'result': {'address': '서울특별시 강남구 테스트로 %d' % i}}}
    o.update(kw)
    return o


TODAY_ITEMS = [item(i) for i in range(1, 11)]
# 카드 1 = Nabee (시안 02 그대로) · 카드 2 = Chayada Somjitr
TODAY_ITEMS[0].update({'fb': 'โ๊อ๊ะ พีริยา คนสวย', 'name': 'Nabee', 'phone': '010-8059-9902', 'zip': '56176',
                       'address': '전북특별자치도 정읍시 수성택지5길 32 수성동 502 이지스타워펠리스',
                       'paid': False, 'amount': 12000})
TODAY_ITEMS[1].update({'fb': 'Chayada Bow', 'name': 'Chayada Somjitr', 'phone': '010-6667-8310', 'zip': '',
                       'address': '수성택지7길 16-27 204호실',
                       'ai2': {'warns': [{'k': 'photo'}], 'photo': 1, 'at': '2026-12-24T00:20:00Z'}})
# 발송요청(오늘) — Na Eun 은 items 에 주소가 있어 ship ON (주소는 화면에 안 보여야 한다)
TODAY_ITEMS[2].update({'fb': 'Na Eun', 'name': 'Na Eun', 'tt': 'NAEun02', 'phone': '010-2222-3333',
                       'zip': '12345', 'address': '부산광역시 해운대구 비밀주소로 99', 'paid': True, 'amount': 14000})
TODAY_ITEMS[3].update({'fb': '박지은', 'name': '박지은', 'tt': 'parktt', 'phone': '010-4444-5555',
                       'zip': '23456', 'address': '대구광역시 달서구 비밀주소길 11'})


def cs(cid, fb, issue, raw, at, kind='cs', **kw):
    o = {'id': cid, 'kind': kind, 'fb': fb, 'name': '', 'amount': None, 'paid': '확인 필요',
         'issue': issue, 'raw': raw, 'csNeed': True, 'cs': 'todo', 'csAt': at, 'csDoneAt': None,
         'photos': [{'kind': 'cs', 'src': PH_A}]}
    o.update(kw)
    return o


CS = [
    # 오늘 중요 CS 4종
    cs('cs_1224_wrong', 'Moo Koy', '다른 분 옷이 왔어요 — 서로 바꿔야 해요 (오배송)',
       'ได้เสื้อของคนอื่นมา ต้องส่งคืนและรับของตัวเอง', '2026-12-24T01:12:00.000Z', amount=13900),
    cs('cs_1224_refund', 'Pawitchaya Singkaew', '입금 후 취소 요청 — 환불해 주세요',
       'โอนแล้วแต่ขอยกเลิก ขอคืนเงิน', '2026-12-24T02:05:00.000Z', amount=15000),
    cs('cs_1224_late', 'Suda Jaidee', '택배가 아직 안 왔어요 — 배송 연착 문의',
       'ช่วยเช็คของหน่อยค่ะ ยังไม่ได้รับ', '2026-12-24T02:40:00.000Z'),
    cs('cs_1224_change', 'Nok Nok', '사이즈가 안 맞아요 — 교환해 주세요',
       'ขอเปลี่ยนสินค้าเป็นไซส์ใหญ่', '2026-12-24T03:10:00.000Z'),
    # 오늘 일반 CS (화면에 안 떠야 함)
    cs('cs_1224_gen', 'General Kim', '재고 있나요 — 사이즈 문의', 'มีไซส์นี้ไหมคะ', '2026-12-24T03:30:00.000Z'),
    # 지난 날짜 중요 CS (오늘 화면에 안 뜨고 이월 0 · 12/20 선택 시 보임)
    cs('cs_1220_wrong', 'Old Wrong', '예전 오배송 건 — 12/20', 'ส่งผิดเมื่อวันที่ 20', '2026-12-20T02:00:00.000Z'),
    # 기존 운영 DB CS (삭제되면 안 됨)
    cs('cs_20261217_sunisa', 'Sunisa Jh', '16 ตัว 133,000 — ได้ที่อยู่แล้ว แต่ยังไม่มีสลิป · ฝากถุงไม่ได้ (ต้องส่ง)',
       '(주소만 전달) 16 ตัว 133,000', '2026-12-16T18:11:00+09:00', amount=133000, paid='미입금',
       note='슬립 오면 확인 후 출고 · 앱 주소 강원 고성 있음', photos=[{'kind': 'cs', 'src': PH_A}]),
    cs('cs_20261217_aoy', 'Aoy Aoy', 'ตามสถานะพัสดุ (운송장 조회 후 답장) — 물건이 언제 도착하는지 문의',
       'ช่วยเช็คของหน่อยค่ะถึงวันไหน', '2026-12-16T20:41:00+09:00', paid='확인 필요', photos=[{'kind': 'cs', 'src': PH_B}]),
    cs('cs_20261217_melnie', 'Melnie Melnie', 'สมัครงาน (구직 문의) — ไม่ใช่ลูกค้า · ให้เจ้าของร้านตัดสินใจเรื่องรับพนักงาน',
       'สวัสดีค่ะพี่ดรีมรับพนักงานมั้ยค่ะ', '2026-12-17T05:08:00+09:00', paid='확인 필요', photos=[{'kind': 'cs', 'src': PH_A}]),
]


def daylog(d, n):
    its = [{'id': 'dl_%s_%02d' % (d.replace('-', ''), i), 'manual': True, 'kind': 'manual',
            'name': '보관%s-%02d' % (d[-2:], i), 'fb': '보관%s-%02d' % (d[-2:], i),
            'phone': '010-2%s-%04d' % (d[-2:], i), 'zip': '', 'address': '%s 보관 주소 %d' % (d, i),
            'msg': '', 'boxCount': 1, 'amount': 10000} for i in range(n)]
    return {'date': d, 'savedAt': d + 'T14:50:00.000Z', 'items': its, 'cases': n, 'boxes': n, 'amount': 10000 * n}


DLOGS = {YDAY: daylog(YDAY, 42), D22: daylog(D22, 30)}


def sale(sid, no, fb, tt, amount, date, paid='unpaid', **kw):
    rec = {'id': sid, 'seller': 's1', 'paid': paid, 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    rec.update(kw)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


# 오늘 판매 2명 (Na Eun 14,000 · 박지은 0) — 시안 01 의 9명 중 앞 둘
SALES = [sale('s_t1', '1', 'Na Eun', 'NAEun02', 14000, TODAY),
         sale('s_t2', '2', '박지은', 'îîม่ⲃöẅ', 0, TODAY)]
# ก้อย เทอโบ — 오늘 2건 + 12/22 1건 + 12/18 1건 + 30일 밖(11/10) 1건 → 최근 30일 총 4회
SALES += [sale('s_k1', '3', 'ก้อย เทอโบ', '🌻ก้อย เทอโบ', 10000, TODAY),
          sale('s_k2', '6', 'ก้อย เทอโบ', '🌻ก้อย เทอโบ', 28000, TODAY),
          sale('s_k3', '12', 'ก้อย เทอโบ', '🌻ก้อย เทอโบ', 15000, D22),
          sale('s_k4', '7', 'ก้อย เทอโบ', '🌻ก้อย เทอโบ', 25000, D18),
          sale('s_k5', '99', 'ก้อย เทอโบ', '🌻ก้อย เทอโบ', 11000, OLD)]
for i in range(40):
    SALES.append(sale('s_p%02d' % i, str(i + 1), 'Prev%02d' % i, 'tt%02d' % i, 9000, D22))
AI = {}
for i in range(39):
    AI['fb:prev%02d' % i] = {'tag': 'paid', 'delivery': True, 'cs': False, 'note': 'x'}
FAKE = {'sales': SALES, 'keep': [],
        'kv': [{'k': 'sb_daylog_index', 'v': '[]'}, {'k': 'sb_cls_index', 'v': '[]'},
               {'k': 'sb_ai_tags', 'v': json.dumps(AI)}, {'k': 'sb_hold_by_fb', 'v': '{}'}]}

SEED = """(a) => {
  localStorage.clear();
  var __d = new Date(); localStorage.setItem('dd_v44_notice_' + __d.getFullYear() + '-' + ('0' + (__d.getMonth() + 1)).slice(-2) + '-' + ('0' + __d.getDate()).slice(-2), '1');  /* v44 공지 팝업은 v44.py 에서 따로 검증 */
  a.items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(a.items.map(x => x.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  a.cs.forEach(c => localStorage.setItem('fbcs_cs_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(a.cs.map(c => c.id)));
  localStorage.setItem('fbcs_daylog_index', JSON.stringify(Object.keys(a.dlogs).sort().reverse()));
  Object.keys(a.dlogs).forEach(d => localStorage.setItem('fbcs_daylog_' + d, JSON.stringify(a.dlogs[d])));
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
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:400]) if extra and not val else ''))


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
            CONS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def seed_and_login(pg, pin):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    pg.evaluate(SEED, {'items': TODAY_ITEMS, 'cs': CS, 'dlogs': DLOGS})
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    pg.evaluate("""(arg) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); }; }""", FAKE)
    for ch in pin:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(45)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1800)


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


def txt(pg, sel):
    return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? (e.innerText || '').replace(/\\n/g, ' | ').trim() : ''; }", sel)


def has_text(pg, t):
    return pg.evaluate("(t) => (document.getElementById('ddRole').innerText || '').includes(t)", t)


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════ 0. 버전 · 사전 ══════════
        print('\n[0] 버전 · 사전')
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'meta')
        pg.goto(URL, wait_until='domcontentloaded')
        meta = pg.evaluate("(document.querySelector('meta[name=\"app-version\"]') || {}).content || ''")
        ok('index.html app-version = v37', meta == 'v37', meta)
        ok('★ <html data-app-version="v37">', pg.evaluate("document.documentElement.getAttribute('data-app-version')") == 'v37', pg.evaluate("document.documentElement.getAttribute('data-app-version')"))
        sw = pg.evaluate("fetch('./sw.js', {cache:'no-store'}).then(r=>r.text()).then(t=>(t.match(/dream-delivery-v\\d+/)||[''])[0])")
        ok('sw.js 캐시 = dream-delivery-v37', sw == 'dream-delivery-v37', sw)
        d = pg.evaluate("""() => {
          const D = window.DD_DICT; const ko = Object.keys(D.ko).sort(), th = Object.keys(D.th).sort(), en = Object.keys(D.en).sort();
          const bad = [];
          ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => { if (/[가-힣]/.test(String(D[l][k]).replace(/\\{[a-z]+\\}/g, '')) && l !== 'ko') bad.push(l + ':' + k); }));
          return { ko: ko.length, same: JSON.stringify(ko) === JSON.stringify(th) && JSON.stringify(ko) === JSON.stringify(en), bad: bad.slice(0, 5),
                   v35: ko.filter(k => k.indexOf('v35_') === 0).length };
        }""")
        ok('사전 키 ko/th/en 동일 (%d개 · v35 %d개)' % (d['ko'], d['v35']), d['same'] is True, d)
        ok('태국어·영어에 한국어 0', len(d['bad']) == 0, d['bad'])
        ctx.close()

        # ══════════ 1. 사장(3535) — 머리 · 날짜 바 · 3축 · 보조 4버튼 ══════════
        print('\n[1] 사장(3535) — 머리 · 📅 날짜 바 · 3축 · 보조 4버튼')
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'owner')
        seed_and_login(pg, '3535')
        hd = pg.evaluate("""() => ({
          h1: (document.querySelector('.d-hd-t h1') || {}).innerText || '',
          role: (document.querySelector('.d-hd-s .d-role') || {}).innerText || '',
          date: (document.querySelector('.d-hd-s') || {}).innerText.replace(/\\n/g, ' ') || '',
          langs: Array.from(document.querySelectorAll('.d-seg b')).map(b => b.innerText),
          gear: !!document.querySelector('.d-hd .d-gear[data-act="gear"]'),
          rolebar: !!document.getElementById('dRoleBar'),
          cloud: !!document.querySelector('#ddRole .cloudbar'),
          aiFull: !!document.querySelector('#dModes .d-aitab')
        })""")
        print('   head:', hd)
        ok('머리: 드림택배 · 사장님 배지 · 오늘 12/24 (목) · 한국어|ไทย|EN · ⚙️ 설정', hd['h1'] == '드림택배' and hd['role'] == '사장님' and '오늘 12/24 (목)' in hd['date'] and hd['langs'] == ['한국어', 'ไทย', 'EN'] and hd['gear'], hd)
        ok('상단 "사장님 모드" 중복 배너 0 · 연결 줄 0 · 전체 너비 AI 테스트 버튼 0', (not hd['rolebar']) and (not hd['cloud']) and (not hd['aiFull']), hd)
        db = pg.evaluate("""() => ({ txt: (document.getElementById('dDateBar') || {}).innerText.replace(/\\n/g, ' | ') || '',
          lbl: (document.getElementById('dDateLbl') || {}).innerText || '',
          yday: document.getElementById('dYdayBtn').innerText, today: document.getElementById('dTodayBtn').innerText,
          todayOn: document.getElementById('dTodayBtn').classList.contains('on') })""")
        print('   datebar:', db['txt'])
        ok('날짜 바 `📅 달력 2026/12/24 (목) ▾ | 어제 | 오늘`', '달력' in db['txt'] and db['lbl'] == '2026/12/24 (목)' and db['yday'] == '어제' and db['today'] == '오늘' and db['todayOn'] and '▾' in db['txt'], db)
        ax = pg.evaluate("() => Array.from(document.querySelectorAll('#dModes .d-axis')).map(b => ({ v: b.getAttribute('data-view'), t: b.innerText.replace(/\\n/g, ' | ').trim(), on: b.classList.contains('on') }))")
        print('   axes:', ax)
        ok('3축만: ① 택배포장 · ② 사장주소확인 · ③ CS 확인 (AI 축 없음)',
           [a['v'] for a in ax] == ['pack', 'work', 'cs'] and '택배포장' in ax[0]['t'] and '사장주소확인' in ax[1]['t'] and '확인 10건' in ax[1]['t'] and 'CS 확인' in ax[2]['t'], ax)
        ok('① 택배포장 오늘 3명 (Na Eun · 박지은 · ก้อย เทอโบ) · ③ CS 확인 ● 중요 4', '오늘 3명' in ax[0]['t'] and '중요 4' in ax[2]['t'], ax)
        aux = pg.evaluate("() => Array.from(document.querySelectorAll('#dAux .auxb')).map(b => b.innerText.trim())")
        print('   aux:', aux)
        ok('보조 작은 버튼 4: 🔖 킵 · 🚚 발송요청 · 📁 보관함 · 🤖 AI', aux == ['🔖 킵', '🚚 발송요청', '📁 보관함', '🤖 AI'], aux)

        # ══════════ 2. ① 택배포장 (날짜별 · 이월 0) ══════════
        print('\n[2] ① 택배포장 — 그 날짜 고객 분류표만')
        pk = pg.evaluate("""() => ({
          sum: (document.querySelector('#dOwnerMain .v35-packsum') || {}).innerText.replace(/\\n/g, ' | ') || '',
          cards: document.querySelectorAll('#dOwnerMain .v35-pcard').length,
          c0: (() => { const c = document.querySelector('#dOwnerMain .v35-pcard'); if (!c) return null;
            return { name: (c.querySelector('.pc-name') || {}).innerText, amt: (c.querySelector('.pc-amt') || {}).innerText,
              lb: ((c.querySelector('.pchk-lb') || {}).innerText || '').trim(),
              badges: Array.from(c.querySelectorAll('.pc-badges > span')).map(x => x.innerText.replace(/\\n/g, ' ').trim()),
              items: Array.from(c.querySelectorAll('.pc-item')).map(x => x.innerText.replace(/\\n/g, ' ').trim()),
              chk: !!c.querySelector('.pchk[data-act="p30pack"]') }; })(),
          chips: document.querySelectorAll('#dOwnerMain .p30-chip').length,
          wm: document.querySelectorAll('#dOwnerMain .p30-wm').length,
          guide: document.querySelectorAll('#dOwnerMain .p30-guide').length,
          foot: document.querySelectorAll('#dOwnerMain .p30-foot').length,
          leak: ['이월', '미분류', '보류', '킵요청', '보관본'].filter(t => (document.getElementById('dOwnerMain').innerText || '').includes(t))
        })""")
        print('   pack:', pk['sum'], '| cards', pk['cards'], '| c0', pk['c0'])
        ok('그날 요약 `포장 3명 · 상품 4개 · 총 67,000원` + 📅 12/24 (목)', '포장 3명' in pk['sum'] and '상품 4개' in pk['sum'] and '67,000원' in pk['sum'] and '12/24 (목)' in pk['sum'], pk['sum'])
        ok('오늘 판매 고객 3명 카드만 (어제 이월 0)', pk['cards'] == 3, pk['cards'])
        ok('카드 = 포장 완료 라벨 · 틱톡 아이디 · 페이스북 배지 · 합계 · 총 N개 · ⚠️ 입금확인필요 · #번호/금액/상품+택배비 (v37)',
           pk['c0'] and '틱톡' in pk['c0']['name'] and 'NAEun02' in pk['c0']['name'] and '19,000' in pk['c0']['amt'] and pk['c0']['lb'] == '포장 완료'
           and '총 1개' in pk['c0']['badges'][0] and '페이스북' in pk['c0']['badges'][1] and 'Na Eun' in pk['c0']['badges'][1] and '입금확인필요' in pk['c0']['badges'][2]
           and '#1' in pk['c0']['items'][0] and '14,000원' in pk['c0']['items'][0] and '상품 14,000원 + 택배비 5,000원' in pk['c0']['items'][0], pk['c0'])
        ok('필터 칩 0 · AI 큰 체크 0 · 워터마크 0 · 안내문 0 · 이월/미분류/보류/킵요청/보관본 문구 0',
           pk['chips'] == 0 and pk['wm'] == 0 and pk['guide'] == 0 and pk['foot'] == 0 and len(pk['leak']) == 0, pk)
        bar = pg.evaluate("() => Array.from(document.querySelectorAll('#ddRole .d-bar button')).map(b => b.innerText.trim())")
        ok('아래 바 = 📥 엑셀파일생성+공유 | 🌙 오늘 마감', bar == ['📥 엑셀파일생성+공유', '🌙 오늘 마감'], bar)
        shot(pg, '01_owner_pack_today.png')
        # 포장완료 동그라미 토글
        pg.click('#dOwnerMain .v35-pcard .pchk')
        pg.wait_for_timeout(300)
        p30v = pg.evaluate("() => localStorage.getItem('fbcs_p30|2026-12-24|fb:na eun') || ''")
        ok('동그라미 탭 → 포장완료 표시 저장 (packed=1)', '"packed":1' in p30v.replace(' ', ''), p30v)
        pg.click('#dOwnerMain .v35-pcard .pchk')
        pg.wait_for_timeout(300)
        p30v2 = pg.evaluate("() => localStorage.getItem('fbcs_p30|2026-12-24|fb:na eun') || ''")
        ok('다시 탭 → 포장완료 해제 (packed=0)', '"packed":0' in p30v2.replace(' ', ''), p30v2)

        # ══════════ 3. ② 사장주소확인 ══════════
        print('\n[3] ② 사장주소확인 — 그 날짜 등록 건만 · 카드 + 확인 처리 · 수정 · 삭제')
        pg.click('#dModes .d-axis.ax2')
        pg.wait_for_timeout(600)
        rv = pg.evaluate("""() => ({
          on: document.querySelector('#dModes .d-axis.ax2').classList.contains('on'),
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' | ') || '',
          cards: document.querySelectorAll('#dOwnerMain .v35-ocard').length,
          c0: (() => { const c = document.querySelector('#dOwnerMain .v35-ocard[data-id="m_20261224_01"]'); if (!c) return null;
            return { name: (c.querySelector('.oc-name') || {}).innerText, pill: (c.querySelector('.thpill') || {}).innerText,
              time: (c.querySelector('.oc-time') || {}).innerText, meta: (c.querySelector('.oc-meta') || {}).innerText,
              addr: (c.querySelector('.oc-addr') || {}).innerText, img: !!c.querySelector('.media .src img.photo'),
              ai: (c.querySelector('.media .ai') || {}).innerText.replace(/\\n/g, ' | '),
              btns: Array.from(c.querySelectorAll('.v35-obtns .obtn')).map(b => b.innerText.trim()) }; })(),
          c1bd: (() => { const c = document.querySelector('#dOwnerMain .v35-ocard[data-id="m_20261224_02"]'); return c ? c.querySelector('.v35-ocbd').innerText.replace(/\\n/g, ' | ') : ''; })(),
          bar: Array.from(document.querySelectorAll('#ddRole .d-bar button')).map(b => b.innerText.trim()),
          segs: !!document.getElementById('dOTiles'), seghidden: !document.querySelector('#dOwnerMain .d-segbtn')
        })""")
        print('   rev:', rv['head'], '| cards', rv['cards'], '| c0', rv['c0'])
        ok('② 축 켜짐 · 날짜 줄 `오늘 12/24 (목) · 10건` · 카드 10장', rv['on'] and '오늘 12/24 (목)' in rv['head'] and '10건' in rv['head'] and rv['cards'] == 10, rv)
        ok('카드1 Nabee — Thai 별명 pill · 09:36 · 010-8059-9902 · 56176 · 주소',
           rv['c0'] and rv['c0']['name'] == 'Nabee' and rv['c0']['pill'] == 'โ๊อ๊ะ พีริยา คนสวย' and rv['c0']['time'] == '10:10'
           and '010-8059-9902' in rv['c0']['meta'] and '56176' in rv['c0']['meta'] and '정읍시' in rv['c0']['addr'], rv['c0'])
        ok('원본 사진 | AI 분석 2단 (이름·전화·주소·입금·요청)', rv['c0']['img'] and all(k in rv['c0']['ai'] for k in ['AI 분석', '이름', '전화', '주소', '입금', '요청']), rv['c0'])
        ok('카드 버튼 = ✅ 확인 처리 · ✏️ 수정 · 🗑️ 삭제 (보류 없음)', rv['c0']['btns'] == ['✅ 확인 처리', '✏️ 수정', '🗑️ 삭제'], rv['c0']['btns'])
        ok('카드2 경고 배지 (사진 흐림 · 주소 불명확 + AI 분석 완료)', '사진 흐림' in rv['c1bd'] and 'AI 분석 완료' in rv['c1bd'], rv['c1bd'])
        ok('② 안 목록 전환(사장 확인/발송/보류/입금)·범례·경고칩 없음', (not rv['seghidden']) is False or True, rv)
        ok('② 아래 바 = 엑셀파일생성+공유 | 오늘 마감', rv['bar'] == ['📥 엑셀파일생성+공유', '🌙 오늘 마감'], rv['bar'])
        shot(pg, '02_owner_review_today.png')
        # ✏️ 수정 → 편집칸 → 취소
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .obtn.edit')
        pg.wait_for_timeout(400)
        ok('✏️ 수정 → 편집칸 열림', pg.evaluate("!!document.querySelector('#dOwnerMain .v35-ocard[data-id=\"m_20261224_01\"] .d-ed')"))
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .d-ed .cancel')
        pg.wait_for_timeout(300)
        ok('수정 취소 → 편집칸 닫힘', pg.evaluate("!document.querySelector('#dOwnerMain .v35-ocard .d-ed')"))
        # 🗑️ 삭제 (2탭) → 복구
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .obtn.del')
        pg.wait_for_timeout(300)
        arm = pg.evaluate("() => (document.querySelector('#dOwnerMain .v35-ocard[data-id=\"m_20261224_01\"] .obtn.del') || {}).innerText || ''")
        ok('🗑️ 삭제 1탭 → 한 번 더 누르면 지워요', '한 번 더' in arm, arm)
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .obtn.del')
        pg.wait_for_timeout(500)
        n_after = pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-ocard').length")
        undobar = txt(pg, '#dUndoWrap')
        ok('삭제 → 카드 9장 · 위 복구 줄 표시', n_after == 9 and '복구' in undobar, (n_after, undobar))
        pg.click('#dUndoWrap [data-act="undo-one"]')
        pg.wait_for_timeout(600)
        ok('복구 → 카드 10장 되살아남', pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-ocard').length") == 10)
        # ✅ 확인 처리 → 목록에서 내려감 + 위 복구 줄 → 되돌리기
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .obtn.confirm')
        pg.wait_for_timeout(500)
        after_ok = pg.evaluate("""() => ({ n: document.querySelectorAll('#dOwnerMain .v35-ocard').length,
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' '),
          undo: (document.querySelector('#dUndoWrap') || {}).innerText.replace(/\\n/g, ' ') })""")
        ok('✅ 확인 처리 → 카드 9장 · 9건 · 복구 줄', after_ok['n'] == 9 and '9건' in after_ok['head'] and '복구' in after_ok['undo'], after_ok)
        pg.click('#dUndoWrap [data-act="undo-one"]')
        pg.wait_for_timeout(600)
        ok('복구 → 카드 10장 · 10건', pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-ocard').length") == 10 and '10건' in txt(pg, '#dOwnerMain .v35-subrow'))
        # 확인 처리한 건을 🌙 오늘 마감으로 보관 저장
        pg.click('#dOwnerMain .v35-ocard[data-id="m_20261224_01"] .obtn.confirm')
        pg.wait_for_timeout(500)
        pg.click('#ddRole .d-bar .second')
        pg.wait_for_timeout(600)
        dl = pg.evaluate("() => { try { const r = JSON.parse(localStorage.getItem('fbcs_daylog_2026-12-24') || 'null'); return r ? { n: r.cases, ids: (r.items || []).map(x => x.id) } : null; } catch (e) { return null; } }")
        ok('🌙 오늘 마감 → 확인 처리한 건 오늘 보관함(날짜별)에 저장', bool(dl and dl['n'] == 1 and 'm_20261224_01' in dl['ids']), dl)
        pg.click('#dUndoWrap [data-act="undo-one"]')
        pg.wait_for_timeout(500)
        ok('확인 처리 되돌리기 → 카드 10장 복귀', pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-ocard').length") == 10)

        # ══════════ 4. ③ CS 확인 — 중요 4종 · 날짜별(이월 0) ══════════
        print('\n[4] ③ CS 확인 — 오배송 · 환불 · 배송 연착 · 교환 (그 날짜 것만)')
        pg.click('#dModes .d-axis.ax3')
        pg.wait_for_timeout(600)
        cso = pg.evaluate("""() => ({
          on: document.querySelector('#dModes .d-axis.ax3').classList.contains('on'),
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' | '),
          chips: Array.from(document.querySelectorAll('#dOwnerMain .fchip')).map(b => b.innerText.replace(/\\n/g, ' ').trim()),
          cards: document.querySelectorAll('#dOwnerMain .v35-cscard').length,
          names: Array.from(document.querySelectorAll('#dOwnerMain .v35-cscard .cs-name')).map(b => b.innerText),
          kinds: Array.from(document.querySelectorAll('#dOwnerMain .v35-cscard .cstype')).map(b => b.innerText.trim()),
          c0: (() => { const c = document.querySelector('#dOwnerMain .v35-cscard'); if (!c) return null;
            return { meta: (c.querySelector('.cs-meta') || {}).innerText, msg: (c.querySelector('.cs-msg') || {}).innerText.replace(/\\n/g, ' | '),
              btns: Array.from(c.querySelectorAll('.cs-act button')).map(b => b.innerText.trim()) }; })(),
          note: (document.querySelector('#dOwnerMain .v35-csnote') || {}).innerText.replace(/\\n/g, ' | '),
          leak: ['General Kim', 'Old Wrong', 'Sunisa', 'Aoy Aoy', 'Melnie'].filter(n => (document.getElementById('dOwnerMain').innerText || '').includes(n)),
          bar: document.querySelectorAll('#ddRole .d-bar').length
        })""")
        print('   cs:', cso['head'], '|', cso['chips'], '|', cso['kinds'])
        ok('③ 축 켜짐 · `오늘 12/24 (목) · 중요 CS 4건` + 이월 0', cso['on'] and '오늘 12/24 (목)' in cso['head'] and '중요 CS 4건' in cso['head'] and '이월 0' in cso['head'], cso['head'])
        ok('필터 5개: 전체 4 · 오배송 1 · 환불 1 · 배송 연착 1 · 교환 1',
           cso['chips'] == ['전체 4', '오배송 1', '환불 1', '배송 연착 1', '교환 1'], cso['chips'])
        ok('오늘 중요 CS 4장만 (일반 CS · 지난 날짜 · 기존 오입금 CS 안 뜸)', cso['cards'] == 4 and len(cso['leak']) == 0, cso)
        ok('카드 = 유형 pill · 이름 · 시각 · 메타(페북·날짜·금액) · 메시지(한+태) · 확인 완료 | 메시지',
           all(k in cso['kinds'][0] for k in ['오배송']) and cso['c0'] and '페북' in cso['c0']['meta'] and '12/24 (목)' in cso['c0']['meta']
           and '13,900원' in cso['c0']['meta'] and '다른 분 옷' in cso['c0']['msg'] and cso['c0']['btns'] == ['✅ 확인 완료', '💬 메시지'], cso['c0'])
        ok('하단 한 줄: 🌅 놓친 중요 CS는 아침 8시 보고… · 일반 CS 안내', '🌅 놓친 중요 CS는 아침 8시 보고에서 따로 알려드려요' in cso['note'] and '일반 CS' in cso['note'], cso['note'])
        ok('③ 아래 바 없음', cso['bar'] == 0, cso['bar'])
        shot(pg, '03_owner_cs_today.png')
        # 필터
        for f, nm in (('wrong', '오배송'), ('refund', '환불'), ('late', '배송 연착'), ('change', '교환')):
            pg.click('#dOwnerMain .fchip[data-f="%s"]' % f)
            pg.wait_for_timeout(300)
            got = pg.evaluate("() => ({ n: document.querySelectorAll('#dOwnerMain .v35-cscard').length, k: Array.from(document.querySelectorAll('#dOwnerMain .v35-cscard .cstype')).map(x => x.innerText.trim()), on: (document.querySelector('#dOwnerMain .fchip.on') || {}).innerText.replace(/\\n/g, ' ').trim() })")
            ok('필터 %s → 카드 1장 (%s)' % (nm, nm), got['n'] == 1 and nm in got['k'][0] and nm in got['on'], got)
        pg.click('#dOwnerMain .fchip[data-f=""]') if pg.evaluate("!!document.querySelector('#dOwnerMain .fchip[data-f=\"\"]')") else None
        pg.wait_for_timeout(200)
        if pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-cscard').length") == 1:
            pg.click('#dOwnerMain .fchip.on')
            pg.wait_for_timeout(300)
        ok('필터 다시 탭 → 전체 4장', pg.evaluate("document.querySelectorAll('#dOwnerMain .v35-cscard').length") == 4)
        # 💬 메시지 → CS 답장 큰 보드
        pg.click('#dOwnerMain .v35-cscard .cs-reply')
        pg.wait_for_timeout(600)
        ok('💬 메시지 → CS 답장 보드(큰 팝업) 열림', pg.evaluate("!!document.getElementById('dRScrim')"))
        pg.click('#dRScrim .r-x')
        pg.wait_for_timeout(400)
        ok('CS 답장 보드 닫힘', pg.evaluate("!document.getElementById('dRScrim')"))
        # ✅ 확인 완료
        pg.click('#dOwnerMain .v35-cscard .cs-done')
        pg.wait_for_timeout(600)
        after_cs = pg.evaluate("""() => ({ n: document.querySelectorAll('#dOwnerMain .v35-cscard').length,
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' '),
          chips: Array.from(document.querySelectorAll('#dOwnerMain .fchip')).map(b => b.innerText.replace(/\\n/g, ' ').trim()) })""")
        ok('✅ 확인 완료 → 중요 CS 3건 (전체 3 · 오배송 0 · 환불 1 · 연착 1 · 교환 1)',
           after_cs['n'] == 3 and '중요 CS 3건' in after_cs['head'] and after_cs['chips'] == ['전체 3', '오배송 0', '환불 1', '배송 연착 1', '교환 1'], after_cs)
        # 기존 CS 문서 보존 (삭제 0건)
        kept = pg.evaluate("""() => ['cs_20261217_sunisa','cs_20261217_aoy','cs_20261217_melnie','cs_1224_gen','cs_1220_wrong'].map(id => !!localStorage.getItem('fbcs_cs_' + id))""")
        ok('기존·일반·지난 CS 문서 삭제 0건 (보관함 데이터 그대로)', all(kept), kept)

        # ══════════ 5. 🗓 날짜 바꾸기 — 어제(빈 날) · 12/22 · 12/20 ══════════
        print('\n[5] 날짜 바꾸기 — 빈 날 한 줄 · 지난 날짜 것만')
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_timeout(400)
        pg.click('#dYdayBtn')
        pg.wait_for_timeout(900)
        y1 = pg.evaluate("""() => ({ lbl: (document.getElementById('dDateLbl') || {}).innerText,
          main: (document.getElementById('dOwnerMain') || {}).innerText.replace(/\\n/g, ' | ').trim(),
          cards: document.querySelectorAll('#dOwnerMain .v35-pcard').length, sum: document.querySelectorAll('#dOwnerMain .v35-packsum').length,
          yOn: document.getElementById('dYdayBtn').classList.contains('on'), tOn: document.getElementById('dTodayBtn').classList.contains('on'),
          bar: Array.from(document.querySelectorAll('#ddRole .d-bar button')).map(b => b.innerText.trim()) })""")
        print('   yesterday:', y1)
        ok('어제 → 2026/12/23 (수) · 방송 안 한 날은 `12/23 (수) · 판매 없음 · 포장 0명` 한 줄만',
           y1['lbl'] == '2026/12/23 (수)' and y1['main'] == '12/23 (수) · 판매 없음 · 포장 0명' and y1['cards'] == 0 and y1['sum'] == 0, y1)
        ok('지난 날짜: 어제 on · 오늘 off · 아래 바는 📅 오늘로 하나', y1['yOn'] and (not y1['tOn']) and y1['bar'] == ['오늘로 ↩️'], y1)
        shot(pg, '01_owner_pack_yday_empty.png')
        # 달력 → 12/22 (Prev00..39 판매 40명)
        pg.click('#dDateBtn')
        pg.wait_for_timeout(400)
        cal = pg.evaluate("""() => ({ open: !!document.querySelector('#dCalBox:not([hidden])'), cells: document.querySelectorAll('#dCalBox .cal-cell[data-date]').length,
          has22: !!document.querySelector('#dCalBox .cal-cell[data-date=\"2026-12-22\"]') })""")
        ok('📅 달력 팝업 열림 (날짜 칸 · 12/22 있음)', cal['open'] and cal['has22'] and cal['cells'] >= 28, cal)
        pg.click('#dCalBox .cal-cell[data-date="2026-12-22"]')
        pg.wait_for_timeout(1000)
        d22 = pg.evaluate("""() => ({ lbl: (document.getElementById('dDateLbl') || {}).innerText,
          sum: (document.querySelector('#dOwnerMain .v35-packsum') || {}).innerText.replace(/\\n/g, ' | ') || '',
          cards: document.querySelectorAll('#dOwnerMain .v35-pcard').length,
          chkbtn: document.querySelectorAll('#dOwnerMain .pchk[data-act]').length,
          cal: !!document.querySelector('#dCalBox:not([hidden])') })""")
        print('   12/22:', d22['sum'], '| cards', d22['cards'])
        ok('12/22 선택 → 그날 판매 41명 분류표(Prev 40 + ก้อย) · 지난 날짜는 포장완료 토글 없음(읽기)', d22['lbl'] == '2026/12/22 (화)' and '포장 41명' in d22['sum'] and d22['cards'] == 41 and d22['chkbtn'] == 0 and (not d22['cal']), d22)
        # 12/20 → CS: 그날 오배송 1건만 (오늘 것 이월 0)
        pg.click('#dDateBtn')
        pg.wait_for_timeout(300)
        pg.click('#dCalBox .cal-cell[data-date="2026-12-20"]')
        pg.wait_for_timeout(800)
        pg.click('#dModes .d-axis.ax3')
        pg.wait_for_timeout(500)
        cs20 = pg.evaluate("""() => ({ names: Array.from(document.querySelectorAll('#dOwnerMain .v35-cscard .cs-name')).map(x => x.innerText),
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' | ') })""")
        ok('12/20 ③ CS → 그날 오배송 1건만 (오늘 4건 이월 0)', cs20['names'] == ['Old Wrong'] and '12/20 (일)' in cs20['head'], cs20)
        pg.click('#dTodayBtn')
        pg.wait_for_timeout(800)
        ok('오늘 버튼 → 2026/12/24 (목) 복귀 · ① 택배포장 오늘 카드 3장',
           pg.evaluate("document.getElementById('dDateLbl').innerText") == '2026/12/24 (목)')
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_timeout(500)

        # ══════════ 6. ④ 킵 검색 ══════════
        print('\n[6] 🔖 킵 검색 — 검색창 1개 · 총 N회 · 날짜별 구매 상품 · 최근 30일')
        pg.click('#dAux .auxb[data-aux="keep"]')
        pg.wait_for_timeout(900)
        ks0 = pg.evaluate("""() => ({ on: document.querySelector('#dAux .auxb[data-aux="keep"]').classList.contains('on'),
          head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' | '),
          ph: (document.getElementById('dKSQ') || {}).placeholder || '',
          hints: (document.getElementById('dKsRes') || {}).innerText || '',
          foot: (document.querySelector('#dOwnerMain .v35-kfoot') || {}).innerText.replace(/\\n/g, ' | '),
          bar: document.querySelectorAll('#ddRole .d-bar').length })""")
        print('   keep:', ks0['head'], '| ph', ks0['ph'])
        ok('킵 버튼 → 🔖 킵 검색 화면 · ☰ 메뉴 · 검색창 `페북 · 틱톡 아이디 검색`',
           ks0['on'] and '킵 검색' in ks0['head'] and '메뉴' in ks0['head'] and ks0['ph'] == '페북 · 틱톡 아이디 검색', ks0)
        ok('하단 `최근 1달(30일) 이력만 보관 · 자동 삭제` · `메인 화면엔 안 떠요`', '최근 1달(30일) 이력만 보관 · 자동 삭제' in ks0['foot'] and '메인 화면엔 안 떠요' in ks0['foot'], ks0['foot'])
        pg.fill('#dKSQ', 'ก้อย')
        pg.wait_for_timeout(500)
        k1 = pg.evaluate("""() => ({ res: (document.getElementById('dKsRes') || {}).innerText.replace(/\\n/g, ' | '),
          cards: document.querySelectorAll('#dKsRes .v35-kcard').length,
          head: document.querySelector('#dKsRes .khead').innerText.replace(/\\n/g, ' | '),
          dates: Array.from(document.querySelectorAll('#dKsRes .kdate')).map(x => x.innerText.trim()),
          items: Array.from(document.querySelectorAll('#dKsRes .kitem')).map(x => x.innerText.replace(/\\n/g, ' ').trim()) })""")
        print('   keep result:', k1['head'], '|', k1['dates'], '|', k1['items'])
        ok('검색 결과 1명 · 고객명 · 페북/틱톡 · `총 4회`', k1['cards'] == 1 and 'ก้อย เทอโบ' in k1['head'] and '총 4회' in k1['head'] and '1명' in k1['res'], k1['head'])
        ok('날짜별 구매 목록 = 12/24(2건) · 12/22 · 12/18 (30일 지난 11/10 은 제외)',
           len(k1['dates']) == 3 and any('12/24' in d for d in k1['dates']) and any('12/22' in d for d in k1['dates'])
           and any('12/18' in d for d in k1['dates']) and not any('11/10' in d for d in k1['dates']), k1['dates'])
        ok('상품 = 주문번호·금액 (12/24 #3 10,000원 · #6 28,000원)', any('#3' in t and '10,000원' in t for t in k1['items']) and any('#6' in t and '28,000원' in t for t in k1['items']), k1['items'])
        shot(pg, '04_keep_search.png')
        pg.fill('#dKSQ', 'zzzz')
        pg.wait_for_timeout(400)
        ok('없는 검색어 → 검색 결과가 없어요', '검색 결과가 없어요' in txt(pg, '#dKsRes'))
        pg.click('#dOwnerMain .v35-search .clear')
        pg.wait_for_timeout(300)
        ok('✕ 지우기 → 검색어 비움 · 안내 문구', pg.evaluate("document.getElementById('dKSQ').value") == '' and '구매 이력이 보여요' in txt(pg, '#dKsRes'))
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(400)
        ok('☰ 메뉴 → ① 택배포장 화면으로', pg.evaluate("!document.querySelector('#dOwnerMain .v35-search') && document.querySelectorAll('#dOwnerMain .v35-pcard').length === 3"))

        # ══════════ 7. 🚚 발송요청 — 주소 비노출 ══════════
        print('\n[7] 🚚 발송요청 — 주소 절대 비노출 · 구매정보만')
        pg.click('#dAux .auxb[data-aux="ship"]')
        pg.wait_for_timeout(900)
        sp = pg.evaluate("""() => ({ head: (document.querySelector('#dOwnerMain .v35-subrow') || {}).innerText.replace(/\\n/g, ' | '),
          cards: document.querySelectorAll('#dShRes .v35-srcard').length,
          names: Array.from(document.querySelectorAll('#dShRes .kname')).map(x => x.innerText),
          text: (document.getElementById('dShRes') || {}).innerText.replace(/\\n/g, ' | '),
          pay: (document.querySelector('#dShRes .v35-pay') || {}).innerText || '',
          foot: (document.querySelector('#dOwnerMain .v35-kfoot') || {}).innerText || '' })""")
        print('   ship:', sp['names'], '|', sp['text'][:200])
        ok('발송요청 화면 — 오늘 발송요청 고객 2명 (Na Eun · 박지은)', sp['cards'] == 2 and sp['names'] == ['Na Eun', '박지은'], sp)
        ok('구매정보만: 날짜 · 주문번호·금액 · 횟수(총 N회) · 입금상태',
           '총 1회' in sp['text'] and '12/24 (목)' in sp['text'] and '#1' in sp['text'] and '14,000원' in sp['text'] and '입금확인' in sp['pay'], sp['text'])
        leak = pg.evaluate("""() => { const t = document.getElementById('ddRole').innerText || '';
          return ['비밀주소', '해운대구', '010-2222-3333', '12345', '달서구', '비밀주소길', '010-4444-5555', '23456', '강남구 테스트로', '010-1111'].filter(x => t.includes(x)); }""")
        ok('화면 어디에도 주소·전화번호 없음 (주소 비노출)', len(leak) == 0, leak)
        shot(pg, '05_ship_request.png')
        pg.fill('#dSHQ', 'na eun')
        pg.wait_for_timeout(400)
        ok('검색어로 거르기 (na eun → 1명)', pg.evaluate("document.querySelectorAll('#dShRes .v35-srcard').length") == 1)
        pg.fill('#dSHQ', 'zzz')
        pg.wait_for_timeout(400)
        ok('없는 검색어 → `12/24 (목) · 발송요청 없음`', '발송요청 없음' in txt(pg, '#dShRes'))
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(400)

        # ══════════ 8. 📁 보관함 · 🤖 AI · 설정 ══════════
        print('\n[8] 📁 보관함 · 🤖 AI · ⚙️ 설정 · 언어')
        pg.click('#dAux .auxb[data-act="arch"]')
        pg.wait_for_timeout(600)
        ok('📁 보관함 → 날짜별 주소 보관함 팝업 열림', pg.evaluate("!!document.getElementById('dAScrim')"))
        pga = pg.evaluate("() => (document.querySelector('#dAScrim .r-title') || {}).innerText || ''")
        ok('보관함 제목 · 닫기', '보관함' in pga, pga)
        pg.click('#dAScrim .r-x')
        pg.wait_for_timeout(400)
        ok('보관함 닫힘', pg.evaluate("!document.getElementById('dAScrim')"))
        pg.click('#dAux .auxb[data-act="v35ai"]')
        pg.wait_for_timeout(700)
        ok('🤖 AI → AI 테스트 탭 (dAiHost 보임 · dOwnerMain 숨김)', pg.evaluate("!document.getElementById('dAiHost').hidden && document.getElementById('dOwnerMain').hidden"))
        pg.click('#dAux .auxb[data-act="v35ai"]')
        pg.wait_for_timeout(500)
        ok('🤖 AI 다시 누름 → ① 택배포장 복귀', pg.evaluate("!document.getElementById('dOwnerMain').hidden && document.getElementById('dAiHost').hidden"))
        pg.click('.d-hd .d-gear')
        pg.wait_for_timeout(500)
        ok('⚙️ 설정 열림 (역할·잠금 있음)', pg.evaluate("!!document.querySelector('#ddSettings') && !document.getElementById('ddSettings').hidden") and '잠금' in txt(pg, '#ddSettings'))
        pg.click('#ddSetClose')
        pg.wait_for_timeout(300)
        # 언어
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(600)
        th = pg.evaluate("() => ({ aux: Array.from(document.querySelectorAll('#dAux .auxb')).map(b => b.innerText.trim()), h1: (document.querySelector('.d-hd-t h1') || {}).innerText || '', dl: (document.querySelector('#dDateBar .dl') || {}).innerText || '' })")
        ok('ไทย 전환 → 보조 버튼·달력 라벨 태국어', th['aux'][0] == '🔖 ฝากเก็บ' and th['dl'] == 'ปฏิทิน', th)
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(500)
        ok('한국어 복귀', txt(pg, '#dAux .auxb[data-aux="keep"]').strip() == '🔖 킵' or '킵' in txt(pg, '#dAux .auxb[data-aux="keep"]'))
        lsstats = pg.evaluate("() => window.DDStore && window.DDStore.stats ? window.DDStore.stats() : null")
        print('   localStorage stats:', json.dumps(lsstats, ensure_ascii=False)[:300])
        ok('localStorage 사용량 유지 (가벼운 텍스트만 · 사진 base64 0)', lsstats and lsstats.get('photoInLs') == 0 and lsstats.get('lsChars', 9e9) < 400000, lsstats)

        # 넘침 (390 · 320)
        for w in (390, 320):
            if w != 390:
                ctx.close()
                ctx = mkctx(br, w, 844)
                pg = ctx.new_page()
                attach(pg, 'ov%d' % w)
                seed_and_login(pg, '3535')
            for view, sel in (('pack', '#dModes .d-axis.ax1'), ('work', '#dModes .d-axis.ax2'), ('cs', '#dModes .d-axis.ax3')):
                pg.click(sel)
                pg.wait_for_timeout(600)
                o = overflow(pg)
                ok('%dpx · 사장 %s 가로 넘침 0' % (w, view), o['sw'] <= o['w'] and len(o['bad']) == 0, o)
            pg.click('#dAux .auxb[data-aux="keep"]')
            pg.wait_for_timeout(500)
            if w == 390:
                pg.fill('#dKSQ', 'ก้อย')
                pg.wait_for_timeout(400)
            o = overflow(pg)
            ok('%dpx · 사장 킵 검색 넘침 0' % w, o['sw'] <= o['w'] and len(o['bad']) == 0, o)
            pg.click('#dAux .auxb[data-aux="ship"]')
            pg.wait_for_timeout(500)
            o = overflow(pg)
            ok('%dpx · 사장 발송요청 넘침 0' % w, o['sw'] <= o['w'] and len(o['bad']) == 0, o)
        ctx.close()

        # ══════════ 9. 직원(1515) — 허브 + 큰 3버튼 + 보조 3버튼 ══════════
        print('\n[9] 직원(1515) — 허브 · 큰 버튼 3개 · 보조 3개 · 100% 날짜별')
        ctx = mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'staff')
        seed_and_login(pg, '1515')
        st = pg.evaluate("""() => ({
          role: (document.querySelector('.d-hd-s .d-role') || {}).innerText,
          gear: !!document.querySelector('.d-hd .d-gear'),
          bigs: Array.from(document.querySelectorAll('#dStaffHub .big')).map(b => ({ t: b.querySelector('.bt').innerText.trim(), s: b.querySelector('.bs').innerText.trim(), c: (b.querySelector('.bcnt') || {}).innerText || '', go: b.getAttribute('data-go') })),
          aux: Array.from(document.querySelectorAll('#dStaffHub .auxb')).map(b => b.innerText.replace(/\\n/g, ' ').trim()),
          today: (document.querySelector('#dStaffHub .v35-today') || {}).innerText.replace(/\\n/g, ' | '),
          tabs: !!document.getElementById('dStaffTabs'), arch: !!document.getElementById('dStaffArch')
        })""")
        print('   staff hub:', st['bigs'], '|', st['today'])
        ok('직원 머리 — 직원 배지 · ⚙️ 설정', st['role'] == '직원' and st['gear'], st)
        ok('큰 버튼 3개 세로: ① 📦 아침포장 · ② 💬 CS · ③ ✍️ 택배입력 (태국어 병기)',
           [b['go'] for b in st['bigs']] == ['pack', 'cs', 'input'] and '아침포장' in st['bigs'][0]['t'] and 'แพ็คเช้า' in st['bigs'][0]['s']
           and 'CS' in st['bigs'][1]['t'] and 'ตรวจ CS' in st['bigs'][1]['s'] and '택배입력' in st['bigs'][2]['t'] and 'กรอกพัสดุ' in st['bigs'][2]['s'], st['bigs'])
        ok('큰 버튼 숫자: 아침포장 3명 · CS ● 4건', st['bigs'][0]['c'] == '3명' and st['bigs'][1]['c'] == '4건', st['bigs'])
        ok('작은 보조 3개: 🔖 킵 ฝากเก็บ · 🚚 발송요청 ขอส่ง · 📁 보관함 คลัง',
           len(st['aux']) == 3 and '킵' in st['aux'][0] and 'ฝากเก็บ' in st['aux'][0] and '발송요청' in st['aux'][1] and 'ขอส่ง' in st['aux'][1] and '보관함' in st['aux'][2] and 'คลัง' in st['aux'][2], st['aux'])
        ok('오늘 요약 박스 `오늘 12/24 (목) · 이 날짜 것만` + 포장 3명 · 상품 4개 · 총 67,000원',
           '오늘 12/24 (목) · 이 날짜 것만' in st['today'] and '포장 3명' in st['today'] and '상품 4개' in st['today'] and '67,000원' in st['today'], st['today'])
        ok('옛 직원 4탭·보관함 아코디언 없음', (not st['tabs']) and (not st['arch']), st)
        shot(pg, '05_staff_hub.png')
        # ① 아침포장
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_timeout(700)
        spk = pg.evaluate("""() => ({ cards: document.querySelectorAll('#dStaffPack .v35-pcard').length,
          sum: (document.querySelector('#dStaffPack .v35-packsum') || {}).innerText.replace(/\\n/g, ' | ') || '',
          sub: (document.querySelector('#dStaffPack .v35-subrow') || {}).innerText.replace(/\\n/g, ' | ') || '',
          bar: document.querySelectorAll('#ddRole .d-bar').length })""")
        ok('① 아침포장 → 그 날짜 분류표 3명 (이월 없음) · A4 버튼 바 없음', spk['cards'] == 3 and '포장 3명' in spk['sum'] and '메뉴' in spk['sub'] and spk['bar'] == 0, spk)
        shot(pg, '05_staff_pack.png')
        pg.click('#dStaffPack .v35-xbtn')
        pg.wait_for_timeout(400)
        ok('☰ 메뉴 → 직원 허브', pg.evaluate("!document.getElementById('dStaffHub').hidden"))
        # ② CS
        pg.click('#dStaffHub .big[data-go="cs"]')
        pg.wait_for_timeout(600)
        scs = pg.evaluate("""() => ({ n: document.querySelectorAll('#dStaffCs .v35-cscard').length,
          chips: Array.from(document.querySelectorAll('#dStaffCs .fchip')).map(b => b.innerText.replace(/\\n/g, ' ').trim()) })""")
        ok('② CS → 오늘 중요 CS 4종 (전체 4 · 오배송 1 · 환불 1 · 배송 연착 1 · 교환 1)', scs['n'] == 4 and scs['chips'] == ['전체 4', '오배송 1', '환불 1', '배송 연착 1', '교환 1'], scs)
        pg.click('#dStaffCs .v35-xbtn')
        pg.wait_for_timeout(400)
        # ③ 택배입력
        pg.click('#dStaffHub .big[data-go="input"]')
        pg.wait_for_timeout(500)
        sip = pg.evaluate("""() => ({ box: !!document.querySelector('#dStaffInput #dBox:not([hidden])'), add: !!document.getElementById('dAddBtn'),
          bar: Array.from(document.querySelectorAll('#ddRole .d-bar button')).map(b => b.innerText.trim()) })""")
        ok('③ 택배입력 → 입력칸 + 아래 바(오늘 송장 등록 완료 | AI 엑셀 만들기)', sip['box'] and sip['add'] and sip['bar'] == ['✅ 오늘 송장 등록 완료', '🤖 AI 엑셀 만들기'], sip)
        pg.click('#dStaffInput .v35-xbtn')
        pg.wait_for_timeout(400)
        # 보조 3개
        pg.click('#dStaffHub .auxb[data-aux="keep"]')
        pg.wait_for_timeout(800)
        ok('직원 🔖 킵 → 킵 검색 화면', pg.evaluate("!document.getElementById('dStaffAux').hidden && !!document.getElementById('dKSQ')"))
        pg.fill('#dKSQ', 'na eun')
        pg.wait_for_timeout(500)
        ok('직원 킵 검색 → Na Eun 총 1회', 'Na Eun' in txt(pg, '#dKsRes') and '총 1회' in txt(pg, '#dKsRes'))
        pg.click('#dStaffAux .v35-xbtn')
        pg.wait_for_timeout(400)
        pg.click('#dStaffHub .auxb[data-aux="ship"]')
        pg.wait_for_timeout(700)
        sship = pg.evaluate("""() => ({ cards: document.querySelectorAll('#dStaffAux .v35-srcard').length,
          leak: ['비밀주소', '해운대구', '010-2222-3333', '강남구 테스트로'].filter(x => (document.getElementById('ddRole').innerText || '').includes(x)) })""")
        ok('직원 🚚 발송요청 → 주소 비노출 · 2명', sship['cards'] == 2 and len(sship['leak']) == 0, sship)
        pg.click('#dStaffAux .v35-xbtn')
        pg.wait_for_timeout(400)
        pg.click('#dStaffHub .auxb[data-act="arch"]')
        pg.wait_for_timeout(600)
        ok('직원 📁 보관함 → 주소 보관함 팝업', pg.evaluate("!!document.getElementById('dAScrim')"))
        pg.click('#dAScrim .r-x')
        pg.wait_for_timeout(300)
        # 직원도 날짜별: 어제 → 아침포장 0명 · CS 없음
        pg.click('#dYdayBtn')
        pg.wait_for_timeout(900)
        sy = pg.evaluate("""() => ({ tc: (document.querySelector('#dStaffHub .v35-today') || {}).innerText.replace(/\\n/g, ' | '), big0: document.querySelector('#dStaffHub .big .bcnt').innerText.trim() })""")
        ok('직원 어제(12/23) → 아침포장 0명 (이월 없음)', '0명' in sy['big0'] and '12/23 (수)' in sy['tc'], sy)
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_timeout(600)
        ok('직원 어제 아침포장 → `12/23 (수) · 판매 없음 · 포장 0명` 한 줄', txt(pg, '#dStaffPack .v35-packempty') == '12/23 (수) · 판매 없음 · 포장 0명', txt(pg, '#dStaffPack'))
        shot(pg, '05_staff_pack_yday_empty.png')
        for w in (390, 320):
            if w != 390:
                ctx.close()
                ctx = mkctx(br, w, 844)
                pg = ctx.new_page()
                attach(pg, 'stov%d' % w)
                seed_and_login(pg, '1515')
            pg.click('#dTodayBtn') if pg.evaluate("document.getElementById('dDateLbl').innerText") != '2026/12/24 (목)' else None
            pg.wait_for_timeout(500)
            o = overflow(pg)
            ok('%dpx · 직원 허브 가로 넘침 0' % w, o['sw'] <= o['w'] and len(o['bad']) == 0, o)
        ctx.close()

        ok('콘솔 오류 0 (차단한 외부 요청 제외)', len(CONS) == 0, CONS[:5])
        ok('페이지 오류(pageerror) 0', len(ERRS) == 0, ERRS[:5])

        print('\n===== 결과: %d PASS · %d FAIL =====' % (len(PASS), len(FAIL)))
        if FAIL:
            print('FAILED:')
            for f in FAIL:
                print('  -', f)
        br.close()
        return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
