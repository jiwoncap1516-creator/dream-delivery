#!/usr/bin/env python3
"""v27 라이브 읽기 전용 확인 — 큰화면 CS 확인 보드 · 화면 유지 코드 · 중복 문서 최신값 (배포본 · 390px · 320px)

· 누르는 것: 보드 타일 열기/닫기 · CS 보드 탭 전환 · ◀▶ 손님 넘기기 · ⏸️ 보류 시트 열기/취소 · 📖 해결법 펼침/접기 ·
  언어 전환(로컬만) · 모달 닫기.
· **누르지 않는 것**: ⏸️ 보류하기(저장) · ✅ 확인 완료 · ↩️ 대기로 · 📋 복사 · 💬 페북 열기 · ＋ 새로 등록 · 해결됨 · 되돌리기 ·
  보드에 추가 · 마감 · 엑셀. → Firestore 에 쓰는 동작 0건.
· 운영 데이터 무변경 확인: 작업 전/후 Firestore `shops/dream-delivery/{items,daylog,kv,cs,config}` 문서
  id+시각 스냅샷 비교 · 화면 조작 중 `lsSet`(서버 저장 호출) 0회. (화면 유지 상태 `dd_view_v1` 은 이 기기 localStorage 직접 저장 — 동기화 아님)
· CS 탭 건수는 Firestore 실제 cs 문서에서 계산한 기대값과 비교한다.
"""
import hashlib
import os
import time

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


