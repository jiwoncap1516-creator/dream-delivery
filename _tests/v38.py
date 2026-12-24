#!/usr/bin/env python3
"""🔧 드림택배 v38 로컬 점검 — 첫 화면 = 항상 직원 3버튼 허브 (사장 모드는 🔒 자물쇠로)

① 새 기기: PIN 게이트 정상 (틀린 번호 거부 · 3535→사장 / 1515→직원 허브)
② PIN 통과된 기기를 새로 열기(새로고침) → 이전 dd_role=owner · v.stab=pack/cs · CS 팝업 ·
   지난 날짜를 저장해 두어도 **항상 직원 3버튼 허브(1 아침포장 · 2 CS · 3 택배입력)**로 시작
③ 열린 상태에서 🔒 → 3535 사장 모드 정상 진입 · 사장 모드로 쓰는 동안 유지(입력·보기 상태 안 날아감)
④ 다시 새로고침 → 다시 직원 3버튼 허브
⑤ v37 회귀: `포장 완료` 라벨 · 틱톡 상단 · 19px · ☰ 메뉴 · 🔒 그대로
· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
"""
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ddv35', os.path.join(HERE, 'v35.py'))
v35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v35)
from playwright.sync_api import sync_playwright  # noqa: E402

SHOTS = '/workspace/work/dd_v38_shots/local'
os.makedirs(SHOTS, exist_ok=True)

PASS, FAIL, ERRS, CONS = [], [], [], []
TODAY_LBL = '2026/12/25 (금)'


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:500]) if extra and not val else ''))


