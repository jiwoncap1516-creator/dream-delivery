#!/usr/bin/env python3
"""📦 드림택배 v24 — 사장님(3535) 전용 개편 점검 (2026-12-18 · 지원님 컨펌 #24110 · #24141)

· Firebase · 행안부(juso) · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`)는 읽지도 쓰지도 않는다 (이 기기 저장만).
· navigator.share 는 add_init_script 스텁으로 가로채 **실제 공유 호출(파일 이름·형식·크기)** 을 확인한다.
  스텁이 없는 컨텍스트에서는 데스크톱 폴백(파일 다운로드 + 토스트 안내)을 확인한다.

확인 항목
 A. 사장님(3535) 메인 — 하단 왼쪽 `📥 엑셀파일생성+공유 N건` · `💾 확인건 보관 N` 골드 알약
    · 클릭 시 CJ 로이스 32열 엑셀 생성 + navigator.share({ files, title })
    · 미지원 환경은 다운로드 + 토스트 폴백 · 공유 취소(AbortError)는 보관함 이동 안 함
 B. 📂 주소 보관함 팝업 — 날짜별 묶음(최신+오늘) · 검색 · 전체 선택(필터 기준·부분 `–`) ·
    개별 체크 · 📄 원본 · 🤖 AI 분석 토글(펼치면 2칸 나란히) · daylog 빈 필드는 같은 id items 문서에서 보완
    · ↩️ 복구 (N건) → fbcs_hidden 제거 · approved/hold · lsSet(Firestore 동기화 경로)
    · 📥 CJ 송장엑셀+공유 (N건) → 공유 호출 + archiveShipped 건너뜀(보관함·보드 상태 그대로)
 C. 👀 사장 확인 카드 개편 (#24141) — 깔끔한 카드 · 경고 배지(도로명없음) ·
    📄 원본 · 🤖 AI 분석 2칸 나란히 접기/펼치기 · ✅ 확인 처리(ownerAt·approved) · ✏️ 수정(수정 칸)
 D. 직원(1515) 화면 무변경 — 버튼명 2개 그대로 · 💾 확인건 보관 없음 · 주소 보관함 v21 그대로
    · 엑셀 버튼은 공유 스텁이 있어도 다운로드 그대로 · 사장 전용 글자 크기 규칙이 직원에 안 닿음
 E. 한·태·영 사전 키 누락 0 · 태국어/영어 문구에 한국어 0
 F. 390px · 320px 가로 넘침 0 · 버튼 잘림 없음 · 콘솔/페이지 오류 0
"""
import http.server
import json
import os
import re
import socketserver
import sys
import tempfile
import threading
import zipfile

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8824
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com')

SHARE_STUB = r"""
  window.__shareCalls = [];
  try {
    Object.defineProperty(navigator, 'share', {
      configurable: true,
      value: function (data) {
        var files = Array.prototype.map.call((data && data.files) || [], function (f) {
          return { name: f.name, type: f.type, size: f.size };
        });
        window.__shareCalls.push({ title: (data && data.title) || '', files: files });
        return Promise.resolve();
      }
    });
    Object.defineProperty(navigator, 'canShare', {
      configurable: true,
      value: function (data) { return !!(data && data.files && data.files.length); }
    });
  } catch (e) {}
"""

ABORT_STUB = r"""
  window.__shareCalls = [];
  try {
    Object.defineProperty(navigator, 'share', {
      configurable: true,
      value: function (data) {
        window.__shareCalls.push({ title: (data && data.title) || '', files: (data && data.files) ? data.files.length : 0 });
        var err = new Error('cancelled');
        err.name = 'AbortError';
        return Promise.reject(err);
      }
    });
    Object.defineProperty(navigator, 'canShare', {
      configurable: true,
      value: function (data) { return !!(data && data.files && data.files.length); }
    });
  } catch (e) {}
"""

SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const now = new Date();
  const p = n => ('0' + n).slice(-2);
  const dstr = d => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  const today = dstr(now);
  const d1 = dstr(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1));
  const d2 = dstr(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 2));
  const iso = (d, hm) => d + 'T' + hm + ':00+09:00';
  const IMG = 'images/sheet_kanchana_addr.png';

  /* 오늘 보드 — 송장 대상 3명(기유라=지번만, Kanchana·Supaporn=도로명) + 사장 확인 대기 2명 */
  const items = [
    { id: 't1', manual: true, fb: '기유라', name: '기유라', phone: '010-6492-6068', zip: '58452',
      address: '전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1, 영암삼호힐스2차아파트 203동 1202호',
      msg: '', raw: '기유라\n010 6492 6068\n전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1, 영암삼호힐스2차아파트 203동 1202호',
      issue: '', approved: true, hold: false, ownerAt: iso(today, '11:20'), paid: true, amount: 32000,
      boxCount: 1, roadSrc: 'owner', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:00') },
    { id: 't2', manual: true, fb: 'Kanchana S.', name: 'กัญจนา', phone: '010-1212-1001', zip: '44716',
      address: '울산광역시 남구 삼산로 55 4층', msg: '',
      raw: 'กัญจนา\n010-1212-1001\n울산광역시 남구 삼산로 55 4층', issue: '',
      approved: true, hold: false, ownerAt: iso(today, '11:30'), paid: false, amount: 22000,
      boxCount: 1, roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:10') },
    { id: 't3', manual: true, fb: 'Supaporn K.', name: 'สุภาภรณ์', phone: '010-4141-2201', zip: '31125',
      address: '충청남도 천안시 서북구 불당로 34 5층', msg: '',
      raw: 'สุภาภรณ์\n010-4141-2201\n충청남도 천안시 서북구 불당로 34 5층', issue: '',
      approved: true, hold: false, ownerAt: iso(today, '11:40'), paid: true, amount: 24000,
      boxCount: 1, roadSrc: 'parse', photos: [], addrImgs: [], addrThumbs: [],
      addedAt: iso(today, '09:20') },
    { id: 'r1', manual: true, fb: 'ห้อย. กด', name: 'ห้อย. กด', phone: '010-4247-5335', zip: '54325',
      address: '전북특별자치도 김제시 중앙5길 48 호남빌2 402호', msg: '',
      raw: 'ห้อย. กด\n01042475335\n김제시 중앙5길48 호남빌2 402 [요촌동60-20]', issue: '',
      approved: false, hold: false, ownerAt: null, paid: false, amount: 21000,
      boxCount: 1, roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '13:41') },
    { id: 'r2', manual: true, fb: 'Mit', name: 'มิตร', phone: '010-3333-4444', zip: '15417',
      address: '경기도 안산시 단원구 고잔동 530-2 2층', msg: '',
      raw: 'มิตร\n010-3333-4444\n경기 안산시 단원구 고잔동 530-2 2층', issue: '',
      approved: false, hold: false, ownerAt: null, paid: null, amount: 31000,
      boxCount: 1, roadSrc: 'parse', photos: [], addrImgs: [], addrThumbs: [],
      addedAt: iso(today, '13:50') },
    /* 과거 보관 건의 같은 id 고객 문서 — daylog 에 없는 raw·사진·입금을 여기서 채워 보여 준다 */
    { id: 'old1', manual: true, fb: 'Lastsky', name: 'ลาสต์สกาย', phone: '010-4545-4004', zip: '18487',
      address: '경기도 화성시 동탄대로 470 101동 502호', msg: '',
      raw: 'ลาสต์สกาย\n010-4545-4004\n경기도 화성시 동탄대로 470 101동 502호', issue: '',
      approved: false, hold: false, ownerAt: iso(d1, '10:00'), paid: true, amount: 28000,
      boxCount: 1, roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(d1, '09:00') }
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify(['old1']));

  /* CS 1건 (직원 화면 구조 확인용) */
  const cs = { id: 'cs_v24_1', kind: 'cs', fb: 'Kanya S.', issue: '주소를 새 집으로 바꿔 주세요',
    raw: '주소를 새 집으로 바꿔 주세요', csNeed: true, cs: 'todo', csAt: iso(today, '13:00'), photos: [] };
  localStorage.setItem('fbcs_cs_cs_v24_1', JSON.stringify(cs));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(['cs_v24_1']));

  /* 날짜별 보관함 — 오늘(기존 1건: 확인건 보관 합치기 확인용) · 어제(old1: 문서에서 원본 보완) · 그제(old2: 문서 없음) */
  localStorage.setItem('fbcs_daylog_' + today, JSON.stringify({
    date: today, savedAt: iso(today, '08:00'), cases: 1, boxes: 1, amount: 26000,
    items: [{ id: 'today_keep', manual: true, kind: 'addr', fb: '기존보관', name: '기존보관',
      phone: '010-7777-0001', zip: '04524', address: '서울특별시 중구 세종대로 110 3층', msg: '',
      boxCount: 1, amount: 26000, paid: true }]
  }));
  localStorage.setItem('fbcs_daylog_' + d1, JSON.stringify({
    date: d1, savedAt: iso(d1, '19:40'), cases: 1, boxes: 1, amount: 28000,
    items: [{ id: 'old1', manual: true, kind: 'addr', fb: 'Lastsky', name: 'ลาสต์สกาย',
      phone: '010-4545-4004', zip: '18487', address: '경기도 화성시 동탄대로 470 101동 502호',
      msg: '', boxCount: 1, amount: 28000 }]
  }));
  localStorage.setItem('fbcs_daylog_' + d2, JSON.stringify({
    date: d2, savedAt: iso(d2, '19:12'), cases: 1, boxes: 1, amount: 19000,
    items: [{ id: 'old2', manual: true, kind: 'addr', fb: 'Pischu', name: 'พิชชู',
      phone: '010-3434-3003', zip: '57922', address: '전라남도 순천시 중앙로 112 3층',
      msg: '', boxCount: 1, amount: 19000 }]
  }));
  localStorage.setItem('fbcs_daylog_index', JSON.stringify([today, d1, d2]));

  window.__dates = { today: today, d1: d1, d2: d2 };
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

