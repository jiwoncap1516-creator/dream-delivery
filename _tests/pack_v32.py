#!/usr/bin/env python3
"""🚀 드림택배 v32 — 📦 아침 포장 🖨️ A4 출력 · 공유 + ✍️ 택배 입력 아래 바(오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기) + AI 킵요청(keep) 로컬 점검

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`, `shops/dream-sales/**`)는 읽지도 쓰지도 않는다.
· `window.DDCloud.readShopColl` 만 가짜 문서(드림 정산 sales/keep/kv)로 바꿔 끼운다.
· 확인 항목
  A. 직원 1515 첫 화면 = 📦 아침 포장 · 아래 바 = 🖨️ A4 출력 · 공유 1개만 (전체 너비)
     · 45명 보드 (3묶음) · AI keep:true 는 주소가 있어도 킵요청 (Artitaya 사례)
  B. 🖨️ A4 출력 · 공유 열림/닫힘 토글 · 묶음 1/3 (15명씩) · 제목/요약/열/합계/버튼 승인 시안 그대로
  C. 📥 PNG 저장·공유 = 실제 PNG (1240×1754 · 3장) · 🖨️ 인쇄 (PC) = window.print() + #dA4PrintArea 3장
  D. 💬 CS · 🚚 발송 요청 중간 탭 = 아래 바 숨김 · ✍️ 택배 입력 = ✅ 오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기
     · 🤖 AI 엑셀 만들기 = 기존 CJ 송장 엑셀(.xlsx) 그대로 · `CJ 송장 엑셀` 문구 화면 0
  E. 사장님 3535 — 📦 아침 포장 탭에서도 🖨️ A4 출력 · 공유 · 🏢 실제 작업 아래 바 100% 그대로 (엑셀파일생성+공유 · 오늘 마감)
  F. 390px · 320px 가로 넘침 0 · 한/태/영 사전 키 동일 · 태국어·영어 화면 한국어 0 · 콘솔/페이지 오류 0
  G. 새로고침해도 A4 미리보기 열림 유지 · 빈 목록 → 안내 문구
"""
import datetime
import http.server
import json
import os
import socketserver
import struct
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8842
os.makedirs(SHOTS, exist_ok=True)
URL = 'http://127.0.0.1:%d/' % PORT

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com')

KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
YEST = (NOW - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
OLD = (NOW - datetime.timedelta(days=2)).strftime('%Y-%m-%d')

N = 45          # 고객 45명 → 15명씩 3묶음
PAGE = 15


def sale(sid, date, no, fb, tt, amount, paid='unpaid', extra=None):
    rec = {'id': sid, 'seller': 's1', 'paid': paid, 'no': no, 'tt': tt, 'fb': fb, 'amount': amount, 'date': date}
    if extra:
        rec.update(extra)
    return {'_id': sid, 'date': date, 'no': no, 'seller': 's1', 'd': json.dumps(rec, ensure_ascii=False)}


def cust(i):
    return 'Cust%02d' % i, 'CustTT%02d' % i


def build_fake():
    sales, ai, hold = [], {}, {}
    for i in range(1, N + 1):
        fb, tt = cust(i)
        amts = [9000, 8000] if i % 2 == 1 else [13000]
        for j, a in enumerate(amts):
            sales.append(sale('s_%03d_%d' % (i, j), YEST, str(i * 2 - 1 + j), fb, tt, a))
        k = 'fb:' + fb.lower()
        if i in (2, 8):
            ai[k] = {'tag': 'paid', 'delivery': True, 'cs': False, 'note': 'test'}
        elif i == 3:
            # 🐞 v32 수정: AI keep:true — 드림택배에 주소가 있어도 발송이 아니라 킵요청 (Artitaya 사례)
            ai[k] = {'tag': 'paid', 'delivery': False, 'keep': True, 'cs': False, 'note': 'ฝากถุง(킵) 이력'}
        elif i == 5:
            ai[k] = {'tag': 'paid', 'delivery': False, 'keep': True, 'cs': False, 'note': 'test'}
        elif i == 10:
            ai[k] = {'tag': 'paid', 'delivery': False, 'cs': False, 'note': 'test'}
        else:
            ai[k] = {'tag': 'check', 'delivery': False, 'cs': False, 'note': 'test'}
    hold['fb:cust04'] = {'at': '2026-12-22T10:00:00Z'}
    kv = [
        {'k': 'sb_daylog_index', 'v': json.dumps([OLD])},
        {'k': 'sb_cls_index', 'v': json.dumps([])},
        {'k': 'sb_ai_tags', 'v': json.dumps(ai, ensure_ascii=False)},
        {'k': 'sb_hold_by_fb', 'v': json.dumps(hold, ensure_ascii=False)},
    ]
    return {'sales': sales, 'keep': [], 'kv': kv}


def expected():
    rows = []
    for i in range(1, N + 1):
        fb, tt = cust(i)
        amts = [9000, 8000] if i % 2 == 1 else [13000]
        s = sum(amts)
        fee = 0 if s >= 100000 else 5000
        rows.append({
            'i': i, 'fb': fb,
            'no': ' · '.join(str(i * 2 - 1 + j) for j in range(len(amts))),
            'items': len(amts), 'sum': s, 'total': s + fee,
            'ship': i in (2, 8), 'paid': i in (2, 3, 5, 8, 10),
        })
    return rows


EXP = expected()
EXP_SHIP = sum(1 for r in EXP if r['ship'])
EXP_KEEP = N - EXP_SHIP
EXP_UNPAID = sum(1 for r in EXP if not r['paid'])
EXP_ITEMS = sum(r['items'] for r in EXP)
EXP_TOTAL = sum(r['total'] for r in EXP)
EXP_PAGE1 = sum(r['total'] for r in EXP[:PAGE])
EXP_SUM = '고객 %d명 · 상품 %d건 · 📦 발송 %d · 📦 킵요청 %d · ⚠️ 입금확인필요 %d · 합계 %s원' % (
    N, EXP_ITEMS, EXP_SHIP, EXP_KEEP, EXP_UNPAID, format(EXP_TOTAL, ','))
FAKE = build_fake()

# 드림택배 쪽 기존 자료 — Cust03 에 주소를 넣어 둔다 (AI keep:true 가 이겨야 함)
SEED = r"""() => {
  try { localStorage.clear(); } catch (e) {}
  const items = [
    { id: 'it_cust03', fb: 'Cust03', name: 'Cust03', phone: '010-1111-3333', zip: '10003',
      address: '서울시 어딘가 3', msg: '', raw: '', approved: true, ownerAt: '2026-12-17T09:10:00+09:00', hold: false, csNeed: false,
      cs: 'todo', addedAt: '2026-12-22T10:00:00+09:00' }
  ];
  items.forEach(c => localStorage.setItem('fbcs_item_' + c.id, JSON.stringify(c)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(c => c.id)));
  localStorage.setItem('fbcs_hidden', JSON.stringify([]));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify([]));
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

PASS, FAIL, ERRS, DLS = [], [], [], []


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


def unlock(pg, pin='1515', seed=True, fake=None, mode='ok'):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    if seed:
        pg.evaluate(SEED)
    data = FAKE if fake is None else fake
    pg.evaluate("""(arg) => {
      window.__p30calls = 0;
      window.DDCloud.readShopColl = function (shop, coll) {
        window.__p30calls++;
        if (arg.mode === 'err') return Promise.resolve(null);
        if (arg.mode === 'empty') return Promise.resolve([]);
        return Promise.resolve(arg.data[coll] || []);
      };
    }""", {'data': data, 'mode': mode})
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(1400)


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


def bar_state(pg):
    return pg.evaluate("""() => ({
      bars: document.querySelectorAll('#ddRole .d-bar').length,
      btns: Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(b => b.innerText.replace(/\\n/g, ' ').trim()),
      exp: (document.querySelector('#ddRole .d-bar [data-act="a4open"]') || {}).getAttribute ? document.querySelector('#ddRole .d-bar [data-act="a4open"]').getAttribute('aria-expanded') : null,
      roleTxt: (document.getElementById('dRoleTxt') || {}).innerText || '',
      roleBtn: (document.getElementById('dRoleBtn') || {}).innerText || '',
      role: document.documentElement.getAttribute('data-dd-role') || ''
    })""")


def a4_state(pg):
    return pg.evaluate("""() => {
      const sc = document.getElementById('dA4Scrim');
      if (!sc) return { open: false };
      const box = sel => { const e = sc.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect();
        return { top: Math.round(b.top), bottom: Math.round(b.bottom), left: Math.round(b.left), right: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
      const txt = el => el ? el.textContent.replace(/\\s+/g, ' ').trim() : null;
      const figs = Array.from(sc.querySelectorAll('.a4-fig'));
      const rowsOf = fig => Array.from(fig.querySelectorAll('tbody tr')).map(tr => Array.from(tr.children).map(td => td.textContent.trim()));
      return {
        open: true,
        modal: box('.a4-modal'), body: box('.a4-body'), acts: box('.a4-acts'),
        tabs: (() => { const t = document.getElementById(document.documentElement.getAttribute('data-dd-role') === 'owner' ? 'dModes' : 'dStaffTabs'); const b = t.getBoundingClientRect(); return { bottom: Math.round(b.bottom) }; })(),
        bar: (() => { const b = document.querySelector('#ddRole .d-bar').getBoundingClientRect(); return { top: Math.round(b.top), bottom: Math.round(b.bottom) }; })(),
        nFigs: figs.length,
        figs: figs.map(f => ({
          cap: txt(f.querySelector('.a4-cap-t')), pill: txt(f.querySelector('.a4-dl')),
          dl: (f.querySelector('.a4-dl') || {}).getAttribute ? f.querySelector('.a4-dl').getAttribute('download') : '',
          hrefPng: String((f.querySelector('.a4-dl') || {}).href || '').length > 8,
          title: txt(f.querySelector('.a4sh-title')), meta: txt(f.querySelector('.a4sh-meta')),
          sum: txt(f.querySelector('.a4sh-sum')),
          heads: Array.from(f.querySelectorAll('thead th')).map(th => th.textContent.trim()),
          rows: rowsOf(f),
          foot: txt(f.querySelector('.a4-tot')), footAll: txt(f.querySelector('.a4-tot .s')),
          brand: txt(f.querySelector('.a4sh-foot'))
        })),
        btns: Array.from(sc.querySelectorAll('.a4-acts button')).map(b => b.innerText.trim()),
        scroll: (() => { const b = sc.querySelector('.a4-body'); return { sh: b.scrollHeight, ch: b.clientHeight }; })()
      };
    }""")


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    w, h = struct.unpack('>II', head[16:24])
    return w, h


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════════ 390px · 직원 1515 ══════════════
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, '390')
        unlock(pg, '1515')

        print('\n[A] 직원 1515 첫 화면 — 📦 아침 포장 · 아래 바 = 🖨️ A4 출력 · 공유 1개')
        tabs = pg.evaluate("Array.from(document.querySelectorAll('#dStaffTabs .p30-tab')).map(e => e.innerText.replace(/\\n/g, ' ').trim())")
        ok('탭 4개 — 아침 포장(활성) · CS · 발송 요청 · 택배 입력',
           len(tabs) == 4 and '아침 포장' in tabs[0] and 'CS' in tabs[1] and '발송 요청' in tabs[2] and '택배 입력' in tabs[3], tabs)
        ok('첫 탭 활성 = 아침 포장', pg.evaluate("document.querySelector('#dStaffTabs .p30-tab.on').getAttribute('data-board')") == 'pack')
        b0 = bar_state(pg)
        print('   bar:', b0['btns'])
        ok('아래 바 = 🖨️ A4 출력 · 공유 1개만 (전체 너비 · 열림 상태 아님)', b0['btns'] == ['🖨️ A4 출력 · 공유'] and b0['exp'] == 'false' and b0['bars'] == 1, b0)
        full = pg.evaluate("""() => { const bar = document.querySelector('#ddRole .d-bar'); const b = bar.querySelector('button').getBoundingClientRect();
             const cs = getComputedStyle(bar); return { bw: Math.round(b.width), inner: Math.round(bar.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)) }; }""")
        ok('A4 버튼이 아래 바 전체 너비', full['bw'] >= full['inner'] - 2, full)
        n_cards = pg.evaluate("document.querySelectorAll('#dStaffPack .p30-card').length")
        summ = pg.inner_text('#dStaffPack .p30-sum')
        print('   sum:', summ, '| cards:', n_cards)
        ok('보드 카드 %d장 · 요약 `아침 포장 45명 · 상품 %d개 · 총 %s원`' % (N, EXP_ITEMS, format(EXP_TOTAL, ',')),
           n_cards == N and summ == '아침 포장 %d명 · 상품 %d개 · 총 %s원' % (N, EXP_ITEMS, format(EXP_TOTAL, ',')), summ)
        vis_txt = pg.evaluate("document.querySelector('#ddRole').innerText")
        ok('직원 화면에 `CJ 송장 엑셀` 문구 0 · `AI 엑셀 만들기` 문구 0 (택배 입력 탭에서만)', 'CJ 송장 엑셀' not in vis_txt and 'AI 엑셀 만들기' not in vis_txt, '')

        # 🐞 v32 keep 수정 — Cust03 (주소 있음 + ai.keep:true) → 킵요청 · Cust02 → 발송
        c3 = pg.evaluate("""() => { const c = document.querySelector('#dStaffPack .p30-card[data-key="fb:cust03"]');
          return c ? { mode: c.getAttribute('data-mode'), wm: c.querySelector('.p30-wm span').innerText, ship: c.querySelector('.p30-chk.ship').classList.contains('on'), state: c.querySelector('.p30-state').innerText } : null; }""")
        print('   Cust03:', c3)
        ok('AI keep:true (Cust03 · 주소 있음) → 워터마크 `킵요청` · 발송요청 체크 OFF (ship=false)', c3 and c3['ship'] is False and c3['mode'] == 'keep' and c3['wm'] == '킵요청' and '발송요청' not in c3['state'], c3)
        c2 = pg.evaluate("""() => { const c = document.querySelector('#dStaffPack .p30-card[data-key="fb:cust02"]');
          return c ? { mode: c.getAttribute('data-mode'), wm: c.querySelector('.p30-wm span').innerText, ship: c.querySelector('.p30-chk.ship').classList.contains('on') } : null; }""")
        ok('ai.delivery:true (Cust02) → 발송', c2 and c2['ship'] is True and c2['mode'] == 'ship' and c2['wm'] == '발송', c2)
        c5 = pg.evaluate("""() => { const c = document.querySelector('#dStaffPack .p30-card[data-key="fb:cust05"]');
          return c ? { mode: c.getAttribute('data-mode'), wm: c.querySelector('.p30-wm span').innerText, ship: c.querySelector('.p30-chk.ship').classList.contains('on') } : null; }""")
        ok('AI keep:true (Cust05) → 킵요청 · 발송요청 OFF', c5 and c5['ship'] is False and c5['mode'] == 'keep' and c5['wm'] == '킵요청', c5)

        # ── B. A4 열기 ──
        print('\n[B] 🖨️ A4 출력 · 공유 → 미리보기 (묶음 1/3 · 15명씩)')
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=10000)
        pg.wait_for_timeout(500)
        a = a4_state(pg)
        print('   figs:', a['nFigs'], '| cap:', a['figs'][0]['cap'], '| title:', a['figs'][0]['title'])
        print('   sum:', a['figs'][0]['sum'])
        print('   foot:', a['figs'][0]['foot'], '|', a['figs'][0]['footAll'])
        ok('아래 바 버튼으로 A4 미리보기 열림 · aria-expanded=true',
           a['open'] and bar_state(pg)['exp'] == 'true', bar_state(pg))
        ok('45명 → 3묶음 (15명씩) · 묶음 1/3 · 2/3 · 3/3',
           a['nFigs'] == 3 and a['figs'][0]['cap'] == '묶음 1/3 · ' + TODAY and a['figs'][1]['cap'] == '묶음 2/3 · ' + TODAY and a['figs'][2]['cap'] == '묶음 3/3 · ' + TODAY, [f['cap'] for f in a['figs']])
        ok('캡션 pill 📥 1/3 · 2/3 · 3/3 + 장미다 PNG 다운로드 링크 (blob:…)',
           [f['pill'] for f in a['figs']] == ['📥 1/3', '📥 2/3', '📥 3/3'] and all(f['hrefPng'] for f in a['figs']) and a['figs'][0]['dl'].endswith('_1of3.png'), [(f['pill'], f['dl']) for f in a['figs']])
        f0 = a['figs'][0]
        ok('제목 = `드림택배 · 아침 포장 목록 · 묶음 1/3`', f0['title'] == '드림택배 · 아침 포장 목록 · 묶음 1/3', f0['title'])
        ok('열 5개 = 고객 · 상품번호 · 합계 · 입금 · 발송/킵요청', f0['heads'] == ['고객', '상품번호', '합계', '입금', '발송/킵요청'], f0['heads'])
        ok('요약 줄 = ' + EXP_SUM, f0['sum'] == EXP_SUM, f0['sum'])
        ok('묶음 1 · 15줄', len(f0['rows']) == 15 and len(a['figs'][1]['rows']) == 15 and len(a['figs'][2]['rows']) == 15, [len(f['rows']) for f in a['figs']])
        r1 = [EXP[0]['fb'], EXP[0]['no'], format(EXP[0]['total'], ','), '미입금', '📦 킵요청']
        okt = [r[0] for r in a['figs'][0]['rows']]
        ok('첫 줄 = ' + ' | '.join(r1), f0['rows'][0] == r1, f0['rows'][0])
        ship_rows = [r[0] for r in f0['rows'] if r[4] == '📦 발송']
        ok('묶음 1 발송 = Cust02 · Cust08 (킵요청 Cust03 은 발송 아님)', ship_rows == ['Cust02', 'Cust08'], ship_rows)
        paid_c3 = [r for r in f0['rows'] if r[0] == 'Cust03'][0][3]
        ok('Cust03 입금 = 입금확인 · 발송/킵요청 = 📦 킵요청', paid_c3 == '입금확인' and [r for r in f0['rows'] if r[0] == 'Cust03'][0][4] == '📦 킵요청', paid_c3)
        ok('합계 줄 = `합계 (15명 · 1/3 묶음)` · `전체 45명 %s원` · `%s원`' % (format(EXP_TOTAL, ','), format(EXP_PAGE1, ',')),
           f0['foot'].index('합계 (15명 · 1/3 묶음)') >= 0 and ('전체 45명 %s원' % format(EXP_TOTAL, ',')) in f0['foot'] and
           ('%s원' % format(EXP_PAGE1, ',')) in f0['foot'], f0['foot'])
        ok('하단 버튼 = 📥 PNG 저장·공유 | 🖨️ 인쇄 (PC)', a['btns'] == ['📥 PNG 저장·공유', '🖨️ 인쇄 (PC)'], a['btns'])
        ok('미리보기는 탭 아래 ~ 아래 바 위 (탭·아래 바 그대로 보임 · 아래 바 누를 수 있음)',
           a['modal']['top'] >= a['tabs']['bottom'] - 2 and a['body']['bottom'] <= a['bar']['top'] + 2, (a['modal'], a['tabs'], a['bar']))
        ov = over_x(pg)
        ok('390px A4 열림 가로 넘침 0', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        pg.screenshot(path=os.path.join(SHOTS, 'v32_local_pack_a4_390.png'))

        # ── C. PNG 저장·공유 · 인쇄 ──
        print('\n[C] 📥 PNG 저장·공유 (실제 PNG 3장) · 🖨️ 인쇄 (PC)')
        got = []
        pg.on('download', lambda d: got.append(d))
        pg.click('#ddRole .a4-acts [data-act="a4save"]')
        pg.wait_for_timeout(2600)
        names = [d.suggested_filename for d in got]
        print('   downloads:', names)
        ok('PNG 저장·공유 → 3장 내려받기 (_1of3 · _2of3 · _3of3 .png)', len(got) == 3 and names[0].endswith('_1of3.png') and names[1].endswith('_2of3.png') and names[2].endswith('_3of3.png'), names)
        if got:
            p1 = os.path.join(SHOTS, 'v32_local_a4_1of3.png')
            got[0].save_as(p1)
            sz = png_size(p1)
            ok('첫 장 = 진짜 PNG 1240×1754 (A4)', sz == (1240, 1754), sz)
            p3 = os.path.join(SHOTS, 'v32_local_a4_3of3.png')
            got[2].save_as(p3)
            ok('셋째 장도 진짜 PNG 1240×1754', png_size(p3) == (1240, 1754), png_size(p3))
        toast_txt = pg.evaluate("(document.getElementById('toast') || {}).innerText || ''")
        ok('저장 토스트 `📥 A4 묶음 3장을 PNG로 저장했어요`', '3장' in toast_txt and 'PNG' in toast_txt, toast_txt)

        pg.evaluate("() => { window.__pr = 0; window.print = function () { window.__pr++; }; }")
        pg.click('#ddRole .a4-acts [data-act="a4print"]')
        pg.wait_for_timeout(200)
        pr = pg.evaluate("({ n: window.__pr, imgs: document.querySelectorAll('#dA4PrintArea img').length, cls: document.body.className })")
        print('   print:', pr)
        ok('🖨️ 인쇄 (PC) → window.print() 1회 · 인쇄 영역에 PNG 3장', pr['n'] == 1 and pr['imgs'] == 3, pr)
        pg.wait_for_timeout(900)
        cls2 = pg.evaluate("document.body.className")
        ok('인쇄 뒤 dd-a4-print 클래스 정리', 'dd-a4-print' not in cls2, cls2)

        # ── A4 닫기 토글 ──
        print('\n[B-2] A4 닫기 토글')
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_timeout(450)
        ok('아래 바 버튼 다시 누르면 A4 미리보기 닫힘 · aria-expanded=false',
           pg.evaluate("!document.getElementById('dA4Scrim')") and bar_state(pg)['exp'] == 'false', bar_state(pg))
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=8000)
        pg.wait_for_timeout(400)
        pg.keyboard.press('Escape')
        pg.wait_for_timeout(400)
        ok('ESC 로도 A4 미리보기 닫힘', pg.evaluate("!document.getElementById('dA4Scrim')"))
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=8000)
        pg.wait_for_timeout(400)
        pg.mouse.click(8, 300)
        pg.wait_for_timeout(400)
        ok('바깥(어두운 바탕) 누르면 A4 미리보기 닫힘', pg.evaluate("!document.getElementById('dA4Scrim')"))

        # ── D. 탭별 아래 바 ──
        print('\n[D] 탭별 아래 바 — 중간 탭 숨김 · ✍️ 택배 입력 2버튼')
        pg.click('#dStaffTabs [data-board="ship"]')
        pg.wait_for_timeout(500)
        bs = bar_state(pg)
        ok('🚚 발송 요청 탭 → 아래 바 숨김', bs['bars'] == 0 and bs['btns'] == [], bs)
        ok('🚚 발송 요청 목록 보임', pg.evaluate("!!document.querySelector('#dStaffLists .d-list.show')"))
        pg.click('#dStaffTabs [data-board="cs"]')
        pg.wait_for_timeout(700)
        csp = pg.evaluate("({ scrim: !!document.getElementById('dRScrim'), bars: document.querySelectorAll('#ddRole .d-bar').length })")
        ok('💬 CS 탭 → 큰 팝업 열림 · 아래 바 숨김', csp['scrim'] and csp['bars'] == 0, csp)
        if csp['scrim']:
            pg.click('#dRScrim [data-act="rclose"]')
            pg.wait_for_timeout(600)
        pg.click('#dStaffTabs [data-board="input"]')
        pg.wait_for_timeout(500)
        bi = bar_state(pg)
        print('   input bar:', bi['btns'])
        ok('✍️ 택배 입력 탭 → 아래 바 = ✅ 오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기', bi['btns'] == ['✅ 오늘 송장 등록 완료', '🤖 AI 엑셀 만들기'] and bi['bars'] == 1, bi)
        in_txt = pg.evaluate("document.querySelector('#ddRole').innerText")
        ok('택배 입력 화면에도 `CJ 송장 엑셀` 문구 0', 'CJ 송장 엑셀' not in in_txt)
        ok('✍️ 택배 입력 칸 그대로 (택배 정보 넣기 · 페이스북 아이디 · 보드에 추가)',
           pg.evaluate("!!document.getElementById('dFb') && !!document.getElementById('dRaw') && !!document.getElementById('dAddBtn')"))
        # 🤖 AI 엑셀 만들기 = 기존 CJ 송장 엑셀 기능 그대로 (.xlsx)
        try:
            got.clear()
            pg.click('#ddRole .d-bar [data-act="cj"]')
            pg.wait_for_timeout(2500)
            xname = pg.evaluate("(document.getElementById('toast') || {}).innerText || ''")
            ok('🤖 AI 엑셀 만들기 → 기존 CJ 송장 엑셀 실행 (안내 토스트)', '엑셀' in xname or 'THAICJ' in xname or '송장' in xname or len(got) > 0, xname)
        except Exception as e:
            ok('🤖 AI 엑셀 만들기 → 기존 CJ 송장 엑셀 실행', False, str(e)[:160])
        # 택배 입력 → 아침 포장 돌아오면 A4 닫힌 상태
        pg.click('#dStaffTabs [data-board="pack"]')
        pg.wait_for_timeout(700)
        bp = bar_state(pg)
        ok('📦 아침 포장으로 돌아오면 아래 바 = 🖨️ A4 출력 · 공유 · 미리보기는 닫힌 상태',
           bp['btns'] == ['🖨️ A4 출력 · 공유'] and bp['exp'] == 'false' and pg.evaluate("!document.getElementById('dA4Scrim')"), bp)

        # ── G. 새로고침해도 A4 열림 유지 ──
        print('\n[G] 새로고침해도 화면 유지')
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=8000)
        pg.wait_for_timeout(500)
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
        pg.wait_for_timeout(1500)
        ok('A4 미리보기를 열어 둔 채 새로고침 → 그대로 열림', pg.evaluate("!!document.getElementById('dA4Scrim')"))
        # 새로고침으로 테스트용 가짜 저장소·print 스텁이 사라졌으니 다시 꽂고 '🔄 다시 불러오기'
        pg.evaluate("""(arg) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); }; }""",
                   {'sales': FAKE['sales'], 'keep': FAKE['keep'], 'kv': FAKE['kv']})
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_timeout(400)
        pg.click('#ddRole [data-act="p30reload"]')
        pg.wait_for_timeout(900)
        ok('다시 불러오기 뒤 보드·A4 정상', pg.evaluate("document.querySelectorAll('#dStaffPack .p30-card').length") == N)

        # ── F. 한·태·영 ──
        print('\n[F] 한·태·영 사전')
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
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=8000)
        pg.wait_for_timeout(700)
        ath = pg.evaluate("document.getElementById('dA4Scrim').innerText")
        ok('태국어 A4 미리보기 — 한국어 0 · ชุด 1/3 · บันทึก PNG', (not any('\uac00' <= ch <= '\ud7a3' for ch in ath)) and 'ชุด 1/3' in ath and 'บันทึก PNG' in ath, ath[:160])
        ovt = over_x(pg)
        ok('태국어 390px A4 넘침 0', ovt['sw'] <= ovt['w'] and not ovt['bad'], ovt)
        pg.click('#ddRole .d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        aen = pg.evaluate("document.getElementById('dA4Scrim').innerText")
        ok('영어 A4 미리보기 — 한국어 0 · Set 1/3 · Save PNG', (not any('\uac00' <= ch <= '\ud7a3' for ch in aen)) and 'Set 1/3' in aen and 'Save PNG' in aen, aen[:160])
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_timeout(300)
        pg.click('#ddRole .d-seg b[data-l="ko"]')
        pg.wait_for_timeout(800)

        # ── E. 사장님 3535 ──
        print('\n[E] 사장님 3535 — 📦 아침 포장 A4 · 🏢 실제 작업 아래 바 그대로')
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(500)
        for ch in '3535':
            pg.click('#pinPad [data-k="%s"]' % ch)
            pg.wait_for_timeout(90)
        pg.wait_for_timeout(1500)
        o = bar_state(pg)
        print('   owner:', o['role'], '|', o['roleTxt'], '|', o['btns'])
        ok('3535 → 사장님 모드 · 📦 아침 포장 보드 · 아래 바 = 🖨️ A4 출력 · 공유',
           o['role'] == 'owner' and '사장님 모드' in o['roleTxt'] and o['btns'] == ['🖨️ A4 출력 · 공유'], o)
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_selector('#dA4Scrim', timeout=8000)
        pg.wait_for_timeout(500)
        ao = a4_state(pg)
        ok('사장님도 A4 미리보기 열림 (3묶음 · 묶음 1/3)', ao['open'] and ao['nFigs'] == 3 and ao['figs'][0]['cap'] == '묶음 1/3 · ' + TODAY, ao.get('nFigs'))
        ov_o = over_x(pg)
        ok('사장님 A4 390px 넘침 0', ov_o['sw'] <= ov_o['w'] and not ov_o['bad'], ov_o)
        pg.click('#ddRole .d-bar [data-act="a4open"]')
        pg.wait_for_timeout(400)
        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(700)
        ow = bar_state(pg)
        ok('사장님 🏢 실제 작업 아래 바 그대로 = 📥 엑셀파일생성+공유 · 🌙 오늘 마감',
           len(ow['btns']) == 2 and '엑셀파일생성' in ow['btns'][0] and '오늘 마감' in ow['btns'][1], ow['btns'])
        ok('사장님 🏢 실제 작업 — 사장 확인 보드 그대로', pg.evaluate("!!document.querySelector('#dOwnerPane .d-board')"))
        pg.click('#dRoleBtn')
        pg.wait_for_timeout(1200)
        sl = bar_state(pg)
        ok('🔒 잠금 1탭 → 직원 · 아침 포장 · 아래 바 = 🖨️ A4 출력 · 공유', sl['role'] == 'staff' and sl['btns'] == ['🖨️ A4 출력 · 공유'], sl)
        ctx.close()

        # ══════════════ 320px ══════════════
        print('\n[F-2] 320px')
        ctx2 = mkctx(br, 320, 800)
        p2 = ctx2.new_page()
        attach_err(p2, '320')
        unlock(p2, '1515')
        ov = over_x(p2)
        ok('320px 가로 넘침 0 (아침 포장)', ov['sw'] <= ov['w'] and not ov['bad'], ov)
        p2.click('#ddRole .d-bar [data-act="a4open"]')
        p2.wait_for_selector('#dA4Scrim', timeout=8000)
        p2.wait_for_timeout(600)
        ov2 = over_x(p2)
        ok('320px 가로 넘침 0 (A4 미리보기)', ov2['sw'] <= ov2['w'] and not ov2['bad'], ov2)
        body_ov = p2.evaluate("""() => { const b = document.querySelector('#dA4Scrim .a4-body'); const t = document.querySelector('#dA4Scrim .a4sh-tbl'); return { bodySW: b.scrollWidth, bodyCW: b.clientWidth, tblW: Math.round(t.getBoundingClientRect().width), bodyW: Math.round(b.getBoundingClientRect().width) }; }""")
        ok('320px A4 표가 미리보기 안에 들어감 (가로 스크롤 없음)', body_ov['bodySW'] <= body_ov['bodyCW'] + 1 and body_ov['tblW'] <= body_ov['bodyW'], body_ov)
        p2.screenshot(path=os.path.join(SHOTS, 'v32_local_a4_320.png'))
        p2.click('#ddRole .d-bar [data-act="a4open"]')
        p2.wait_for_timeout(300)
        p2.click('#dStaffTabs [data-board="input"]')
        p2.wait_for_timeout(400)
        bi2 = bar_state(p2)
        ok('320px ✍️ 택배 입력 아래 바 2버튼 그대로', bi2['btns'] == ['✅ 오늘 송장 등록 완료', '🤖 AI 엑셀 만들기'], bi2)
        ctx2.close()

        # ══════════════ 빈 목록 ══════════════
        print('\n[H] 빈 목록 → A4 안내 문구')
        ctx3 = mkctx(br, 390, 844)
        p3 = ctx3.new_page()
        attach_err(p3, 'empty')
        unlock(p3, '1515', fake={'sales': [], 'keep': [], 'kv': []})
        p3.click('#ddRole .d-bar [data-act="a4open"]')
        p3.wait_for_selector('#dA4Scrim', timeout=8000)
        p3.wait_for_timeout(500)
        emp = p3.evaluate("document.getElementById('dA4Scrim').innerText")
        ok('고객 0명 → `오늘 포장할 고객이 없어요` 안내 · 버튼은 그대로',
           '오늘 포장할 고객이 없어요' in emp and p3.evaluate("document.querySelectorAll('#ddRole .a4-acts button').length") == 2, emp[:80])
        ctx3.close()

        br.close()

    httpd.shutdown()
    print('\n오류 %d · 통과 %d · 실패 %d' % (len(ERRS), len(PASS), len(FAIL)))
    if ERRS:
        print('ERRS:', ERRS[:10])
    if FAIL:
        print('FAILS:')
        for f in FAIL:
            print('  -', f)


if __name__ == '__main__':
    main()