def attach(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        loc = (m.location or {}).get('url', '')
        if m.type == 'error' and ('ERR_FAILED' not in m.text and 'ERR_ABORTED' not in m.text):
            if 'ERR_UNKNOWN_URL_SCHEME' in m.text and 'ddphoto' in loc:
                return   # 테스트 씨드 사진이 IndexedDB 로 옮기기 전 잠간 보이는 표시 — 검사용 씨드 탓
            CONS.append('%s console: %s @%s' % (tag, m.text[:200], loc[:120]))
    pg.on('console', oncon)


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


HUB_JS = r"""() => {
  const root = document.getElementById('ddRole');
  const hub = document.getElementById('dStaffHub');
  const pack = document.getElementById('dStaffPack');
  const cs = document.getElementById('dStaffCs');
  const inp = document.getElementById('dStaffInput');
  const vis = e => { if (!e) return false; const b = e.getBoundingClientRect(); const s = getComputedStyle(e); return !e.hidden && b.width > 0 && b.height > 0 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const bigs = Array.from(document.querySelectorAll('#dStaffHub .big')).map(b => ({
    go: b.getAttribute('data-go'), num: (b.querySelector('.bnum') || {}).innerText || '', txt: (b.querySelector('.bt') || {}).innerText || '',
    sub: (b.querySelector('.bs') || {}).innerText || '', cnt: (b.querySelector('.bcnt') || {}).innerText || ''
  }));
  return {
    role: root ? root.getAttribute('data-role') : '', roleAttr: document.documentElement.getAttribute('data-dd-role') || '',
    hubVis: vis(hub), packVis: vis(pack), csVis: vis(cs), inputVis: vis(inp),
    bigs: bigs, scrim: !!document.getElementById('dRScrim'),
    date: (document.getElementById('dDateLbl') || {}).innerText || '',
    badge: (document.querySelector('.d-hd-s .d-role') || {}).innerText || '',
    lock: !!document.querySelector('#ddRole .d-lock'),
    gateOn: document.getElementById('pinGate') ? document.getElementById('pinGate').classList.contains('on') : false,
    aux: Array.from(document.querySelectorAll('#dStaffHub .aux button, #dStaffHub .aux .auxb')).map(b => (b.innerText || '').trim()),
    ls: { role: localStorage.getItem('dd_role') || '', ok: localStorage.getItem('dd_pin_ok') || '', own: localStorage.getItem('dd_pin_owner_local') || '',
          staff: localStorage.getItem('dd_pin_local') || '', view: localStorage.getItem('dd_view_v1') || '' }
  };
}"""


def hub(pg):
    return pg.evaluate(HUB_JS)


def type_pin(pg, pin, wait=80):
    for ch in pin:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(wait)


def wait_hub(pg):
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_selector('#dStaffHub .big', timeout=25000)
    pg.wait_for_timeout(1200)


def main():
    # ── [0] 버전 · 캐시 ──
    print('\n[0] v38 버전 · 캐시')
    idx = open(os.path.join(v35.BASE, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(v35.BASE, 'sw.js'), encoding='utf-8').read()
    ok('index.html <meta app-version> = v38', '<meta name="app-version" content="v38" />' in idx)
    ok('index.html <html data-app-version="v38">', 'data-app-version="v38"' in idx)
    ok('sw.js 캐시 = dream-delivery-v38', "const CACHE = 'dream-delivery-v38';" in sw)
    ok('v37 기능 유지 (포장 완료 · v37 사전 · 아이콘 ?v=icon1)', all(x in idx for x in ("v37_pack_done: '포장 완료'", 'icon-192.png?v=icon1')))

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        ctx = v35.mkctx(br)
        pg = ctx.new_page()
        attach(pg, 'v38')

        # ══════════ [1] 새 기기 — PIN 게이트 정상 ══════════
        print('\n[1] 새 기기 — PIN 게이트 (틀린 번호 거부 → 1515 직원 허브)')
        pg.goto(v35.URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        pg.evaluate(v35.SEED, {'items': v35.TODAY_ITEMS, 'cs': v35.CS, 'dlogs': v35.DLOGS})
        pg.reload(wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=25000)
        ok('새 기기 — 잠금 화면(PIN 게이트) 먼저', pg.evaluate("document.getElementById('pinGate').classList.contains('on')"))
        type_pin(pg, '1234')
        pg.wait_for_timeout(500)
        ok('틀린 번호 1234 — 게이트 유지 · 오류 문구', pg.evaluate("document.getElementById('pinGate').classList.contains('on')") and '달라' in (pg.evaluate("(document.getElementById('pinMsg')||{}).textContent||''")))
        type_pin(pg, '1515')
        wait_hub(pg)
        h = hub(pg)
        ok('1515 → 직원 모드 · 직원 3버튼 허브 보임', h['role'] == 'staff' and h['hubVis'] and not h['packVis'], (h['role'], h['hubVis'], h['packVis']))
        ok('허브 큰 버튼 3개 = 1 아침포장 · 2 CS · 3 택배입력', [b['go'] for b in h['bigs']] == ['pack', 'cs', 'input'] and [b['num'] for b in h['bigs']] == ['1', '2', '3']
           and '아침포장' in h['bigs'][0]['txt'] and 'CS' in h['bigs'][1]['txt'] and '택배입력' in h['bigs'][2]['txt'], h['bigs'])
        ok('허브 모양 = 지원님 보낸 사진과 같음 (번호 1·2·3 · 아침포장 · CS · 택배입력)', [b['num'] for b in h['bigs']] == ['1', '2', '3'] and h['bigs'][0]['txt'] == '📦 아침포장' and h['bigs'][2]['txt'] == '✍️ 택배입력', h['bigs'])
        ok('허브 보조 버튼 3개 (킵 · 발송요청 · 보관함) · 🔒 있음', len(h['aux']) == 3 and h['lock'], h['aux'])
        ok('날짜 바 오늘 = %s' % TODAY_LBL, h['date'] == TODAY_LBL, h['date'])
        ok('localStorage dd_role = staff', h['ls']['role'] == 'staff', h['ls']['role'])
        shot(pg, 'v38_local_start_hub_390.png')

        # ══════════ [2] 탭 이동 + 이전 화면 저장 → 새로고침 = 허브 ══════════
        print('\n[2] ① 아침포장 → 새로고침 → 다시 직원 3버튼 허브 (v37 회귀 포함)')
        pg.click('#dStaffHub .big[data-go="pack"]')
        pg.wait_for_selector('#dStaffPack:not([hidden])', timeout=20000)
        pg.wait_for_timeout(900)
        h2 = hub(pg)
        v2 = json.loads(h2['ls']['view'] or '{}')
        ok('1 아침포장 탭 — dStaffPack 보임 · dStaffHub 숨김 · 저장된 stab = pack', h2['packVis'] and not h2['hubVis'] and v2.get('stab') == 'pack', (h2['packVis'], h2['hubVis'], v2.get('stab')))

        # 이전에 보던 상태를 일부러 남긴다: stab=cs + CS 큰 팝업 열림 + 지난 날짜 + 검색어
        pg.evaluate("""() => {
          const v = JSON.parse(localStorage.getItem('dd_view_v1') || '{}');
          v.role = 'staff'; v.stab = 'cs'; v.rpop = true; v.vd = '2026-12-23'; v.ksq = 'abc'; v.shq = 'xyz';
          localStorage.setItem('dd_view_v1', JSON.stringify(v));
        }""")
        pg.reload(wait_until='domcontentloaded')
        wait_hub(pg)
        h3 = hub(pg)
        v3 = json.loads(h3['ls']['view'] or '{}')
        ok('새로고침 → 직원 3버튼 허브로 시작 (stab=cs 저장 무시)', h3['role'] == 'staff' and h3['hubVis'] and not h3['csVis'] and len(h3['bigs']) == 3, (h3['role'], h3['hubVis'], h3['csVis']))
        ok('이전 CS 팝업(rpop)·지난 날짜(vd) 안 되살아남 · 오늘 날짜', (not h3['scrim']) and h3['date'] == TODAY_LBL, (h3['scrim'], h3['date']))
        ok('저장된 화면도 stab = hub 로 갱신', v3.get('stab') == 'hub' and not v3.get('rpop') and not v3.get('vd'), {k: v3.get(k) for k in ('stab', 'rpop', 'vd')})

        # ══════════ [2b] v37 회귀 — 가짜 자료로 ① 아침포장 카드 라벨·19px ══════════
        print('\n[2b] v37 회귀 — ① 아침포장 카드 (포장 완료 라벨 · 틱톡 위 · 19px · ☰ 메뉴)')
        ctx3 = v35.mkctx(br)
        pg3 = ctx3.new_page()
        attach(pg3, 'v37-reg')
        # v35 씨드는 12/24 기준 — 오늘(12/25)에 맞게 날짜만 하루씩 옮긴다
        def shifted(o):
            s = json.dumps(o, ensure_ascii=False)
            for a, b in ((v35.TODAY, '2026-12-25'), (v35.YDAY, '2026-12-24'), (v35.D22, '2026-12-23'), (v35.D18, '2026-12-19')):
                s = s.replace(a, b)
            return json.loads(s)
        pg3.goto(v35.URL, wait_until='domcontentloaded')
        pg3.wait_for_selector('#pinGate.on', timeout=25000)
        pg3.evaluate(v35.SEED, {'items': shifted(v35.TODAY_ITEMS), 'cs': shifted(v35.CS), 'dlogs': shifted(v35.DLOGS)})
        pg3.reload(wait_until='domcontentloaded')
        pg3.wait_for_selector('#pinGate.on', timeout=25000)
        pg3.evaluate("""(arg) => { window.DDCloud.readShopColl = function (shop, coll) { return Promise.resolve(arg[coll] || []); }; }""", shifted(v35.FAKE))
        type_pin(pg3, '1515')
        wait_hub(pg3)
        ok('1515 로그인 (v35 방식) → 직원 3버튼 허브', hub(pg3)['hubVis'] and hub(pg3)['role'] == 'staff', hub(pg3)['role'])
        pg3.click('#dStaffHub .big[data-go="pack"]')
        pg3.wait_for_selector('#dStaffPack .v35-pcard, #dStaffPack .v35-packempty', timeout=20000)
        pg3.wait_for_timeout(900)
        ok('가짜 오늘 자료 — ① 아침포장 카드 보임', pg3.evaluate("document.querySelectorAll('#dStaffPack .v35-pcard').length") >= 1, pg3.evaluate("document.querySelectorAll('#dStaffPack .v35-pcard').length"))
        shot(pg3, 'v38_local_staff_pack_390.png')
        lb = pg3.evaluate("Array.from(new Set(Array.from(document.querySelectorAll('#dStaffPack .pchk-lb')).map(e => e.innerText.trim())))")
        ok('v37 유지 — 포장 완료 라벨', lb == ['포장 완료'], lb)
        ok('v37 유지 — ☰ 메뉴 버튼', pg3.evaluate("!!document.querySelector('#dStaffPack .v35-xbtn')"))
        fs = pg3.evaluate("""() => { const c = document.querySelector('#dStaffPack .v35-pcard'); if (!c) return null; const id = c.querySelector('.pc-name .pc-id'), pr = c.querySelector('.pc-price'); return { id: id ? getComputedStyle(id).fontSize : '', price: pr ? getComputedStyle(pr).fontSize : '' }; }""")
        ok('v37 유지 — 아이디·가격 19px', fs and fs['id'] == '19px' and fs['price'] == '19px', fs)
        need = pg3.evaluate("document.querySelectorAll('#dStaffPack .pchk-lb').length")
        ncar = pg3.evaluate("document.querySelectorAll('#dStaffPack .v35-pcard').length")
        ok('v37 유지 — 카드 전부 라벨 있음 (3장)', need == ncar and ncar == 3, (need, ncar))
        ctx3.close()

        # ══════════ [3] 🔒 → 3535 사장 모드 ══════════
        print('\n[3] 열린 화면 🔒 자물쇠 → 3535 사장 모드 전환 · 사용 중 유지')
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        ok('🔒 1탭 → PIN 게이트 열림', pg.evaluate("document.getElementById('pinGate').classList.contains('on')"))
        type_pin(pg, '3535')
        pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
        pg.wait_for_selector('#ddRole[data-role="owner"]', timeout=25000)
        pg.wait_for_selector('#dOwnerMain .v35-msg, #dOwnerMain .v35-packsum, #dOwnerMain .v35-packempty, #dOwnerMain .v35-pcard', timeout=30000)
        pg.wait_for_timeout(1200)
        o = pg.evaluate("""() => ({
          role: document.getElementById('ddRole').getAttribute('data-role'),
          axes: Array.from(document.querySelectorAll('#dModes .d-axis')).map(b => (b.innerText || '').replace(/\\n/g, ' ').trim()),
          mainVis: !!(document.getElementById('dOwnerMain') && !document.getElementById('dOwnerMain').hidden && document.getElementById('dOwnerMain').getBoundingClientRect().height > 0),
          badge: (document.querySelector('.d-hd-s .d-role') || {}).innerText || '',
          lsRole: localStorage.getItem('dd_role') || '', ok: localStorage.getItem('dd_pin_ok') || '', own: localStorage.getItem('dd_pin_owner_local') || '',
          view: localStorage.getItem('dd_view_v1') || ''
        })""")
        ok('3535 → 사장 모드 화면 (#ddRole data-role=owner · 사장 3축 · 사장 배지)', o['role'] == 'owner' and len(o['axes']) == 3 and o['mainVis'] and o['badge'] == '사장님', (o['role'], o['axes'], o['mainVis'], o['badge']))
        ok('사장 모드 — dd_role=owner · dd_pin_ok=사장 해시 저장', o['lsRole'] == 'owner' and o['ok'] == o['own'] and o['ok'] != '', (o['lsRole'], o['ok'][:8], o['own'][:8]))
        shot(pg, 'v38_local_owner_after_lock_390.png')
        # 사장 모드로 쓰는 동안(몇 초) 역할·화면 유지 — 입력 중 새로고침/전환 없음
        pg.wait_for_timeout(3500)
        o2 = pg.evaluate("""() => ({ role: document.getElementById('ddRole').getAttribute('data-role'), main: !!document.querySelector('#dOwnerMain .v35-msg, #dOwnerMain .v35-packsum, #dOwnerMain .v35-packempty, #dOwnerMain .v35-pcard'),
          viewRole: (JSON.parse(localStorage.getItem('dd_view_v1') || '{}')).role || '' })""")
        ok('사장 모드 3.5초 유지 — 역할·화면 그대로 · 저장된 view role=owner', o2['role'] == 'owner' and o2['main'] and o2['viewRole'] == 'owner', o2)
        # 사장 모드에서 다른 보기(③ CS 확인)로 이동해도 정상
        pg.click('#dModes .d-axis[data-view="cs"]')
        pg.wait_for_timeout(700)
        ok('사장 모드 ③ CS 확인 탭 이동 정상 (data-role=owner 유지)', pg.evaluate("document.getElementById('ddRole').getAttribute('data-role')") == 'owner' and pg.evaluate("!!document.querySelector('#dOwnerMain .v35-cs, #dOwnerMain .v35-packsum, #dOwnerMain .v35-packempty, #dOwnerMain .v35-csx, #dOwnerMain > *')"))

        # ══════════ [4] 사장 모드에서 새로고침 → 다시 직원 허브 ══════════
        print('\n[4] 사장 모드 상태에서 새로고침 → 다시 직원 3버튼 허브')
        before = pg.evaluate("() => ({ role: localStorage.getItem('dd_role'), ok: localStorage.getItem('dd_pin_ok'), own: localStorage.getItem('dd_pin_owner_local'), view: localStorage.getItem('dd_view_v1') })")
        ok('새로고침 직전 — dd_role=owner · dd_pin_ok 유효(사장 해시)', before['role'] == 'owner' and before['ok'] == before['own'] and before['ok'] != '', (before['role'], before['ok'][:8]))
        pg.reload(wait_until='domcontentloaded')
        wait_hub(pg)
        h4 = hub(pg)
        ok('사장 모드 새로고침 → 직원 3버튼 허브 (사장 아님)', h4['role'] == 'staff' and h4['hubVis'] and len(h4['bigs']) == 3 and h4['badge'] == '직원', (h4['role'], h4['hubVis'], len(h4['bigs']), h4['badge']))
        ok('게이트 안 뜸 · 오늘 날짜 · dd_role=staff 로 갱신', (not h4['gateOn']) and h4['date'] == TODAY_LBL and h4['ls']['role'] == 'staff', (h4['gateOn'], h4['date'], h4['ls']['role']))
        shot(pg, 'v38_local_owner_reload_to_hub_390.png')

        # ══════════ [5] v38 시나리오 그대로: dd_role=owner + v.stab=pack + 유효 dd_pin_ok → 새로 열기 = 허브 ══════════
        print('\n[5] dd_role=owner · v.stab=pack/cs/input/keep · 유효한 dd_pin_ok 저장 후 새로 열기')
        for vrole, stab in (('owner', 'pack'), ('staff', 'pack'), ('staff', 'cs'), ('staff', 'input'), ('staff', 'keep'), ('staff', 'ship')):
            pg.evaluate("""(a) => {
              localStorage.setItem('dd_role', 'owner');
              localStorage.setItem('dd_pin_ok', localStorage.getItem('dd_pin_owner_local') || '');
              const v = { v: 1, role: a[0], at: Date.now(), stab: a[1], otab: 'cs', oview: 'cs', osub: 'x', vd: '2026-12-23', rpop: true, aux: 'keep', ksq: 'q', shq: 'q', scrollY: 900 };
              localStorage.setItem('dd_view_v1', JSON.stringify(v));
            }""", [vrole, stab])
            pg.reload(wait_until='domcontentloaded')
            wait_hub(pg)
            hs = hub(pg)
            ok('v.role=%s · v.stab=%s · dd_role=owner 저장 → 새로 열기 = 직원 3버튼 허브' % (vrole, stab),
               hs['role'] == 'staff' and hs['hubVis'] and len(hs['bigs']) == 3 and (not hs['scrim']) and hs['date'] == TODAY_LBL and hs['badge'] == '직원',
               (hs['role'], hs['hubVis'], len(hs['bigs']), hs['scrim'], hs['date'], hs['badge']))

        # ══════════ [6] 직원 허브에서 2 CS · 3 택배입력 · ☰ 메뉴 회귀 ══════════
        print('\n[6] 허브 버튼 동작 — 2 CS · 3 택배입력 · ☰ 메뉴 → 허브')
        pg.click('#dStaffHub .big[data-go="cs"]')
        pg.wait_for_timeout(700)
        ok('2 CS → CS 화면 보임', pg.evaluate("(() => { const e = document.getElementById('dStaffCs'); return e && !e.hidden && e.getBoundingClientRect().height > 0; })()"))
        pg.click('#dStaffCs .v35-xbtn')
        pg.wait_for_timeout(500)
        ok('CS 화면 ☰ 메뉴 → 허브 복귀', hub(pg)['hubVis'])
        pg.click('#dStaffHub .big[data-go="input"]')
        pg.wait_for_timeout(500)
        ok('3 택배입력 → 입력 화면 보임 (#dBox)', pg.evaluate("(() => { const e = document.getElementById('dStaffInput'); const b = document.getElementById('dBox'); return e && !e.hidden && b && !b.hidden; })()"))
        pg.click('#dStaffInput .v35-xbtn')
        pg.wait_for_timeout(500)
        ok('택배입력 ☰ 메뉴 → 허브 복귀', hub(pg)['hubVis'])
        # 새로고침 → 또 허브
        pg.reload(wait_until='domcontentloaded')
        wait_hub(pg)
        ok('허브에서 새로고침 → 허브 유지', hub(pg)['hubVis'])

        # ══════════ [7] 320px 좁은 화면 넘침 · 오류 ══════════
        print('\n[7] 320px 넘침 · 콘솔/페이지 오류')
        ctx2 = v35.mkctx(br, 320, 700)
        pg2 = ctx2.new_page()
        attach(pg2, 'v38-320')
        pg2.goto(v35.URL, wait_until='domcontentloaded')
        pg2.wait_for_selector('#pinGate.on', timeout=25000)
        type_pin(pg2, '1515')
        wait_hub(pg2)
        ov = v35.overflow(pg2)
        ok('320px 직원 허브 가로 넘침 0', ov['sw'] <= ov['w'] and len(ov['bad']) == 0, ov)
        shot(pg2, 'v38_local_start_hub_320.png')
        ctx2.close()

        ok('페이지 오류(pageerror) 0', len(ERRS) == 0, ERRS[:5])
        ok('콘솔 오류 0 (차단된 외부 요청 제외)', len(CONS) == 0, CONS[:5])
        br.close()

    print('\n===== v38 로컬 결과: %d PASS · %d FAIL =====' % (len(PASS), len(FAIL)))
    if FAIL:
        print('FAILED:')
        for x in FAIL:
            print('  -', x)
    with open('/workspace/work/dd_v38_shots/local_v38_result.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': len(PASS), 'fail': len(FAIL), 'failed': FAIL}, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