PASS = []
FAIL = []
ERRS = []
DL = tempfile.mkdtemp(prefix='dd24_')


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def mkctx(br, w, h, share='stub'):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True, locale='ko-KR',
                         timezone_id='Asia/Seoul', service_workers='block')
    if share == 'stub':
        ctx.add_init_script(SHARE_STUB)
    elif share == 'abort':
        ctx.add_init_script(ABORT_STUB)

    def route(r):
        u = r.request.url
        if any(b in u for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def unlock(pg, pin, seed=True):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if seed:
        pg.evaluate(SEED)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(900)
    # lsSet 호출 키 기록 (Firestore 동기화 경로 확인 — 클라우드는 막혀 있지만 lsSet 는 그대로 불린다)
    pg.evaluate("""() => {
      if (window.__lsWrapped) return;
      window.__lsWrapped = 1;
      window.__lsKeys = [];
      var orig = window.lsSet;
      window.lsSet = function (k, v) { window.__lsKeys.push(k); return orig.apply(this, arguments); };
    }""")


def attach_err(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        ERRS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def over_x(pg, root='#ddRole'):
    return pg.evaluate("""(root) => {
      const w = document.documentElement.clientWidth;
      const bad = [];
      const R = document.querySelector(root) || document;
      R.querySelectorAll('*').forEach(e => {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > w + 1.5 || b.left < -0.5)) {
          const p = e.parentElement;
          const scrollable = p && getComputedStyle(p).overflowX !== 'visible';
          if (!scrollable) bad.push((e.className || e.tagName).toString().slice(0, 48) + ' ' + Math.round(b.right));
        }
      });
      return { w: w, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 6) };
    }""", root)


def sheet_metrics(pg):
    return pg.evaluate("""() => {
      const sheet = document.querySelector('#dAScrim .d-sheet');
      const list = document.querySelector('#dAList');
      const ft = document.querySelector('#dAFt');
      if (!sheet || !list || !ft) return { missing: true };
      const sb = sheet.getBoundingClientRect(), lb = list.getBoundingClientRect(), fb = ft.getBoundingClientRect();
      const over = [];
      document.querySelectorAll('#dAScrim *').forEach(e => {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > sb.right + 0.5 || b.left < sb.left - 0.5)) {
          over.push((e.className || e.tagName).toString().slice(0, 40) + ' ' + Math.round(b.right));
        }
      });
      return {
        sheet: { x: Math.round(sb.x), y: Math.round(sb.y), w: Math.round(sb.width), h: Math.round(sb.height),
                 sw: sheet.scrollWidth, cw: sheet.clientWidth },
        list: { sw: list.scrollWidth, cw: list.clientWidth },
        ft: { sw: ft.scrollWidth, cw: ft.clientWidth, y: Math.round(fb.y), h: Math.round(fb.height) },
        over: over.slice(0, 6),
        buttons: Array.from(ft.querySelectorAll('button')).map(e => {
          const b = e.getBoundingClientRect();
          return { text: e.innerText.trim(), w: Math.round(b.width), h: Math.round(b.height),
                   clipped: e.scrollWidth > e.clientWidth + 1, disabled: !!e.disabled };
        })
      };
    }""")


def ls_json(pg, key):
    return pg.evaluate("(k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }", key)


def card_state(pg, cid):
    return pg.evaluate("""(id) => {
      const v = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
      return v ? { approved: !!v.approved, hold: !!v.hold, ownerAt: !!v.ownerAt } : null;
    }""", cid)


def pick_row(pg, text):
    """보관함 카드 중 text 가 들어간 행의 왼쪽 체크박스를 누른다."""
    loc = pg.locator('#dAScrim .a-pick', has_text=text).first
    loc.locator('.a-chk').click()
    pg.wait_for_timeout(150)
    return loc


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # A · B · C · F — 사장님 3535 (390px) · 공유 스텁
    # ══════════════════════════════════════════════════════════════
    print('\n[A/B/C] 사장님 3535 · 390px — 메인 버튼 · 확인건 보관 · 주소 보관함 · 사장 확인 카드')
    ctx = mkctx(br, 390, 844, share='stub')
    pg = ctx.new_page()
    attach_err(pg, 'owner390')
    unlock(pg, '3535')
    dates = pg.evaluate("window.__dates")

    # A-1) 메인 버튼 · 💾 확인건 보관
    bar = pg.eval_on_selector_all('#ddRole .d-bar > button', 'e => e.map(x => x.innerText.trim())')
    ok('사장 하단 왼쪽 버튼 = 📥 엑셀파일생성+공유 3건', bar[0] == '📥 엑셀파일생성+공유 3건', bar)
    ok('사장 하단 오른쪽 = 🌙 오늘 마감 그대로', bar[1] == '🌙 오늘 마감', bar)
    ok('버튼 잘림 없음', pg.evaluate("""() => {
        const b = document.querySelector('#ddRole .d-bar .primary');
        return b.scrollWidth <= b.clientWidth + 1;
    }"""))
    sb_txt = pg.inner_text('#ddRole .d-sec-h .d-savebtn').replace('\n', ' ').strip()
    ok('👀 사장 확인 헤더 옆 💾 확인건 보관 3', '💾 확인건 보관' in sb_txt and sb_txt.endswith('3'), sb_txt)
    ok('골드 알약 버튼', pg.evaluate("!!document.querySelector('#ddRole .d-sec-h .d-savebtn')"))
    ok('헤더 줄에 원본 ↔ 송장 주소 + 보관 버튼 같이 있음',
       '원본 ↔ 송장 주소' in pg.inner_text('#ddRole .d-sec-h'))
    ox = over_x(pg)
    ok('사장 메인 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)

    # 💾 확인건 보관 클릭 → 오늘 보관함에 합쳐 보관 (기존 오늘 1건 보존)
    pg.click('#ddRole .d-savebtn')
    pg.wait_for_timeout(600)
    tst = pg.inner_text('#toast')
    ok('💾 확인건 보관 토스트', ('확인건' in tst and '보관' in tst and dates['today'] in tst), tst)
    dl_today = ls_json(pg, 'fbcs_daylog_' + dates['today'])
    ids_today = [x.get('id') for x in ((dl_today or {}).get('items') or [])]
    ok('오늘 보관함 = 기존 1 + 확인건 3 합쳐짐 (충돌 없음)',
       sorted(ids_today) == sorted(['today_keep', 't1', 't2', 't3']), ids_today)
    ok('기존 오늘 보관 건 그대로', 'today_keep' in ids_today)
    ok('보관해도 송장 대상 그대로 (3건)', pg.eval_on_selector_all('#ddRole .d-bar .primary', 'e => e[0].innerText').strip() == '📥 엑셀파일생성+공유 3건')
    ok('다른 날 보관함 안 건드림',
       len((ls_json(pg, 'fbcs_daylog_' + dates['d1']) or {}).get('items') or []) == 1 and
       len((ls_json(pg, 'fbcs_daylog_' + dates['d2']) or {}).get('items') or []) == 1)

    # C) 👀 사장 확인 카드 개편
    print('\n[C] 👀 사장 확인 카드 — 깔끔한 카드 · 원본/AI 2칸 · ✅ 확인 처리')
    n_rev = pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length')
    ok('사장 확인 카드 2장', n_rev == 2, n_rev)
    card_info = pg.evaluate("""() => {
      const c = document.querySelector('#dLbody_rev .d-ord[data-id="r1"]');
      const m = document.querySelector('#dLbody_rev .d-ord[data-id="r2"]');
      const t = c.querySelector('.a-top');
      const cs = getComputedStyle(c);
      return {
        topText: t ? t.innerText.replace(/\\n/g, ' | ') : '',
        hasFb: !!c.querySelector('.a-top em'),
        hasChkZip: /54325/.test(t.innerText),
        expandedByDefault: document.querySelectorAll('#dLbody_rev .a-exp').length,
        togText: (c.querySelector('.a-tog') || {}).innerText.replace(/\\n/g, ' | ') || '',
        okBtn: (c.querySelector('[data-act="owner-ok"]') || {}).innerText || '',
        editBtn: (c.querySelector('[data-act="edit"]') || {}).innerText || '',
        holdBtn: (c.querySelector('[data-act="hold"]') || {}).innerText || '',
        undoBtn: (c.querySelector('[data-act="undo"]') || {}).innerText || '',
        delBtn: (c.querySelector('[data-act="del-item"]') || {}).innerText || '',
        r2Warn: m.querySelector('.rev-bd') ? m.querySelector('.rev-bd').innerText : '',
        r2Addr: m.querySelector('.a-top .r3').innerText,
        okVisible: (() => { const b = c.querySelector('[data-act="owner-ok"]'); const r = b.getBoundingClientRect(); return r.width > 40 && r.height > 30 && r.bottom <= innerHeight + 200; })(),
        editVisible: (() => { const b = c.querySelector('[data-act="edit"]'); const r = b.getBoundingClientRect(); return r.width > 30 && r.height > 30; })(),
        dlVisible: (() => { const b = c.querySelector('[data-act="del-item"]'); const r = b.getBoundingClientRect(); return r.width > 30 && r.height > 20; })()
      };
    }""")
    ok('카드 상단 — 이름 · 페북 · 전화·우편번호·주소 콤팩트',
       'ห้อย. กด' in card_info['topText'] and card_info['hasFb'] and card_info['hasChkZip'], card_info['topText'])
    ok('기본은 모두 접힘 (깔끔)', card_info['expandedByDefault'] == 0, card_info['expandedByDefault'])
    ok('토글 문구 = 📄 원본 · 🤖 AI 분석 | 보기 ▾',
       '📄 원본 · 🤖 AI 분석' in card_info['togText'] and '보기 ▾' in card_info['togText'], card_info['togText'])
    ok('✅ 확인 처리 버튼 보임', '확인 처리' in card_info['okBtn'] and card_info['okVisible'], card_info['okBtn'])
    ok('✏️ 수정 버튼 보임', '수정' in card_info['editBtn'] and card_info['editVisible'], card_info['editBtn'])
    # v25 (지원님 #24203) — 합배송 보류 버튼은 없어지고 ↩️ 복구 · 🗑️ 삭제만 남는다
    ok('📦 합배송 보류 없음 · ↩️ 복구 + 🗑️ 삭제 버튼',
       '보류' not in card_info['holdBtn'] and '복구' in card_info['undoBtn'] and
       '삭제' in card_info['delBtn'] and card_info['dlVisible'],
       (card_info['holdBtn'], card_info['undoBtn'], card_info['delBtn']))
    ok('경고 배지 도로명없음 (지번만 주소 r2)', '도로명없음' in card_info['r2Warn'] and '고잔동 530-2' in card_info['r2Addr'],
       (card_info['r2Warn'], card_info['r2Addr']))

    # 펼치기 — 원본(사진+원문) | AI 분석(이름·전화·우편번호·주소·입금) 2칸 나란히
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(400)
    exp = pg.evaluate("""() => {
      const c = document.querySelector('#dLbody_rev .d-ord[data-id="r1"]');
      const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
      if (!o || !a) return { missing: true };
      const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
      const im = o.querySelector('img.a-photo');
      return {
        side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12 && ra.x >= ro.right - 2,
        orig: o.innerText.replace(/\\n/g, ' | '),
        ai: a.innerText.replace(/\\n/g, ' | '),
        img: im ? { nw: im.naturalWidth, cw: Math.round(im.getBoundingClientRect().width) } : null,
        tog: c.querySelector('.a-tog').innerText.replace(/\\n/g, ' | '),
        okVisible: (() => { const b = c.querySelector('[data-act="owner-ok"]'); const r = b.getBoundingClientRect(); return r.width > 40 && r.height > 30; })()
      };
    }""")
    ok('펼침 — 원본 | AI 분석 2칸 나란히', exp.get('side') is True, exp)
    ok('원본 칸 — 주소 사진 로드 + 고객 원문', bool(exp.get('img')) and exp['img']['nw'] > 0 and 'ห้อย. กด' in exp['orig'] and '01042475335' in exp['orig'], exp.get('img'))
    ok('AI 분석 칸 — 이름·전화·우편번호·주소·입금',
       all(x in exp['ai'] for x in ['이름', '전화', '주소', '입금', 'ห้อย. กด', '010-4247-5335', '54325', '김제시', '미입금', '21,000']),
       exp.get('ai'))
    ok('펼치면 토글 = 접기 ▴', '접기 ▴' in exp.get('tog', ''), exp.get('tog'))
    ok('펼친 상태에서도 ✅ 확인 처리 버튼 보임 (1초 확인)', exp.get('okVisible') is True)

    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(350)
    ok('다시 누르면 접힘', pg.eval_on_selector_all('#dLbody_rev .a-exp', 'e => e.length') == 0)

    # 두 번째 카드(r2 — 사진 없음) 펼침: 빈 사진 안내 + 도로명없음 배지 + 입금 확인 필요
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] .a-tog').click()
    pg.wait_for_timeout(350)
    exp2 = pg.evaluate("""() => {
      const c = document.querySelector('#dLbody_rev .d-ord[data-id="r2"]');
      return { orig: c.querySelector('.a-orig').innerText.replace(/\\n/g, ' | '),
               ai: c.querySelector('.a-ai').innerText.replace(/\\n/g, ' | '),
               nophoto: !!c.querySelector('.a-nophoto') };
    }""")
    ok('사진 없는 카드 — 주소 사진 없음 안내 + 원문', exp2['nophoto'] and 'มิตร' in exp2['orig'], exp2)
    ok('r2 AI 분석 — 도로명없음 배지 + 입금 확인 필요',
       '도로명없음' in exp2['ai'] and '확인 필요' in exp2['ai'] and '15417' in exp2['ai'], exp2['ai'])
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] .a-tog').click()
    pg.wait_for_timeout(300)

    screenshot_review = os.path.join(SHOTS, 'v24_owner_review_390.png')
    pg.evaluate("""() => {
      const c = document.querySelector('#dLbody_rev .d-ord[data-id="r1"]');
      c.querySelector('.a-tog').click();
    }""")
    pg.wait_for_timeout(400)
    pg.screenshot(path=screenshot_review, full_page=True)
    pg.evaluate("""() => { const c = document.querySelector('#dLbody_rev .d-ord[data-id="r1"]'); c.querySelector('.a-tog').click(); }""")
    pg.wait_for_timeout(300)

    # ✏️ 수정 → 수정 칸(기존 유지: AI 다시 읽기 버튼) → 취소
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] [data-act="edit"]').click()
    pg.wait_for_timeout(350)
    ok('✏️ 수정 → 수정 칸 열림', pg.is_visible('#dLbody_rev .d-ord[data-id="r1"] .d-ed'))
    ok('수정 칸 안 AI 읽기 버튼 유지', pg.is_visible('#dLbody_rev .d-ord[data-id="r1"] .d-ed [data-act="ai"]'))
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .d-ed [data-act="edit-cancel"]').click()
    pg.wait_for_timeout(300)

    # ✅ 확인 처리 (접힌 카드에서 바로) — r2 → ownerAt·approved, 사장 확인 2→1, 송장 대상 3→4
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] [data-act="owner-ok"]').click()
    pg.wait_for_timeout(650)
    st = card_state(pg, 'r2')
    ok('✅ 확인 처리 → approved:true · hold:false · ownerAt 기록', st and st['approved'] and (not st['hold']) and st['ownerAt'], st)
    ok('사장 확인 카드 2 → 1', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    ok('💾 확인건 보관 3 → 4', pg.inner_text('#ddRole .d-savebtn').replace('\n', ' ').strip().endswith('4'),
       pg.inner_text('#ddRole .d-savebtn').replace('\n', ' '))
    ok('하단 버튼 = 📥 엑셀파일생성+공유 4건',
       pg.inner_text('#ddRole .d-bar .primary').strip() == '📥 엑셀파일생성+공유 4건',
       pg.inner_text('#ddRole .d-bar .primary').strip())
    ok('확인 처리 토스트', '확인' in pg.inner_text('#toast') and '송장 대상' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    pg.screenshot(path=os.path.join(SHOTS, 'v24_owner_main_390.png'))

    # B) 📂 주소 보관함 팝업
    print('\n[B] 📂 주소 보관함 — 날짜별 · 검색 · 전체/개별 체크 · 원본/AI 보완 · 복구 · 재출력 공유')
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(400)
    init = pg.evaluate("""() => ({
      title: document.querySelector('#dAScrim .r-title').innerText,
      cards: document.querySelectorAll('#dAScrim .a-pick').length,
      dates: Array.from(document.querySelectorAll('#dAScrim .a-dayrow')).map(e => e.innerText.replace(/\\n/g, ' ')),
      selAll: document.querySelector('#dAScrim .a-all').innerText.replace(/\\n/g, ' | '),
      selCnt: document.querySelector('#dAScrim .a-cnt').innerText.replace(/\\n/g, ' '),
      ft: Array.from(document.querySelectorAll('#dAFt button')).map(e => ({ t: e.innerText.trim(), d: !!e.disabled })),
      exp: document.querySelectorAll('#dAScrim .a-exp').length,
      chk: document.querySelectorAll('#dAScrim .a-chk').length,
      tog: document.querySelectorAll('#dAScrim .a-tog').length
    })""")
    ok('제목 = 📂 주소 보관함', init['title'] == '📂 주소 보관함', init['title'])
    ok('날짜별 묶음 = 오늘(날짜) → 어제 → 그제 → 오늘(보드) 최신순',
       [x.split()[0] for x in init['dates']] == [dates['today'], dates['d1'], dates['d2'], '오늘'], init['dates'])
    ok('카드 8장 · 카드마다 체크박스 + 토글', init['cards'] == 8 and init['chk'] == 8 and init['tog'] == 8, init)
    ok('처음엔 0건 선택 — 총 8건', '총 8건' in init['selCnt'], init['selCnt'])
    ok('전체 선택 버튼 = 전체 선택 (빈 상자)', '전체 선택' in init['selAll'], init['selAll'])
    ok('하단 버튼 비활성 (0건)', all(b['d'] for b in init['ft']) and '(0건)' in init['ft'][0]['t'] and '(0건)' in init['ft'][1]['t'], init['ft'])
    ok('하단 버튼 문구 = ↩️ 복구 (0건) · 📥 CJ 송장엑셀+공유 (0건)',
       init['ft'][0]['t'] == '↩️ 복구 (0건)' and init['ft'][1]['t'] == '📥 CJ 송장엑셀+공유 (0건)', init['ft'])
    ox = over_x(pg)
    ok('보관함 팝업 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    sm = sheet_metrics(pg)
    ok('시트·목록·하단바 가로 스크롤 없음', sm and sm['sheet']['sw'] <= sm['sheet']['cw'] + 1 and sm['list']['sw'] <= sm['list']['cw'] + 1 and sm['ft']['sw'] <= sm['ft']['cw'] + 1, sm)

    # 개별 체크 → 부분 선택 (–) · 선택 건수 · 하단 버튼
    pick_row(pg, 'Kanchana')
    part = pg.evaluate("""() => ({
      cls: document.querySelector('#dAScrim .a-all').className,
      bx: document.querySelector('#dAScrim .a-all .bx').innerText,
      cnt: document.querySelector('#dAScrim .a-cnt').innerText.replace(/\\n/g, ' '),
      ft: Array.from(document.querySelectorAll('#dAFt button')).map(e => ({ t: e.innerText.trim(), d: !!e.disabled }))
    })""")
    ok('1건 체크 → 전체 선택 `–` 부분 상태', 'part' in part['cls'] and part['bx'] == '–', part)
    ok('선택 건수 = 1/8 선택', part['cnt'] == '1/8 선택', part['cnt'])
    ok('하단 버튼 활성 — ↩️ 복구 (1건) · 📥 CJ 송장엑셀+공유 (1건)',
       part['ft'][0]['t'] == '↩️ 복구 (1건)' and part['ft'][1]['t'] == '📥 CJ 송장엑셀+공유 (1건)' and
       not part['ft'][0]['d'] and not part['ft'][1]['d'], part['ft'])
    pick_row(pg, 'Kanchana')   # 해제
    ok('다시 누르면 0건 — 버튼 비활성', pg.eval_on_selector_all('#dAFt button[disabled]', 'e => e.length') == 2)

    # 검색 필터 기준 전체 선택
    pg.fill('#dAScrim .d-qrow input', 'Lastsky')
    pg.wait_for_timeout(300)
    filt = pg.evaluate("() => ({n: document.querySelectorAll('#dAScrim .a-pick').length, cnt: document.querySelector('#dAScrim .a-cnt').innerText.replace(/\\n/g,' ')})")
    ok('검색(Lastsky) → 1건 · 총 1건', filt['n'] == 1 and '총 1건' in filt['cnt'], filt)
    pg.click('.a-all')
    pg.wait_for_timeout(250)
    ok('검색 결과 기준 전체 선택 → 1/1 선택', pg.inner_text('.a-cnt').replace('\n', ' ') == '1/1 선택' or '1/1 선택' in pg.inner_text('.a-cnt'))
    pg.fill('#dAScrim .d-qrow input', '')
    pg.wait_for_timeout(300)
    ok('검색 지우면 1/8 선택 유지 · 전체 선택 `–`', '1/8 선택' in pg.inner_text('#dAScrim .a-cnt') and 'part' in pg.get_attribute('#dAScrim .a-all', 'class'))
    pg.click('#dAScrim .a-all')   # 부분 선택에서 한 번 누르면 보이는 전체 선택
    pg.wait_for_timeout(250)
    ok('부분 선택에서 전체 선택 → 8/8', '8/8 선택' in pg.inner_text('#dAScrim .a-cnt') and pg.eval_on_selector_all('#dAScrim .a-chk.on', 'e => e.length') == 8,
       pg.inner_text('#dAScrim .a-cnt'))
    pg.click('#dAScrim .a-all')   # 다시 누르면 전체 해제
    pg.wait_for_timeout(250)
    ok('전체 선택 다시 누르면 0건', pg.eval_on_selector_all('#dAScrim .a-chk.on', 'e => e.length') == 0)

    # 과거 daylog(old1) → 같은 id items 문서에서 raw·사진·입금 보완되어 보임
    pg.locator('#dAScrim .a-pick', has_text='Lastsky').locator('.a-tog').click()
    pg.wait_for_timeout(500)
    old1 = pg.evaluate("""() => {
      const c = Array.from(document.querySelectorAll('#dAScrim .a-pick')).find(x => x.innerText.includes('Lastsky'));
      const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
      const im = o.querySelector('img.a-photo');
      const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
      return { orig: o.innerText.replace(/\\n/g, ' | '), ai: a.innerText.replace(/\\n/g, ' | '),
               img: im ? im.naturalWidth : 0, side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12 };
    }""")
    ok('과거 daylog — 같은 id 문서에서 원본 글·사진·입금 보완', 'ลาสต์สกาย' in old1['orig'] and '010-4545-4004' in old1['orig'] and old1['img'] > 0, old1)
    ok('과거 daylog — AI 분석(이름·전화·주소·입금 확인)',
       all(x in old1['ai'] for x in ['ลาสต์สกาย', '010-4545-4004', '18487', '동탄대로', '입금 확인', '28,000']), old1['ai'])
    ok('보관함 카드도 원본 | AI 2칸 나란히', old1['side'] is True)
    pg.locator('#dAScrim .a-pick', has_text='Lastsky').locator('.a-tog').click()
    pg.wait_for_timeout(250)

    # 문서 없는 old2 → 원본 글 없음 안내 + 주소·입금은 daylog 값으로
    pg.locator('#dAScrim .a-pick', has_text='Pischu').locator('.a-tog').click()
    pg.wait_for_timeout(400)
    old2 = pg.evaluate("""() => {
      const c = Array.from(document.querySelectorAll('#dAScrim .a-pick')).find(x => x.innerText.includes('Pischu'));
      return { orig: c.querySelector('.a-orig').innerText.replace(/\\n/g, ' | '),
               ai: c.querySelector('.a-ai').innerText.replace(/\\n/g, ' | ') };
    }""")
    ok('문서 없는 과거 건 — 원본 글이 없어요 + daylog 주소·입금', '원본 글이 없어요' in old2['orig'] and '순천시 중앙로 112' in old2['ai'], old2)
    pg.locator('#dAScrim .a-pick', has_text='Pischu').locator('.a-tog').click()
    pg.wait_for_timeout(250)

    # ↩️ 복구 — old1(hidden) · old2(문서 없음) 체크 → 보드 복구 + lsSet(Firestore 동기화 경로)
    pick_row(pg, 'Lastsky')
    pick_row(pg, 'Pischu')
    ok('2건 체크 → ↩️ 복구 (2건)', '↩️ 복구 (2건)' in pg.inner_text('#dAFt .a-rest'))
    pg.evaluate("window.__lsKeys = []")
    pg.click('#dAFt .a-rest')
    pg.wait_for_timeout(700)
    hid = ls_json(pg, 'fbcs_hidden')
    newids = ls_json(pg, 'fbcs_new_ids')
    st1 = card_state(pg, 'old1')
    st2 = card_state(pg, 'old2')
    keys = pg.evaluate("window.__lsKeys.slice()")
    ok('복구 — fbcs_hidden 에서 old1 제거', 'old1' not in (hid or []), hid)
    ok('복구 — old1 approved:true · hold:false', st1 and st1['approved'] and not st1['hold'], st1)
    ok('복구 — 문서 없던 old2 새로 보드 복귀 (approved:true · hold:false)',
       st2 and st2['approved'] and not st2['hold'] and 'old2' in (newids or []), (st2, newids))
    ok('복구 — Firestore 동기화 경로(lsSet) 호출 (hidden·item·new_ids)',
       ('fbcs_hidden' in keys) and ('fbcs_item_old1' in keys) and ('fbcs_item_old2' in keys) and ('fbcs_new_ids' in keys), keys[:10])
    ok('복구 토스트 = ↩️ 2건을 보드로 복구했어요', '2건을 보드로 복구했어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('복구 뒤 체크 초기화 · 버튼 비활성', pg.eval_on_selector_all('#dAFt button[disabled]', 'e => e.length') == 2)

    # 📥 CJ 송장엑셀+공유 (2건) — 기유라(지번만) + Kanchana(도로명) → 공유 2파일 · archiveShipped 건너뜀
    pick_row(pg, '기유라')
    pick_row(pg, 'Kanchana')
    dl_before = ls_json(pg, 'fbcs_daylog_' + dates['today'])
    t1_before = card_state(pg, 't1')
    t2_before = card_state(pg, 't2')
    hid_before = ls_json(pg, 'fbcs_hidden')
    pg.evaluate("window.__shareCalls = []")
    pg.click('#dAFt .a-xl')
    pg.wait_for_timeout(800)
    sc = pg.evaluate("window.__shareCalls.slice()")
    ok('📥 CJ 송장엑셀+공유 → navigator.share 1회 호출', len(sc) == 1, sc)
    files = sc[0]['files'] if sc else []
    ok('공유 파일 2개 — 일반 THAICJ…xlsx + 도로명없음 분리', len(files) == 2 and
       any(f['name'].startswith('THAICJ') and '도로명없음' not in f['name'] for f in files) and
       any('도로명없음' in f['name'] for f in files), files)
    ok('공유 파일 형식 = xlsx · 내용 있음', all('spreadsheetml' in f['type'] and f['size'] > 1500 for f in files), files)
    ok('공유 title 에 파일 이름', sc and all(f['name'] in sc[0]['title'] for f in files), sc[0]['title'] if sc else '')
    ok('보관함 재출력은 archiveShipped 건너뜀 — 오늘 보관함 그대로',
       sorted(x.get('id') for x in (ls_json(pg, 'fbcs_daylog_' + dates['today']) or {}).get('items', [])) ==
       sorted(x.get('id') for x in (dl_before or {}).get('items', [])))
    ok('보관함 재출력 — 보드 상태(t1·t2 approved/ownerAt·hidden) 그대로',
       card_state(pg, 't1') == t1_before and card_state(pg, 't2') == t2_before and ls_json(pg, 'fbcs_hidden') == hid_before)
    ok('공유 완료 토스트', '공유 창에서 보냈어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    # 스크린샷 (보관함 팝업 — 2건 체크 + 첫 카드 펼침)
    pick_row(pg, 'Kanchana')
    pg.locator('#dAScrim .a-pick', has_text='기유라').locator('.a-tog').click()
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(SHOTS, 'v24_owner_archive_390.png'))
    pg.locator('#dAScrim .a-pick', has_text='기유라').locator('.a-tog').click()
    pg.wait_for_timeout(200)

    # 📂 보관함 서브 탭 — 날짜 펼침의 📥 다시 엑셀생성공유
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(250)
    pg.click('#dSubs button[data-sub="arch"]')
    pg.wait_for_timeout(400)
    pg.locator('#dOwnerPane .d-day-h').first.click()
    pg.wait_for_timeout(350)
    ok('📂 보관함 날짜 펼침 — 📥 다시 엑셀생성공유 버튼', pg.is_visible('#dOwnerPane .d-day.open .d-day-xlsx .xls'))
    pg.evaluate("window.__shareCalls = []")
    pg.click('#dOwnerPane .d-day.open .d-day-xlsx .xls')
    pg.wait_for_timeout(700)
    sc2 = pg.evaluate("window.__shareCalls.slice()")
    ok('📥 다시 엑셀생성공유 → share 호출', len(sc2) == 1 and len(sc2[0]['files']) >= 1, sc2)
    pg.click('#dSubs button[data-sub="arch"]') if False else None
    pg.click('#dOwnerPane .d-sub-h .back')
    pg.wait_for_timeout(300)

    # A-2) 메인 하단 📥 엑셀파일생성+공유 — share 호출 + archiveShipped(오늘 보관함 이동)
    #      이 시점 송장 대상 = t1,t2,t3,r2 + 복구된 old1,old2 = 6명 (복구는 approved:true 로 보드에 올림)
    ok('하단 버튼 = 📥 엑셀파일생성+공유 6건 (복구 2명 포함)',
       pg.inner_text('#ddRole .d-bar .primary').strip() == '📥 엑셀파일생성+공유 6건',
       pg.inner_text('#ddRole .d-bar .primary').strip())
    pg.evaluate("window.__shareCalls = []")
    pg.click('#ddRole .d-bar .primary')
    pg.wait_for_timeout(900)
    sc3 = pg.evaluate("window.__shareCalls.slice()")
    ok('메인 📥 엑셀파일생성+공유 → navigator.share 1회', len(sc3) == 1, sc3)
    f3 = sc3[0]['files'] if sc3 else []
    ok('엑셀 2파일(일반 5명 + 도로명없음 1명) 공유', len(f3) == 2 and
       any('도로명없음' not in f['name'] and f['name'].startswith('THAICJ') for f in f3) and
       any('도로명없음' in f['name'] for f in f3), f3)
    ok('메인 공유 파일 형식·내용', all('spreadsheetml' in f['type'] and f['size'] > 1500 for f in f3), f3)
    pg.wait_for_timeout(600)
    st_t1 = card_state(pg, 't1')
    ok('메인 출력 뒤 — 송장 대상 승인 해제 (t1 approved:false)', st_t1 and st_t1['approved'] is False, st_t1)
    dl_after = ls_json(pg, 'fbcs_daylog_' + dates['today'])
    ids_after = sorted(x.get('id') for x in (dl_after or {}).get('items', []))
    ok('오늘 보관함에 확인건 6명(t1·t2·t3·r2·old1·old2) 합쳐짐',
       all(i in ids_after for i in ['t1', 't2', 't3', 'r2', 'old1', 'old2']) and 'today_keep' in ids_after, ids_after)
    ok('메인 출력 토스트 — 공유 + 보관함 이동',
       '공유 창에서 보냈어요' in pg.inner_text('#toast') and '보관함으로 옮겼어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('하단 버튼 = 📥 엑셀파일생성+공유 (0건 → 개수 없음)',
       pg.inner_text('#ddRole .d-bar .primary').strip() == '📥 엑셀파일생성+공유', pg.inner_text('#ddRole .d-bar .primary').strip())

    # E) 사전 키 누락 0 · 태국어/영어 문구에 한국어 0
    print('\n[E] 한·태·영 사전')
    miss = pg.evaluate("""() => {
      const D = window.DD_DICT; if (!D) return ['(사전 없음)'];
      const out = [];
      Object.keys(D.ko).forEach(k => ['th', 'en'].forEach(l => { if (D[l][k] === undefined) out.push(l + ':' + k); }));
      Object.keys(D.th).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
      Object.keys(D.en).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
      return out;
    }""")
    ok('DICT th/en 키 누락 0', not miss, miss[:6])
    hang = pg.evaluate("""() => {
      const D = window.DD_DICT; const bad = [];
      ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => {
        if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) bad.push(l + ':' + k);
      }));
      return bad;
    }""")
    ok('태국어·영어 문구에 한국어 0', not hang, hang[:6])
    # 태국어 화면 — 사장 전용 문구 확인
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(800)
    bar_th = pg.inner_text('#ddRole .d-bar .primary').strip()
    ok('태국어 하단 버튼 = 📥 สร้าง+แชร์ไฟล์ Excel', bar_th == '📥 สร้าง+แชร์ไฟล์ Excel', bar_th)
    if pg.evaluate("!!document.querySelector('#ddRole .d-archbtn')"):
        pg.click('#ddRole .d-archbtn')
    pg.wait_for_timeout(500)
    ok('태국어 화면 — 주소 보관함 팝업 (있으면) 제목 📂 คลังที่อยู่',
       (not pg.evaluate("!!document.querySelector('#dAScrim')")) or 'คลังที่อยู่' in pg.inner_text('#dAScrim .r-title'),
       pg.inner_text('#dAScrim .r-title') if pg.evaluate("!!document.querySelector('#dAScrim')") else '(팝업 없음)')
    if pg.evaluate("!!document.querySelector('#dAScrim')"):
        th_texts = pg.evaluate("""() => Array.from(document.querySelectorAll('#dAScrim .a-all, #dAScrim .a-tog, #dAScrim #dAFt button')).map(e => e.innerText.replace(/\\n/g, ' ').trim())""")
        ok('태국어 보관함 버튼 문구에 한국어 0', all(not re.search(r'[\uAC00-\uD7A3]', t) for t in th_texts), th_texts[:4])
        pg.click('#dAScrim .r-x')
        pg.wait_for_timeout(200)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(800)
    bar_en = pg.inner_text('#ddRole .d-bar .primary').strip()
    ok('영어 하단 버튼 = 📥 Excel file · create + share', bar_en == '📥 Excel file · create + share', bar_en)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(700)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # A-3) 데스크톱 폴백 (navigator.share 없음) + 공유 취소(AbortError)
    # ══════════════════════════════════════════════════════════════
    print('\n[A-3] 공유 미지원(데스크톱) 폴백 — 다운로드 + 토스트 · 공유 취소는 보관함 이동 안 함')
    ctx = mkctx(br, 390, 844, share=None)
    pg = ctx.new_page()
    attach_err(pg, 'fallback')
    unlock(pg, '3535')
    downloads = []
    pg.on('download', lambda d: downloads.append(d))
    pg.click('#ddRole .d-bar .primary')
    pg.wait_for_timeout(2200)
    fn = downloads[0].suggested_filename if downloads else ''
    ok('폴백 — THAICJ…xlsx 다운로드 (공유 창 없음)', len(downloads) == 2 and fn.startswith('THAICJ') and
       any('도로명없음' in x.suggested_filename for x in downloads),
       [x.suggested_filename for x in downloads])
    path = os.path.join(DL, 'fallback_' + fn)
    if downloads:
        downloads[0].save_as(path)
    rows = 0
    xml = ''
    if os.path.exists(path):
        with zipfile.ZipFile(path) as z:
            xml = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
        rows = len(re.findall(r'<row[^>]*>', xml))
    ok('폴백 — 일반 2명 + 머리글 = 3줄 · CJ 32열', rows == 3 and '고객주문번호' in xml and '받는분성명' in xml, rows)
    ok('폴백 토스트 — 공유 창 없어 파일로 저장 안내', '공유 창이 없어 파일로 저장' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('폴백도 오늘 보관함으로 이동 (t1 approved:false)', card_state(pg, 't1')['approved'] is False)
    ctx.close()

    ctx = mkctx(br, 390, 844, share='abort')
    pg = ctx.new_page()
    attach_err(pg, 'abort')
    unlock(pg, '3535')
    pg.click('#ddRole .d-bar .primary')
    pg.wait_for_timeout(600)
    ok('공유 취소(AbortError) 토스트', '공유를 취소했어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('공유 취소 시 보관함 이동 안 함 (t1 승인 유지)', card_state(pg, 't1')['approved'] is True)
    ok('공유 취소 시 오늘 보관함 그대로 (기존 1건)', len((ls_json(pg, 'fbcs_daylog_' + dates['today']) or {}).get('items') or []) == 1)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # D) 직원(1515) 화면 무변경
    # ══════════════════════════════════════════════════════════════
    print('\n[D] 직원 1515 — 화면·보관함·다운로드 그대로 (공유 스텁이 있어도 share 호출 안 함)')
    ctx = mkctx(br, 390, 844, share='stub')
    pg = ctx.new_page()
    attach_err(pg, 'staff390')
    unlock(pg, '1515')
    sbar = pg.eval_on_selector_all('#ddRole .d-bar > button', 'e => e.map(x => x.innerText.trim())')
    ok('직원 하단 버튼 그대로 = ✅ 오늘 송장 등록 완료 · 📥 CJ 송장 엑셀',
       sbar == ['✅ 오늘 송장 등록 완료', '📥 CJ 송장 엑셀'], sbar)
    ok('직원 화면에 💾 확인건 보관 없음', pg.eval_on_selector_all('#ddRole .d-savebtn', 'e => e.length') == 0)
    ok('직원 화면에 사장 확인 카드 없음', pg.eval_on_selector_all('#ddRole #dLbody_rev .d-ord', 'e => e.length') == 0)
    ok('직원 화면 타일 3개 그대로', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    fs_staff = pg.evaluate("getComputedStyle(document.querySelector('#ddRole .d-bar > button')).fontSize")
    ok('직원 아래 바 글자 크기 = 14.5px 그대로 (사장 전용 규칙 미적용)', fs_staff == '14.5px', fs_staff)
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(350)
    sa = pg.evaluate("""() => ({
      title: document.querySelector('#dAScrim .r-title').innerText,
      pick: document.querySelectorAll('.a-pick').length, chk: document.querySelectorAll('.a-chk').length,
      tog: document.querySelectorAll('.a-tog').length, ft: document.querySelectorAll('#dAFt, .a-ft').length,
      arrows: document.querySelectorAll('#dAList .d-arrow').length,
      selbar: document.querySelectorAll('.a-selbar').length
    })""")
    ok('직원 주소 보관함 — v21 그대로 (📁 주소 보관함 · 체크/하단바 없음 · 일반 카드 8장)',
       sa['title'] == '📁 주소 보관함' and sa['pick'] == 0 and sa['chk'] == 0 and sa['tog'] == 0 and
       sa['ft'] == 0 and sa['selbar'] == 0 and sa['arrows'] == 8, sa)
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(250)
    pg.evaluate("window.__shareCalls = []")
    with pg.expect_download(timeout=20000) as dl2:
        pg.click('#ddRole .d-bar [data-act="cj"]')
    d2 = dl2.value
    ok('직원 📥 CJ 송장 엑셀 → 다운로드 그대로 (share 호출 0)', d2.suggested_filename.startswith('THAICJ') and
       pg.evaluate("window.__shareCalls.length") == 0,
       (d2.suggested_filename, pg.evaluate("window.__shareCalls.length")))
    ox = over_x(pg)
    ok('직원 화면 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # F) 320px 좁은 폰 — 사장 화면 · 보관함 · 사장 확인 카드
    # ══════════════════════════════════════════════════════════════
    print('\n[F] 320px 좁은 폰 — 사장 메인 · 주소 보관함 · 사장 확인 카드')
    ctx = mkctx(br, 320, 800, share='stub')
    pg = ctx.new_page()
    attach_err(pg, 'owner320')
    unlock(pg, '3535')
    w320 = pg.evaluate("""() => {
      const b = document.querySelector('#ddRole .d-bar .primary');
      const sb = document.querySelector('#ddRole .d-savebtn');
      const r = b.getBoundingClientRect(), s = sb.getBoundingClientRect();
      return { sw: document.documentElement.scrollWidth,
               bar: { text: b.innerText.trim(), clipped: b.scrollWidth > b.clientWidth + 1, w: Math.round(r.width) },
               save: { text: sb.innerText.replace(/\\n/g, ' ').trim(), w: Math.round(s.width), h: Math.round(s.height),
                       clipped: sb.scrollWidth > sb.clientWidth + 1 } };
    }""")
    ok('320px 메인 가로 넘침 0', w320['sw'] <= 320, w320)
    ok('320px 하단 버튼 문구 잘림 없음', not w320['bar']['clipped'], w320['bar'])
    ok('320px 💾 확인건 보관 잘림 없음', not w320['save']['clipped'] and '확인건 보관' in w320['save']['text'], w320['save'])
    # 사장 확인 카드 펼침 320
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(400)
    ox = over_x(pg)
    ok('320px 사장 확인 카드 펼침 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(250)
    # 보관함 320
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(400)
    pg.locator('#dAScrim .a-pick', has_text='기유라').locator('.a-chk').click()
    pg.wait_for_timeout(200)
    pg.locator('#dAScrim .a-pick', has_text='기유라').locator('.a-tog').click()
    pg.wait_for_timeout(450)
    ox = over_x(pg)
    sm320 = sheet_metrics(pg)
    ok('320px 주소 보관함 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    ok('320px 시트·목록·하단바 가로 스크롤 없음',
       sm320['sheet']['sw'] <= sm320['sheet']['cw'] + 1 and sm320['list']['sw'] <= sm320['list']['cw'] + 1 and sm320['ft']['sw'] <= sm320['ft']['cw'] + 1, sm320)
    ok('320px 하단 버튼 2개 잘림 없음 (복구/재출력 공유)',
       len(sm320['buttons']) == 2 and all(not b['clipped'] for b in sm320['buttons']), sm320['buttons'])
    pg.screenshot(path=os.path.join(SHOTS, 'v24_owner_archive_320.png'))
    pg.click('#dAScrim .r-x')
    ctx.close()

    br.close()
    httpd.shutdown()

print('\n콘솔/페이지 오류: %d건' % len(ERRS))
for e in ERRS[:10]:
    print('  -', e)
print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
if FAIL or ERRS:
    for f in FAIL:
        print('  ❌', f)
    sys.exit(1)
print('모두 통과 ✅')
