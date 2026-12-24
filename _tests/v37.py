#!/usr/bin/env python3
"""🔧 드림택배 v37 로컬 점검 — 승인 시안 work/dd_v37_shots/v37_mockup_pack.png · v37_mockup_pack_th.png

① 체크 동그라미 위 `포장 완료` 라벨 (ko 포장 완료 · th แพ็คเสร็จ · en Packed · 9.5px / th 9px · #8E7E68 → 체크 시 #0b5b52)
② 위치 교체: 맨 위 굵은 자리 = 틱톡 아이디(앞에 `틱톡` 칩 10.5px) · 아래 배지 줄 = 페이스북 <고객명> 배지(단어 칩 10.5px + 아이디 19px)
   틱톡 아이디가 없는 고객은 페북명만 맨 위 · 아래 중복 배지 없음
③ 글자 크기 19px 통일: 틱톡 아이디 · 페이스북 아이디 · #상품번호 배지 · 상품가격 · 보조설명 아래 줄 오른쪽 11px
④ 버전/캐시 v37
· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
· v35.py 의 도우미(가짜 자료 시드 · 로그인 · 넘침 측정)를 그대로 불러 쓴다.
"""
import copy
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ddv35', os.path.join(HERE, 'v35.py'))
v35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v35)
from playwright.sync_api import sync_playwright  # noqa: E402

SHOTS = '/workspace/work/dd_v37_shots/local'
os.makedirs(SHOTS, exist_ok=True)

PASS, FAIL, ERRS, CONS = [], [], [], []

TT_LONG = '🌻ก้อย เทอโบ🌻โฮมมี่ค้าขาย'
TODAY = v35.TODAY

# v37 점검용 — 긴 태국어 틱톡 닉네임(2줄 줄바꿈) · 틱톡 없는 고객(Chayada Bow) 추가
_SALES = []
for _s in v35.SALES:
    if _s['_id'] in ('s_k1', 's_k2'):
        _rec = json.loads(_s['d'])
        _rec['tt'] = TT_LONG
        _s = dict(_s)
        _s['d'] = json.dumps(_rec, ensure_ascii=False)
    _SALES.append(_s)
_SALES.append(v35.sale('s_cb', '32', 'Chayada Bow', '', 32000, TODAY))
_v35_fake = copy.deepcopy(v35.FAKE)
_v35_fake['sales'] = _SALES
v35.FAKE = _v35_fake


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:500]) if extra and not val else ''))


