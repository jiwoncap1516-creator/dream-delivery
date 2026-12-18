#!/usr/bin/env python3
"""v24 라이브 읽기 전용 확인 — 사장님(3535) 전용 개편 (배포본 · 390px)

· 누르는 것: 타일/목록 열기·닫기 · 📂 주소 보관함 열기/닫기 · 검색어 없음 · 카드 체크(로컬만) ·
  📄 원본 · 🤖 AI 분석 펼침/접기 · 사장 확인 카드 펼침/접기 · 언어 전환.
· **누르지 않는 것**: ✅ 확인 처리(owner-ok) · ✏️ 수정 저장 · 삭제 · 보류 · 💾 확인건 보관 ·
  ↩️ 복구 · 📥 엑셀파일생성+공유 / CJ 송장엑셀+공유 · 🌙 오늘 마감 · 보드에 추가.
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
    print(('  ✅ ' if val else '  ❌ ') + label + ((' — ' + str(extra)) if extra and not val else ''))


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
    sw = pg.request.get(URL + 'sw.js?x=live24').text()
    html = pg.request.get(URL + 'index.html?x=live24').text()
    ok('sw.js = dream-delivery-v24', "const CACHE = 'dream-delivery-v24'" in sw)
    ok('index.html 에 v24 코드', all(x in html for x in ['arch-confirmed', 'revopen', 'cjShareFiles', 'navigator.share', 'arch_own_t', 'd-revcard']))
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
      save: (() => { const b = document.querySelector('#ddRole .d-savebtn'); return b ? { t: b.innerText.replace(/\\n/g, ' ').trim(), dis: !!b.disabled } : null; })(),
      chips: Array.from(document.querySelectorAll('#dChips .d-chip')).map(e => e.innerText.replace(/\\n/g, ' ')),
      archBtn: (document.querySelector('#ddRole .d-archbtn') || {}).innerText ? document.querySelector('#ddRole .d-archbtn').innerText.replace(/\\n/g, ' ').trim() : '',
      revN: document.querySelectorAll('#dLbody_rev .d-ord').length,
      revCard: (() => {
        const c = document.querySelector('#dLbody_rev .d-ord');
        if (!c) return null;
        return { top: c.querySelector('.a-top').innerText.replace(/\\n/g, ' | '),
                 tog: (c.querySelector('.a-tog') || {}).innerText.replace(/\\n/g, ' | ') || '',
                 ok: (c.querySelector('[data-act="owner-ok"]') || {}).innerText.trim(),
                 edit: (c.querySelector('[data-act="edit"]') || {}).innerText.trim(),
                 hasKv: !!c.querySelector('.d-kv'),
                 exp: c.querySelectorAll('.a-exp').length };
      })(),
      nTiles: document.querySelectorAll('#ddRole .d-tile').length
    })""")
    ok('사장님 모드', info['role'] == 'owner', info['role'])
    ok('하단 왼쪽 = 📥 엑셀파일생성+공유 (개수 붙음)', info['bar'][0].startswith('📥 엑셀파일생성+공유'), info['bar'])
    ok('하단 오른쪽 = 🌙 오늘 마감', info['bar'][1] == '🌙 오늘 마감', info['bar'])
    ship_n = 0
    for ch in info['chips']:
        if '송장 대상' in ch:
            ship_n = int(ch.strip().split()[0])
    ok('💾 확인건 보관 골드 알약 = 송장 대상 건수', info['save'] is not None and '확인건 보관' in info['save']['t']
       and info['save']['t'].split()[-1] == str(ship_n), (info['save'], ship_n))
    ok('📁 주소 보관함 버튼', '주소 보관함' in info['archBtn'], info['archBtn'])
    ox = over_x(pg)
    ok('라이브 사장 메인 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.screenshot(path=os.path.join(SHOTS, 'v24_live_owner_390.png'))

    if info['revN'] > 0:
        rc = info['revCard']
        ok('사장 확인 카드 개편 — 토글 📄 원본 · 🤖 AI 분석', '📄 원본 · 🤖 AI 분석' in rc['tog'], rc)
        ok('✅ 확인 처리 · ✏️ 수정 버튼', '확인 처리' in rc['ok'] and '수정' in rc['edit'], rc)
        ok('기본 접힘 (a-exp 0)', rc['exp'] == 0)
        pg.locator('#dLbody_rev .d-ord .a-tog').first.click()
        pg.wait_for_timeout(500)
        exp = pg.evaluate("""() => {
          const c = document.querySelector('#dLbody_rev .d-ord.open');
          if (!c) return { missing: true };
          const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
          if (!o || !a) return { missing: true };
          const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
          const im = o.querySelector('img.a-photo');
          return { side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12, orig: o.innerText.slice(0, 60).replace(/\\n/g, ' | '),
                   ai: a.innerText.slice(0, 120).replace(/\\n/g, ' | '), img: im ? im.naturalWidth : 0 };
        }""")
        ok('펼침 — 원본 | AI 분석 2칸 나란히', exp.get('side') is True, exp)
        ok('원본/AI 내용 있음', ('원본' in exp.get('orig', '')) and ('이름' in exp.get('ai', '') or '전화' in exp.get('ai', '')), exp)
        pg.screenshot(path=os.path.join(SHOTS, 'v24_live_owner_review_open_390.png'))
        pg.locator('#dLbody_rev .d-ord .a-tog').first.click()
        pg.wait_for_timeout(350)
    else:
        print('     (지금 사장 확인 대기 0건 — 카드 펼침 확인은 로컬 v24 테스트에서 109건으로 확인)')

    print('[live] 📂 주소 보관함 (열기 → 펼치기 → 체크(로컬만) → 해제 → 닫기)')
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=15000)
    pg.wait_for_timeout(600)
    am = pg.evaluate("""() => ({
      title: document.querySelector('#dAScrim .r-title').innerText,
      cards: document.querySelectorAll('#dAScrim .a-pick').length,
      dates: Array.from(document.querySelectorAll('#dAScrim .a-dayrow')).map(e => e.innerText.replace(/\\n/g, ' ')).slice(0, 5),
      selCnt: document.querySelector('#dAScrim .a-cnt').innerText.replace(/\\n/g, ' '),
      ft: Array.from(document.querySelectorAll('#dAFt button')).map(e => ({ t: e.innerText.trim(), d: !!e.disabled })),
      hasChk: document.querySelectorAll('#dAScrim .a-chk').length,
      hasTog: document.querySelectorAll('#dAScrim .a-tog').length,
      days: document.querySelectorAll('#dAScrim .a-dayrow').length
    })""")
    ok('제목 = 📂 주소 보관함', am['title'] == '📂 주소 보관함', am['title'])
    ok('날짜별 묶음 있음', am['days'] >= 1 and len(am['dates']) >= 1, am['dates'])
    ok('카드마다 체크박스·토글', am['cards'] > 0 and am['hasChk'] == am['cards'] and am['hasTog'] == am['cards'], am)
    ok('처음엔 0건 선택 · 하단 버튼 비활성',
       f"총 {am['cards']}건" == am['selCnt'] and all(b['d'] for b in am['ft']), (am['selCnt'], am['ft']))
    ok('하단 버튼 = ↩️ 복구 (0건) · 📥 CJ 송장엑셀+공유 (0건)',
       am['ft'][0]['t'] == '↩️ 복구 (0건)' and am['ft'][1]['t'] == '📥 CJ 송장엑셀+공유 (0건)', am['ft'])
    # 첫 카드 펼침
    pg.locator('#dAScrim .a-pick .a-tog').first.click()
    pg.wait_for_timeout(600)
    aexp = pg.evaluate("""() => {
      const c = document.querySelector('#dAScrim .a-pick .a-card.open');
      if (!c) return { missing: true };
      const o = c.querySelector('.a-orig'), a = c.querySelector('.a-ai');
      if (!o || !a) return { missing: true };
      const ro = o.getBoundingClientRect(), ra = a.getBoundingClientRect();
      const im = o.querySelector('img.a-photo');
      return { side: ro.x < ra.x && Math.abs(ro.y - ra.y) < 12,
               origLen: o.innerText.trim().length, aiText: a.innerText.slice(0, 100).replace(/\\n/g, ' | '),
               photo: im ? im.naturalWidth : 0, tog: c.querySelector('.a-tog').innerText.replace(/\\n/g, ' | ') };
    }""")
    ok('카드 펼침 — 원본 | AI 분석 2칸 나란히', aexp.get('side') is True, aexp)
    ok('펼친 카드에 원본/AI 내용 (사진은 있으면 로드)', aexp.get('origLen', 0) > 5 and 'AI 분석' in aexp.get('aiText', ''), aexp)
    # 체크박스 (로컬 선택만) → 1건 선택 · 하단 활성 → 해제
    pg.locator('#dAScrim .a-pick .a-chk').first.click()
    pg.wait_for_timeout(250)
    sel1 = pg.evaluate("""() => ({
      cnt: document.querySelector('#dAScrim .a-cnt').innerText.replace(/\\n/g, ' '),
      cls: document.querySelector('#dAScrim .a-all').className,
      bx: document.querySelector('#dAScrim .a-all .bx').innerText,
      t: Array.from(document.querySelectorAll('#dAFt button')).map(e => e.innerText.trim()),
      d: Array.from(document.querySelectorAll('#dAFt button')).map(e => !!e.disabled)
    })""")
    ok('1건 체크 → 1/N 선택 · 전체 선택 `–` · 하단 버튼 활성',
       sel1['cnt'].startswith('1/') and 'part' in sel1['cls'] and sel1['bx'] == '–' and
       not sel1['d'][0] and not sel1['d'][1] and '(1건)' in sel1['t'][0], sel1)
    pg.screenshot(path=os.path.join(SHOTS, 'v24_live_owner_archive_390.png'))
    pg.locator('#dAScrim .a-pick .a-chk').first.click()
    pg.wait_for_timeout(250)
    ok('해제하면 0건 · 하단 버튼 다시 비활성', pg.eval_on_selector_all('#dAFt button[disabled]', 'e => e.length') == 2)
    ox = over_x(pg)
    ok('라이브 보관함 팝업 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(300)
    ok('닫기 → 팝업 사라짐', pg.evaluate("!document.querySelector('#dAScrim')"))

    # 언어 전환 (로컬만)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    th_bar = pg.inner_text('#ddRole .d-bar .primary').strip()
    ok('태국어 하단 버튼 = 📥 สร้าง+แชร์ไฟล์ Excel', th_bar == '📥 สร้าง+แชร์ไฟล์ Excel', th_bar)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(600)

    writes = pg.evaluate("window.__lsKeys.slice()")
    ok('화면 조작 중 저장 호출(lsSet) 0회 — 운영 데이터 무변경', len(writes) == 0, writes)

    snap_after = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 후:', digest(snap_after))
    ok('Firestore 스냅샷 전/후 동일 (items·daylog·kv·cs)', snap_before == snap_after, digest(snap_after))
    ctx.close()

    # 직원 1515 — 무변경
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
      save: document.querySelectorAll('#ddRole .d-savebtn').length,
      tiles: document.querySelectorAll('#ddRole .d-tile').length
    })""")
    ok('직원 하단 버튼 그대로 = ✅ 오늘 송장 등록 완료 · 📥 CJ 송장 엑셀',
       sm['role'] == 'staff' and sm['bar'] == ['✅ 오늘 송장 등록 완료', '📥 CJ 송장 엑셀'] and sm['tiles'] == 3, sm)
    ok('직원 화면에 💾 확인건 보관 없음', sm['save'] == 0)
    ps.click('#ddRole .d-archbtn')
    ps.wait_for_selector('#dAScrim .d-sheet', timeout=15000)
    ps.wait_for_timeout(400)
    sa = ps.evaluate("""() => ({
      title: document.querySelector('#dAScrim .r-title').innerText,
      pick: document.querySelectorAll('#dAScrim .a-pick').length,
      chk: document.querySelectorAll('#dAScrim .a-chk').length,
      ft: document.querySelectorAll('#dAFt, .a-ft').length,
      arrows: document.querySelectorAll('#dAList .d-arrow').length
    })""")
    ok('직원 주소 보관함 v21 그대로 (📁 주소 보관함 · 체크/하단바 없음)',
       sa['title'] == '📁 주소 보관함' and sa['pick'] == 0 and sa['chk'] == 0 and sa['ft'] == 0 and sa['arrows'] > 0, sa)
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
