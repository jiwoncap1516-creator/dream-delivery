#!/usr/bin/env python3
"""💬 드림택배 v27 — 큰화면 CS 확인 보드 (1명씩 크게 · 대화 캡처 확대 · 보류/확인) 로컬 점검

지원님 승인 시안(`work/_dd_v26_cs_preview/`) 그대로 실제 앱에 들어간 v27 을 이 기기(localStorage)만으로 검사한다.
  · Firebase · 행안부(juso) · OpenAI 요청은 이 테스트 안에서만 가로챈다.
    → 운영 Firestore(`shops/dream-delivery/**`)는 읽지도 쓰지도 않는다.

확인 항목
 A. 4개 상태 필터(답장 대기·보류·반송·교환·확인완료) · 진행 줄 ◀ n / N명 ▶ · 1명 큰 카드
    (닉네임 24px · 상태 배지 · D+ · CS 칩/요약/태국어 원문 · 페북/복사 · 대화 캡처 크게 · 하단 큰 버튼 · 해결법)
 B. 기존 데이터 호환 — cs:'doing' → 답장 대기 · 항목(items) csNeed · 반송·교환 탭 보드 그대로(유형·단계·클레임·해결됨·빨리 등록)
 C. 동작 — ◀▶ 넘기기 · 보류 사유 시트(csHold 4필드) · ↩️ 대기로 · ✅ 확인 완료 · 캡처 1/N 넘기기 · 전체 화면 확대
 D. 타일 배지 drCsN = 보류 포함 미해결 전체
 E. 한·태·영 사전 키 동일 · 태국어/영어에 한국어 0 · 화면 문구 실제 전환
 F. 390px · 320px 가로 넘침 0 · 잘림 0 · 콘솔/페이지 오류 0
 G. 직원(1515) 도 같은 큰 보드 · 쓰기 동작은 이 기기 저장에만
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8837
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com')

SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const IMG = 'images/sheet_pranaya_addr.png', IMG2 = 'images/sheet_kanchana_addr.png', IMG3 = 'images/sheet_priyarat_addr.png';
  const cs = [
    { id: 'cs_a', kind: 'cs', fb: 'Tanyalut Toei', name: '', phone: '', zip: '', address: '', amount: 17000, paid: null,
      issue: 'นัดโอนวันพุธ(16/12) ตอนเย็น 17,000 — รอสลิปวันนี้ (수요일 저녁 입금 예정)',
      raw: '12/14 17:50 — 수요일(12/16) 저녁에 송금하겠다고 함 [스캔 요약]',
      photos: [{ kind: 'cs', src: IMG }], csNeed: true, cs: 'todo', csAt: '2026-12-14T17:50:00+09:00', csDoneAt: null,
      note: '태국 틱톡명 ใบเตย · 12/14 No.1·32 (2벌)', src: 'test' },
    { id: 'cs_b', kind: 'cs', fb: 'Urai Kh', name: '', phone: '', zip: '', address: '', amount: 28000, paid: null,
      issue: 'ส่งสลิป 28,000 มา แต่ร้านยังไม่ตอบ — ต้องตรวจยอดแล้วตอบกลับ (슬립 확인·회신 필요)',
      raw: '12/14 17:57 — สลิป 28,000', photos: [{ kind: 'slip', src: IMG2 }, { kind: 'cs', src: IMG }, { kind: 'cs', src: IMG3 }],
      csNeed: true, cs: 'doing', csAt: '2026-12-14T17:57:00+09:00', csDoneAt: null, note: '금액 대조 필요' },
    { id: 'cs_c', kind: 'cs', fb: 'Melnie Melnie', name: '', phone: '', zip: '', address: '', amount: null, paid: '확인 필요',
      issue: 'สมัครงาน (구직 문의) — ไม่ใช่ลูกค้า · ให้เจ้าของร้านตัดสินใจเรื่องรับพนักงาน',
      raw: 'สวัสดีค่ะพี่ดรีมรับพนักงานมั้ยค่ะ หญิงเดี่ยวค่ะพี่', photos: [],
      csNeed: true, cs: 'todo', csAt: '2026-12-17T05:08:00+09:00', csDoneAt: null, note: '채용 여부는 사장님 결정' },
    { id: 'cs_h', kind: 'cs', fb: 'Sunisa Jh', name: '', phone: '', zip: '', address: '', amount: 133000, paid: '미입금',
      issue: '16 ตัว 133,000 — ได้ที่อยู่แล้ว แต่ยังไม่มีสลิป · ฝากถุงไม่ได้ (ต้องส่ง)',
      raw: '(주소만 전달) 16 ตัว 133,000', photos: [{ kind: 'cs', src: IMG2 }],
      csNeed: true, cs: 'todo', csAt: '2026-12-16T18:11:00+09:00', csDoneAt: null,
      csHold: true, csHoldReason: '손님 답장 대기', csHoldNote: '오늘 오후 3시에 다시 확인', csHoldAt: '2026-12-21T18:58:00+09:00' },
    { id: 'cs_d', kind: 'cs', fb: 'Yao Yao', name: '', phone: '', zip: '', address: '', amount: 140000, paid: '입금 확인',
      issue: 'โอนครบ 140,000 แล้ว (13 ตัว) · ขอราคาต่อตัว (เพื่อนฝากซื้อหลายคน) — ต้องส่งราคาแต่ละหมายเลขให้',
      raw: 'สลิป 140,000 + ที่อยู่ + รบกวนส่งราคามาให้ด้วยได้ไหมคะ จำราคาไม่ได้คะ เพื่อนฝากเอฟหลายคน',
      photos: [{ kind: 'cs', src: IMG }], csNeed: true, cs: 'done', csAt: '2026-12-17T07:05:00+09:00',
      csDoneAt: '2026-12-21T10:00:00+09:00', note: '품목별 가격표 회신 필요' },
    { id: 'cs_r1', kind: 'cs', fb: '나탈', name: '', issue: '주소 오타 반송 — 재발송 확인', raw: '', photos: [],
      csNeed: true, cs: 'todo', csAt: '2026-12-18T10:00:00+09:00', rkind: 'return', since: '2026-12-18', rstage: 0, doneAt: null, claim: '' },
    { id: 'cs_r2', kind: 'cs', fb: 'Jed', name: '', issue: '오배송 — 다른 집', raw: '', photos: [],
      csNeed: true, cs: 'todo', csAt: '2026-12-19T10:00:00+09:00', rkind: 'wrong', since: '2026-12-19', rstage: 1, doneAt: null, claim: 'CJ 통화함' }
  ];
  cs.forEach(c => localStorage.setItem('fbcs_cs_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(cs.map(c => c.id)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(['it_cs']));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  /* 기존 고객(items) 문서에 csNeed 가 붙은 CS — 100% 호환 확인용 */
  const it = { id: 'it_cs', manual: true, fb: 'Item CS', name: 'Item CS', phone: '010-1111-2222', zip: '',
    address: '', msg: '', raw: '', issue: '주소 확인 부탁', photos: [], csNeed: true, cs: 'todo',
    csAt: '2026-12-17T09:00:00+09:00', csDoneAt: null, approved: true, hold: false,
    ownerAt: '2026-12-17T09:10:00+09:00', paid: false, amount: 9000, boxCount: 1, addedAt: '2026-12-17T08:00:00+09:00' };
  localStorage.setItem('fbcs_item_it_cs', JSON.stringify(it));
  // 장시간 타이핑 없이 안정 — 보류 시각은 지금 기준
  window.__seed = { now: new Date().toISOString() };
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


def open_cs(pg):
    if pg.locator('#ddRole .d-tile[data-board="cs"]').count():
        pg.click('#ddRole .d-tile[data-board="cs"]')
    else:
        pg.click('#ddRole #dStaffTabs [data-board="cs"]')     # v30 직원 탭
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
    pg.wait_for_timeout(350)


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


def inner(pg, sel):
    return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText.replace(/\\n/g, ' | ') : ''; }", sel)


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


def clipped(pg, sels):
    return pg.evaluate("""(sels) => {
      const out = [];
      sels.forEach(sel => {
        document.querySelectorAll(sel).forEach(e => {
          const cs = getComputedStyle(e);
          if (cs.display === 'none' || e.offsetWidth === 0) return;
          if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible' && cs.textOverflow !== 'ellipsis') {
            out.push(sel + ' "' + (e.innerText || '').replace(/\\n/g, ' ').slice(0, 30) + '" ' + e.scrollWidth + '>' + e.clientWidth);
          }
          if (e.scrollHeight > e.clientHeight + 1 && cs.overflowY === 'hidden' && e.className.indexOf('csx-csmain') < 0 && e.className.indexOf('csx-capframe') < 0) {
            out.push(sel + ' H "' + (e.innerText || '').replace(/\\n/g, ' ').slice(0, 30) + '" ' + e.scrollHeight + '>' + e.clientHeight);
          }
        });
      });
      return out.slice(0, 8);
    }""", sels)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # A) 사장님 3535 · 390px — 첫 화면 · 탭 · 카드
    # ══════════════════════════════════════════════════════════════
    print('\n[A] 사장님 3535 · 390px — 큰화면 CS 보드 첫 화면')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    attach_err(pg, 'owner390')
    pages = []
    ctx.on('page', lambda x: pages.append(x))
    unlock(pg, '3535')
    tiles = pg.evaluate("Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|'))")
    print('     타일:', tiles)
    ok('타일 💬 CS 숫자 = 미해결 전체 7 (답장 대기 4 + 보류 1 + 반송·교환 2) · 중요 2',
       tiles[0] == '💬|7|CS 확인|중요 2', tiles[0])
    open_cs(pg)
    tabs = pg.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
    ok('탭 4개 = 답장 대기 4 · 보류 1 · 반송·교환 2 · 확인완료 1',
       tabs == ['답장 대기 4', '보류 1', '반송·교환 2', '확인완료 1'], tabs)
    sub = inner(pg, '#dRSub')
    ok('요약 줄 — 답장 대기 4 · 보류 1 · 반송·교환 2 · 오늘도 그대로',
       sub == '답장 대기 4 · 보류 1 · 반송·교환 2 · 오늘도 그대로', sub)
    ok('기본 탭 = 답장 대기', pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'wait')
    prog = inner(pg, '#dRProg')
    ok('진행 줄 = 1 / 4명 · 답장 대기 4건', '1 / 4명' in prog and '답장 대기 4건' in prog, prog)
    info = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const r = s => { const e = q(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.width*10)/10, Math.round(b.height*10)/10]; };
      const c = q('#dRStage .csx-card');
      return {
        card: !!c, nick: q('.csx-nick').innerText, nickFs: getComputedStyle(q('.csx-nick')).fontSize,
        badge: q('.csx-badge').innerText, last: q('.csx-last').innerText,
        chips: Array.from(document.querySelectorAll('.csx-chip')).map(e => e.innerText),
        main: q('.csx-csmain').innerText, mainFs: getComputedStyle(q('.csx-csmain')).fontSize,
        th: q('.csx-csth').innerText,
        quick: Array.from(document.querySelectorAll('.csx-qbtn')).map(e => e.innerText.trim()),
        cap: r('.csx-capframe'), capFade: q('.csx-capfade').innerText.replace(/\\n/g, ' | '),
        capImg: (() => { const im = q('.csx-capframe img'); return im ? { w: im.naturalWidth, h: im.naturalHeight } : null; })(),
        bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => ({ t: e.innerText.trim(), r: r('#dRBar .' + e.classList[1]) })),
        help: q('.csx .r-help-h') ? q('.csx .r-help-h').innerText.trim() : '',
        sheetW: r('.csx') ? r('.csx')[0] : 0
      };
    }""")
    ok('1명 큰 카드 표시', info['card'] and info['nick'] == 'Tanyalut Toei', info)
    ok('닉네임 24px', info['nickFs'] == '24px', info['nickFs'])
    ok('상태 배지 🔴 답장 대기', info['badge'] == '🔴 답장 대기', info['badge'])
    ok('접수시각 · D+7', '12/14 17:50' in info['last'] and 'D+7' in info['last'], info['last'])
    ok('CS 칩 3개 (금액·슬립·입금 예정)', info['chips'] == ['💰 17,000원', '🧾 슬립', '⏳ 입금 예정'], info['chips'])
    ok('한국어 한 줄 요약 = 수요일 저녁 입금 예정', info['main'] == '수요일 저녁 입금 예정', info['main'])
    ok('태국어 원문 표시', 'นัดโอนวันพุธ' in info['th'], info['th'])
    ok('빠른 도구 2개 — 💬 페북 채팅 열기 · 📋 추천 답장 복사',
       info['quick'] == ['💬 페북 채팅 열기', '📋 추천 답장 복사'], info['quick'])
    ok('대화 캡처 크게 (높이 200px 이상 · 이미지 로드)', info['cap'] and info['cap'][1] >= 200 and info['capImg'] and info['capImg']['w'] > 0, info['cap'])
    ok('캡처 페이드 — 눌러서 전체 크게 보기 · 전체 1장',
       '눌러서 전체 크게 보기' in info['capFade'] and '전체 1장' in info['capFade'], info['capFade'])
    ok('하단 큰 버튼 ⏸️ 보류(104×52) · ✅ 확인 완료(≈230×52)',
       len(info['bar']) == 2 and info['bar'][0]['t'] == '⏸️ 보류' and abs(info['bar'][0]['r'][0] - 104) < 2 and
       abs(info['bar'][0]['r'][1] - 52) < 1 and info['bar'][1]['t'] == '✅ 확인 완료' and abs(info['bar'][1]['r'][1] - 52) < 1, info['bar'])
    ok('맨 아래 📖 문제 해결법 · CJ 반품/배송 조회 보기', '문제 해결법' in info['help'] and 'CJ 반품/배송 조회' in info['help'], info['help'])
    sh = over_x(pg)
    ok('390px 가로 넘침 0', not sh['bad'] and sh['sw'] <= sh['w'] + 1, sh)
    clip = clipped(pg, ['#dRTabs .csx-tab span', '#dRSub', '#dRProg .csx-ptxt', '.csx-nick', '.csx-chip', '.csx-qbtn .t',
                        '#dRBar .csx-sbtn', '.csx .r-help-h span', '.csx-capfade span'])
    ok('390px 잘림 0', not clip, clip)
    shot(pg, 'v27_local_owner_cs_390.png')

    # ── B) ◀▶ 넘기기 · cs:'doing' · 캡처 1/N · 캡처 없는 건
    print('\n[B] 넘기기 · cs:doing → 답장 대기 · 캡처 1/N · 캡처 없는 건')
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(300)
    ok('▶ 다음 = Urai Kh (cs:doing → 답장 대기로 보임)',
       pg.inner_text('.csx-nick') == 'Urai Kh' and pg.inner_text('.csx-badge') == '🔴 답장 대기',
       pg.inner_text('.csx-nick') + ' / ' + pg.inner_text('.csx-badge'))
    capinfo = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { n: q('.csx-capn') ? q('.csx-capn').innerText : '', pg: Array.from(document.querySelectorAll('.csx-pg')).length,
               ct: q('.csx-capfade .ct').innerText, src: q('.csx-capframe img').getAttribute('src'),
               imgOk: q('.csx-capframe img').naturalWidth > 0 };
    }""")
    ok('캡처 여러 장 — kind:cs 2장만 (slip 제외) · 1 / 2 · 넘기기 버튼',
       capinfo['n'] == '1 / 2' and capinfo['pg'] == 2 and capinfo['ct'] == '전체 2장' and capinfo['imgOk'], capinfo)
    src1 = capinfo['src']
    pg.click('.csx-pg.next')
    pg.wait_for_timeout(250)
    src2 = pg.evaluate("document.querySelector('.csx-capframe img').getAttribute('src')")
    ok('캡처 › 누르면 2 / 2 로 넘어감', pg.inner_text('.csx-capn') == '2 / 2' and src1 != src2, pg.inner_text('.csx-capn'))
    shot(pg, 'v27_local_owner_cs_cap2_390.png')
    pg.click('.csx-pg.prev')
    pg.wait_for_timeout(200)
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(300)
    ok('▶ 다음 = Melnie Melnie (캡처 없음)',
       pg.inner_text('.csx-nick') == 'Melnie Melnie' and bool(pg.evaluate("!!document.querySelector('.csx-capframe.nocap')")),
       pg.inner_text('.csx-nick'))
    nocap = inner(pg, '.csx-capnone')
    ok('캡처 없는 건 — 대화 캡처가 아직 없어요 / 페북 채팅을 열어 내용을 확인해요',
       '대화 캡처가 아직 없어요' in nocap and '페북 채팅을 열어 내용을 확인해요' in nocap, nocap)
    ok('Melnie 칩 — 확인 필요 · 구직 문의', inner(pg, '.csx-chips') == '❓ 확인 필요 | 🙋 구직 문의', inner(pg, '.csx-chips'))
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(300)
    ok('▶ 다음 = Item CS (기존 items 문서 csNeed)',
       pg.inner_text('.csx-nick') == 'Item CS' and '4 / 4명' in inner(pg, '#dRProg'), pg.inner_text('.csx-nick') + ' / ' + inner(pg, '#dRProg'))
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(300)
    ok('▶ 끝에서 처음으로 순환 (Tanyalut Toei)', pg.inner_text('.csx-nick') == 'Tanyalut Toei', pg.inner_text('.csx-nick'))
    pg.click('#dRProg .csx-pa[data-act="csx-prev"]')
    pg.wait_for_timeout(300)
    ok('◀ 뒤로 순환 (Item CS)', pg.inner_text('.csx-nick') == 'Item CS', pg.inner_text('.csx-nick'))
    pg.keyboard.press('ArrowRight')
    pg.wait_for_timeout(250)
    ok('키보드 → 다음 (Tanyalut Toei)', pg.inner_text('.csx-nick') == 'Tanyalut Toei', pg.inner_text('.csx-nick'))

    # ── C) 캡처 전체 화면 확대
    print('\n[C] 대화 캡처 전체 화면 확대')
    pg.click('.csx-capframe')
    pg.wait_for_timeout(350)
    z = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      if (!q('#dRCsZoom')) return null;
      const im = q('#dRCsZoom .csx-zm-body img'), b = im ? im.getBoundingClientRect() : null;
      return { title: q('.csx-zm-title').innerText, cnt: q('.csx-zm-cnt').innerText, w: b ? Math.round(b.width) : 0,
               h: b ? Math.round(b.height) : 0, ok: im ? im.naturalWidth > 0 : false, z: getComputedStyle(q('#dRCsZoom')).zIndex,
               nav: document.querySelectorAll('#dRCsZoom .csx-zm-nav').length };
    }""")
    ok('캡처 탭 → 전체 화면 확대 (제목 · 전체 1장 · 폭 390)', z and z['title'] == 'Tanyalut Toei · 페북 대화 캡처' and z['cnt'] == '1 / 1' and z['w'] >= 385 and z['ok'], z)
    ok('확대는 시트·토스트보다 위 (z-index 9500)', z and z['z'] == '9500', z and z['z'])
    ok('1장이면 넘기기 화살표 없음', z and z['nav'] == 0, z and z['nav'])
    shot(pg, 'v27_local_owner_cs_zoom_390.png')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(250)
    ok('Esc → 확대만 닫고 CS 보드는 그대로', pg.evaluate("!document.querySelector('#dRCsZoom') && !!document.querySelector('#dRScrim .csx')"))
    pg.click('.csx-capframe')
    pg.wait_for_timeout(250)
    pg.click('#dRCsZoom .csx-zm-x')
    pg.wait_for_timeout(200)
    ok('✕ → 확대 닫기', pg.evaluate("!document.querySelector('#dRCsZoom')"))
    # 여러 장 확대 넘기기
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(250)
    pg.click('.csx-capframe')
    pg.wait_for_timeout(250)
    ok('여러 장 확대 — 1 / 2 · 화살표 2개',
       pg.inner_text('#dRCsZoom .csx-zm-cnt') == '1 / 2' and pg.evaluate("document.querySelectorAll('#dRCsZoom .csx-zm-nav').length") == 2,
       pg.inner_text('#dRCsZoom .csx-zm-cnt'))
    pg.click('#dRCsZoom .csx-zm-nav.next')
    pg.wait_for_timeout(200)
    ok('확대 화살표 › → 2 / 2', pg.inner_text('#dRCsZoom .csx-zm-cnt') == '2 / 2', pg.inner_text('#dRCsZoom .csx-zm-cnt'))
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    pg.click('#dRProg .csx-pa[data-act="csx-prev"]')
    pg.wait_for_timeout(250)

    # ── D) 보류 · 확인완료 · 대기로
    print('\n[D] ⏸️ 보류 사유 시트 · ✅ 확인 완료 · ↩️ 대기로')
    ok('보류 전 현재 카드 = Tanyalut Toei', pg.inner_text('.csx-nick') == 'Tanyalut Toei')
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(300)
    hs = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      if (!q('#dRHs .csx-hs')) return null;
      return { t: q('#csxHsTitle').innerText, s: q('.csx-hs-s').innerText,
               chips: Array.from(document.querySelectorAll('.csx-hs-chip')).map(e => e.innerText),
               pick: Array.from(document.querySelectorAll('.csx-hs-chip')).findIndex(e => e.classList.contains('on')),
               ph: q('#dRHsMemo').getAttribute('placeholder'), btns: Array.from(document.querySelectorAll('.csx-hs-btns .csx-sbtn')).map(e => e.innerText) };
    }""")
    ok('보류 사유 시트 — 제목 · 손님 이름 · 사유 4개(첫째 기본 선택) · 메모 칸 · 취소/보류하기',
       hs and hs['t'] == '⏸️ 보류로 둘까요?' and 'Tanyalut Toei' in hs['s'] and
       hs['chips'] == ['손님 답장 대기', '사장님 확인 후', '입금 확인 후', '내일 다시'] and hs['pick'] == 0 and
       '보류 사유 한 줄' in hs['ph'] and hs['btns'] == ['취소', '⏸️ 보류하기'], hs)
    shot(pg, 'v27_local_owner_cs_holdsheet_390.png')
    pg.click('#dRHs .csx-hs-chip[data-i="1"]')
    pg.wait_for_timeout(200)
    ok('사유 칩 고르면 선택 표시가 옮겨감',
       pg.evaluate("Array.from(document.querySelectorAll('.csx-hs-chip')).findIndex(e => e.classList.contains('on'))") == 1)
    pg.fill('#dRHsMemo', '오늘 오후 3시에 다시 확인')
    pg.wait_for_timeout(150)
    pg.click('#dRHs .csx-hs-chip[data-i="1"]')   # 다시 눌러도 메모 유지
    pg.wait_for_timeout(200)
    ok('사유 칩 다시 눌러도 메모 유지', pg.input_value('#dRHsMemo') == '오늘 오후 3시에 다시 확인', pg.input_value('#dRHsMemo'))
    pg.click('.csx-hs-ok')
    pg.wait_for_timeout(450)
    hrec = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_a') || '{}')")
    ok('보류 저장 — csHold:true · csHoldReason · csHoldNote · csHoldAt (cs 값은 그대로 todo)',
       hrec.get('csHold') is True and hrec.get('csHoldReason') == '사장님 확인 후' and
       hrec.get('csHoldNote') == '오늘 오후 3시에 다시 확인' and bool(hrec.get('csHoldAt')) and hrec.get('cs') == 'todo', hrec)
    tabs2 = pg.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
    ok('보류 뒤 건수 — 답장 대기 3 · 보류 2 · 확인완료 1',
       tabs2 == ['답장 대기 3', '보류 2', '반송·교환 2', '확인완료 1'], tabs2)
    ok('보류 뒤 다음 손님(Urai Kh)으로 넘어옴', pg.inner_text('.csx-nick') == 'Urai Kh', pg.inner_text('.csx-nick'))
    ok('알림 띠 — ⏸️ Tanyalut Toei님을 보류로 옮겼어요 · 다음 손님으로',
       'Tanyalut Toei님을 보류로 옮겼어요' in inner(pg, '#dRNotice') and 'hold' in pg.evaluate("document.querySelector('#dRNotice').className"),
       inner(pg, '#dRNotice'))
    pg.click('#dRTabs .csx-tab[data-tab="hold"]')
    pg.wait_for_timeout(350)
    holdinfo = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { nick: q('.csx-nick').innerText, badge: q('.csx-badge').innerText, hold: q('.csx-holdbar') ? q('.csx-holdbar').innerText.replace(/\\n/g, ' | ') : '',
               prog: q('#dRProg').innerText.replace(/\\n/g, ' '), dis: Array.from(document.querySelectorAll('.csx-pa')).map(e => e.disabled),
               bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()),
               cardCls: q('.csx-card').className };
    }""")
    ok('보류 탭 첫 카드 = 보류가 가장 오래된 Sunisa Jh (기존 보류) · 배지 ⏸️ 보류중 · 사유/메모/시각',
       holdinfo['nick'] == 'Sunisa Jh' and holdinfo['badge'] == '⏸️ 보류중' and
       '손님 답장 대기' in holdinfo['hold'] and '오늘 오후 3시에 다시 확인' in holdinfo['hold'] and '12/21 18:58 보류' in holdinfo['hold'] and
       'hold' in holdinfo['cardCls'], holdinfo)
    ok('보류 탭 진행 줄 = 1 / 2명 · 보류 2건', '1 / 2명' in holdinfo['prog'] and '보류 2건' in holdinfo['prog'], holdinfo['prog'])
    ok('보류 카드 버튼 = ↩️ 대기로 · ✅ 확인 완료', holdinfo['bar'] == ['↩️ 대기로', '✅ 확인 완료'], holdinfo['bar'])
    shot(pg, 'v27_local_owner_cs_hold_390.png')
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(300)
    ok('보류 탭 ▶ 다음 = 방금 보류한 Tanyalut Toei', pg.inner_text('.csx-nick') == 'Tanyalut Toei', pg.inner_text('.csx-nick'))
    ok('방금 보류 카드 — 사유 사장님 확인 후 · 메모 표시', '사장님 확인 후' in inner(pg, '.csx-holdbar') and '오늘 오후 3시에 다시 확인' in inner(pg, '.csx-holdbar'), inner(pg, '.csx-holdbar'))
    # ↩️ 대기로 (보류에서)
    pg.click('#csxBackBtn')
    pg.wait_for_timeout(400)
    hrec2 = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_a') || '{}')")
    ok('↩️ 대기로 — csHold:false · csHoldAt:null · csHoldReason:"" · cs:todo',
       hrec2.get('csHold') is False and hrec2.get('csHoldAt') is None and hrec2.get('csHoldReason') == '' and hrec2.get('cs') == 'todo', hrec2)
    ok('↩️ 대기로 → 답장 대기 탭 · 그 손님 자리(1 / 4명)로 돌아옴',
       pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'wait' and
       pg.inner_text('.csx-nick') == 'Tanyalut Toei' and '1 / 4명' in inner(pg, '#dRProg'),
       inner(pg, '#dRProg') + ' ' + pg.inner_text('.csx-nick'))
    ok('알림 띠 — ↩️ Tanyalut Toei님을 답장 대기로 되돌렸어요', '답장 대기로 되돌렸어요' in inner(pg, '#dRNotice'), inner(pg, '#dRNotice'))

    # ✅ 확인 완료 (답장 대기에서)
    pg.click('#csxDoneBtn')
    pg.wait_for_timeout(400)
    drec = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_a') || '{}')")
    ok('✅ 확인 완료 — cs:done · csDoneAt 기록', drec.get('cs') == 'done' and bool(drec.get('csDoneAt')), drec)
    ok('확인 완료 뒤 다음 손님(Urai Kh) · 띠 문구',
       pg.inner_text('.csx-nick') == 'Urai Kh' and '확인 완료 · 다음 손님으로 넘어왔어요' in inner(pg, '#dRNotice'),
       pg.inner_text('.csx-nick') + ' / ' + inner(pg, '#dRNotice'))
    pg.click('#dRTabs .csx-tab[data-tab="done"]')
    pg.wait_for_timeout(350)
    dtab = pg.evaluate("""() => ({ n: document.querySelector('.csx-nick').innerText, badge: document.querySelector('.csx-badge').innerText,
      bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()),
      barW: Math.round(document.querySelector('#dRBar .csx-sbtn').getBoundingClientRect().width),
      prog: document.querySelector('#dRProg').innerText.replace(/\\n/g, ' ') })""")
    ok('확인완료 탭 — 방금 확인한 Tanyalut Toei · ✅ 확인 완료 · 버튼 ↩️ 대기로 하나(꽉 참)',
       dtab['n'] == 'Tanyalut Toei' and dtab['badge'] == '✅ 확인 완료' and dtab['bar'] == ['↩️ 대기로'] and dtab['barW'] > 300 and '확인 완료 2건' in dtab['prog'], dtab)
    shot(pg, 'v27_local_owner_cs_done_390.png')
    pg.click('#csxBackBtn')
    pg.wait_for_timeout(400)
    drec2 = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_a') || '{}')")
    ok('확인완료에서 ↩️ 대기로 — cs:todo · csDoneAt:null · 답장 대기 탭 그 자리로',
       drec2.get('cs') == 'todo' and drec2.get('csDoneAt') is None and
       pg.evaluate("document.querySelector('#dRTabs .csx-tab.on').getAttribute('data-tab')") == 'wait' and
       pg.inner_text('.csx-nick') == 'Tanyalut Toei', drec2)
    # Item CS (items 문서) ✅ 확인 완료 → items 문서에 저장되는지
    for _ in range(3):
        pg.click('#dRProg .csx-pa[data-act="csx-next"]')
        pg.wait_for_timeout(200)
    ok('Item CS 차례', pg.inner_text('.csx-nick') == 'Item CS', pg.inner_text('.csx-nick'))
    pg.click('#csxDoneBtn')
    pg.wait_for_timeout(400)
    irec = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_item_it_cs') || '{}')")
    ok('기존 items 문서(csNeed) — cs:done 저장 · 무손실(approved·ownerAt 유지)',
       irec.get('cs') == 'done' and bool(irec.get('csDoneAt')) and irec.get('approved') is True and bool(irec.get('ownerAt')), irec)

    # ── E) 반송·교환 탭 (기존 보드 그대로)
    print('\n[E] 반송·교환 탭 — 기존 보드 그대로')
    pg.click('#dRTabs .csx-tab[data-tab="ret"]')
    pg.wait_for_timeout(350)
    ret = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { progHidden: q('#dRProg').hidden, bar: q('#dRBar').innerText.trim(),
        keep: q('#dRKeep') ? q('#dRKeep').innerText : '', counts: q('#dRCounts') ? q('#dRCounts').innerText.replace(/\\n/g, ' ') : '',
        filters: Array.from(document.querySelectorAll('#dRFilters .r-ft .fl')).map(e => e.innerText),
        reg: q('#dRRegBox') ? q('#dRRegBox .r-reg-h').innerText.replace(/\\n/g, ' ') : '',
        cards: Array.from(document.querySelectorAll('#dRList .r-card')).map(e => ({ name: e.querySelector('.r-name').innerText, steps: e.querySelectorAll('.r-steps button').length, claim: !!e.querySelector('.r-claim'), done: !!e.querySelector('.r-done') })),
        scrollH: q('#dRStage').scrollHeight, clientH: q('#dRStage').clientHeight };
    }""")
    ok('반송·교환 탭 — 진행줄·하단 버튼 감춤', ret['progHidden'] is True and ret['bar'] == '', ret['bar'])
    ok('유형 필터 4개 (반송·교환·오배송·수거·배송확인)', ret['filters'] == ['반송', '교환', '오배송', '수거·배송확인'], ret['filters'])
    ok('반송 카드 2개 — 단계 막대 · 💰 택배사 클레임 · ✅ 해결됨', len(ret['cards']) == 2 and all(c['steps'] >= 3 and c['claim'] and c['done'] for c in ret['cards']), ret['cards'])
    ok('＋ 새로 등록 · 사진 · 메모 있음', '새로 등록' in ret['reg'], ret['reg'])
    ok('반송 보드 스크롤 가능', ret['scrollH'] >= ret['clientH'], (ret['scrollH'], ret['clientH']))
    shot(pg, 'v27_local_owner_cs_ret_390.png')
    pg.click('#dRFilters .r-ft[data-filt="wrong"]')
    pg.wait_for_timeout(250)
    ok('유형 필터=오배송 → 카드 1개(Jed)', pg.evaluate("document.querySelectorAll('#dRList .r-card').length") == 1 and pg.inner_text('#dRList .r-name') == 'Jed')
    pg.click('#dRRegBox .r-reg-h')
    pg.wait_for_timeout(250)
    pg.fill('#dRFb', '테스트손님')
    pg.fill('#dRMemo', '박스 3 · 기사님 안 오심')
    pg.click('#dRFilters .r-ft[data-filt="wrong"]')
    pg.wait_for_timeout(250)
    ok('빠른 등록 펼침 유지 · 적던 이름/메모 유지 (다시 그려도 안 날아감)',
       pg.evaluate("document.querySelector('#dRRegBox').classList.contains('open')") and pg.input_value('#dRFb') == '테스트손님' and pg.input_value('#dRMemo') == '박스 3 · 기사님 안 오심')
    pg.click('#dRRegBox .r-add')
    pg.wait_for_timeout(400)
    newr = pg.evaluate("""() => { const ids = JSON.parse(localStorage.getItem('fbcs_cs_ids') || '[]');
      const id = ids[ids.length - 1]; return { id: id, rec: JSON.parse(localStorage.getItem('fbcs_cs_' + id) || '{}') }; }""")
    ok('＋ 등록 → fbcs_cs_* 새 문서 rkind:wrong · 페북 이름 · 메모',
       newr['rec'].get('rkind') == 'wrong' and newr['rec'].get('fb') == '테스트손님' and newr['rec'].get('issue') == '박스 3 · 기사님 안 오심', newr)
    if not pg.evaluate("document.querySelector('#dRFilters .r-ft[data-filt=wrong]').classList.contains('on')"):
        pg.click('#dRFilters .r-ft[data-filt="wrong"]')
        pg.wait_for_timeout(250)
    ok('＋ 등록 후 카드 2개 (wrong 필터)', pg.evaluate("document.querySelectorAll('#dRList .r-card').length") == 2, pg.evaluate("document.querySelectorAll('#dRList .r-card').length"))
    pg.locator('#dRList .r-card .r-done').first.click()
    pg.wait_for_timeout(400)
    ok('✅ 해결됨 → 목록에서 내려가고 해결됨 상자에 1건',
       pg.evaluate("document.querySelectorAll('#dRList .r-card').length") == 1 and '해결됨 1건' in inner(pg, '#dRList .r-dbox'), inner(pg, '#dRList .r-dbox'))
    pg.click('#dRList .r-dh')
    pg.wait_for_timeout(250)
    pg.locator('#dRList .r-dlist .r-undo').first.click()
    pg.wait_for_timeout(400)
    ok('해결됨 ↩️ 되돌리기 → 다시 목록으로', pg.evaluate("document.querySelectorAll('#dRList .r-card').length") == 2)
    # 해결법 줄
    pg.click('#dRHelp .r-help-h')
    pg.wait_for_timeout(300)
    ok('📖 해결법 펼침 — 4항목', pg.evaluate("document.querySelectorAll('#dRHelp.open .r-hi').length") == 4 and pg.evaluate("document.querySelector('#dRHelp').classList.contains('open')"))
    shot(pg, 'v27_local_owner_cs_help_390.png')
    pg.click('#dRHelp .r-help-h')
    pg.wait_for_timeout(200)
    pg.click('#dRTabs .csx-tab[data-tab="wait"]')
    pg.wait_for_timeout(300)

    # ── F) 페북 열기 · 복사 토스트 · Esc/배경 닫기
    print('\n[F] 페북 채팅 열기 · 추천 답장 복사 · 닫기')
    pg.click('.csx-qbtn.fb')
    pg.wait_for_timeout(700)
    ok('💬 페북 채팅 열기 → 토스트(대화방 번호 없으면 페이지 인박스)', ('페북 채팅' in inner(pg, '.toast') or '페이지 인박스' in inner(pg, '.toast')), (len(pages), inner(pg, '.toast')))
    for x in pages:
        try:
            x.close()
        except Exception:
            pass
    pages.clear()
    pg.click('.csx-qbtn.cp')
    pg.wait_for_timeout(350)
    ok('📋 추천 답장 복사 → 토스트', '복사' in inner(pg, '.toast'), inner(pg, '.toast'))
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(250)
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(250)
    ok('Esc → 보류 시트만 닫힘', pg.evaluate("!document.querySelector('#dRHs .csx-hs, #dRHs:not([hidden]) .csx-hs') && !!document.querySelector('#dRScrim .csx')"))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    ok('✕ → CS 보드 닫힘', pg.evaluate("!document.querySelector('#dRScrim')") and 'on' not in (pg.get_attribute('#ddRole .d-tile[data-board="cs"]', 'class') or 'on'))
    open_cs(pg)
    pg.click('#dRScrim', position={'x': 4, 'y': 4})
    pg.wait_for_timeout(300)
    ok('어두운 배경 탭 → 닫힘', pg.evaluate("!document.querySelector('#dRScrim')"))
    errs_before = len(ERRS)

    # ── G) 한·태·영
    print('\n[G] 한·태·영 — 사전 100% · 문구 실제 전환')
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
      ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => {
        if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) bad.push(l + ':' + k);
      }));
      return bad;
    }""")
    ok('태국어·영어 사전 문구에 한국어 0', not hang, hang[:8])
    # 태국어
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(800)
    open_cs(pg)
    th = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { tabs: Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' ')),
        title: q('.csx-title').innerText, sub: q('#dRSub').innerText, prog: q('#dRProg').innerText.replace(/\\n/g, ' '),
        badge: q('.csx-badge').innerText, cslab: q('.csx-cslab').innerText, quick: Array.from(document.querySelectorAll('.csx-qbtn')).map(e => e.innerText.trim()),
        caplab: q('.csx-caphead .l').innerText, zoom: q('.csx-caphead .r') ? q('.csx-caphead .r').innerText : '',
        capfade: q('.csx-capfade').innerText.replace(/\\n/g, ' | '),
        bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()),
        help: q('.csx .r-help-h').innerText.trim()
      };
    }""")
    print('     th:', th)
    ok('태국어 탭 = รอตอบ 3 · พักไว้ 1 · ตีกลับ·เปลี่ยน 3 · ตรวจแล้ว 2',
       th['tabs'] == ['รอตอบ 3', 'พักไว้ 1', 'ตีกลับ·เปลี่ยน 3', 'ตรวจแล้ว 2'], th['tabs'])
    ok('태국어 카드 문구 — ตรวจ CS · เรื่อง CS · ปุ่ม พักไว้/ตรวจแล้ว · ป้ายแชท',
       th['title'] == '💬 ตรวจ CS' and th['cslab'] == '💬 เรื่อง CS' and th['quick'] == ['💬 เปิดแชท Facebook', '📋 คัดลอกข้อความตอบ'] and
       th['bar'] == ['⏸️ พักไว้', '✅ ตรวจแล้ว'] and 'ภาพแชท Messenger' in th['caplab'] and 'แตะเพื่อดูเต็มจอ' in th['capfade'], th)
    th_ui = ' '.join([th['title'], th['sub'], th['prog'], th['badge'], th['cslab'], th['caplab'], th['capfade'], th['help']] +
                     th['quick'] + th['bar'] + th['tabs'])
    ok('태국어 화면 UI 에 한국어 0', not any('\uac00' <= ch <= '\ud7a3' for ch in th_ui), [ch for ch in th_ui if '\uac00' <= ch <= '\ud7a3'][:10])
    ok('태국어 화면 — CS 데이터(한국어 요약)는 그대로 (데이터)', th['sub'] != '')
    shot(pg, 'v27_local_owner_cs_th_390.png')
    # 태국어 보류 시트
    pg.click('#dRProg .csx-pa[data-act="csx-next"]')
    pg.wait_for_timeout(250)
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(300)
    thh = pg.evaluate("""() => ({ chips: Array.from(document.querySelectorAll('.csx-hs-chip')).map(e => e.innerText),
      t: document.querySelector('#csxHsTitle').innerText, btns: Array.from(document.querySelectorAll('.csx-hs-btns .csx-sbtn')).map(e => e.innerText) })""")
    ok('태국어 보류 시트 — 이유 4개 · พักไว้ · ยกเลิก',
       thh['chips'] == ['รอลูกค้าตอบ', 'รอเจ้าของตรวจ', 'รอตรวจการโอน', 'พรุ่งนี้ค่อยดู'] and thh['btns'] == ['ยกเลิก', '⏸️ พักไว้'], thh)
    ok('태국어 보류 시트에 한국어 0', not any('\uac00' <= ch <= '\ud7a3' for ch in ' '.join(thh['chips'] + thh['btns'] + [thh['t']])), thh)
    shot(pg, 'v27_local_owner_cs_th_holdsheet_390.png')
    pg.click('#dRHs .csx-hs-cancel')
    pg.wait_for_timeout(200)
    # 영어
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-seg b[data-l="en"]')
    pg.wait_for_timeout(800)
    open_cs(pg)
    pg.click('#dRProg .csx-pa[data-act="csx-prev"]')
    pg.wait_for_timeout(300)
    en = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { tabs: Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' ')),
        title: q('.csx-title').innerText, sub: q('#dRSub').innerText, prog: q('#dRProg').innerText.replace(/\\n/g, ' '),
        badge: q('.csx-badge').innerText, cslab: q('.csx-cslab').innerText, quick: Array.from(document.querySelectorAll('.csx-qbtn')).map(e => e.innerText.trim()),
        capfade: q('.csx-capfade') ? q('.csx-capfade').innerText.replace(/\\n/g, ' | ') : '',
        caplab: q('.csx-caphead .l').innerText,
        bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()), help: q('.csx .r-help-h').innerText.trim() };
    }""")
    print('     en:', en)
    ok('영어 탭 = Waiting 3 · On hold 1 · Return·Change 3 · Done 2',
       en['tabs'] == ['Waiting 3', 'On hold 1', 'Return·Change 3', 'Done 2'], en['tabs'])
    ok('영어 카드 문구 — CS check · CS summary · 버튼 Hold/Mark done',
       en['title'] == '💬 CS check' and en['cslab'] == '💬 CS summary' and en['quick'] == ['💬 Open Facebook chat', '📋 Copy suggested reply'] and
       en['bar'][0] == '⏸️ Hold' and en['bar'][1] == '✅ Mark done' and 'Tap to view full size' in en['capfade'] and 'chat capture' in en['caplab'], en)
    en_ui = ' '.join([en['title'], en['sub'], en['prog'], en['badge'], en['cslab'], en['caplab'], en['capfade'], en['help']] +
                     en['quick'] + en['bar'] + en['tabs'])
    ok('영어 화면 UI 에 한국어 0', not any('\uac00' <= ch <= '\ud7a3' for ch in en_ui), [ch for ch in en_ui if '\uac00' <= ch <= '\ud7a3'][:10])
    shot(pg, 'v27_local_owner_cs_en_390.png')
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(200)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(600)
    ok('390px 콘솔/페이지 오류 0', len(ERRS) == errs_before, ERRS[:4])
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # H) 320px 좁은 폰
    # ══════════════════════════════════════════════════════════════
    print('\n[H] 320px — 좁은 폰 (카드 · 보류 시트 · 확대 · 태국어)')
    ctx = mkctx(br, 320, 844)
    pg = ctx.new_page()
    attach_err(pg, 'owner320')
    unlock(pg, '3535')
    open_cs(pg)
    s320 = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const r = s => { const e = q(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; };
      return { sheet: r('.csx'), card: r('.csx-card'), cap: r('.csx-capframe'), nickFs: getComputedStyle(q('.csx-nick')).fontSize,
        holdB: r('#csxHoldBtn'), doneB: r('#csxDoneBtn'), tabs: r('#dRTabs') };
    }""")
    print('     320:', s320)
    sh = over_x(pg)
    ok('320px 가로 넘침 0', not sh['bad'] and sh['sw'] <= sh['w'] + 1, sh)
    clip = clipped(pg, ['#dRTabs .csx-tab span', '#dRSub', '#dRProg .csx-ptxt', '.csx-nick', '.csx-chip', '.csx-qbtn .t',
                        '#dRBar .csx-sbtn', '.csx-capfade span'])
    ok('320px 잘림 0', not clip, clip)
    ok('320px 캡처 높이 120 이상', s320['cap'] and s320['cap'][1] >= 120, s320['cap'])
    shot(pg, 'v27_local_owner_cs_320.png')
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(300)
    sh = over_x(pg)
    ok('320px 보류 시트 넘침 0', not sh['bad'], sh)
    clip = clipped(pg, ['.csx-hs-chip', '.csx-hs-tt', '.csx-hs-in', '.csx-hs-btns .csx-sbtn'])
    ok('320px 보류 시트 잘림 0', not clip, clip)
    shot(pg, 'v27_local_owner_cs_holdsheet_320.png')
    pg.click('#dRHs .csx-hs-cancel')
    pg.wait_for_timeout(200)
    pg.click('.csx-capframe')
    pg.wait_for_timeout(300)
    sh = over_x(pg)
    ok('320px 확대 넘침 0 · 이미지 폭 320', not sh['bad'] and pg.evaluate("Math.round(document.querySelector('#dRCsZoom .csx-zm-body img').getBoundingClientRect().width)") >= 315, sh)
    shot(pg, 'v27_local_owner_cs_zoom_320.png')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    open_cs(pg)
    sh = over_x(pg)
    ok('320px 태국어 넘침 0', not sh['bad'], sh)
    shot(pg, 'v27_local_owner_cs_th_320.png')
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(200)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(400)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # I) 직원 1515 — 같은 보드 · 이 기기 저장
    # ══════════════════════════════════════════════════════════════
    print('\n[I] 직원 1515 — 같은 큰 보드 · 보류/확인 저장')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    attach_err(pg, 'staff390')
    unlock(pg, '1515')
    tiles = pg.evaluate("Array.from(document.querySelectorAll('#ddRole #dStaffTabs .p30-tab')).map(e => e.innerText.replace(/\\n/g, ' ').trim())")
    ok('직원 v30 탭 CS 숫자 7 (보류 포함) · 중요 2', 'CS 7' in tiles[1] and '● 2' in tiles[1], tiles)
    open_cs(pg)
    ok('직원도 같은 큰 보드 · 4탭', pg.evaluate("document.querySelectorAll('#dRTabs .csx-tab').length") == 4 and pg.inner_text('.csx-nick') == 'Tanyalut Toei')
    pg.click('#csxHoldBtn')
    pg.wait_for_timeout(250)
    pg.fill('#dRHsMemo', '직원 메모')
    pg.click('.csx-hs-ok')
    pg.wait_for_timeout(400)
    hrec = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_a') || '{}')")
    ok('직원 ⏸️ 보류 저장 (기본 사유 · 메모)', hrec.get('csHold') is True and hrec.get('csHoldReason') == '손님 답장 대기' and hrec.get('csHoldNote') == '직원 메모', hrec)
    ok('보류 뒤 다음 손님 Urai Kh', pg.inner_text('.csx-nick') == 'Urai Kh', pg.inner_text('.csx-nick'))
    pg.click('#csxDoneBtn')
    pg.wait_for_timeout(400)
    ok('직원 ✅ 확인 완료', pg.evaluate("JSON.parse(localStorage.getItem('fbcs_cs_cs_b') || '{}').cs") == 'done')
    shot(pg, 'v27_local_staff_cs_390.png')
    ctx.close()

    br.close()

httpd.shutdown()

print('\n════════════════════════════════════════')
print('PASS %d · FAIL %d · ERRS %d' % (len(PASS), len(FAIL), len(ERRS)))
if FAIL:
    print('FAIL:')
    for f in FAIL:
        print('  -', f)
if ERRS:
    print('ERRS:', ERRS[:10])
sys.exit(1 if (FAIL or ERRS) else 0)
