#!/usr/bin/env python3
"""v25 라이브 읽기 전용 확인 — 📦 합배송 보류 제거(↩️ 복구 · 🗑️ 삭제) · 사장님 모든 보드 카드 원본/AI 통일 (배포본 · 390px)

· 누르는 것: 보드 타일 열기/닫기 · 📄 원본 · 🤖 AI 분석 펼침/접기 · 언어 전환 · (사장 확인 카드 펼침/접기)
· **누르지 않는 것**: ✅ 확인 처리 · ✏️ 수정 저장 · ↩️ 복구 · 🗑️ 삭제 · 📦 킵 해제 · ✅ 입금 확인/미입금 ·
  💾 확인건 보관 · 📥 엑셀파일생성+공유 · CJ 송장엑셀 · 🌙 오늘 마감 · 보드에 추가 · CS 단계 버튼.
  → Firestore 에 쓰는 동작은 하나도 하지 않는다.
· 운영 데이터 무변경 확인: 작업 전/후 Firestore `shops/dream-delivery/{items,daylog,kv,cs}` 문서
  id+시각 스냅샷을 비교하고, 화면 조작 중 `lsSet`(저장 호출)이 0회인지 확인한다.
"""
import hashlib
import json
import os

from playwright.sync_api import sync_playwright

URL = 'https://jiwoncap1516-creator.github.io/dream-delivery/'
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
os.makedirs(SHOTS, exist_ok=True)

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def md5s(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def unlock(pg, pin, wait_ms=2500):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=45000)
    pg.wait_for_timeout(wait_ms)


def over_x(pg):
    return pg.evaluate("""() => {
      const w = document.documentElement.clientWidth;
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > w + 1.5 || b.left < -0.5)) {
          const p = e.parentElement;
          const scrollable = p && getComputedStyle(p).overflowX !== 'visible';
          if (!scrollable) bad.push((e.className || e.tagName).toString().slice(0, 40) + ' ' + Math.round(b.right));
        }
      });
      return { sw: document.documentElement.scrollWidth, w: w, bad: bad.slice(0, 5) };
    }""")


SNAPSHOT_JS = r"""async () => {
  const [appMod, fsMod, authMod] = await Promise.all([
    import('https://www.gstatic.com/firebasejs/11.6.1/firebase-app.js'),
    import('https://www.gstatic.com/firebasejs/11.6.1/firebase-firestore.js'),
    import('https://www.gstatic.com/firebasejs/11.6.1/firebase-auth.js')
  ]);
  const app = appMod.getApp();
  const db = fsMod.getFirestore(app);
  const out = {};
  for (const c of ['items', 'daylog', 'kv', 'cs']) {
    const snap = await fsMod.getDocs(fsMod.collection(db, 'shops', 'dream-delivery', c));
    out[c] = snap.docs.map(d => {
      const o = d.data() || {};
      return d.id + '@' + (o.t || o.savedAt || '') + '#' + (o.d || o.v || '').length;
    }).sort().join('|');
  }
  return out;
}"""


