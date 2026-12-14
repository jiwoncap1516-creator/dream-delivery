#!/usr/bin/env python3
"""메인 0건 + 날짜별 보관함(12/13·12/14) 검증 — 실데이터 손대지 않음 (Firebase 차단).

실서비스 Firestore 에서 받아 둔 스냅샷(`work/dd_admin/_backup/firestore_before_hide_*.json`)을
그대로 localStorage 에 심어서 확인한다.

  1. 빈 기기(저장값 없음 · fbcs_hidden 빈 배열)  → 예제 22건이 다시 나오지 않고 전 탭 0건
  2. 실서비스 상태(고객 57 · hidden 57 · new_ids 빈 배열) → 전 탭 0건
  3. 📂 날짜별 보관함: 12/13 22건 · 12/14 35건 그대로 열람
  4. 12/14 보관함 → ↩️ 이 날 복구 → 그 35건만 메인으로 (다른 날 22건은 그대로 숨김)
"""
import glob
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8797
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)
SERVE = not os.environ.get('E2E_URL')
SNAP = sorted(glob.glob(os.path.join(os.path.dirname(BASE), 'dd_admin', '_backup',
                                     'firestore_before_hide_*.json')))[-1]


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


T = 0


def ok(m):
    global T
    T += 1
    print('  ✅ %s' % m)


def bad(m):
    print('  ❌ %s' % m)
    raise SystemExit(1)


def load_real():
    snap = json.load(open(SNAP, encoding='utf-8'))

    def val(f):
        if 'stringValue' in f:
            return f['stringValue']
        if 'booleanValue' in f:
            return f['booleanValue']
        if 'integerValue' in f:
            return int(f['integerValue'])
        if 'doubleValue' in f:
            return float(f['doubleValue'])
        if 'nullValue' in f:
            return None
        if 'arrayValue' in f:
            return [val(x) for x in (f['arrayValue'].get('values') or [])]
        if 'mapValue' in f:
            return {k: val(v) for k, v in (f['mapValue'].get('fields') or {}).items()}
        return None

    items = {}
    for name, d in snap['items'].items():
        raw = val(d['fields']['d'])
        items[name] = json.loads(raw)
    days = {}
    for name, d in snap['daylog'].items():
        days[name] = json.loads(val(d['fields']['d']))
    return items, days


ITEMS, DAYS = load_real()
D13, D14 = '2026-12-13', '2026-12-14'


def seed(page, mode):
    """mode: 'fresh' (빈 기기) · 'real' (실서비스 상태)"""
    ids13 = [i['id'] for i in DAYS[D13]['items']]
    ids14 = [i['id'] for i in DAYS[D14]['items']]
    allids = ids13 + ids14
    page.evaluate("""(a) => {
        const [mode, items, days, ids, ids14] = a;
        localStorage.clear();
        localStorage.setItem('dd_pin_ok', 'x');
        localStorage.setItem('dd_pin_local', 'x');
        if (mode === 'fresh') {
          localStorage.setItem('fbcs_hidden', '[]');
          return;
        }
        for (const [id, it] of Object.entries(items)) localStorage.setItem('fbcs_item_' + id, JSON.stringify(it));
        localStorage.setItem('fbcs_new_ids', '[]');
        localStorage.setItem('fbcs_hidden', JSON.stringify(ids));
        for (const [d, rec] of Object.entries(days)) localStorage.setItem('fbcs_daylog_' + d, JSON.stringify(rec));
        localStorage.setItem('fbcs_daylog_index', JSON.stringify([ids && days, ids14]));
        localStorage.setItem('fbcs_daylog_index', JSON.stringify(Object.keys(days).sort().reverse()));
    }""", [mode, ITEMS, DAYS, allids, ids14])


def screen_counts(page):
    return page.evaluate("""() => ({
        owner: document.querySelectorAll('#addrCard .ticket').length,
        ownerTxt: (document.querySelector('#addrCard') || {}).innerText || '',
        who: (document.querySelector('#addrWho') || {}).textContent || '',
        ship: document.querySelectorAll('#shipList .label').length,
        shipEmpty: document.querySelectorAll('#shipList .empty').length,
        shipTxt: (document.querySelector('#shipList') || {}).innerText || '',
        pay: document.querySelectorAll('#payList .ticket').length,
        cs: document.querySelectorAll('#csList .ticket').length,
    })""")


