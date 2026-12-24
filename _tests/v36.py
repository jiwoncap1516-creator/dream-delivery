#!/usr/bin/env python3
"""🔧 드림택배 v36 로컬 점검 — 헤더 우측 작은 🔒 잠금 · ✕ 닫기 → 큰 ☰ 메뉴

· Firebase · 행안부 · OpenAI 요청은 이 테스트 안에서만 가로챈다 (운영 Firestore 안 읽고 안 씀).
· v35.py 의 도우미(가짜 자료 시드 · 로그인 · 넘침 측정)를 그대로 불러 쓴다.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ddv35', os.path.join(HERE, 'v35.py'))
v35 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v35)
from playwright.sync_api import sync_playwright  # noqa: E402

SHOTS = os.path.join('/workspace/work/dd_v36_shots', 'local')
os.makedirs(SHOTS, exist_ok=True)

PASS, FAIL, ERRS, CONS = [], [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)[:400]) if extra and not val else ''))


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name))


def pin(pg, p):
    for ch in p:
        pg.click("#pinPad [data-k='%s']" % ch)
        pg.wait_for_timeout(45)


def hdinfo(pg):
    return pg.evaluate("""() => {
      const r = document.querySelector('#ddRole .v35-hd');
      const lock = r && r.querySelector('.d-lock');
      const gear = r && r.querySelector('.d-gear');
      const seg = r && r.querySelector('.d-seg');
      const tb = r && r.querySelector('.d-hd-t');
      const box = e => { if (!e) return null; const b = e.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height), t: Math.round(b.top), b: Math.round(b.bottom)}; };
      const kids = r ? Array.from(r.querySelector('.d-hd-r').children).map(e => e.className || e.tagName) : [];
      return { lock: !!lock, lockAct: lock && lock.getAttribute('data-act'), lockAria: lock && lock.getAttribute('aria-label'),
        lockTitle: lock && lock.getAttribute('title'), lockTxt: lock && lock.innerText.trim(),
        lockBox: box(lock), gearBox: box(gear), segBox: box(seg), tbBox: box(tb), rowBox: box(r),
        kids: kids, vw: document.documentElement.clientWidth,
        overlap: (() => { if (!lock || !gear || !seg || !tb) return null; const l = lock.getBoundingClientRect(), g = gear.getBoundingClientRect(), s = seg.getBoundingClientRect(), t = tb.getBoundingClientRect(); return { lockGear: Math.round(g.right - l.left), segTb: Math.round(t.right - s.left) }; })() };
    }""")


def btninfo(pg, sel):
    return pg.evaluate("""(s) => {
      const b = document.querySelector(s); if (!b) return null;
      const cs = getComputedStyle(b); const r = b.getBoundingClientRect();
      return { txt: b.innerText.replace(/\\n/g, ' ').trim(), act: b.getAttribute('data-act'), go: b.getAttribute('data-go'), aux: b.getAttribute('data-aux'),
        h: Math.round(r.height), w: Math.round(r.width), fs: parseFloat(cs.fontSize), fw: cs.fontWeight, bg: cs.backgroundColor, col: cs.color,
        vis: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' };
    }""", sel)


def menu_ok(inf, txt='☰ 메뉴'):
    return bool(inf) and inf['txt'] == txt and inf['h'] >= 40 and inf['fs'] >= 14 and int(inf['fw']) >= 800 \
        and inf['bg'] == 'rgb(11, 91, 82)' and inf['col'] == 'rgb(255, 255, 255)' and inf['vis']


def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ══════════ 사장(3535) ══════════
        print('\n[1] 사장(3535) — 헤더 🔒 · ② 주소확인 · 킵/발송요청 ☰ 메뉴')
        ctx = v35.mkctx(br)
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: ERRS.append('owner pageerror: %s' % e))
        pg.on('console', lambda m: CONS.append('owner: ' + m.text[:160]) if m.type == 'error' and not any(x in m.text for x in ('ERR_FAILED', 'ERR_ABORTED', 'ERR_UNKNOWN_URL_SCHEME')) else None)
        v35.seed_and_login(pg, '3535')
        h = hdinfo(pg)
        print('   head:', h)
        ok('헤더 🔒 버튼 있음 (data-act=lock · 오른쪽 끝 · ⚙️ 옆)', h['lock'] and h['lockAct'] == 'lock' and h['kids'] == ['d-seg', 'd-gear', 'd-lock v35-lock'], h['kids'])
        ok('title·aria-label = `사장·직원 전환 (잠금)` · 글자 🔒', h['lockAria'] == '사장·직원 전환 (잠금)' and h['lockTitle'] == '사장·직원 전환 (잠금)' and h['lockTxt'] == '🔒', h)
        ok('🔒 작게 (30×30) · 헤더 안 · 오른쪽 끝 넘침 0 · 겹침 0', h['lockBox']['w'] == 30 and h['lockBox']['h'] == 30 and h['lockBox']['r'] <= h['vw'] and h['lockBox']['r'] <= h['rowBox']['r'] + 1 and h['overlap']['lockGear'] <= 0 and h['overlap']['segTb'] <= 0, h)
        shot(pg, 'v36_local_owner_pack.png')

        # ② 사장주소확인 (탭) → 그 화면 헤더에도 🔒 노출
        pg.click('#dModes .d-axis.ax2')
        pg.wait_for_timeout(700)
        ok('② 사장주소확인 화면에도 헤더 🔒 노출', pg.evaluate("!!document.querySelector('#ddRole .v35-hd .d-lock')") and v35.overflow(pg)['sw'] <= v35.overflow(pg)['w'])

        # 🔖 킵 검색 (사장 보조)
        pg.click('#dModes .d-axis.ax1')
        pg.wait_for_timeout(600)
        pg.click('#dAux .auxb[data-aux="keep"]')
        pg.wait_for_timeout(900)
        b = btninfo(pg, '#dOwnerMain .v35-xbtn')
        print('   keep btn:', b)
        ok('사장 🔖 킵 — `☰ 메뉴` 크고 진한 버튼 (40px · 14.5px · 800 · #0b5b52 · 흰 글씨)', menu_ok(b), b)
        ok('킵 화면 가로 넘침 0 (390)', v35.overflow(pg)['sw'] <= v35.overflow(pg)['w'] and len(v35.overflow(pg)['bad']) == 0, v35.overflow(pg))
        shot(pg, 'v36_local_owner_keep.png')
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(500)
        ok('사장 킵 `☰ 메뉴` 탭 → ① 택배포장 복귀', pg.evaluate("!document.querySelector('#dOwnerMain .v35-search') && document.querySelectorAll('#dOwnerMain .v35-pcard').length === 3"))

        # 🚚 발송요청 (사장 보조)
        pg.click('#dAux .auxb[data-aux="ship"]')
        pg.wait_for_timeout(900)
        b2 = btninfo(pg, '#dOwnerMain .v35-xbtn')
        print('   ship btn:', b2)
        ok('사장 🚚 발송요청 — `☰ 메뉴` 크고 진한 버튼', menu_ok(b2), b2)
        ok('발송요청 화면 가로 넘침 0 (390)', v35.overflow(pg)['sw'] <= v35.overflow(pg)['w'] and len(v35.overflow(pg)['bad']) == 0)
        shot(pg, 'v36_local_owner_ship.png')
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(500)
        ok('사장 발송요청 `☰ 메뉴` 탭 → ① 택배포장 복귀', pg.evaluate("!!document.querySelector('#dOwnerMain .v35-packsum') && !document.querySelector('#dOwnerMain .v35-search')"))

        # 다국어 (th / en)
        pg.click('.d-seg b[data-l="th"]')
        pg.wait_for_timeout(600)
        pg.click('#dAux .auxb[data-aux="keep"]')
        pg.wait_for_timeout(700)
        bth = btninfo(pg, '#dOwnerMain .v35-xbtn')
        ok('태국어 — `☰ เมนู` · 🔒 aria ไทย (한국어 0)', bth['txt'] == '☰ เมนู' and hdinfo(pg)['lockAria'] == 'สลับเจ้าของ·พนักงาน (ล็อก)' and not any('\uac00' <= c <= '\ud7a3' for c in (hdinfo(pg)['lockAria'] + bth['txt'])), (bth['txt'], hdinfo(pg)['lockAria']))
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(400)
        pg.click('.d-seg b[data-l="en"]')
        pg.wait_for_timeout(700)
        pg.click('#dAux .auxb[data-aux="keep"]')
        pg.wait_for_timeout(700)
        ben = btninfo(pg, '#dOwnerMain .v35-xbtn')
        ok('영어 — `☰ Menu` · 🔒 aria English', ben['txt'] == '☰ Menu' and hdinfo(pg)['lockAria'] == 'Switch owner · staff (lock)', (ben['txt'], hdinfo(pg)['lockAria']))
        pg.click('#dOwnerMain .v35-xbtn')
        pg.wait_for_timeout(400)
        pg.click('.d-seg b[data-l="ko"]')
        pg.wait_for_timeout(700)
        o390 = v35.overflow(pg)
        ok('390px 사장 헤더 포함 가로 넘침 0', o390['sw'] <= o390['w'] and len(o390['bad']) == 0, o390)

        # 🔒 클릭 → 잠금 화면 → 직원 1515 로 전환
        pg.click('#ddRole .v35-hd .d-lock')
        pg.wait_for_selector('#pinGate.on', timeout=20000)
        ok('사장 헤더 🔒 탭 → 잠금 화면 (비밀번호 다시 넣기)', pg.evaluate("document.getElementById('pinGate').classList.contains('on') && !document.getElementById('pinGate').hidden"))
        shot(pg, 'v36_local_lock_screen.png')
        pin(pg, '1515')
        pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
        pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
        pg.wait_for_timeout(1200)
        ok('잠금 화면에 1515 → 직원 모드 전환 (직원 배지 · 허브)', pg.evaluate("(document.querySelector('.d-hd-s .d-role') || {}).innerText") == '직원' and pg.evaluate("!!document.querySelector('#dStaffHub .big')"))
        ctx.close()

        # ══════════ 직원(1515) ══════════
        print('\n[2] 직원(1515) — 헤더 🔒 · 아침포장·CS·택배입력·킵·발송요청 ☰ 메뉴 → 허브 복귀')
        ctx2 = v35.mkctx(br)
        pg2 = ctx2.new_page()
        pg2.on('pageerror', lambda e: ERRS.append('staff pageerror: %s' % e))
        pg2.on('console', lambda m: CONS.append('staff: ' + m.text[:160]) if m.type == 'error' and not any(x in m.text for x in ('ERR_FAILED', 'ERR_ABORTED', 'ERR_UNKNOWN_URL_SCHEME')) else None)
        v35.seed_and_login(pg2, '1515')
        h2 = hdinfo(pg2)
        print('   head:', h2)
        ok('직원 헤더 🔒 노출 · 같은 자리 (⚙️ 옆 오른쪽 끝)', h2['lock'] and h2['lockAct'] == 'lock' and h2['kids'] == ['d-seg', 'd-gear', 'd-lock v35-lock'] and h2['lockTxt'] == '🔒', h2['kids'])
        ok('직원 🔒 title·aria = `사장·직원 전환 (잠금)` · 30×30 · 넘침 0 · 겹침 0', h2['lockAria'] == '사장·직원 전환 (잠금)' and h2['lockBox']['w'] == 30 and h2['lockBox']['r'] <= h2['vw'] and h2['overlap']['lockGear'] <= 0 and h2['overlap']['segTb'] <= 0, h2)
        o2 = v35.overflow(pg2)
        ok('390px 직원 허브 헤더 가로 넘침 0', o2['sw'] <= o2['w'] and len(o2['bad']) == 0, o2)
        shot(pg2, 'v36_local_staff_hub.png')

        def back_hub(label):
            pg2.click('#ddRole .v35-hd .d-lock') if False else None
            pg2.wait_for_timeout(300)
            ok(label, pg2.evaluate("!document.getElementById('dStaffHub').hidden && document.getElementById('dStaffPack').hidden && document.getElementById('dStaffCs').hidden && document.getElementById('dStaffInput').hidden && document.getElementById('dStaffAux').hidden"))

        # ① 아침포장
        pg2.click('#dStaffHub .big[data-go="pack"]')
        pg2.wait_for_timeout(900)
        b = btninfo(pg2, '#dStaffPack .v35-xbtn')
        print('   staff pack btn:', b)
        ok('직원 아침포장 — `☰ 메뉴` 크고 진한 버튼 · data-act=staffgo · data-go=hub', menu_ok(b) and b['act'] == 'staffgo' and b['go'] == 'hub', b)
        ok('아침포장 가로 넘침 0', v35.overflow(pg2)['sw'] <= v35.overflow(pg2)['w'] and len(v35.overflow(pg2)['bad']) == 0)
        shot(pg2, 'v36_local_staff_pack.png')
        pg2.click('#dStaffPack .v35-xbtn')
        back_hub('아침포장 ☰ 메뉴 탭 → 직원 허브 복귀')

        # ② CS
        pg2.click('#dStaffHub .big[data-go="cs"]')
        pg2.wait_for_timeout(900)
        bc = btninfo(pg2, '#dStaffCs .v35-xbtn')
        ok('직원 CS — `☰ 메뉴` 크고 진한 버튼', menu_ok(bc), bc)
        pg2.click('#dStaffCs .v35-xbtn')
        back_hub('CS ☰ 메뉴 탭 → 직원 허브 복귀')

        # ③ 택배입력
        pg2.click('#dStaffHub .big[data-go="input"]')
        pg2.wait_for_timeout(800)
        bi = btninfo(pg2, '#dStaffInput .v35-xbtn')
        print('   staff input btn:', bi)
        ok('직원 택배입력 — `☰ 메뉴` 크고 진한 버튼', menu_ok(bi), bi)
        ok('택배입력 가로 넘침 0', v35.overflow(pg2)['sw'] <= v35.overflow(pg2)['w'] and len(v35.overflow(pg2)['bad']) == 0)
        shot(pg2, 'v36_local_staff_input.png')
        pg2.click('#dStaffInput .v35-xbtn')
        back_hub('택배입력 ☰ 메뉴 탭 → 직원 허브 복귀')

        # 🔖 킵
        pg2.click('#dStaffHub .auxb[data-aux="keep"]')
        pg2.wait_for_timeout(1200)
        bk = btninfo(pg2, '#dStaffAux .v35-xbtn')
        print('   staff keep btn:', bk)
        ok('직원 🔖 킵 — `☰ 메뉴` 크고 진한 버튼 · data-act=v35aux', menu_ok(bk) and bk['act'] == 'v35aux' and bk['aux'] == '', bk)
        shot(pg2, 'v36_local_staff_keep.png')
        pg2.click('#dStaffAux .v35-xbtn')
        back_hub('직원 킵 ☰ 메뉴 탭 → 직원 허브 복귀')

        # 🚚 발송요청
        pg2.click('#dStaffHub .auxb[data-aux="ship"]')
        pg2.wait_for_timeout(1500)
        bs = btninfo(pg2, '#dStaffAux .v35-xbtn')
        ok('직원 🚚 발송요청 — `☰ 메뉴` 크고 진한 버튼', menu_ok(bs) and bs['act'] == 'v35aux', bs)
        shot(pg2, 'v36_local_staff_ship.png')
        pg2.click('#dStaffAux .v35-xbtn')
        back_hub('직원 발송요청 ☰ 메뉴 탭 → 직원 허브 복귀')

        # 320px
        ctx3 = v35.mkctx(br, 320, 700)
        pg3 = ctx3.new_page()
        pg3.on('pageerror', lambda e: ERRS.append('320 pageerror: %s' % e))
        pg3.on('console', lambda m: CONS.append('320: ' + m.text[:160]) if m.type == 'error' and not any(x in m.text for x in ('ERR_FAILED', 'ERR_ABORTED', 'ERR_UNKNOWN_URL_SCHEME')) else None)
        v35.seed_and_login(pg3, '1515')
        o3 = v35.overflow(pg3)
        h3 = hdinfo(pg3)
        ok('320px 직원 허브 — 헤더 넘침 0 · 🔒 있음', o3['sw'] <= o3['w'] and len(o3['bad']) == 0 and h3['lock'], (o3, h3['lockBox']))
        pg3.click('#dStaffHub .big[data-go="pack"]')
        pg3.wait_for_timeout(900)
        o3b = v35.overflow(pg3)
        ok('320px 직원 아침포장 — ☰ 메뉴 버튼 포함 넘침 0', o3b['sw'] <= o3b['w'] and len(o3b['bad']) == 0, o3b)
        shot(pg3, 'v36_local_staff_pack_320.png')
        ctx3.close()

        # 직원 🔒 탭 → 잠금 → 3535 사장 복귀
        pg2.click('#ddRole .v35-hd .d-lock')
        pg2.wait_for_selector('#pinGate.on', timeout=20000)
        ok('직원 헤더 🔒 탭 → 잠금 화면', True)
        pin(pg2, '3535')
        pg2.wait_for_selector('#pinGate', state='hidden', timeout=20000)
        pg2.wait_for_timeout(1200)
        ok('잠금 화면에 3535 → 사장 모드 전환 (사장님 배지)', pg2.evaluate("(document.querySelector('.d-hd-s .d-role') || {}).innerText") == '사장님')
        ctx2.close()
        br.close()

    ok('콘솔 오류 0', len(CONS) == 0, CONS[:5])
    ok('페이지 오류 0', len(ERRS) == 0, ERRS[:5])
    print('\n===== v36 로컬 결과: %d PASS · %d FAIL =====' % (len(PASS), len(FAIL)))
    if FAIL:
        for x in FAIL:
            print('  - FAIL', x)


if __name__ == '__main__':
    main()