def attach(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type == 'error' and ('ERR_FAILED' not in m.text and 'ERR_ABORTED' not in m.text):
            CONS.append('%s console: %s' % (tag, m.text[:200]))
    pg.on('console', oncon)


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


CARD_JS = r"""() => {
  const rect = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {l:Math.round(b.left), r:Math.round(b.right), t:Math.round(b.top), b:Math.round(b.bottom), w:Math.round(b.width), h:Math.round(b.height)}; };
  const info = e => { if (!e) return null; const s = getComputedStyle(e);
    return { txt: (e.innerText || '').trim(), fs: s.fontSize, fw: s.fontWeight, col: s.color, ta: s.textAlign, ff: s.fontFamily.slice(0, 40),
             vis: !!(e.getBoundingClientRect().width && e.getBoundingClientRect().height) && s.display !== 'none' && s.visibility !== 'hidden', box: rect(e) }; };
  const cards = Array.from(document.querySelectorAll(ARGS.root + ' .v35-pcard'));
  return cards.map(c => ({
    key: c.getAttribute('data-key'),
    name: info(c.querySelector('.pc-name')), id: info(c.querySelector('.pc-name .pc-id')),
    srctag: info(c.querySelector('.pc-srctag')),
    fbpill: info(c.querySelector('.pc-fbpill')), fbpillEm: info(c.querySelector('.pc-fbpill em')), fbpillB: info(c.querySelector('.pc-fbpill b')),
    amt: info(c.querySelector('.pc-amt')), cnt: info(c.querySelector('.pc-cnt')), state: info(c.querySelector('.pc-state')),
    no: info(c.querySelector('.pc-no')), price: info(c.querySelector('.pc-price')), fee: info(c.querySelector('.pc-fee')),
    item: rect(c.querySelector('.pc-item')),
    lb: info(c.querySelector('.pchk-lb')), chk: rect(c.querySelector('.pchk')), chkCls: (c.querySelector('.pc-chk') || {}).className || '',
    chkAria: (c.querySelector('.pchk') || {}).getAttribute ? c.querySelector('.pchk').getAttribute('aria-checked') : null,
    oldSrc: c.querySelectorAll('.pc-src').length, oldThPc: c.querySelectorAll('.pc-name.th').length,
    badges: Array.from(c.querySelectorAll('.pc-badges > *')).map(x => x.className),
    card: rect(c), scrollW: c.scrollWidth, clientW: c.clientWidth
  }));
}"""


def cards(pg, root):
    return pg.evaluate(CARD_JS.replace('ARGS.root', json.dumps(root)))


def overlap_bad(pg, root):
    return pg.evaluate(r"""(root) => {
      const hit = (a, b) => Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) > 0.5 && Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)) > 0.5;
      const bad = [];
      document.querySelectorAll(root + ' .v35-pcard').forEach((c, i) => {
        const q = s => c.querySelector(s);
        const lb = q('.pchk-lb'), chk = q('.pchk'), nm = q('.pc-name'), amt = q('.pc-amt'), cnt = q('.pc-cnt'), fb = q('.pc-fbpill'), st = q('.pc-state');
        const r = e => e.getBoundingClientRect();
        if (lb && chk) {
          if (hit(r(lb), r(chk))) bad.push(i + ' label-chk');
          if (r(lb).bottom > r(chk).top + 0.5) bad.push(i + ' label-below-chk-top');
          if (Math.abs(r(lb).left - r(chk).left) > 1.5) bad.push(i + ' label-not-left-aligned');
        }
        if (nm && amt && hit(r(nm), r(amt))) bad.push(i + ' name-amt');
        if (fb) {
          if (cnt && hit(r(fb), r(cnt))) bad.push(i + ' fb-cnt');
          if (st && hit(r(fb), r(st))) bad.push(i + ' fb-state');
          if (nm && hit(r(fb), r(nm))) bad.push(i + ' fb-name');
          const ib = r(q('.pc-item'));
          if (hit(r(fb), ib)) bad.push(i + ' fb-item');
        }
        if (cnt && st && hit(r(cnt), r(st))) bad.push(i + ' cnt-state');
        const cr = r(c);
        c.querySelectorAll('*').forEach(e => {
          const b = r(e);
          if (b.width > 0 && (b.right > cr.right - 0.5 || b.left < cr.left - 0.5)) bad.push(i + ' outside-card ' + (String(e.className) || e.tagName));
        });
        if (c.scrollWidth > c.clientWidth + 1) bad.push(i + ' card-scroll');
      });
      return bad;
    }""", root)


def main():
    # ── [0] 버전 · 캐시 ──
    print('\n[0] v37 버전 · 캐시')
    idx = open(os.path.join(v35.BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(v35.BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v37', '<meta name="app-version" content="v37" />' in idx)
    ok('index.html <html data-app-version="v37">', 'data-app-version="v37"' in idx)
    ok('sw.js 캐시 = dream-delivery-v37', "const CACHE = 'dream-delivery-v37';" in sw)
    ok('v37 사전 3개 언어: 포장 완료 · แพ็คเสร็จ · Packed', all(x in idx for x in ("v37_pack_done: '포장 완료'", "v37_pack_done: 'แพ็คเสร็จ'", "v37_pack_done: 'Packed'")))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════ 사장(3535) ══════════
        print('\n[1] 사장(3535) ① 택배포장 — 라벨 · 위치 교체 · 19px 실측')
        ctx = v35.mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'owner')
        v35.seed_and_login(pg, '3535')
        pg.wait_for_selector('#dOwnerMain .v35-pcard', timeout=20000)
        pg.wait_for_timeout(700)

        meta = pg.evaluate("(document.querySelector('meta[name=\"app-version\"]') || {}).content || ''")
        ok('브라우저 로드 meta app-version = v37', meta == 'v37', meta)
        ok('브라우저 로드 data-app-version = v37', pg.evaluate("document.documentElement.getAttribute('data-app-version')") == 'v37')

        cs_owner = cards(pg, '#dOwnerMain')
        print('   cards:', len(cs_owner), [c['id']['txt'] if c['id'] else None for c in cs_owner])
        ok('오늘 카드 4장 (Na Eun · 박지은 · ก้อย เทอโบ · Chayada Bow · Prev 없음)', len(cs_owner) == 4, len(cs_owner))

        c0 = cs_owner[0]
        # ① 라벨
        ok('카드1 라벨 = `포장 완료` · 9.5px · 900 · #8E7E68 (rgb(142, 126, 104))',
           c0['lb'] and c0['lb']['txt'] == '포장 완료' and c0['lb']['fs'] == '9.5px' and int(c0['lb']['fw']) >= 800 and c0['lb']['col'] == 'rgb(142, 126, 104)', c0['lb'])
        ok('라벨이 체크 동그라미 위 (라벨 bottom ≤ 동그라미 top · 왼쪽 정렬)',
           c0['lb']['box']['b'] <= c0['chk']['t'] + 0.5 and abs(c0['lb']['box']['l'] - c0['chk']['l']) <= 1.5, (c0['lb']['box'], c0['chk']))
        # ② 위치 교체
        ok('맨 위 = `틱톡` 칩(10.5px) + 틱톡 아이디 `NAEun02`(19px)',
           c0['srctag'] and c0['srctag']['txt'] == '틱톡' and c0['srctag']['fs'] == '10.5px' and c0['srctag']['fw'] == '900'
           and c0['id'] and c0['id']['txt'] == 'NAEun02' and c0['id']['fs'] == '19px', (c0['srctag'], c0['id']))
        ok('아래 배지 = `페이스북` 단어 칩(10.5px) + `Na Eun`(19px)',
           c0['fbpill'] and '페이스북' in c0['fbpill']['txt'] and 'Na Eun' in c0['fbpill']['txt']
           and c0['fbpill']['fs'] == '19px' and c0['fbpillEm']['fs'] == '10.5px' and c0['fbpillB']['fs'] == '19px'
           and c0['fbpill']['txt'].index('페이스북') < c0['fbpill']['txt'].index('Na Eun'), (c0['fbpill'], c0['fbpillEm'], c0['fbpillB']))
        ok('배지 순서 = 총 N개 · 페이스북 배지 · 입금 상태', c0['badges'] == ['pc-cnt', 'pc-fbpill', 'pc-state'] and c0['cnt']['txt'] == '총 1개' and '입금확인필요' in c0['state']['txt'], c0['badges'])
        ok('옛 `.pc-src` · `.pc-name.th` 없음 (틱톡/페북 자리 교체 완료)', c0['oldSrc'] == 0 and c0['oldThPc'] == 0, (c0['oldSrc'], c0['oldThPc']))
        # ③ 19px 통일
        ok('`#1` 배지 19px · `14,000원` 19px · 높이 32px/최소 52px',
           c0['no']['txt'] == '#1' and c0['no']['fs'] == '19px' and c0['no']['box']['h'] == 32 and c0['no']['box']['w'] >= 52
           and c0['price']['txt'] == '14,000원' and c0['price']['fs'] == '19px', (c0['no'], c0['price']))
        ok('보조 설명 `상품 14,000원 + 택배비 5,000원` = 11px · 오른쪽 정렬 · 아래 줄',
           c0['fee']['txt'] == '상품 14,000원 + 택배비 5,000원' and c0['fee']['fs'] == '11px' and c0['fee']['ta'] == 'right'
           and c0['fee']['box']['t'] >= c0['no']['box']['b'] - 2 and c0['fee']['box']['l'] < c0['price']['box']['l']
           and abs(c0['fee']['box']['r'] - c0['item']['r']) <= 10, (c0['fee'], c0['no']['box'], c0['item']))

        # 긴 태국어 닉네임 = 2줄 줄바꿈 · 넘침 0
        gk = [c for c in cs_owner if c['id'] and c['id']['txt'] == TT_LONG]
        ok('긴 태국어 틱톡 닉네임 카드 존재 (ก้อย เทอโบ)', len(gk) == 1, [c['id']['txt'] if c['id'] else '' for c in cs_owner])
        if gk:
            g = gk[0]
            ok('긴 태국어 닉네임 2줄 줄바꿈 (높이 ≥ 40px · 카드 안 넘침 0)',
               g['id']['box']['h'] >= 40 and g['id']['box']['r'] <= g['card']['r'] - 1 and g['scrollW'] <= g['clientW'] + 1, (g['id']['box'], g['card']))
            ok('긴 닉네임 카드도 틱톡 아이디 19px · 페이스북 배지 19px', g['id']['fs'] == '19px' and g['fbpill'] and g['fbpill']['fs'] == '19px', g)

        # 틱톡 없는 고객 = 페북명만 맨 위 · 중복 배지 없음
        cb = [c for c in cs_owner if c['id'] and c['id']['txt'] == 'Chayada Bow']
        ok('틱톡 없는 고객 카드 존재 (Chayada Bow)', len(cb) == 1)
        if cb:
            b = cb[0]
            ok('틱톡 없는 고객 — 페북명만 맨 위(19px) · 틱톡 칩 0 · 아래 페북 배지 0 (중복 없음)',
               b['srctag'] is None and b['fbpill'] is None and b['id']['fs'] == '19px' and b['badges'] == ['pc-cnt', 'pc-state'],
               (b['srctag'], b['fbpill'], b['badges']))
            ok('틱톡 없는 고객 카드도 #32 19px · 32,000원 19px', b['no']['txt'] == '#32' and b['no']['fs'] == '19px' and b['price']['fs'] == '19px', (b['no'], b['price']))

        # 겹침 · 넘침
        ov = overlap_bad(pg, '#dOwnerMain')
        ok('사장 ① 택배포장 카드 내부 겹침 0 · 카드 밖 넘침 0 · 스크롤 0', len(ov) == 0, ov[:8])
        o = v35.overflow(pg)
        ok('사장 ① 택배포장 390px 가로 넘침 0', o['sw'] <= o['w'] and len(o['bad']) == 0, o)
        ok('v36 유지 — 헤더 🔒 있음 · 아래 v36 요소 그대로', pg.evaluate("!!document.querySelector('#ddRole .v35-hd .d-lock')"))
        shot(pg, 'v37_local_owner_pack_ko.png')

        # 체크 → 라벨 딥그린
        pg.click('#dOwnerMain .v35-pcard .pchk')
        pg.wait_for_timeout(500)
        c1 = cards(pg, '#dOwnerMain')[0]
        ok('체크 완료 → 라벨 #0b5b52 (rgb(11, 91, 82)) · pc-chk.on · ✓ · aria-checked=true',
           c1['lb']['col'] == 'rgb(11, 91, 82)' and 'on' in c1['chkCls'].split() and c1['chkAria'] == 'true', (c1['lb']['col'], c1['chkCls'], c1['chkAria']))
        ok('체크 상태 저장 (packed=1)', '"packed":1' in (pg.evaluate("localStorage.getItem('fbcs_p30|2026-12-24|fb:na eun')") or '').replace(' ', ''))
        shot(pg, 'v37_local_owner_pack_on_ko.png')
        pg.click('#dOwnerMain .v35-pcard .pchk')
        pg.wait_for_timeout(500)
        c2 = cards(pg, '#dOwnerMain')[0]
        ok('다시 탭 → 해제 · 라벨 #8E7E68 복귀', c2['lb']['col'] == 'rgb(142, 126, 104)' and 'on' not in c2['chkCls'].split(), (c2['lb']['col'], c2['chkCls']))

        # ══════════ 태국어 ══════════
        print('\n[2] 사장 ① 택배포장 — 태국어 (แพ็คเสร็จ · 9px)')
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(900)
        cst = cards(pg, '#dOwnerMain')
        ok('태국어 모드 data-lang=th · 라벨 `แพ็คเสร็จ` 표시(숨김 아님) · 9px · 800',
           pg.evaluate("document.documentElement.getAttribute('data-lang')") == 'th'
           and all(c['lb']['txt'] == 'แพ็คเสร็จ' and c['lb']['vis'] and c['lb']['fs'] == '9px' and int(c['lb']['fw']) >= 700 for c in cst),
           [(c['lb']['txt'], c['lb']['vis'], c['lb']['fs'], c['lb']['fw']) for c in cst])
        ok('태국어 모드 — 틱톡 칩 `ติ๊กต็อก` · 페북 칩 `Facebook` · 19px 유지',
           cst[0]['srctag']['txt'] == 'ติ๊กต็อก' and 'Facebook' in cst[0]['fbpill']['txt'] and cst[0]['id']['fs'] == '19px' and cst[0]['fbpill']['fs'] == '19px' and cst[0]['no']['fs'] == '19px' and cst[0]['price']['fs'] == '19px', cst[0])
        ok('태국어 모드 라벨 색 평소 #8E7E68', cst[0]['lb']['col'] == 'rgb(142, 126, 104)', cst[0]['lb']['col'])
        ov = overlap_bad(pg, '#dOwnerMain')
        ot = v35.overflow(pg)
        ok('태국어 모드 겹침 0 · 가로 넘침 0', len(ov) == 0 and ot['sw'] <= ot['w'] and len(ot['bad']) == 0, (ov[:5], ot))
        shot(pg, 'v37_local_owner_pack_th.png')

        # ══════════ 영어 ══════════
        print('\n[3] 사장 ① 택배포장 — 영어 (Packed)')
        pg.click('.d-seg b[data-l="en"]')
        pg.wait_for_timeout(900)
        cse = cards(pg, '#dOwnerMain')
        ok('영어 모드 라벨 `Packed` · 틱톡 칩 `TikTok`', all(c['lb']['txt'] == 'Packed' and c['lb']['vis'] and c['lb']['fs'] == '9.5px' for c in cse) and cse[0]['srctag']['txt'] == 'TikTok', (cse[0]['lb'], cse[0]['srctag']))
        ok('영어 모드 19px 유지', cse[0]['id']['fs'] == '19px' and cse[0]['fbpill']['fs'] == '19px' and cse[0]['no']['fs'] == '19px' and cse[0]['price']['fs'] == '19px')
        oe = v35.overflow(pg)
        ok('영어 모드 가로 넘침 0', oe['sw'] <= oe['w'] and len(oe['bad']) == 0, oe)
        shot(pg, 'v37_local_owner_pack_en.png')
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(700)
        ok('한국어 복귀 — 라벨 `포장 완료`', all(c['lb']['txt'] == '포장 완료' for c in cards(pg, '#dOwnerMain')))
        ctx.close()

        # ══════════ 직원(1515) ① 아침포장 ══════════
        print('\n[4] 직원(1515) ① 아침포장 — 같은 카드 · 라벨 · 19px')
        ctx2 = v35.mkctx(br)
        pg2 = ctx2.new_page()
        attach(pg2, 'staff')
        v35.seed_and_login(pg2, '1515')
        ok('직원 허브 · v36 헤더 🔒 유지', pg2.evaluate("!!document.querySelector('#dStaffHub .big') && !!document.querySelector('#ddRole .v35-hd .d-lock')"))
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_selector('#dStaffPack .v35-pcard', timeout=20000)
        pg2.wait_for_timeout(800)
        csk = cards(pg2, '#dStaffPack')
        ok('직원 ① 아침포장 카드 4장', len(csk) == 4, len(csk))
        s0 = csk[0]
        ok('직원 화면 — 라벨 `포장 완료` 9.5px · 체크 위 · #8E7E68',
           s0['lb']['txt'] == '포장 완료' and s0['lb']['fs'] == '9.5px' and s0['lb']['box']['b'] <= s0['chk']['t'] + 0.5 and s0['lb']['col'] == 'rgb(142, 126, 104)', s0['lb'])
        ok('직원 화면 — 맨 위 `틱톡` 칩 + NAEun02(19px) · 아래 `페이스북` 칩 + Na Eun(19px)',
           s0['srctag']['txt'] == '틱톡' and s0['id']['txt'] == 'NAEun02' and s0['id']['fs'] == '19px'
           and 'Na Eun' in s0['fbpill']['txt'] and s0['fbpill']['fs'] == '19px' and s0['fbpillEm']['fs'] == '10.5px', s0)
        ok('직원 화면 — #1 19px · 14,000원 19px · 보조설명 11px 오른쪽', s0['no']['fs'] == '19px' and s0['price']['fs'] == '19px' and s0['fee']['fs'] == '11px' and s0['fee']['ta'] == 'right', s0['fee'])
        ok('직원 화면 — ☰ 메뉴 버튼 유지 (v36)', pg2.evaluate("(document.querySelector('#dStaffPack .v35-xbtn') || {}).innerText.trim()") == '☰ 메뉴')
        ov = overlap_bad(pg2, '#dStaffPack')
        os_ = v35.overflow(pg2)
        ok('직원 ① 아침포장 겹침 0 · 390px 가로 넘침 0', len(ov) == 0 and os_['sw'] <= os_['w'] and len(os_['bad']) == 0, (ov[:5], os_))
        shot(pg2, 'v37_local_staff_pack_ko.png')

        # 직원 화면에서 체크 → 라벨 딥그린
        pg2.click('#dStaffPack .v35-pcard .pchk')
        pg2.wait_for_timeout(500)
        s1 = cards(pg2, '#dStaffPack')[0]
        ok('직원 체크 → 라벨 #0b5b52 · pc-chk.on', s1['lb']['col'] == 'rgb(11, 91, 82)' and 'on' in s1['chkCls'].split(), (s1['lb']['col'], s1['chkCls']))
        pg2.click('#dStaffPack .v35-pcard .pchk')
        pg2.wait_for_timeout(400)

        # 태국어 · 영어
        pg2.click('.d-seg b[data-l="th"]')
        pg2.wait_for_timeout(900)
        cst2 = cards(pg2, '#dStaffPack')
        ok('직원 태국어 — 라벨 `แพ็คเสร็จ` 9px(표시됨) · 틱톡 칩 `ติ๊กต็อก` · 19px',
           all(c['lb']['txt'] == 'แพ็คเสร็จ' and c['lb']['vis'] and c['lb']['fs'] == '9px' for c in cst2)
           and cst2[0]['srctag']['txt'] == 'ติ๊กต็อก' and cst2[0]['id']['fs'] == '19px' and cst2[0]['fbpill']['fs'] == '19px', cst2[0])
        ot2 = v35.overflow(pg2)
        ov2 = overlap_bad(pg2, '#dStaffPack')
        ok('직원 태국어 겹침 0 · 가로 넘침 0', len(ov2) == 0 and ot2['sw'] <= ot2['w'] and len(ot2['bad']) == 0, (ov2[:5], ot2))
        shot(pg2, 'v37_local_staff_pack_th.png')

        pg2.click('.d-seg b[data-l="en"]')
        pg2.wait_for_timeout(900)
        cse2 = cards(pg2, '#dStaffPack')
        ok('직원 영어 — 라벨 `Packed` · 틱톡 칩 `TikTok`', all(c['lb']['txt'] == 'Packed' and c['lb']['vis'] for c in cse2) and cse2[0]['srctag']['txt'] == 'TikTok', (cse2[0]['lb'], cse2[0]['srctag']))
        pg2.click('.d-seg b[data-l="ko"]')
        pg2.wait_for_timeout(600)
        ctx2.close()

        # ══════════ 320px ══════════
        print('\n[5] 320px 좁은 화면 — 넘침 0')
        ctx3 = v35.mkctx(br, 320, 700)
        pg3 = ctx3.new_page()
        attach(pg3, '320')
        v35.seed_and_login(pg3, '3535')
        pg3.wait_for_selector('#dOwnerMain .v35-pcard', timeout=20000)
        pg3.wait_for_timeout(600)
        o3 = v35.overflow(pg3)
        ov3 = overlap_bad(pg3, '#dOwnerMain')
        ok('320px 사장 ① 택배포장 겹침 0 · 가로 넘침 0', o3['sw'] <= o3['w'] and len(o3['bad']) == 0 and len(ov3) == 0, (o3, ov3[:6]))
        shot(pg3, 'v37_local_owner_pack_320.png')
        ctx3.close()
        br.close()

    ok('콘솔 오류 0', len(CONS) == 0, CONS[:5])
    ok('페이지 오류 0', len(ERRS) == 0, ERRS[:5])
    print('\n===== v37 로컬 결과: %d PASS · %d FAIL =====' % (len(PASS), len(FAIL)))
    if FAIL:
        for x in FAIL:
            print('  - FAIL', x)


if __name__ == '__main__':
    main()