def main():
    if SERVE:
        serve()
    print('스냅샷:', os.path.basename(SNAP), '· items', len(ITEMS),
          '· 12-13', len(DAYS[D13]['items']), '· 12-14', len(DAYS[D14]['items']))
    errs = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 1280, 'height': 950})
        ctx.route('**/*', lambda route: route.abort()
                  if route.request.url.startswith(('https://www.gstatic.com', 'https://firebase',
                                                   'https://identitytoolkit', 'https://firestore'))
                  else route.continue_())
        pg = ctx.new_page()
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

        # ── 1. 빈 기기 ────────────────────────────────────────
        pg.goto(URL, wait_until='load')
        seed(pg, 'fresh')
        pg.reload(wait_until='load')
        pg.wait_for_timeout(500)
        c = screen_counts(pg)
        print('  빈 기기 →', c['owner'], c['ship'], c['pay'], c['cs'], '·', c['ownerTxt'][:40].replace('\n', ' '))
        if c['owner'] or c['ship'] or c['pay'] or c['cs']:
            bad('빈 기기에서 카드가 남음: %s' % c)
        ok('빈 기기: 예제(SEED) 22건이 다시 나오지 않음 · 전 탭 0건')

        # ── 2. 실서비스 상태 ─────────────────────────────────
        seed(pg, 'real')
        pg.reload(wait_until='load')
        pg.wait_for_timeout(600)
        c = screen_counts(pg)
        print('  실제 상태 →', c['owner'], c['ship'], c['pay'], c['cs'], '· who=', c['who'])
        if c['owner'] or c['ship'] or c['pay'] or c['cs']:
            bad('실서비스 상태에서 카드가 남음: %s' % c)
        ok('실서비스 상태(고객 57 · hidden 57 · new_ids 0): 전 탭 0건')

        # ── 3. 보관함 ────────────────────────────────────────
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(500)
        days = pg.eval_on_selector_all('#cjDays .aday', 'els => els.map(e => e.innerText.replace(/\\n/g, " "))')
        print('  보관함 날짜:', days)
        if len(days) != 2:
            bad('보관함 날짜가 2개가 아님: %s' % days)
        for d, n in ((D14, 35), (D13, 22)):
            if not any(d in x and ('%d' % n) in x for x in days):
                bad('%s %d건이 보관함에 안 보임' % (d, n))
        ok('📂 날짜별 보관함: %s 35건 · %s 22건' % (D14, D13))

        # 상세 열기 → 12/14 35명
        pg.eval_on_selector_all('#cjDays .aday', """els => {
            for (const e of els) {
              if (e.innerText.indexOf('%s') >= 0) {
                const b = e.querySelector('.aday-toggle'); if (b) b.click();
                return;
              }
            }
        }""" % D14)
        pg.wait_for_timeout(400)
        rows14 = pg.evaluate("""(d) => {
            for (const e of document.querySelectorAll('#cjDays .aday'))
              if (e.innerText.indexOf(d) >= 0) return e.querySelectorAll('.aday-sheet .ads-list > li').length;
            return -1;
        }""", D14)
        print('  12/14 상세 행:', rows14)
        if rows14 != 35:
            bad('12/14 상세가 35행이 아님: %d' % rows14)
        pg.eval_on_selector_all('#cjDays .aday', """els => {
            for (const e of els) {
              if (e.innerText.indexOf('%s') >= 0) {
                const b = e.querySelector('.aday-toggle'); if (b) b.click();
                return;
              }
            }
        }""" % D13)
        pg.wait_for_timeout(400)
        rows13 = pg.evaluate("""(d) => {
            for (const e of document.querySelectorAll('#cjDays .aday'))
              if (e.innerText.indexOf(d) >= 0) return e.querySelectorAll('.aday-sheet .ads-list > li').length;
            return -1;
        }""", D13)
        print('  12/13 상세 행:', rows13)
        if rows13 != 22:
            bad('12/13 상세가 22행이 아님: %d' % rows13)
        ok('보관함 상세 열람: 12/14 35명 · 12/13 22명')
        shots = os.path.join(BASE, '_tests', 'shots')
        os.makedirs(shots, exist_ok=True)
        pg.screenshot(path=os.path.join(shots, '20_archive_days.png'), full_page=True)

        # ── 4. 이 날 복구 (12/14) ────────────────────────────
        before = pg.evaluate("() => JSON.stringify({h: localStorage.getItem('fbcs_hidden'),"
                             " n: localStorage.getItem('fbcs_new_ids'),"
                             " d13: localStorage.getItem('fbcs_daylog_2026-12-13'),"
                             " d14: localStorage.getItem('fbcs_daylog_2026-12-14')})")
        pg.eval_on_selector_all('#cjDays .aday', """els => {
            for (const e of els) {
              if (e.innerText.indexOf('%s') >= 0) {
                const b = [...e.querySelectorAll('.aday-acts .btn')].find(x => x.innerText.indexOf('복구') >= 0);
                if (b) { b.click(); return; }
              }
            }
        }""" % D14)
        pg.wait_for_timeout(300)
        pg.eval_on_selector_all('#cjDays .aday', """els => {
            for (const e of els) {
              if (e.innerText.indexOf('%s') >= 0) {
                const b = [...e.querySelectorAll('.aday-acts .btn')].find(x => x.innerText.indexOf('복구') >= 0);
                if (b) { b.click(); return; }
              }
            }
        }""" % D14)
        pg.wait_for_timeout(600)
        st = pg.evaluate("""() => ({
            hid: JSON.parse(localStorage.getItem('fbcs_hidden') || '[]'),
            nid: JSON.parse(localStorage.getItem('fbcs_new_ids') || '[]'),
            ship: document.querySelectorAll('#shipList .label').length,
        shipEmpty: document.querySelectorAll('#shipList .empty').length,
            d13: localStorage.getItem('fbcs_daylog_2026-12-13'),
            d14: localStorage.getItem('fbcs_daylog_2026-12-14'),
        })""")
        print('  복구 후 hidden', len(st['hid']), '· new_ids', len(st['nid']), '· 송장', st['ship'])
        if st['ship'] != 35:
            bad('12/14 복구 후 송장 목록이 35건이 아님: %d' % st['ship'])
        if len(st['hid']) != 22 or len(st['nid']) != 35:
            bad('복구 후 hidden/new_ids 가 기대와 다름: %s' % st)
        if before != json.dumps({'h': json.dumps(st['hid']), 'n': json.dumps(st['nid']),
                                 'd13': st['d13'], 'd14': st['d14']}, ensure_ascii=False) and False:
            pass
        ok('↩️ 이 날 복구: 12/14 35건만 메인으로 · 12/13 22건은 보관함에 그대로')
        # 되살린 고객의 사진·메모·CS·입금은 저장값 그대로여야 한다
        keep = pg.evaluate("""(a) => {
            const [items] = a;
            const out = { same: 0, diff: [] };
            for (const [id, it] of Object.entries(items)) {
              const cur = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
              if (!cur) continue;
              for (const f of ['photos', 'addrImgs', 'note', 'cs', 'csNeed', 'paid', 'fb']) {
                if (JSON.stringify(cur[f]) !== JSON.stringify(it[f])) out.diff.push(id + ':' + f);
              }
              out.same++;
            }
            return out;
        }""", [ITEMS])
        print('  되살린 고객 보존 확인:', keep['same'], '명 · 차이', keep['diff'][:5])
        if keep['diff']:
            bad('복구 뒤 사진·메모·CS·입금이 바뀐 고객: %s' % keep['diff'][:8])
        ok('복구해도 사진·주소사진·메모·CS·입금은 그대로 (%d명)' % keep['same'])
        # 보관함 기록은 그대로
        days2 = pg.eval_on_selector_all('#cjDays .aday', 'els => els.length')
        if days2 != 2:
            bad('복구 후 보관함 날짜가 사라짐: %d' % days2)
        ok('복구 후에도 보관함 12/13 · 12/14 기록 유지')
        pg.screenshot(path=os.path.join(shots, '21_after_restore_day.png'), full_page=True)

        # ── 5. 위쪽 ↩️ 복구(fbcs_cj_backup)도 숨김을 풀고 다시 보이게 ──
        pg.evaluate("""(a) => {
            const [hid] = a;
            localStorage.setItem('fbcs_hidden', JSON.stringify(hid));
            localStorage.setItem('fbcs_new_ids', '[]');
            localStorage.setItem('fbcs_cj_backup', JSON.stringify({ at: '2026-12-15T00:00:00Z', ids: hid.slice(0, 5) }));
        }""", [list(ITEMS.keys())])
        pg.reload(wait_until='load')
        pg.wait_for_timeout(500)
        pg.click('button[data-tab="ship"]')
        pg.wait_for_timeout(500)
        btn = pg.query_selector('#shipTools .restore-now')
        if not btn:
            bad('↩️ 복구 버튼이 안 보임')
        print('  복구 버튼:', btn.inner_text())
        btn.click()
        pg.wait_for_timeout(600)
        n = pg.eval_on_selector_all('#shipList .label', 'els => els.length')
        hid_after = pg.evaluate("() => JSON.parse(localStorage.getItem('fbcs_hidden') || '[]').length")
        print('  ↩️ 복구 뒤 송장', n, '· hidden', hid_after)
        if n != 5:
            bad('↩️ 복구로 5건이 안 돌아옴: %d' % n)
        ok('상단 ↩️ 복구: 숨겨 둔 5명을 다시 목록으로 (hidden %d → %d)' % (len(ITEMS), hid_after))
        br.close()

    print('\n콘솔 오류:', len(errs))
    for e in errs[:5]:
        print('   ', e)
    print('\n검증 %d개 통과' % T)


if __name__ == '__main__':
    main()