def digest(snap):
    return {k: (len(v.split('|')) if v else 0, hashlib.md5((v or '').encode()).hexdigest()[:10]) for k, v in snap.items()}


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: ERRS.append('pageerror: %s' % e))

    def oncon(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        ERRS.append('console: %s' % m.text)
    pg.on('console', oncon)

    print('[live] 배포본 버전 · md5')
    sw = pg.request.get(URL + 'sw.js?x=live25').text()
    html = pg.request.get(URL + 'index.html?x=live25').text()
    ok('sw.js = dream-delivery-v25', "const CACHE = 'dream-delivery-v25'" in sw)
    ok('index.html 에 v25 코드', all(x in html for x in ['d-owncard', 'owopen', 'undo-one', 'undo_ok_t', 'arch_orig_ai']))
    local_idx = md5s(os.path.join(BASE, 'index.html'))
    local_sw = md5s(os.path.join(BASE, 'sw.js'))
    ok('index.html md5 로컬 = 배포본', hashlib.md5(html.encode('utf-8')).hexdigest() == local_idx, local_idx)
    ok('sw.js md5 로컬 = 배포본', hashlib.md5(sw.encode('utf-8')).hexdigest() == local_sw, local_sw)

    unlock(pg, '3535')
    state = pg.evaluate("window.DDCloud && DDCloud.state()")
    ok('클라우드 연결 = live', state == 'live', state)

    snap_before = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 전:', digest(snap_before))
    pg.evaluate("""() => {
      window.__lsWrapped = 1; window.__lsKeys = [];
      var orig = window.lsSet;
      window.lsSet = function (k) { window.__lsKeys.push(k); return orig.apply(this, arguments); };
    }""")

    print('[live] 사장님 3535 · 390px — 메인')
    info = pg.evaluate("""() => ({
      role: document.querySelector('#ddRole').getAttribute('data-role'),
      bar: Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(e => e.innerText.trim()),
      chips: Array.from(document.querySelectorAll('#dChips .d-chip')).map(e => e.innerText.replace(/\\n/g, ' ')),
      tiles: Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|')),
      revN: document.querySelectorAll('#dLbody_rev .d-ord').length,
      holdBtns: document.querySelectorAll('#ddRole [data-act="hold"]').length,
      undoBtns: document.querySelectorAll('#ddRole [data-act="undo"]').length,
      revActs: (() => {
        const c = document.querySelector('#dLbody_rev .d-ord');
        return c ? Array.from(c.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()) : [];
      })(),
      hasHapHold: document.querySelector('#ddRole').innerText.indexOf('합배송 보류') >= 0
    })""")
    ok('사장님 모드', info['role'] == 'owner', info['role'])
    ok('📦 합배송 보류 글자 0', info['hasHapHold'] is False)
    ok('[data-act="hold"] 버튼 0', info['holdBtns'] == 0, info['holdBtns'])
    ok('보드 타일 3개 (CS · 킵 · 발송)', len(info['tiles']) == 3, info['tiles'])
    print('     칩:', info['chips'], '| 사장 확인 카드:', info['revN'], '| 카드 버튼:', info['revActs'])
    if info['revActs']:
        ok('사장 확인 카드 = ✅ 확인 처리 · ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제',
           len(info['revActs']) == 4 and '확인 처리' in info['revActs'][0] and '수정' in info['revActs'][1] and
           '복구' in info['revActs'][2] and '삭제' in info['revActs'][3], info['revActs'])
    ox = over_x(pg)
    ok('라이브 사장 메인 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.screenshot(path=os.path.join(SHOTS, 'v25_live_owner_390.png'))

    def board(kind, title):
        pg.evaluate("""(kind) => {
          const t = document.querySelector('#ddRole .d-tile[data-board="' + kind + '"]');
          if (t && t.getAttribute('aria-expanded') !== 'true') t.click();
        }""", kind)
        pg.wait_for_timeout(700)
        m = pg.evaluate("""(kind) => {
          const list = document.querySelector('#dLbody_' + kind);
          if (!list) return { missing: true };
          const cards = list.querySelectorAll('.d-owncard');
          const first = cards[0];
          return {
            n: cards.length,
            oldCards: list.querySelectorAll('.d-who').length,
            togs: list.querySelectorAll('.a-tog').length,
            title: (document.querySelector('.d-list.show .d-list-h b') || {}).innerText || '',
            acts: first ? Array.from(first.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()) : [],
            holdInText: (first ? first.innerText : '').indexOf('합배송 보류') >= 0,
            top: first ? first.querySelector('.a-top').innerText.replace(/\\n/g, ' | ') : ''
          };
        }""", kind)
        print('     [%s] 카드 %d · 토글 %d · 첫 카드 버튼 %s' % (kind, m.get('n', 0), m.get('togs', 0), m.get('acts')))
        if not m.get('n', 0):
            print('     (%s 지금 0건 — 카드 모양은 로컬 v25 테스트 93건으로 확인)' % title)
        else:
            ok('%s — 통일 카드(.d-owncard) %d장 · 옛 카드 0' % (title, m.get('n', 0)),
               m.get('oldCards') == 0 and m.get('togs') == m.get('n'), m)
        ok('%s — 카드에 📦 합배송 보류 없음' % title, not m.get('holdInText'))
        if m.get('acts'):
            ok('%s — 첫 카드에 ↩️ 복구 · 🗑️ 삭제' % title,
               any('복구' in a for a in m['acts']) and any('삭제' in a for a in m['acts']) and
               not any('보류' in a for a in m['acts']), m['acts'])
        if m.get('n', 0):
            pg.locator('#dLbody_%s .d-owncard .a-tog' % kind).first.click()
            pg.wait_for_timeout(600)
            e = pg.evaluate("""(kind) => {
              const c = document.querySelector('#dLbody_' + kind + ' .d-owncard.open');
              if (!c) return { missing: true };
              const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
              if (!o || !a) return { noexp: true };
              const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
              const im = o.querySelector('img.a-photo');
              return { side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12,
                       orig: o.innerText.slice(0, 50).replace(/\\n/g, ' | '),
                       ai: a.innerText.slice(0, 90).replace(/\\n/g, ' | '),
                       photo: im ? im.naturalWidth : 0 };
            }""", kind)
            ok('%s — 📄 원본 | 🤖 AI 분석 2칸 나란히' % title, e.get('side') is True, e)
            ok('%s — 원본/AI 내용 있음' % title,
               len(e.get('orig', '')) > 3 and ('이름' in e.get('ai', '') or '전화' in e.get('ai', '')), e)
            pg.screenshot(path=os.path.join(SHOTS, 'v25_live_owner_%s_390.png' % kind))
            pg.locator('#dLbody_%s .d-owncard.open .a-tog' % kind).first.click()
            pg.wait_for_timeout(400)
        ox = over_x(pg)
        ok('%s — 390px 가로 넘침 0' % title, ox['sw'] <= 390 and not ox['bad'], ox)
        pg.evaluate("""(kind) => {
          const t = document.querySelector('#ddRole .d-tile[data-board="' + kind + '"]');
          if (t && t.getAttribute('aria-expanded') === 'true') t.click();
        }""", kind)
        pg.wait_for_timeout(500)

    print('[live] 사장 보드 — 📦 킵 요청 · 🚚 발송 요청')
    board('keep', '📦 킵 요청')
    board('ship', '🚚 발송 요청')

    print('[live] 사장 서브 탭 — 💰 입금 · 💬 CS')
    for sub, name in (('pay', '💰 입금'), ('cs', '💬 CS')):
        pg.click('#dSubs button[data-sub="%s"]' % sub)
        pg.wait_for_timeout(700)
        m = pg.evaluate("""() => ({
          n: document.querySelectorAll('#dOwnerPane .d-owncard').length,
          old: document.querySelectorAll('#dOwnerPane .d-card').length,
          togs: document.querySelectorAll('#dOwnerPane .a-tog').length,
          acts: (() => { const c = document.querySelector('#dOwnerPane .d-owncard');
                          return c ? Array.from(c.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()) : []; })(),
          holdTxt: (document.querySelector('#dOwnerPane').innerText.indexOf('합배송 보류') >= 0)
        })""")
        print('     [%s] 카드 %d · 토글 %d · 버튼 %s' % (sub, m['n'], m['togs'], m['acts']))
        if not m['n']:
            print('     (%s 지금 0건 — 카드 모양은 로컬 v25 테스트 93건으로 확인)' % name)
        else:
            ok('%s — 통일 카드 %d장 (옛 카드 0)' % (name, m['n']), m['old'] == 0 and m['togs'] == m['n'], m)
        ok('%s — 📦 합배송 보류 없음' % name, not m['holdTxt'])
        if m['n']:
            pg.locator('#dOwnerPane .d-owncard .a-tog').first.click()
            pg.wait_for_timeout(600)
            e = pg.evaluate("""() => {
              const c = document.querySelector('#dOwnerPane .d-owncard.open');
              if (!c) return { missing: true };
              const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
              if (!o || !a) return { noexp: true };
              const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
              return { side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12, ai: a.innerText.slice(0, 80).replace(/\\n/g, ' | ') };
            }""")
            ok('%s — 📄 원본 | 🤖 AI 분석 2칸' % name, e.get('side') is True, e)
            pg.screenshot(path=os.path.join(SHOTS, 'v25_live_owner_%s_390.png' % sub))
            pg.locator('#dOwnerPane .d-owncard.open .a-tog').first.click()
            pg.wait_for_timeout(400)
        ox = over_x(pg)
        ok('%s — 390px 가로 넘침 0' % name, ox['sw'] <= 390 and not ox['bad'], ox)
        pg.click('#dOwnerPane .d-sub-h .back')
        pg.wait_for_timeout(500)

    print('[live] 언어 전환 (로컬만)')
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(900)
    th_bar = pg.inner_text('#ddRole .d-bar .primary').strip()
    ok('태국어 하단 버튼 = 📥 สร้าง+แชร์ไฟล์ Excel', th_bar == '📥 สร้าง+แชร์ไฟล์ Excel', th_bar)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(700)

    writes = pg.evaluate("window.__lsKeys.slice()")
    ok('화면 조작 중 저장 호출(lsSet) 0회 — 운영 데이터 무변경', len(writes) == 0, writes)

    snap_after = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 후:', digest(snap_after))
    ok('Firestore 스냅샷 전/후 동일 (items·daylog·kv·cs)', snap_before == snap_after, digest(snap_after))
    ctx.close()

    print('[live] 직원 1515 — 무변경 확인')
    ctx_s = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                           device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    ps = ctx_s.new_page()
    ps.on('pageerror', lambda e: ERRS.append('staff pageerror: %s' % e))
    ps.on('console', lambda m: ERRS.append('staff console: %s' % m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
    unlock(ps, '1515')
    sm = ps.evaluate("""() => ({
      role: document.querySelector('#ddRole').getAttribute('data-role'),
      bar: Array.from(document.querySelectorAll('#ddRole .d-bar > button')).map(e => e.innerText.trim()),
      own: document.querySelectorAll('#ddRole .d-owncard').length,
      undo: document.querySelectorAll('#ddRole [data-act="undo"]').length,
      undobar: document.querySelectorAll('#ddRole #dUndo').length,
      tiles: document.querySelectorAll('#ddRole .d-tile').length
    })""")
    ok('직원 하단 버튼 그대로 = ✅ 오늘 송장 등록 완료 · 📥 CJ 송장 엑셀',
       sm['role'] == 'staff' and sm['bar'] == ['✅ 오늘 송장 등록 완료', '📥 CJ 송장 엑셀'] and sm['tiles'] == 3, sm)
    ok('직원 화면 — 통일 카드 0 · 복구 버튼 0 · 복구 줄 0',
       sm['own'] == 0 and sm['undo'] == 0 and sm['undobar'] == 0, sm)
    ps.click('#ddRole .d-tile[data-board="ship"]')
    ps.wait_for_timeout(800)
    st = ps.evaluate("""() => {
      const list = document.querySelector('#dLbody_ship');
      const first = list ? list.querySelector('.d-who') : null;
      return { who: list ? list.querySelectorAll('.d-who').length : 0,
               own: list ? list.querySelectorAll('.d-owncard').length : 0,
               togs: list ? list.querySelectorAll('.a-tog').length : 0 };
    }""")
    if not st['who']:
        print('     (직원 발송 요청 지금 0건 — 옛 카드는 로컬 v25 테스트에서 확인)')
    else:
        ok('직원 발송 요청 = 옛 카드(.d-who) 그대로 · 2칸 토글 없음', st['own'] == 0 and st['togs'] == 0, st)
    if st['who']:
        ps.locator('#dLbody_ship .d-who .d-who-head').first.click()
        ps.wait_for_timeout(500)
        sh = ps.evaluate("""() => Array.from(document.querySelectorAll('#dLbody_ship .d-who.open .d-wacts button'))
          .map(b => b.innerText.trim())""")
        ok('직원 카드에 📦 보류 유지 (v22 그대로)', any('보류' in t for t in sh), sh)
    ox = over_x(ps)
    ok('직원 화면 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx_s.close()
    br.close()

print('\n콘솔/페이지 오류: %d건' % len(ERRS))
for e in ERRS[:10]:
    print('  -', e)
print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
if FAIL or ERRS:
    for f in FAIL:
        print('  ❌', f)
    raise SystemExit(1)
print('모두 통과 ✅')
