#!/usr/bin/env python3
"""📦 드림택배 v25 — 합배송 보류 제거(↩️ 복구 · 🗑️ 삭제) + 사장님 모든 보드 카드 원본/AI 통일

지원님 최종 지시(#24203 · 시안 없이 바로 개발·배포):
  "이렇게 합배송 보류 대신 복구 삭제만있으면 됨 / 모든 칸이 주소 원본 ai 분석으로 저렇게 보드 처리"

· Firebase · 행안부(juso) · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`)는 읽지도 쓰지도 않는다 (이 기기 저장만).
· 시드 데이터도 이 기기(localStorage)에만 넣는다.

확인 항목
 A. 사장님(3535) — 📦 합배송 보류 버튼 0개 (사장 화면 어디에도 없음)
 B. 👀 사장 확인 카드 = 1줄 [✅ 확인 처리 | ✏️ 수정] · 2줄 [↩️ 복구 | 🗑️ 삭제]
    · 복구 이력이 없으면 흐림(off) + 누르면 '되돌릴 것이 없어요' 안내
 C. 🗑️ 삭제 → 위 복구 줄('방금 지운 …') → ↩️ 복구로 되살아난다 (fbcs_hidden 원복)
 D. ✅ 확인 처리 → 송장 대상으로 → 발송 요청 카드의 ↩️ 복구 → 사장 확인으로 되돌아온다
 E. 📦 킵 요청 · 🚚 발송 요청 · 💰 입금 · 💬 CS — 사장 화면 모든 보드 카드가
    콤팩트 머리 + `📄 원본 · 🤖 AI 분석` 2칸 (원본 사진·원문 | AI 분석)
 F. 보드별 처리 버튼 유지 (킵 해제 · 입금 확인/미입금 · CS 단계) + ✏️ 수정 + ↩️ 복구/🗑️ 삭제
 G. 직원(1515) 화면 무변경 — 옛 카드(.d-who) 그대로 · 📦 보류 그대로 · 복구/2칸 토글 없음
 H. 한·태·영 사전 키 누락 0 · 태국어/영어 문구에 한국어 0
 I. 390px · 320px 가로 넘침 0 · 카드 버튼 잘림 없음 · 콘솔/페이지 오류 0
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8827
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com')

SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const now = new Date();
  const p = n => ('0' + n).slice(-2);
  const dstr = d => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  const today = dstr(now);
  const iso = (d, hm) => d + 'T' + hm + ':00+09:00';
  const IMG = 'images/sheet_kanchana_addr.png';
  const items = [
    /* 👀 사장 확인 — 사진+글이 있는 건(r1) · 사진 없는 지번 주소(r2) */
    { id: 'r1', manual: true, fb: 'ห้อย. กด', name: 'ห้อย. กด', phone: '010-4247-5335', zip: '54325',
      address: '전북특별자치도 김제시 중앙5길 48 호남빌2 402호', msg: '',
      raw: 'ห้อย. กด\n01042475335\n김제시 중앙5길48 호남빌2 402 [요촌동60-20]', issue: '',
      approved: false, hold: false, ownerAt: null, paid: false, amount: 21000, boxCount: 1,
      roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      aiRead: { at: iso(today, '13:40'), result: { address: '전북특별자치도 김제시 중앙5길 48', zip: '54325' } },
      addedAt: iso(today, '13:41') },
    { id: 'r2', manual: true, fb: 'Mit', name: 'มิตร', phone: '010-3333-4444', zip: '15417',
      address: '경기도 안산시 단원구 고잔동 530-2 2층', msg: '',
      raw: 'มิตร\n010-3333-4444\n경기 안산시 단원구 고잔동 530-2 2층', issue: '',
      approved: false, hold: false, ownerAt: null, paid: null, amount: 31000, boxCount: 1,
      roadSrc: 'parse', photos: [], addrImgs: [], addrThumbs: [], addedAt: iso(today, '13:50') },
    /* 🚚 발송 요청(ship) + 💰 입금 — 사장 확인을 마친 송장 대상 */
    { id: 's1', manual: true, fb: '기유라', name: '기유라', phone: '010-6492-6068', zip: '58452',
      address: '전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1, 영암삼호힐스2차아파트 203동 1202호', msg: '',
      raw: '기유라\n010 6492 6068\n전남광주통합특별시 영암군 삼호읍 용앙리 39 0-1', issue: '',
      approved: true, hold: false, ownerAt: iso(today, '11:20'), paid: true, amount: 32000, boxCount: 1,
      roadSrc: 'owner', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:00') },
    /* 📦 킵 요청 — 사흘째 묶어 둔 건 */
    { id: 'k1', manual: true, fb: 'Kanya K.', name: 'กัญญา', phone: '010-5151-7788', zip: '31125',
      address: '충청남도 천안시 서북구 불당로 34 5층', msg: '',
      raw: 'กัญญา\n010-5151-7788\n충남 천안시 서북구 불당로 34 5층', issue: '',
      approved: false, hold: true, holdAt: iso(dstr(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 3)), '10:00'),
      ownerAt: null, paid: false, amount: 25000, boxCount: 2, roadSrc: 'parse',
      photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:30') },
    /* 💰 입금 미확인 */
    { id: 'p1', manual: true, fb: 'Nok', name: 'นก', phone: '010-6161-9911', zip: '44716',
      address: '울산광역시 남구 삼산로 55 4층', msg: '',
      raw: 'นก\n010-6161-9911\n울산 남구 삼산로 55 4층', issue: '',
      approved: true, hold: false, ownerAt: iso(today, '11:30'), paid: false, amount: 22000, boxCount: 1,
      roadSrc: 'juso', photos: [{ kind: 'addr', src: IMG }], addrImgs: [IMG], addrThumbs: [''],
      addedAt: iso(today, '09:10') }
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));

  /* 💬 CS — 답장 대기 1건(진행중) + 해결 1건 (새 접수 문서 fbcs_cs_*) */
  const a = { id: 'cs_v25_a', kind: 'cs', fb: 'Kanya S.', issue: '사이즈 교환 문의하고 싶어요',
    raw: '사이즈 교환 문의하고 싶어요', csNeed: true, cs: 'doing', csAt: iso(today, '13:30'), photos: [] };
  const b = { id: 'cs_v25_b', kind: 'cs', fb: 'Ploy', issue: '송장번호 알려 주세요',
    raw: '송장번호 알려 주세요', csNeed: true, cs: 'done', csDoneAt: iso(today, '12:10'),
    csAt: iso(today, '11:50'), photos: [] };
  localStorage.setItem('fbcs_cs_cs_v25_a', JSON.stringify(a));
  localStorage.setItem('fbcs_cs_cs_v25_b', JSON.stringify(b));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(['cs_v25_a', 'cs_v25_b']));
  window.__dates = { today: today };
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

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True, locale='ko-KR',
                         timezone_id='Asia/Seoul', service_workers='block')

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


def item_state(pg, cid):
    return pg.evaluate("""(id) => {
      const v = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
      return v ? { approved: !!v.approved, hold: !!v.hold, ownerAt: !!v.ownerAt, paid: v.paid } : null;
    }""", cid)


def inner(pg, sel):
    return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText.replace(/\\n/g, ' | ') : ''; }", sel)


OPEN_BOARD = """(kind) => {
  const t = document.querySelector('#ddRole .d-tile[data-board="' + kind + '"]');
  if (t && t.getAttribute('aria-expanded') !== 'true') t.click();
}"""


def open_board(pg, kind):
    pg.evaluate(OPEN_BOARD, kind)
    pg.wait_for_timeout(450)


def close_board(pg, kind):
    pg.evaluate("""(kind) => {
      const t = document.querySelector('#ddRole .d-tile[data-board="' + kind + '"]');
      if (t && t.getAttribute('aria-expanded') === 'true') t.click();
    }""", kind)
    pg.wait_for_timeout(400)


def card_buttons(pg, sel):
    return pg.evaluate("""(sel) => Array.from(document.querySelectorAll(sel + ' .d-acts button'))
      .map(b => ({ t: b.innerText.replace(/\\n/g, ' ').trim(), act: b.getAttribute('data-act'),
                   w: Math.round(b.getBoundingClientRect().width),
                   clipped: b.scrollWidth > b.clientWidth + 1 }))""", sel)


def exp_pair(pg, sel):
    """카드 안 📄 원본 · 🤖 AI 분석 2칸이 나란히 있는지"""
    return pg.evaluate("""(sel) => {
      const c = document.querySelector(sel);
      if (!c) return { missing: true };
      const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
      if (!o || !a) return { noexp: true };
      const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
      return {
        side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12 && ra.x >= ro.right - 2,
        orig: o.innerText.replace(/\\n/g, ' | '),
        ai: a.innerText.replace(/\\n/g, ' | '),
        img: !!o.querySelector('img.a-photo'), nophoto: !!o.querySelector('.a-nophoto')
      };
    }""", sel)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # A · B · C · D — 사장님 3535 (390px)
    # ══════════════════════════════════════════════════════════════
    print('\n[A] 사장님 3535 · 390px — 📦 합배송 보류 없음')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    attach_err(pg, 'owner390')
    unlock(pg, '3535')

    ok('사장 메인에 [data-act="hold"] 버튼 0개', pg.eval_on_selector_all('#ddRole [data-act="hold"]', 'e => e.length') == 0)
    ok('사장 메인 화면 글에 "합배송 보류" 0', '합배송 보류' not in pg.inner_text('#ddRole'))
    n_rev = pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length')
    ok('👀 사장 확인 카드 2장', n_rev == 2, n_rev)

    print('\n[B] 👀 사장 확인 카드 — 확인 처리 | 수정 · 복구 | 삭제')
    rb = card_buttons(pg, '#dLbody_rev .d-ord[data-id="r1"]')
    txts = [b['t'] for b in rb]
    ok('버튼 4개 = ✅ 확인 처리 · ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제',
       len(rb) == 4 and '확인 처리' in txts[0] and '수정' in txts[1] and '복구' in txts[2] and '삭제' in txts[3], txts)
    ok('📦 합배송 보류 버튼 없음', not any('보류' in t for t in txts), txts)
    ok('1줄 = 확인 처리 | 수정 (나란히)',
       pg.evaluate("""() => {
         const c = document.querySelector('#dLbody_rev .d-ord[data-id="r1"]');
         const rows = c.querySelectorAll('.oa-row');
         if (rows.length !== 2) return false;
         const a = rows[0].querySelectorAll('button'), b = rows[1].querySelectorAll('button');
         const ra = rows[0].getBoundingClientRect(), rb = rows[1].getBoundingClientRect();
         return a.length === 2 && b.length === 2 && rb.top >= ra.bottom - 1;
       }"""))
    ok('카드 상단 — 이름 · 페북 · 전화·우편번호·주소', all(x in inner(pg, '#dLbody_rev .d-ord[data-id="r1"] .a-top')
                                              for x in ['ห้อย. กด', '010-4247-5335', '54325', '김제시']))
    ok('토글 = 📄 원본 · 🤖 AI 분석 | 보기 ▾',
       '📄 원본 · 🤖 AI 분석' in inner(pg, '#dLbody_rev .d-ord[data-id="r1"] .a-tog') and
       '보기 ▾' in inner(pg, '#dLbody_rev .d-ord[data-id="r1"] .a-tog'))
    ok('처음엔 접힘 (펼침 0)', pg.eval_on_selector_all('#dLbody_rev .a-exp', 'e => e.length') == 0)

    # 복구 이력 없는 카드 — 흐림(off) + 안내만
    off = pg.evaluate("""() => {
      const b = document.querySelector('#dLbody_rev .d-ord[data-id="r1"] [data-act="undo"]');
      return { off: b.classList.contains('off'), dis: b.getAttribute('data-off'), op: getComputedStyle(b).opacity };
    }""")
    ok('복구 — 이력 없으면 흐림(off) 표시', off['off'] is True and off['dis'] == '1' and float(off['op']) < 1, off)
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] [data-act="undo"]').click()
    pg.wait_for_timeout(400)
    ok('이력 없이 복구 → "되돌릴 것이 없어요" 안내', '되돌릴 것이 없어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('이력 없이 복구해도 카드 그대로 (2장)', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)

    # 펼치기 — 원본 | AI 분석
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(400)
    ex = exp_pair(pg, '#dLbody_rev .d-ord[data-id="r1"]')
    ok('👀 사장 확인 — 원본 | AI 분석 2칸 나란히', ex.get('side') is True, ex)
    ok('원본 칸 — 사진 + 고객 원문', ex.get('img') is True and '01042475335' in ex.get('orig', ''), ex.get('orig'))
    ok('AI 분석 칸 — 이름·전화·주소·입금',
       all(x in ex.get('ai', '') for x in ['이름', '전화', '주소', '입금', '54325', '미입금', '21,000']), ex.get('ai'))
    ok('펼치면 접기 ▴', '접기 ▴' in inner(pg, '#dLbody_rev .d-ord[data-id="r1"] .a-tog'))
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_rev_390.png'), full_page=True)
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] .a-tog').click()
    pg.wait_for_timeout(300)

    # ══════════════════════════════════════════════════════════════
    print('\n[C] 🗑️ 삭제 → 위 복구 줄 → ↩️ 복구로 되살리기')
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] [data-act="del-item"]').click()
    pg.wait_for_timeout(300)
    ok('첫 누름 = 확인 문구로 바뀜 (아직 안 지움)', '한 번 더' in inner(pg, '#dLbody_rev .d-ord[data-id="r2"] [data-act="del-item"]') and
       pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)
    pg.locator('#dLbody_rev .d-ord[data-id="r2"] [data-act="del-item"]').click()
    pg.wait_for_timeout(600)
    ok('두 번째 누르면 목록에서 사라짐 (1장)', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    ok('fbcs_hidden 에 r2 기록', 'r2' in pg.evaluate("JSON.parse(localStorage.getItem('fbcs_hidden')||'[]')"))
    ok('삭제 토스트 = 위 ↩️ 복구 안내', '복구' in pg.inner_text('#toast'), pg.inner_text('#toast'))
    ok('보드 위 복구 줄 = 방금 지운 Mit + ↩️ 복구',
       pg.is_visible('#dUndo') and '방금 지운' in pg.inner_text('#dUndo') and 'มิตร' in pg.inner_text('#dUndo') and
       '복구' in pg.inner_text('#dUndo'), inner(pg, '#dUndo'))
    pg.click('#dUndo .u')
    pg.wait_for_timeout(700)
    ok('↩️ 복구 → 카드 다시 2장', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)
    ok('↩️ 복구 → fbcs_hidden 에서 r2 빠짐', 'r2' not in pg.evaluate("JSON.parse(localStorage.getItem('fbcs_hidden')||'[]')"))
    ok('↩️ 복구 → 복구 줄 사라짐', not pg.is_visible('#dUndo'))
    ok('복구 토스트', '다시 보드에 올렸어요' in pg.inner_text('#toast'), pg.inner_text('#toast'))

    # ══════════════════════════════════════════════════════════════
    print('\n[D] ✅ 확인 처리 → 발송 요청 → ↩️ 복구로 사장 확인 되돌리기')
    pg.locator('#dLbody_rev .d-ord[data-id="r1"] [data-act="owner-ok"]').click()
    pg.wait_for_timeout(650)
    st = item_state(pg, 'r1')
    ok('✅ 확인 처리 → approved · ownerAt 기록', st['approved'] and st['ownerAt'], st)
    ok('사장 확인 2 → 1', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    open_board(pg, 'ship')
    ok('🚚 발송 요청에 r1 카드 있음', pg.eval_on_selector_all('#dLbody_ship .d-owncard[data-id="r1"]', 'e => e.length') == 1)
    ok('발송 요청 r1 카드 — 사장 확인 배지', '사장 확인' in inner(pg, '#dLbody_ship .d-owncard[data-id="r1"]'),
       inner(pg, '#dLbody_ship .d-owncard[data-id="r1"]')[:120])
    sb = card_buttons(pg, '#dLbody_ship .d-owncard[data-id="r1"]')
    ok('발송 요청 카드 버튼 = ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제 (+보류 없음)',
       len(sb) == 3 and '수정' in sb[0]['t'] and '복구' in sb[1]['t'] and '삭제' in sb[2]['t'] and
       not any('보류' in b['t'] for b in sb), [b['t'] for b in sb])
    pg.locator('#dLbody_ship .d-owncard[data-id="r1"] [data-act="undo"]').click()
    pg.wait_for_timeout(700)
    st2 = item_state(pg, 'r1')
    ok('↩️ 복구 → r1 사장 확인 전으로 되돌아감 (ownerAt·approved 해제)',
       (not st2['ownerAt']) and (not st2['approved']), st2)
    close_board(pg, 'ship')
    ok('사장 확인 1 → 2 (r1 돌아옴)', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2,
       pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length'))

    # ══════════════════════════════════════════════════════════════
    print('\n[E] 📦 킵 요청 — 통일 카드 + 킵 해제 | 수정 · 복구 | 삭제')
    open_board(pg, 'keep')
    ok('킵 요청 카드 1장', pg.eval_on_selector_all('#dLbody_keep .d-owncard', 'e => e.length') == 1)
    kb = card_buttons(pg, '#dLbody_keep .d-owncard[data-id="k1"]')
    kt = [b['t'] for b in kb]
    ok('킵 카드 버튼 = ✅ 킵 해제 · ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제',
       len(kb) == 4 and '킵 해제' in kt[0] and '수정' in kt[1] and '복구' in kt[2] and '삭제' in kt[3], kt)
    ok('킵 카드에 📦 보류 없음', not any('보류' in t for t in kt), kt)
    ok('킵 카드 — 며칠째 배지', '일째' in inner(pg, '#dLbody_keep .d-owncard[data-id="k1"] .rev-bd'),
       inner(pg, '#dLbody_keep .d-owncard[data-id="k1"] .rev-bd'))
    pg.locator('#dLbody_keep .d-owncard[data-id="k1"] .a-tog').click()
    pg.wait_for_timeout(450)
    ek = exp_pair(pg, '#dLbody_keep .d-owncard[data-id="k1"]')
    ok('킵 카드 — 원본 | AI 분석 2칸', ek.get('side') is True, ek)
    ok('킵 카드 AI 분석 — 천안 주소·미입금', '천안시' in ek.get('ai', '') and '미입금' in ek.get('ai', ''), ek.get('ai'))
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_keep_390.png'), full_page=True)
    pg.locator('#dLbody_keep .d-owncard[data-id="k1"] [data-act="keep-off"]').click()
    pg.wait_for_timeout(650)
    ok('✅ 킵 해제 → hold 해제', item_state(pg, 'k1')['hold'] is False, item_state(pg, 'k1'))
    ok('킵 요청 0장', pg.eval_on_selector_all('#dLbody_keep .d-owncard', 'e => e.length') == 0)
    close_board(pg, 'keep')
    ok('킵 해제한 k1 은 사장 확인으로 (3장)', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 3)
    pg.locator('#dLbody_rev .d-ord[data-id="k1"] [data-act="undo"]').click()
    pg.wait_for_timeout(700)
    ok('↩️ 복구 → k1 다시 킵 요청으로', item_state(pg, 'k1')['hold'] is True, item_state(pg, 'k1'))
    ok('사장 확인 다시 2장', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 2)

    # ══════════════════════════════════════════════════════════════
    print('\n[E] 🚚 발송 요청 — 통일 카드 (원본 | AI 2칸)')
    open_board(pg, 'ship')
    s_cards = pg.eval_on_selector_all('#dLbody_ship .d-owncard', 'e => e.length')
    ok('발송 요청 카드 있음 (%d장)' % s_cards, s_cards >= 3, s_cards)
    ok('발송 요청 — 체크칸 유지', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == s_cards)
    u2 = card_buttons(pg, '#dLbody_ship .d-owncard[data-id="r2"]')
    ok('발송 요청 — 아직 확인 전인 카드는 ✅ 확인 처리 + ✏️ 수정 + 복구/삭제',
       len(u2) == 4 and '확인 처리' in u2[0]['t'] and '수정' in u2[1]['t'] and '복구' in u2[2]['t'] and '삭제' in u2[3]['t'],
       [b['t'] for b in u2])
    pg.locator('#dLbody_ship .d-owncard[data-id="s1"] .a-tog').click()
    pg.wait_for_timeout(450)
    es = exp_pair(pg, '#dLbody_ship .d-owncard[data-id="s1"]')
    ok('발송 요청 — 원본 | AI 분석 2칸', es.get('side') is True, es)
    ok('발송 요청 AI 칸 — 주소·입금·판독', all(x in es.get('ai', '') for x in ['영암군', '입금 확인', '판독']), es.get('ai'))
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_ship_390.png'), full_page=True)
    pg.locator('#dLbody_ship .d-owncard[data-id="s1"] .a-tog').click()
    pg.wait_for_timeout(300)
    close_board(pg, 'ship')

    # ══════════════════════════════════════════════════════════════
    print('\n[E/F] 💰 입금 — 통일 카드 + 입금 확인 | 미입금 · 수정 · 복구 | 삭제')
    pg.click('#dSubs button[data-sub="pay"]')
    pg.wait_for_timeout(500)
    pay_n = pg.eval_on_selector_all('#dOwnerPane .d-owncard', 'e => e.length')
    ok('입금 카드 있음 (%d장)' % pay_n, pay_n >= 3, pay_n)
    ok('입금 카드 — 옛 .d-card 없음 (통일 카드로 바뀜)', pg.eval_on_selector_all('#dOwnerPane .d-card', 'e => e.length') == 0)
    pb = card_buttons(pg, '#dOwnerPane .d-owncard[data-id="p1"]')
    pt = [b['t'] for b in pb]
    ok('입금 카드 버튼 = ✅ 입금 확인 · ⏳ 미입금 · ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제',
       len(pb) == 5 and '입금 확인' in pt[0] and '미입금' in pt[1] and '수정' in pt[2] and '복구' in pt[3] and '삭제' in pt[4], pt)
    ok('입금 카드에 📦 보류 없음', not any('보류' in t for t in pt), pt)
    ok('입금 카드 — 금액 칸 유지', pg.eval_on_selector_all('#dOwnerPane .d-owncard[data-id="p1"] input[data-pay="p1"]', 'e => e.length') == 1)
    pg.locator('#dOwnerPane .d-owncard[data-id="p1"] .a-tog').click()
    pg.wait_for_timeout(450)
    ep = exp_pair(pg, '#dOwnerPane .d-owncard[data-id="p1"]')
    ok('입금 카드 — 원본 | AI 분석 2칸', ep.get('side') is True, ep)
    ok('입금 카드 AI 분석 — 울산 주소·미입금', '울산' in ep.get('ai', '') and '미입금' in ep.get('ai', ''), ep.get('ai'))
    pg.locator('#dOwnerPane .d-owncard[data-id="p1"] [data-act="paid-on"]').click()
    pg.wait_for_timeout(650)
    ok('✅ 입금 확인 → paid true', item_state(pg, 'p1')['paid'] is True, item_state(pg, 'p1'))
    ok('입금 확인한 카드는 입금 목록에서 내려간다', pg.eval_on_selector_all('#dOwnerPane .d-owncard[data-id="p1"]', 'e => e.length') == 0)
    ok('보드 위 복구 줄 = 방금 입금 확인한 Nok + ↩️ 복구',
       pg.is_visible('#dUndo') and '입금 확인' in pg.inner_text('#dUndo') and 'นก' in pg.inner_text('#dUndo'),
       inner(pg, '#dUndo'))
    pg.click('#dUndo .u')
    pg.wait_for_timeout(700)
    ok('↩️ 복구 → 미입금으로 되돌아감', item_state(pg, 'p1')['paid'] is False, item_state(pg, 'p1'))
    ok('↩️ 복구 → 카드 다시 입금 목록에', pg.eval_on_selector_all('#dOwnerPane .d-owncard[data-id="p1"]', 'e => e.length') == 1)
    ok('↩️ 복구 → 복구 줄 사라짐', not pg.is_visible('#dUndo'))
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_pay_390.png'), full_page=True)

    # ══════════════════════════════════════════════════════════════
    print('\n[E/F] 💬 CS — 통일 카드 (답장 단계 버튼만)')
    pg.click('#dOwnerPane .d-sub-h .back')
    pg.wait_for_timeout(400)
    pg.click('#dSubs button[data-sub="cs"]')
    pg.wait_for_timeout(500)
    cs_n = pg.eval_on_selector_all('#dOwnerPane .d-owncard', 'e => e.length')
    ok('CS 카드 2장', cs_n == 2, cs_n)
    cb = card_buttons(pg, '#dOwnerPane .d-owncard[data-id="cs_v25_a"]')
    ct = [b['t'] for b in cb]
    ok('CS 진행중 카드 = ✅ 문제 해결 (삭제/복구 없음)', len(cb) == 1 and '문제 해결' in ct[0], ct)
    ok('CS 해결 카드 = 버튼 없음', pg.eval_on_selector_all('#dOwnerPane .d-owncard[data-id="cs_v25_b"] .d-acts', 'e => e.length') == 0)
    pg.locator('#dOwnerPane .d-owncard[data-id="cs_v25_a"] .a-tog').click()
    pg.wait_for_timeout(450)
    ec = exp_pair(pg, '#dOwnerPane .d-owncard[data-id="cs_v25_a"]')
    ok('CS 카드 — 원본 | AI 분석 2칸', ec.get('side') is True, ec)
    ok('CS 원본 칸 — 고객 문의 글', '사이즈 교환' in ec.get('orig', ''), ec.get('orig'))
    ok('CS 카드 — 답장 단계 배지', '처리중' in inner(pg, '#dOwnerPane .d-owncard[data-id="cs_v25_a"] .rev-bd'),
       inner(pg, '#dOwnerPane .d-owncard[data-id="cs_v25_a"] .rev-bd'))
    pg.locator('#dOwnerPane .d-owncard[data-id="cs_v25_a"] [data-act="cs-adv"]').click()
    pg.wait_for_timeout(600)
    ok('✅ 문제 해결 → cs done', pg.evaluate("(JSON.parse(localStorage.getItem('fbcs_cs_cs_v25_a')||'{}')).cs") == 'done')
    pg.click('#dOwnerPane .d-sub-h .back')
    pg.wait_for_timeout(400)

    print('\n[A] 사장 화면 전체 — 보드·서브탭 모두 "합배송 보류" 0')
    ok('사장 화면 글에 "합배송 보류" 0', '합배송 보류' not in pg.inner_text('#ddRole'))
    ok('사장 화면 [data-act="hold"] 0', pg.eval_on_selector_all('#ddRole [data-act="hold"]', 'e => e.length') == 0)
    ox = over_x(pg)
    ok('사장 화면 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_main_390.png'), full_page=True)

    # 사전 (한·태·영)
    print('\n[H] 한·태·영 사전')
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
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(900)
    th_btn = card_buttons(pg, '#dLbody_rev .d-ord')
    ok('태국어 — 복구 버튼 문구에 한국어 0',
       all(not any('\uac00' <= ch <= '\ud7a3' for ch in b['t']) for b in th_btn), [b['t'] for b in th_btn])
    ok('태국어 — 보류 버튼 없음', not any('พักรวมส่ง' in b['t'] or '보류' in b['t'] for b in th_btn), [b['t'] for b in th_btn])
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(800)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # G) 직원(1515) 화면 무변경
    # ══════════════════════════════════════════════════════════════
    print('\n[G] 직원 1515 — 옛 카드 그대로 (2칸 토글·복구·복구 줄 없음 · 📦 보류 유지)')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    attach_err(pg, 'staff390')
    unlock(pg, '1515')
    ok('직원 화면에 통일 카드(.d-owncard) 0', pg.eval_on_selector_all('#ddRole .d-owncard', 'e => e.length') == 0)
    ok('직원 화면에 ↩️ 복구 버튼 0', pg.eval_on_selector_all('#ddRole [data-act="undo"]', 'e => e.length') == 0)
    ok('직원 화면에 복구 줄(#dUndo) 0', pg.eval_on_selector_all('#ddRole #dUndo', 'e => e.length') == 0)
    ok('직원 화면에 사장 확인 카드 0', pg.eval_on_selector_all('#ddRole #dLbody_rev .d-ord', 'e => e.length') == 0)
    pg.click('#ddRole #dStaffTabs [data-board="ship"]')     # v30 직원 탭(발송 요청)
    pg.wait_for_timeout(500)
    ok('직원 발송 요청 = 옛 카드(.d-who)', pg.eval_on_selector_all('#dLbody_ship .d-who', 'e => e.length') > 0)
    ok('직원 발송 카드에 📄 원본 · 🤖 AI 분석 토글 없음', pg.eval_on_selector_all('#dLbody_ship .a-tog', 'e => e.length') == 0)
    pg.locator('#dLbody_ship .d-who .d-who-head').first.click()
    pg.wait_for_timeout(400)
    sh = pg.evaluate("""() => Array.from(document.querySelectorAll('#dLbody_ship .d-who.open .d-wacts button, #dLbody_ship .d-who.open .d-edits button'))
      .map(b => b.innerText.trim())""")
    ok('직원 카드 버튼 = 📦 보류 유지 (v22 그대로)', any('보류' in t for t in sh) and any('수정' in t for t in sh)
       and any('삭제' in t for t in sh), sh)
    ox = over_x(pg)
    ok('직원 화면 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # I) 320px 좁은 폰
    # ══════════════════════════════════════════════════════════════
    print('\n[I] 320px — 사장 화면 · 모든 보드 카드 펼침')
    ctx = mkctx(br, 320, 800)
    pg = ctx.new_page()
    attach_err(pg, 'owner320')
    unlock(pg, '3535')
    ox = over_x(pg)
    ok('320px 사장 메인 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    for cid in ['r1', 'r2']:
        pg.locator('#dLbody_rev .d-ord[data-id="%s"] .a-tog' % cid).click()
    pg.wait_for_timeout(500)
    ox = over_x(pg)
    ok('320px 사장 확인 카드 펼침 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    cl = [b for b in card_buttons(pg, '#dLbody_rev .d-ord[data-id="r1"]') if b['clipped']]
    ok('320px 사장 확인 버튼 잘림 없음', not cl, cl)
    ok('320px 복구·삭제 버튼 폭 ≥ 55px',
       all(b['w'] >= 55 for b in card_buttons(pg, '#dLbody_rev .d-ord[data-id="r1"]')[2:]), card_buttons(pg, '#dLbody_rev .d-ord[data-id="r1"]'))
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_rev_320.png'), full_page=True)
    for cid in ['r1', 'r2']:
        pg.locator('#dLbody_rev .d-ord[data-id="%s"] .a-tog' % cid).click()
    pg.wait_for_timeout(300)
    for kind in ['keep', 'ship']:
        open_board(pg, kind)
        pg.locator('#dLbody_%s .d-owncard .a-tog' % kind).first.click()
        pg.wait_for_timeout(450)
        ox = over_x(pg)
        ok('320px %s 카드 펼침 가로 넘침 0' % kind, ox['sw'] <= 320 and not ox['bad'], ox)
        cl = [b for b in card_buttons(pg, '#dLbody_%s .d-owncard' % kind) if b['clipped']]
        ok('320px %s 버튼 잘림 없음' % kind, not cl, cl[:3])
        close_board(pg, kind)
    pg.click('#dSubs button[data-sub="pay"]')
    pg.wait_for_timeout(500)
    pg.locator('#dOwnerPane .d-owncard .a-tog').first.click()
    pg.wait_for_timeout(450)
    ox = over_x(pg)
    ok('320px 입금 카드 펼침 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    cl = [b for b in card_buttons(pg, '#dOwnerPane .d-owncard') if b['clipped']]
    ok('320px 입금 버튼 잘림 없음', not cl, cl[:3])
    pg.screenshot(path=os.path.join(SHOTS, 'v25_owner_pay_320.png'), full_page=True)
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
