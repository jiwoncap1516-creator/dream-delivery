#!/usr/bin/env python3
"""드림택배 v27 — 클라우드 분리 경로(`shops/dream-test27`) 실기기 2대 동기화 점검

  · 앱의 임시 사본을 `_tests/_cloud_v27_site/` 에 만들어 SHOP 만 `dream-test27` 로 바꾸고
    서버·확장용 키(리퍼러 제한 없음)로 Firebase 에 실제 연결한다.
  · **운영 `shops/dream-delivery` 는 읽기 전용 지문 비교만** (쓰기 0건).
  · 검사 구역 `shops/dream-test27` 에 시드 → 두 기기(브라우저 context)에서 v27 CS 보드로
    보류/확인 처리 → Firestore 반영 확인 → 끝나면 검사 구역 전부 비움.
"""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import socketserver
import http.server
import threading
import time
import urllib.parse
import urllib.request

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE = os.path.dirname(os.path.dirname(BASE))
SITE = os.path.join(BASE, '_tests', '_cloud_v27_site')
SHOTS = os.path.join(BASE, '_tests', 'shots')
os.makedirs(SHOTS, exist_ok=True)
PORT = 8843
URL = 'http://127.0.0.1:%d/' % PORT
PROJECT = 'dream-karrot-shop'
REF = 'https://jiwoncap1516-creator.github.io/'
TEST_SHOP = 'dream-test27'
BROWSER_KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def server_key():
    for env in ('DREAM_SERVER_KEY', 'DREAM_ALT_KEY'):
        v = os.environ.get(env, '').strip()
        if v:
            return v
    doc = os.path.join(WORKSPACE, 'work', 'API-KEY-보안-설정-20261215.md')
    keys = re.findall(r'AIzaSy[A-Za-z0-9_\-]{20,}', open(doc, encoding='utf-8').read())
    return keys[-1]


def tok():
    req = urllib.request.Request('https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + server_key(),
                                 data=json.dumps({'returnSecureToken': True}).encode(),
                                 headers={'Content-Type': 'application/json', 'Referer': REF})
    return json.loads(urllib.request.urlopen(req, timeout=25).read())['idToken']