def unlock(pg, pin, wait_ms=2500, q='?v=27'):
    pg.goto(URL + q, wait_until='domcontentloaded')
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
    if (c === 'cs') {
      out.__cs = snap.docs.map(d => {
        const o = d.data() || {};
        let r = {};
        try { r = JSON.parse(o.d || '{}'); } catch (e) {}
        return { doc: d.id, k: o.k || '', t: o.t || 0, id: r.id || '', fb: r.fb || '', cs: r.cs || '',
                 hold: !!r.csHold, rkind: r.rkind || '', doneAt: r.doneAt || null,
                 nPhotos: Array.isArray(r.photos) ? r.photos.length : 0,
                 nCs: Array.isArray(r.photos) ? r.photos.filter(p => p && (p.kind === 'cs' || String(p.src || '').indexOf('cs:') === 0)).length : 0 };
      });
    }
  }
  const cfg = await fsMod.getDoc(fsMod.doc(db, 'shops', 'dream-delivery', 'config', 'main'));
  out.config = cfg.exists() ? JSON.stringify(cfg.data() || {}).length + '' : 'none';
  return out;
}"""


def digest(snap):
    return {k: (len(v.split('|')) if v and not k.startswith('__') and k != 'config' else (len(v) if k == '__cs' else v),
                hashlib.md5((v if isinstance(v, str) else str(v)).encode()).hexdigest()[:10]) for k, v in snap.items()}


def expected_counts(cs_docs):
    """앱 v27 규칙과 같게 — 같은 id 면 t 최대 문서만. 반송·교환(rkind·doneAt)은 rOpenList/rDoneList."""
    best = {}
    for d in cs_docs:
        if not d['id']:
            continue
        b = best.get(d['id'])
        if not b or d['t'] > b['t']:
            best[d['id']] = d
    wait = hold = ret = done = 0
    for d in best.values():
        if d['rkind']:
            if d['doneAt']:
                done += 0
            else:
                ret += 1
            continue
        if d['cs'] == 'done':
            done += 1
        elif d['hold']:
            hold += 1
        else:
            wait += 1
    return {'wait': wait, 'hold': hold, 'ret': ret, 'done': done, 'unresolved': wait + hold + ret, 'people': len(best)}


def attach(pg, tag):
    pg.on('pageerror', lambda e: ERRS.append('%s pageerror: %s' % (tag, e)))

    def oncon(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        ERRS.append('%s console: %s' % (tag, m.text))
    pg.on('console', oncon)


def over_x(pg):
    return pg.evaluate("""() => { const w = document.documentElement.clientWidth; const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => { const b = e.getBoundingClientRect();
        if (b.width > 0 && (b.right > w + 1.5 || b.left < -0.5)) { const p = e.parentElement;
          if (!(p && getComputedStyle(p).overflowX !== 'visible')) bad.push((e.className || e.tagName).toString().slice(0, 40)); } });
      return { w: w, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 5) }; }""")


def spy(pg):
    pg.evaluate("""() => { window.__lsKeys = []; var orig = window.lsSet;
      window.lsSet = function (k) { window.__lsKeys.push(k); return orig.apply(this, arguments); }; }""")


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ── 0) 배포본 파일 확인 (GitHub Pages 반영 기다림)
    print('[live] 배포본 버전 · md5 (GitHub Pages 반영 확인)')
    ctx0 = br.new_context(viewport={'width': 390, 'height': 844})
    p0 = ctx0.new_page()
    sw = html = ''
    local_idx = md5s(os.path.join(BASE, 'index.html'))
    local_sw = md5s(os.path.join(BASE, 'sw.js'))
    for i in range(40):
        sw = p0.request.get(URL + 'sw.js?x=' + str(time.time())).text()
        html = p0.request.get(URL + 'index.html?x=' + str(time.time())).text()
        if "const CACHE = 'dream-delivery-v27'" in sw and hashlib.md5(html.encode('utf-8')).hexdigest() == local_idx:
            break
        time.sleep(6)
    ctx0.close()
    ok('sw.js = dream-delivery-v27', "const CACHE = 'dream-delivery-v27'" in sw, sw[:80])
    ok('index.html 에 v27 코드 (csx-tab · dd_view_v1 · IndexedDB dd_pending_v1 · 중복 CS 최신값)',
       all(x in html for x in ['csx-tab', 'dd_view_v1', 'dd_pending_v1', 'var best = {}', 'drPendRestore']))
    ok('index.html md5 로컬 = 배포본', hashlib.md5(html.encode('utf-8')).hexdigest() == local_idx, local_idx)
    ok('sw.js md5 로컬 = 배포본', hashlib.md5(sw.encode('utf-8')).hexdigest() == local_sw, local_sw)

    # ── 1) 사장 3535 · 390px
    print('\n[live] 사장님 3535 · 390px — 읽기 전용 조작')
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    attach(pg, 'owner')
    unlock(pg, '3535')
    ok('클라우드 연결 = live', pg.evaluate("window.DDCloud && DDCloud.state()") == 'live', pg.evaluate("window.DDCloud && DDCloud.state()"))
    ok('실제 돌아가는 v27 코드 (csx-tab 함수)', pg.evaluate("document.documentElement.innerHTML.indexOf('csx-tab') >= 0"))

    snap_before = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 전:', digest(snap_before))
    exp = expected_counts(snap_before['__cs'])
    print('     Firestore cs 실제 → 기대 건수:', exp)
    spy(pg)

    tiles = pg.evaluate("Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|'))")
    print('     타일:', tiles)
    ok('타일 💬 CS 숫자 = 보류 포함 미해결 전체 (%d)' % exp['unresolved'], tiles[0].split('|')[1] == str(exp['unresolved']) if len(tiles) and len(tiles[0].split('|')) > 1 else False, tiles[0] if tiles else '')
    pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_main_390.png'))

    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=10000)
    pg.wait_for_timeout(700)

    tabs = pg.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
    want_tabs = ['답장 대기 %d' % exp['wait'], '보류 %d' % exp['hold'], '반송·교환 %d' % exp['ret'], '확인완료 %d' % exp['done']]
    print('     탭:', tabs, '| 기대:', want_tabs)
    ok('4개 상태 필터 건수 = Firestore 실제와 일치', tabs == want_tabs, tabs)
    sub = pg.inner_text('#dRSub')
    ok('요약 줄 — 답장 대기 N · 보류 N · 반송·교환 N · 오늘도 그대로',
       ('답장 대기 %d' % exp['wait']) in sub and ('보류 %d' % exp['hold']) in sub and ('반송·교환 %d' % exp['ret']) in sub and sub.endswith('오늘도 그대로'), sub)

    def card_info():
        return pg.evaluate("""() => { const q = s => document.querySelector(s);
          const c = q('#dRStage .csx-card');
          if (!c) return { empty: (q('#dRStage') ? q('#dRStage').innerText.replace(/\\n/g, ' | ').slice(0, 80) : '') };
          return { nick: q('.csx-nick').innerText, badge: q('.csx-badge').innerText, last: q('.csx-last').innerText,
            chips: Array.from(document.querySelectorAll('.csx-chip')).map(e => e.innerText),
            main: q('.csx-csmain') ? q('.csx-csmain').innerText : '', th: q('.csx-csth') ? q('.csx-csth').innerText.slice(0, 60) : '',
            quick: Array.from(document.querySelectorAll('.csx-qbtn')).map(e => e.innerText.trim()),
            capframe: !!q('.csx-capframe'), nocap: !!q('.csx-capframe.nocap'),
            capinfo: q('.csx-capfade') ? q('.csx-capfade').innerText.replace(/\\n/g, ' | ') : '',
            bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()),
            prog: q('#dRProg').innerText.replace(/\\n/g, ' '),
            help: q('.csx .r-help-h') ? q('.csx .r-help-h').innerText.trim().replace(/\\n/g, ' ') : '' }; }""")

    ci = card_info()
    print('     첫 카드:', {k: ci.get(k) for k in ('nick', 'badge', 'last', 'chips', 'bar', 'prog')})
    ok('답장 대기 탭 — 1명 큰 카드 (닉네임 24px · 배지 · D+ · 칩 · 버튼 · 해결법)',
       (not ci.get('empty')) and ci['prog'].startswith('◀ 1 / %d' % exp['wait']) and ci['badge'] == '🔴 답장 대기' and
       'D+' in ci['last'] and ci['quick'] == ['💬 페북 채팅 열기', '📋 추천 답장 복사'] and
       ci['bar'] == ['⏸️ 보류', '✅ 확인 완료'] and '문제 해결법' in ci['help'] and ci['capframe'], ci)
    ok('닉네임 24px', pg.evaluate("getComputedStyle(document.querySelector('.csx-nick')).fontSize") == '24px')
    ok('캡처 영역 — 사진 있으면 이미지 · 없으면 \"대화 캡처가 아직 없어요\"', ci.get('nocap') or pg.evaluate("!!document.querySelector('.csx-capframe img')"), ci.get('capinfo'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_390.png'))

    # ◀▶ 넘기기 (읽기 전용)
    if exp['wait'] > 1:
        pg.click('#dRProg .csx-pa[data-act="csx-next"]')
        pg.wait_for_timeout(400)
        c2 = card_info()
        ok('▶ 다음 손님 (2 / %d)' % exp['wait'], c2['prog'].startswith('◀ 2 / %d' % exp['wait']) and c2['nick'] != ci['nick'], (c2['nick'], c2['prog']))
        pg.click('#dRProg .csx-pa[data-act="csx-prev"]')
        pg.wait_for_timeout(400)
        ok('◀ 이전 손님 (1 / %d)' % exp['wait'], card_info()['nick'] == ci['nick'])

    # ⏸️ 보류 시트 열기 → 취소 (저장 안 함)
    if exp['wait'] > 0:
        pg.click('#csxHoldBtn')
        pg.wait_for_timeout(400)
        hs = pg.evaluate("""() => ({ open: !!document.querySelector('#dRHs .csx-hs'),
          chips: Array.from(document.querySelectorAll('.csx-hs-chip')).map(e => e.innerText),
          btns: Array.from(document.querySelectorAll('.csx-hs-btns .csx-sbtn')).map(e => e.innerText) })""")
        ok('⏸️ 보류 사유 시트 — 사유 4개 · 취소/보류하기 (보류하기는 누르지 않음)',
           hs['open'] and hs['chips'] == ['손님 답장 대기', '사장님 확인 후', '입금 확인 후', '내일 다시'] and hs['btns'] == ['취소', '⏸️ 보류하기'], hs)
        pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_holdsheet_390.png'))
        pg.click('#dRHs .csx-hs-cancel')
        pg.wait_for_timeout(300)
        ok('취소 → 시트 닫힘 · 보드 그대로', pg.evaluate("!document.querySelector('#dRHs .csx-hs') && !!document.querySelector('#dRScrim .csx')"))

    # 보류 탭
    pg.click('#dRTabs .csx-tab[data-tab="hold"]')
    pg.wait_for_timeout(500)
    ci_h = card_info()
    print('     보류 탭:', {k: ci_h.get(k) for k in ('nick', 'badge', 'bar', 'prog')}, ci_h.get('empty', ''))
    if exp['hold'] > 0:
        hb = pg.evaluate("document.querySelector('.csx-holdbar') ? document.querySelector('.csx-holdbar').innerText.replace(/\\n/g, ' | ') : ''")
        ok('보류 탭 — 배지 ⏸️ 보류중 · 사유 막대 · 버튼 ↩️ 대기로/✅ 확인 완료',
           ci_h['badge'] == '⏸️ 보류중' and bool(hb) and ci_h['bar'] == ['↩️ 대기로', '✅ 확인 완료'], (ci_h['badge'], hb, ci_h['bar']))
        pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_hold_390.png'))
    else:
        ok('보류 탭 — 빈 화면 안내', bool(ci_h.get('empty')), ci_h)

    # 확인완료 탭
    pg.click('#dRTabs .csx-tab[data-tab="done"]')
    pg.wait_for_timeout(500)
    ci_d = card_info()
    print('     확인완료 탭:', {k: ci_d.get(k) for k in ('nick', 'badge', 'bar', 'prog')}, ci_d.get('empty', ''))
    if exp['done'] > 0:
        ok('확인완료 탭 — 배지 ✅ 확인 완료 · 버튼 ↩️ 대기로 하나', ci_d['badge'] == '✅ 확인 완료' and ci_d['bar'] == ['↩️ 대기로'], (ci_d['badge'], ci_d['bar']))
    else:
        ok('확인완료 탭 — 빈 화면 안내', bool(ci_d.get('empty')), ci_d)

    # 반송·교환 탭 (기존 보드 그대로)
    pg.click('#dRTabs .csx-tab[data-tab="ret"]')
    pg.wait_for_timeout(600)
    ret = pg.evaluate("""() => { const q = s => document.querySelector(s);
      return { progHidden: q('#dRProg').hidden, filters: Array.from(document.querySelectorAll('#dRFilters .r-ft .fl')).map(e => e.innerText),
        reg: q('#dRRegBox') ? q('#dRRegBox .r-reg-h').innerText.replace(/\\n/g, ' ') : '',
        cards: document.querySelectorAll('#dRList .r-card').length,
        doneBox: q('#dRList .r-dbox') ? q('#dRList .r-dbox').innerText.replace(/\\n/g, ' ') : '' }; }""")
    print('     반송·교환 탭:', ret)
    ok('반송·교환 탭 — 기존 보드 그대로 (유형 4 · ＋ 새로 등록 · 카드 %d)' % exp['ret'],
       ret['progHidden'] and ret['filters'] == ['반송', '교환', '오배송', '수거·배송확인'] and '새로 등록' in ret['reg'] and ret['cards'] == exp['ret'], ret)
    pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_ret_390.png'))

    # 📖 해결법 펼침/접기
    pg.click('#dRHelp .r-help-h')
    pg.wait_for_timeout(300)
    ok('📖 문제 해결법 · CJ 반품/배송 조회 보기 펼침 (4항목)', pg.evaluate("document.querySelector('#dRHelp').classList.contains('open') && document.querySelectorAll('#dRHelp .r-hi').length") == 4)
    pg.click('#dRHelp .r-help-h')
    pg.wait_for_timeout(200)

    # 언어 전환 (로컬만)
    pg.click('#dRTabs .csx-tab[data-tab="wait"]')
    pg.wait_for_timeout(300)
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(400)
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(900)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
    pg.wait_for_timeout(500)
    th = pg.evaluate("""() => { const q = s => document.querySelector(s);
      return { tabs: Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' ')),
        title: q('.csx-title').innerText, bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim()),
        help: q('.csx .r-help-h').innerText.trim(), sub: q('#dRSub').innerText }; }""")
    print('     태국어:', th)
    ok('태국어 — รอตอบ · พักไว้ · ตีกลับ·เปลี่ยน · ตรวจแล้ว / ปุ่ม พักไว้·ตรวจแล้ว / วิธีแก้ปัญหา',
       th['tabs'][0].startswith('รอตอบ ') and th['tabs'][1].startswith('พักไว้ ') and th['tabs'][2].startswith('ตีกลับ·เปลี่ยน ') and
       th['tabs'][3].startswith('ตรวจแล้ว ') and th['title'] == '💬 ตรวจ CS' and th['bar'] == ['⏸️ พักไว้', '✅ ตรวจแล้ว'] and
       'วิธีแก้ปัญหา' in th['help'], th)
    ok('태국어 UI 에 한국어 0', not any('\uac00' <= ch <= '\ud7a3' for ch in ' '.join([th['title'], th['bar'][0], th['bar'][1], th['help'], th['tabs'][0], th['tabs'][1], th['tabs'][2], th['tabs'][3]])))
    pg.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_th_390.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    pg.click('#ddRole .d-seg b[data-l="ko"]')
    pg.wait_for_timeout(700)

    writes = pg.evaluate("window.__lsKeys.slice()")
    ok('사장 화면 조작 중 저장 호출(lsSet) 0회 — 운영 데이터 무변경', len(writes) == 0, writes)
    snap_after = pg.evaluate(SNAPSHOT_JS)
    print('     Firestore 후:', digest(snap_after))
    ok('Firestore 스냅샷 전/후 동일 (items·daylog·kv·cs·config)',
       all(snap_before[k] == snap_after[k] for k in ('items', 'daylog', 'kv', 'cs', 'config')) and snap_before['__cs'] == snap_after['__cs'],
       digest(snap_after))

    # 서비스 워커 캐시 v27
    try:
        ck = pg.evaluate("""async () => { if (!navigator.serviceWorker) return [];
          try { await navigator.serviceWorker.ready; } catch (e) {}
          return await caches.keys(); }""")
        ok('서비스 워커 캐시에 dream-delivery-v27', 'dream-delivery-v27' in (ck or []), ck)
    except Exception as e:
        ok('서비스 워커 캐시에 dream-delivery-v27', False, e)
    ctx.close()

    # ── 2) 직원 1515 · 390px
    print('\n[live] 직원 1515 · 390px')
    ctx_s = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                           device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    ps = ctx_s.new_page()
    attach(ps, 'staff')
    unlock(ps, '1515')
    ok('직원 모드', ps.get_attribute('#ddRole', 'data-role') == 'staff')
    sb = ps.evaluate(SNAPSHOT_JS)
    spy(ps)
    st = ps.evaluate("Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|'))")
    ok('직원 타일 💬 CS 숫자 = %d' % exp['unresolved'], st[0].split('|')[1] == str(exp['unresolved']), st[0] if st else '')
    ps.click('#ddRole .d-tile[data-board="cs"]')
    ps.wait_for_selector('#dRScrim .d-sheet.csx', timeout=10000)
    ps.wait_for_timeout(600)
    tabsS = ps.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
    ok('직원도 같은 큰 CS 보드 · 4탭 건수 일치', tabsS == want_tabs, tabsS)
    if exp['wait'] > 0:
        cs0 = ps.evaluate("({nick: (document.querySelector('.csx-nick')||{}).innerText, bar: Array.from(document.querySelectorAll('#dRBar .csx-sbtn')).map(e => e.innerText.trim())})")
        ok('직원 카드 — 이름 · ⏸️ 보류 / ✅ 확인 완료', bool(cs0['nick']) and cs0['bar'] == ['⏸️ 보류', '✅ 확인 완료'], cs0)
        ps.screenshot(path=os.path.join(SHOTS, 'live_v27_staff_cs_390.png'))
    ps.click('#dRScrim .r-x')
    ps.wait_for_timeout(300)
    w2 = ps.evaluate("window.__lsKeys.slice()")
    ok('직원 화면 조작 중 lsSet 0회', len(w2) == 0, w2)
    sa = ps.evaluate(SNAPSHOT_JS)
    ok('직원 조작 전/후 Firestore 동일', all(sb[k] == sa[k] for k in ('items', 'daylog', 'kv', 'cs', 'config')), digest(sa))
    ctx_s.close()

    # ── 3) 사장 3535 · 320px (좁은 폰)
    print('\n[live] 사장님 3535 · 320px — 좁은 폰 잘림/넘침')
    ctx_n = br.new_context(viewport={'width': 320, 'height': 844}, is_mobile=True, has_touch=True,
                           device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pn = ctx_n.new_page()
    attach(pn, 'owner320')
    unlock(pn, '3535')
    spy(pn)
    pn.click('#ddRole .d-tile[data-board="cs"]')
    pn.wait_for_selector('#dRScrim .d-sheet.csx', timeout=10000)
    pn.wait_for_timeout(600)
    ov = over_x(pn)
    ok('320px 가로 넘침 0', not ov['bad'] and ov['sw'] <= ov['w'] + 1, ov)
    clip = pn.evaluate("""() => { const out = [];
      document.querySelectorAll('#dRTabs .csx-tab span, #dRSub, #dRProg .csx-ptxt, .csx-nick, .csx-chip, .csx-qbtn .t, #dRBar .csx-sbtn, .csx .r-help-h span').forEach(e => {
        const cs = getComputedStyle(e); if (cs.display === 'none' || e.offsetWidth === 0) return;
        if (e.scrollWidth > e.clientWidth + 1 && cs.overflowX !== 'visible' && cs.textOverflow !== 'ellipsis') out.push((e.className || e.tagName) + ' ' + e.scrollWidth + '>' + e.clientWidth); });
      return out.slice(0, 6); }""")
    ok('320px 잘림 0', not clip, clip)
    pn.screenshot(path=os.path.join(SHOTS, 'live_v27_owner_cs_320.png'))
    w3 = pn.evaluate("window.__lsKeys.slice()")
    ok('320px 조작 중 lsSet 0회', len(w3) == 0, w3)
    ctx_n.close()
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
