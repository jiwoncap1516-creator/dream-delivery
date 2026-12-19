#!/usr/bin/env python3
"""v26 라이브 읽기 전용 확인 — 🔧 fbcs_hidden 서버 동기화(삭제·복구) · 사장 PIN 변경 dd_pin_ok (배포본 · 390px)

· 누르는 것: 보드 타일 열기/닫기 · 카드 펼침/접기 · 서브 탭 · 언어 전환(로컬만) · ⚙️ 설정 열기(내용 보기만).
· **누르지 않는 것**: 🗑️ 삭제 · ↩️ 복구 · ✅ 확인 처리 · ✏️ 수정 저장 · 📦 킵 해제 · ✅ 입금 확인/미입금 ·
  💾 확인건 보관 · 📥 엑셀파일생성+공유 · CJ 송장엑셀 · 🌙 오늘 마감 · 보드에 추가 · CS 단계 버튼 · 비밀번호 변경 저장.
  → Firestore 에 쓰는 동작은 하나도 하지 않는다.
· 운영 데이터 무변경 확인: 작업 전/후 Firestore `shops/dream-delivery/{items,daylog,kv,cs}` 문서
  id+시각 스냅샷을 비교하고, 화면 조작 중 `lsSet`(저장 호출)이 0회인지 확인한다.
"""
import hashlib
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
  const hdoc = await fsMod.getDoc(fsMod.doc(db, 'shops', 'dream-delivery', 'kv', 'fbcs_hidden'));
  out.__hidden = hdoc.exists() ? (JSON.parse((hdoc.data() || {}).v || '[]').length + '') : 'none';
  return out;
}"""


def digest(snap):
    return {k: (len(v.split('|')) if v and k != '__hidden' else v,
                hashlib.md5((v or '').encode()).hexdigest()[:10]) for k, v in snap.items()}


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
    sw = pg.request.get(URL + 'sw.js?x=live26').text()
    html = pg.request.get(URL + 'index.html?x=live26').text()
    ok('sw.js = dream-delivery-v26', "const CACHE = 'dream-delivery-v26'" in sw)
    ok('index.html 에 v26 코드 (drSetHidden · okNow === prevOwner)',
       all(x in html for x in ['function drSetHidden', "lsSet('fbcs_hidden', raw)", 'okNow === prevOwner']))
    ok("index.html 직접 fbcs_hidden setItem 은 drSetHidden 폴백 1곳뿐",
       html.count("localStorage.setItem('fbcs_hidden'") == 1)
    local_idx = md5s(os.path.join(BASE, 'index.html'))
    local_sw = md5s(os.path.join(BASE, 'sw.js'))
    ok('index.html md5 로컬 = 배포본', hashlib.md5(html.encode('utf-8')).hexdigest() == local_idx, local_idx)
    ok('sw.js md5 로컬 = 배포본', hashlib.md5(sw.encode('utf-8')).hexdigest() == local_sw, local_sw)

    unlock(pg, '3535')
    state = pg.evaluate("window.DDCloud && DDCloud.state()")
    ok('클라우드 연결 = live', state == 'live', state)
    ok('인라인 스크립트에 drSetHidden (실제 돌아가는 v26 코드)', pg.evaluate("document.documentElement.innerHTML.indexOf('function drSetHidden') >= 0"))

    snap_before = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 전:', digest(snap_before))
    pg.evaluate("""() => {
      window.__lsKeys = [];
      var orig = window.lsSet;
      window.lsSet = function (k) { window.__lsKeys.push(k); return orig.apply(this, arguments); };
    }""")

    print('[live] 사장님 3535 · 390px — 읽기 전용 조작')
    info = pg.evaluate("""() => ({
      role: document.querySelector('#ddRole').getAttribute('data-role'),
      tiles: Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|')),
      revN: document.querySelectorAll('#dLbody_rev .d-ord').length,
      revActs: (() => {
        const c = document.querySelector('#dLbody_rev .d-ord');
        return c ? Array.from(c.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()) : [];
      })()
    })""")
    ok('사장님 모드', info['role'] == 'owner', info['role'])
    ok('보드 타일 3개 (CS · 킵 · 발송)', len(info['tiles']) == 3, info['tiles'])
    print('     사장 확인 카드:', info['revN'], '| 카드 버튼:', info['revActs'])
    if info['revActs']:
        ok('사장 확인 카드 = ✅ 확인 처리 · ✏️ 수정 · ↩️ 복구 · 🗑️ 삭제',
           len(info['revActs']) == 4 and '확인 처리' in info['revActs'][0] and '복구' in info['revActs'][2] and
           '삭제' in info['revActs'][3], info['revActs'])
    pg.screenshot(path=os.path.join(SHOTS, 'v26_live_owner_390.png'))

    for kind, title in (('keep', '📦 킵 요청'), ('ship', '🚚 발송 요청')):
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
          return { n: cards.length,
                   acts: first ? Array.from(first.querySelectorAll('.d-acts button')).map(b => b.innerText.trim()) : [] };
        }""", kind)
        print('     [%s] 카드 %d · 버튼 %s' % (title, m.get('n', 0), m.get('acts')))
        if m.get('n', 0):
            ok('%s 카드에 ↩️ 복구 · 🗑️ 삭제 버튼' % title,
               any('복구' in a for a in m['acts']) and any('삭제' in a for a in m['acts']), m['acts'])
            pg.locator('#dLbody_%s .d-owncard .a-tog' % kind).first.click()
            pg.wait_for_timeout(500)
            pg.locator('#dLbody_%s .d-owncard.open .a-tog' % kind).first.click()
            pg.wait_for_timeout(300)
        pg.evaluate("""(kind) => {
          const t = document.querySelector('#ddRole .d-tile[data-board="' + kind + '"]');
          if (t && t.getAttribute('aria-expanded') === 'true') t.click();
        }""", kind)
        pg.wait_for_timeout(400)

    for sub, name in (('pay', '💰 입금'), ('cs', '💬 CS')):
        pg.click('#dSubs button[data-sub="%s"]' % sub)
        pg.wait_for_timeout(600)
        n = pg.evaluate("document.querySelectorAll('#dOwnerPane .d-owncard').length")
        print('     [%s] 카드 %d' % (name, n))
        if n:
            pg.locator('#dOwnerPane .d-owncard .a-tog').first.click()
            pg.wait_for_timeout(400)
            pg.locator('#dOwnerPane .d-owncard.open .a-tog').first.click()
            pg.wait_for_timeout(300)
        pg.click('#dOwnerPane .d-sub-h .back')
        pg.wait_for_timeout(400)

    # ⚙️ 설정 열기 — 내용만 보고 닫기 (저장 버튼 누르지 않음)
    pg.locator('#ddRole [data-act="gear"]').click()
    pg.wait_for_timeout(500)
    st = pg.evaluate("""() => ({
      open: !document.getElementById('ddSettings').hidden,
      ownerPinInputs: !!document.getElementById('ddOwPin1') && !!document.getElementById('ddOwPin2'),
      saveBtn: (document.getElementById('ddOwPinSave') || {}).innerText || ''
    })""")
    ok('⚙️ 설정 열림 · 사장 비밀번호 칸 · 저장 버튼 (누르지 않음)',
       st['open'] and st['ownerPinInputs'] and '사장' in st['saveBtn'], st)
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)

    print('[live] 언어 전환 (로컬만)')
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(800)
    th_bar = pg.inner_text('#ddRole .d-bar .primary').strip()
    ok('태국어 하단 버튼 유지', th_bar == '📥 สร้าง+แชร์ไฟล์ Excel', th_bar)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(600)

    writes = pg.evaluate("window.__lsKeys.slice()")
    ok('화면 조작 중 저장 호출(lsSet) 0회 — 운영 데이터 무변경', len(writes) == 0, writes)

    snap_after = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 후:', digest(snap_after))
    ok('Firestore 스냅샷 전/후 동일 (items·daylog·kv·cs + kv/fbcs_hidden)',
       snap_before == snap_after, digest(snap_after))
    ctx.close()

    print('[live] 직원 1515 — 읽기 전용 확인')
    ctx_s = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                           device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    ps = ctx_s.new_page()
    ps.on('pageerror', lambda e: ERRS.append('staff pageerror: %s' % e))
    ps.on('console', lambda m: ERRS.append('staff console: %s' % m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
    unlock(ps, '1515')
    role = ps.evaluate("document.querySelector('#ddRole').getAttribute('data-role')")
    ok('직원 모드', role == 'staff', role)
    sb = ps.evaluate(SNAPSHOT_JS)
    ps.evaluate("""() => {
      window.__lsKeys = [];
      var orig = window.lsSet;
      window.lsSet = function (k) { window.__lsKeys.push(k); return orig.apply(this, arguments); };
    }""")
    ps.click('#ddRole .d-tile[data-board="ship"]')
    ps.wait_for_timeout(700)
    stf = ps.evaluate("""() => {
      const list = document.querySelector('#dLbody_ship');
      return { n: list ? list.querySelectorAll('.d-who').length : 0 };
    }""")
    print('     직원 발송 요청 카드:', stf['n'])
    if stf['n']:
        ps.locator('#dLbody_ship .d-who .d-who-head').first.click()
        ps.wait_for_timeout(500)
        delb = ps.evaluate("document.querySelectorAll('#dLbody_ship .d-who.open [data-act=\\"del-item\\"]').length")
        ok('직원 발송 요청 카드 펼치면 🗑️ 삭제 버튼 있음 (누르지 않음)', delb >= 1, delb)
    w2 = ps.evaluate("window.__lsKeys.slice()")
    ok('직원 화면 조작 중 lsSet 0회', len(w2) == 0, w2)
    sa = ps.evaluate(SNAPSHOT_JS)
    ok('직원 화면 조작 전/후 Firestore 동일', sb == sa, digest(sa))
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