def _req(url, t, method='GET', body=None):
    hdr = {'Authorization': 'Bearer ' + t, 'Referer': REF, 'Cache-Control': 'no-cache, no-store, max-age=0', 'Pragma': 'no-cache'}
    data = None
    if body is not None:
        hdr['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    with urllib.request.urlopen(req, timeout=40) as f:
        raw = f.read()
        return json.loads(raw) if raw else {}


def doc_url(shop, coll, doc_id=''):
    u = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s/%s' % (PROJECT, shop, coll)
    return u + ('/' + urllib.parse.quote(doc_id, safe='') if doc_id else '')


def list_docs(shop, coll, t):
    out, pgt = [], None
    while True:
        q = '?pageSize=300' + ('&pageToken=' + urllib.parse.quote(pgt) if pgt else '')
        data = _req(doc_url(shop, coll) + q, t)
        out += data.get('documents', [])
        pgt = data.get('nextPageToken')
        if not pgt:
            return out


def digest(shop, t):
    out = {}
    for coll in ('items', 'cs', 'kv', 'daylog', 'config'):
        docs = list_docs(shop, coll, t)
        out[coll] = (len(docs), hashlib.md5(json.dumps(sorted(
            [d['name'].split('/')[-1] + '@' + ((d.get('fields', {}).get('t') or {}).get('integerValue', '')) + '#' +
             str(len((d.get('fields', {}).get('d') or d.get('fields', {}).get('v') or {}).get('stringValue', '')))
             for d in docs])).encode()).hexdigest()[:8])
    return out


def fv(v):
    if isinstance(v, bool):
        return {'booleanValue': v}
    if isinstance(v, int):
        return {'integerValue': str(v)}
    if isinstance(v, float):
        return {'doubleValue': v}
    if v is None:
        return {'nullValue': None}
    if isinstance(v, str):
        return {'stringValue': v}
    if isinstance(v, list):
        return {'arrayValue': {'values': [fv(x) for x in v]}}
    if isinstance(v, dict):
        return {'mapValue': {'fields': {k: fv(x) for k, x in v.items() if x is not None}}}
    return {'stringValue': str(v)}


def get_doc(shop, coll, doc_id, t):
    try:
        return _req(doc_url(shop, coll, doc_id), t)
    except Exception:
        return None


def put_doc(shop, coll, doc_id, fields, t):
    url = doc_url(shop, coll, doc_id)
    q = '&'.join('updateMask.fieldPaths=' + urllib.parse.quote(k, safe='') for k in fields)
    hdr = {'Authorization': 'Bearer ' + t, 'Referer': REF, 'Content-Type': 'application/json'}
    req = urllib.request.Request(url + '?' + q, data=json.dumps({'fields': {k: fv(v) for k, v in fields.items()}}).encode(),
                                 headers=hdr, method='PATCH')
    urllib.request.urlopen(req, timeout=30).read()


def del_doc(shop, coll, doc_id, t):
    try:
        _req(doc_url(shop, coll, doc_id), t, 'DELETE')
    except Exception:
        pass


def rec_of(shop, doc_id, t):
    d = get_doc(shop, 'cs', doc_id, t)
    if not d:
        return None
    try:
        return json.loads((d.get('fields', {}).get('d') or {}).get('stringValue', 'null'))
    except Exception:
        return {'_raw': d}


def seed_cs(shop, doc_id, rec, t, ts=None):
    put_doc(shop, 'cs', doc_id, {
        'k': 'fbcs_cs_' + rec['id'], 'd': json.dumps(rec, ensure_ascii=False, separators=(',', ':')),
        't': int(ts if ts is not None else time.time() * 1000), 'by': 'test_seed'
    }, t)


def all_recs(shop, t):
    """같은 id 문서가 여럿이면 t 가 가장 큰 문서의 레코드 (앱 v27 과 같은 규칙)."""
    best = {}
    for d in list_docs(shop, 'cs', t):
        f = d.get('fields') or {}
        try:
            rec = json.loads((f.get('d') or {}).get('stringValue', 'null'))
        except Exception:
            continue
        if not isinstance(rec, dict) or not rec.get('id'):
            continue
        try:
            tv = int((f.get('t') or {}).get('integerValue') or 0)
        except Exception:
            tv = 0
        b = best.get(rec['id'])
        if not b or tv > b[0]:
            best[rec['id']] = (tv, rec, d['name'].split('/')[-1])
    return best


def clear_shop(t):
    for coll in ('cs', 'kv', 'config', 'items', 'daylog'):
        for d in list_docs(TEST_SHOP, coll, t):
            del_doc(TEST_SHOP, coll, d['name'].split('/')[-1], t)


def make_capture_dataurl():
    """검사용 캡처 — render_fb_capture.py 로 1장 만들고 780px JPEG dataURL 로."""
    tmp = os.path.join(BASE, '_tests', 'tmp_cloud_cap')
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    man = {'out': os.path.relpath(tmp, WORKSPACE), 'items': [{'fb': 'Urai Kh', 'chat': [
        ['day', '14/12/2026 17:57'], ['in', 'ส่งสลิป 28,000 แล้วนะคะ', '17:57'],
        ['in', 'รบกวนตรวจยอดแล้วแจ้งด้วยนะคะ 🙏', '17:59']]}]}
    mp = os.path.join(tmp, '_threads.json')
    json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False)
    import subprocess, sys
    p = subprocess.run([sys.executable, os.path.join(BASE, 'tools', 'render_fb_capture.py'), '--manifest', mp],
                       capture_output=True, text=True, cwd=WORKSPACE, timeout=180)
    png = None
    for f in os.listdir(tmp):
        if f.endswith('.png'):
            png = os.path.join(tmp, f)
    if not png:
        raise SystemExit('capture render failed: %s %s' % (p.stdout[-300:], p.stderr[-300:]))
    im = Image.open(png)
    if im.width > 780:
        im = im.resize((780, round(im.height * 780 / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.convert('RGB').save(buf, 'JPEG', quality=72, optimize=True)
    du = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    shutil.rmtree(tmp, ignore_errors=True)
    return du


def build_site():
    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    os.makedirs(os.path.join(SITE, 'images'))
    html = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
    a = "var SHOP = ['shops', 'dream-delivery'];"
    assert html.count(a) == 1
    html = html.replace(a, "var SHOP = ['shops', 'dream-test27'];")
    assert html.count("var SHOP = ['shops', 'dream-test27'];") == 1
    assert html.count("var SHOP = ['shops', 'dream-delivery'];") == 0
    assert html.count(BROWSER_KEY) == 1
    html = html.replace(BROWSER_KEY, server_key())
    open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8').write(html)
    for f in ('manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'sw.js'):
        shutil.copy(os.path.join(BASE, f), os.path.join(SITE, f))
    for f in os.listdir(os.path.join(BASE, 'images')):
        shutil.copy(os.path.join(BASE, 'images', f), os.path.join(SITE, 'images', f))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=SITE, **kw)

    def log_message(self, *a):
        pass


def mkctx(br, w=390, h=844):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')

    def route(r):
        u = r.request.url
        if u.startswith(URL) or 'firebase' in u or 'googleapis.com' in u or 'gstatic.com/firebasejs' in u:
            r.continue_()
        else:
            r.abort()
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


def unlock(pg, pin):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=45000)
    pg.wait_for_function("window.DDCloud && window.DDCloud.state() === 'live'", timeout=30000)
    pg.wait_for_timeout(1200)


def wait_for(fn, timeout=45, step=0.5, pg=None):
    """pg 를 주면 Playwright 이벤트 루프를 펌프하며 기다린다 (ctx.route 가로채기 때문에 필요)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg is not None:
            pg.wait_for_timeout(int(step * 1000))
        v = fn()
        if v:
            return v
        if pg is None:
            time.sleep(step)
    return None


def main():
    t = tok()
    prod_before = digest('dream-delivery', t)
    print('운영 지문(전):', prod_before)
    test_before = digest(TEST_SHOP, t)
    print('검사 구역 지문(전):', test_before)
    clear_shop(t)

    # ── 시드: 검사 구역에 CS 문서 3건 + fbcs_cs_ids (kv)
    cap = make_capture_dataurl()
    rec1 = {'id': 'cs_c1', 'kind': 'cs', 'fb': 'Tanyalut Toei', 'issue': 'นัดโอนวันพุธ (수요일 저녁 입금 예정)',
            'raw': 'นัดโอนวันพุธ(16/12) ตอนเย็น 17,000', 'amount': 17000, 'paid': None, 'photos': [],
            'csNeed': True, 'cs': 'todo', 'csAt': '2026-12-14T17:50:00+09:00', 'csDoneAt': None, 'note': '테스트 메모'}
    rec2 = {'id': 'cs_c2', 'kind': 'cs', 'fb': 'Urai Kh', 'issue': 'ส่งสลิป 28,000 มา แต่ร้านยังไม่ตอบ (슬립 확인 필요)',
            'raw': '', 'amount': 28000, 'paid': None,
            'photos': [{'kind': 'slip', 'src': 'https://example.invalid/slip.png'}, {'kind': 'cs', 'src': cap}],
            'csNeed': True, 'cs': 'doing', 'csAt': '2026-12-14T17:57:00+09:00', 'csDoneAt': None,
            'csCap': {'hash': 'test', 'by': 'dd_capture_tool'}}
    rec3 = {'id': 'cs_c3', 'kind': 'cs', 'fb': 'Sunisa Jh', 'issue': '16 ตัว 133,000 — ยังไม่มีสลิป (미입금)',
            'raw': '', 'amount': 133000, 'paid': '미입금', 'photos': [], 'csNeed': True, 'cs': 'todo',
            'csAt': '2026-12-16T18:11:00+09:00', 'csDoneAt': None,
            'csHold': True, 'csHoldReason': '입금 확인 후', 'csHoldNote': '아침에 다시', 'csHoldAt': '2026-12-21T18:58:00+09:00'}
    OLD = 1700000000000          # 옛 배치 문서(운영의 fbcs_cs_cs_* 들과 같은 모양 · 오래된 t)
    seed_cs(TEST_SHOP, 'fbcs_cs_cs_c1', rec1, t, ts=OLD)
    seed_cs(TEST_SHOP, 'fbcs_cs_cs_c2', rec2, t, ts=OLD)
    seed_cs(TEST_SHOP, 'cs_c3', rec3, t)                                  # 앱이 쓴 최신 문서
    rec3_old = dict(rec3, csHold=False, csHoldReason='', csHoldNote='', csHoldAt=None)
    seed_cs(TEST_SHOP, 'fbcs_cs_cs_c3', rec3_old, t, ts=OLD)              # 같은 손님의 옛 중복 문서
    put_doc(TEST_SHOP, 'kv', 'fbcs_cs_ids', {'k': 'fbcs_cs_ids', 'v': json.dumps(['cs_c1', 'cs_c2', 'cs_c3']),
                                             't': int(time.time() * 1000), 'by': 'test_seed'}, t)
    ok('검사 구역 시드 — cs 4문서(3명 · c3 중복) + kv/fbcs_cs_ids', len(list_docs(TEST_SHOP, 'cs', t)) == 4)

    build_site()
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

        # ── 기기 A
        print('\n[A기기] 사장님 3535 · 클라우드(dream-test27)에서 CS 보드 열기')
        ctxA = mkctx(br)
        pgA = ctxA.new_page()
        attach_err(pgA, 'A')
        unlock(pgA, '3535')
        ok('A기기 클라우드 live · 사장님 모드',
           pgA.evaluate("window.DDCloud.state()") == 'live' and pgA.get_attribute('#ddRole', 'data-role') == 'owner')
        tiles = pgA.evaluate("Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|'))")
        ok('A기기 타일 — CS 3 (답장 대기 2 + 보류 1)', tiles[0].startswith('💬|3|'), tiles[0])
        pgA.click('#ddRole .d-tile[data-board="cs"]')
        pgA.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
        pgA.wait_for_timeout(600)
        tabs = pgA.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
        ok('A기기 4탭 — 답장 대기 2 · 보류 1 · 반송·교환 0 · 확인완료 0',
           tabs == ['답장 대기 2', '보류 1', '반송·교환 0', '확인완료 0'], tabs)
        ok('A기기 첫 카드 = Tanyalut Toei (클라우드에서 온 데이터)', pgA.inner_text('.csx-nick') == 'Tanyalut Toei', pgA.inner_text('.csx-nick'))
        pgA.screenshot(path=os.path.join(SHOTS, 'v27_cloud_A_cs_390.png'))

        # 두 번째 카드 = Urai Kh · 클라우드에 붙은 캡처(dataURL) 크게 보임
        pgA.click('#dRProg .csx-pa[data-act="csx-next"]')
        pgA.wait_for_timeout(400)
        capinfo = pgA.evaluate("""() => {
          const q = s => document.querySelector(s);
          const im = q('.csx-capframe img'); const b = im ? im.getBoundingClientRect() : null;
          return { nick: q('.csx-nick').innerText, badge: q('.csx-badge').innerText,
            img: im ? { src: im.getAttribute('src').slice(0, 30), nw: im.naturalWidth, h: b ? Math.round(b.height) : 0 } : null,
            fade: q('.csx-capfade') ? q('.csx-capfade').innerText.replace(/\\n/g, ' | ') : '',
            pager: document.querySelectorAll('.csx-pg').length };
        }""")
        ok('Urai Kh(doing → 답장 대기) · 클라우드 캡처가 카드에 크게 (kind:cs 우선 · slip 제외)',
           capinfo['nick'] == 'Urai Kh' and capinfo['badge'] == '🔴 답장 대기' and capinfo['img'] and
           capinfo['img']['nw'] > 0 and capinfo['img']['h'] >= 200 and capinfo['pager'] == 0 and
           capinfo['img']['src'].startswith('data:image/jpeg;base64,'), capinfo)
        pgA.screenshot(path=os.path.join(SHOTS, 'v27_cloud_A_cs_capture_390.png'))
        # 확대
        pgA.click('.csx-capframe')
        pgA.wait_for_timeout(350)
        z = pgA.evaluate("""() => { const im = document.querySelector('#dRCsZoom .csx-zm-body img');
          const b = im ? im.getBoundingClientRect() : null;
          return im ? { w: Math.round(b.width), h: Math.round(b.height), nw: im.naturalWidth } : null; }""")
        ok('A기기 캡처 전체 화면 확대 (폭 390 · 원본 로드)', z and z['w'] >= 385 and z['nw'] > 0, z)
        pgA.screenshot(path=os.path.join(SHOTS, 'v27_cloud_A_cs_zoom_390.png'))
        pgA.keyboard.press('Escape')
        pgA.wait_for_timeout(250)

        # ── 보류 (Urai Kh) → Firestore 반영
        print('\n[A기기] ⏸️ 보류 → Firestore(cs_c2) 확인')
        pgA.click('#csxHoldBtn')
        pgA.wait_for_timeout(300)
        pgA.click('#dRHs .csx-hs-chip[data-i="2"]')
        pgA.wait_for_timeout(200)
        pgA.fill('#dRHsMemo', '클라우드 보류 메모')
        pgA.click('.csx-hs-ok')
        f2 = wait_for(lambda: (lambda b: (lambda r: r if r and r.get('csHold') and r.get('csHoldNote') == '클라우드 보류 메모' else None)(b.get('cs_c2', (0, None))[1]))(all_recs(TEST_SHOP, t)), pg=pgA)
        ok('Firestore cs_c2 — csHold:true · csHoldReason:입금 확인 후 · csHoldNote · csHoldAt · cs:doing 유지',
           f2 and f2.get('csHoldReason') == '입금 확인 후' and f2.get('csHoldAt') and f2.get('cs') == 'doing', f2 and {k: f2.get(k) for k in ('cs', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt')})
        ok('Firestore cs_c2 — csCap(캡처 도구 기록)은 그대로', f2 and isinstance(f2.get('csCap'), dict) and f2['csCap'].get('hash') == 'test', f2 and f2.get('csCap'))
        bmap = all_recs(TEST_SHOP, t)
        ok('Firestore — 앱이 쓴 최신 문서(cs_c2)가 생기고 옛 문서(fbcs_cs_cs_c2)보다 최신 t',
           bmap['cs_c2'][2] == 'cs_c2' and bmap['cs_c2'][0] > OLD, bmap['cs_c2'][2])
        tabsA = pgA.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
        ok('A기기 보류 뒤 — 답장 대기 1 · 보류 2', tabsA[:2] == ['답장 대기 1', '보류 2'], tabsA)

        # ── ✅ 확인 완료 (남은 답장 대기 Tanyalut) → Firestore cs_c1
        print('\n[A기기] ✅ 확인 완료 → Firestore(cs_c1) 확인')
        ok('보류 뒤 다음 손님 Tanyalut Toei', pgA.inner_text('.csx-nick') == 'Tanyalut Toei', pgA.inner_text('.csx-nick'))
        pgA.click('#csxDoneBtn')
        f1 = wait_for(lambda: (lambda b: (lambda r: r if r and r.get('cs') == 'done' and r.get('csDoneAt') else None)(b.get('cs_c1', (0, None))[1]))(all_recs(TEST_SHOP, t)), pg=pgA)
        ok('Firestore cs_c1 — cs:done · csDoneAt', bool(f1), all_recs(TEST_SHOP, t)['cs_c1'][1])
        ok('옛 필드 유지 — issue · note · amount', f1 and f1.get('note') == '테스트 메모' and f1.get('amount') == 17000)

        # ── 기기 B (새 localStorage) — 클라우드에서 같은 상태
        print('\n[B기기] 새 기기 3535 — 클라우드 상태 그대로 보이는지')
        ctxB = mkctx(br)
        pgB = ctxB.new_page()
        attach_err(pgB, 'B')
        unlock(pgB, '3535')
        tilesB = pgB.evaluate("Array.from(document.querySelectorAll('#ddRole .d-tile')).map(e => e.innerText.replace(/\\n/g, '|'))")
        ok('B기기 타일 — CS 2 (안 끝난 것: 보류 2 · 확인완료 1은 타일 숫자에서 빠짐)', tilesB[0].startswith('💬|2|'), tilesB[0])
        pgB.click('#ddRole .d-tile[data-board="cs"]')
        pgB.wait_for_selector('#dRScrim .d-sheet.csx', timeout=8000)
        pgB.wait_for_timeout(600)
        tabsB = pgB.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
        ok('B기기 4탭 — 답장 대기 0 · 보류 2 · 확인완료 1', tabsB == ['답장 대기 0', '보류 2', '반송·교환 0', '확인완료 1'], tabsB)
        ok('B기기 답장 대기 빈 화면 — 🎉 다 처리했어요',
           '다 처리했어요' in pgB.inner_text('#dRStage') and '보류 탭에서 다시 볼 수 있어요' in pgB.inner_text('#dRStage'), pgB.inner_text('#dRStage')[:80])
        pgB.screenshot(path=os.path.join(SHOTS, 'v27_cloud_B_cs_empty_390.png'))
        pgB.click('#dRTabs .csx-tab[data-tab="hold"]')
        pgB.wait_for_timeout(400)
        ok('B기기 c3 — 중복 문서 중 최신(cs_c3 보류)을 씀 (옛 fbcs_cs_cs_c3 todo 로 덮이지 않음)', tabsB[1] == '보류 2', tabsB)
        holdB = pgB.evaluate("""() => ({ nick: document.querySelector('.csx-nick').innerText,
          hold: document.querySelector('.csx-holdbar') ? document.querySelector('.csx-holdbar').innerText.replace(/\\n/g, ' | ') : '',
          prog: document.querySelector('#dRProg').innerText.replace(/\\n/g, ' ') })""")
        ok('B기기 보류 탭 — Sunisa Jh(먼저 보류) → ▶ Urai Kh(방금 보류 · 메모 클라우드 보류 메모)',
           holdB['nick'] == 'Sunisa Jh' and '입금 확인 후' in holdB['hold'], holdB)
        pgB.click('#dRProg .csx-pa[data-act="csx-next"]')
        pgB.wait_for_timeout(350)
        ok('B기기 보류 두 번째 = Urai Kh · 사유 입금 확인 후 · 메모 클라우드 보류 메모 · 캡처 유지',
           pgB.inner_text('.csx-nick') == 'Urai Kh' and '입금 확인 후' in pgB.inner_text('.csx-holdbar') and
           '클라우드 보류 메모' in pgB.inner_text('.csx-holdbar') and pgB.evaluate("!!document.querySelector('.csx-capframe img')"),
           pgB.inner_text('.csx-holdbar'))
        pgB.screenshot(path=os.path.join(SHOTS, 'v27_cloud_B_cs_hold_390.png'))
        # B기기에서 ↩️ 대기로 → Firestore cs_c2 csHold false
        pgB.click('#csxBackBtn')
        f2b = wait_for(lambda: (lambda b: (lambda r: r if r and r.get('csHold') is False else None)(b.get('cs_c2', (0, None))[1]))(all_recs(TEST_SHOP, t)), pg=pgB)
        ok('B기기 ↩️ 대기로 → Firestore cs_c2 csHold:false · csHoldNote:"" · cs:todo',
           f2b and f2b.get('cs') == 'todo' and f2b.get('csHoldNote') == '' and f2b.get('csHoldAt') is None,
           f2b and {k: f2b.get(k) for k in ('cs', 'csHold', 'csHoldNote', 'csHoldAt')})
        # A기기에서도 다시 보류가 풀려 답장 대기로 보이는지 (실시간)
        pgA.wait_for_timeout(800)
        tabsA2 = pgA.evaluate("Array.from(document.querySelectorAll('#dRTabs .csx-tab')).map(e => e.innerText.replace(/\\n/g, ' '))")
        ok('A기기 실시간 반영 — 답장 대기 1 · 보류 1 · 확인완료 1', tabsA2 == ['답장 대기 1', '보류 1', '반송·교환 0', '확인완료 1'], tabsA2)
        # B기기 확인완료 탭 → Tanyalut · ↩️ 대기로 → Firestore cs_c1 todo
        pgB.click('#dRTabs .csx-tab[data-tab="done"]')
        pgB.wait_for_timeout(350)
        ok('B기기 확인완료 탭 = Tanyalut Toei', pgB.inner_text('.csx-nick') == 'Tanyalut Toei', pgB.inner_text('.csx-nick'))
        pgB.click('#csxBackBtn')
        f1b = wait_for(lambda: (lambda b: (lambda r: r if r and r.get('cs') == 'todo' and r.get('csDoneAt') is None else None)(b.get('cs_c1', (0, None))[1]))(all_recs(TEST_SHOP, t)), pg=pgB)
        ok('B기기 확인완료에서 ↩️ 대기로 → Firestore cs_c1 todo · csDoneAt null', bool(f1b), all_recs(TEST_SHOP, t)['cs_c1'][1])
        ctxA.close()
        ctxB.close()
        br.close()

    httpd.shutdown()

    # ── 정리 · 운영 무변경
    clear_shop(t)
    ok('검사 구역 shops/dream-test27 비움 (cs · kv · config · items · daylog)', all(len(list_docs(TEST_SHOP, c, t)) == 0 for c in ('cs', 'kv', 'config', 'items', 'daylog')))
    prod_after = digest('dream-delivery', t)
    ok('운영 shops/dream-delivery 무변경 (지문 동일)', prod_before == prod_after, (prod_before, prod_after))
    ok('콘솔/페이지 오류 0', len(ERRS) == 0, ERRS[:5])
    shutil.rmtree(SITE, ignore_errors=True)

    print('\n════════════════════════════════════════')
    print('PASS %d · FAIL %d · ERRS %d' % (len(PASS), len(FAIL), len(ERRS)))
    for f in FAIL:
        print('  -', f)
    if ERRS:
        print('ERRS:', ERRS[:8])
    raise SystemExit(1 if (FAIL or ERRS) else 0)


if __name__ == '__main__':
    main()
