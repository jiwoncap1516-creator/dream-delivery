#!/usr/bin/env python3
"""CJ 송장 이름 규칙 — 실제 앱에서 끝까지 (천리안 아님 · Firebase 막고 이 기기만).

· 운영 Firestore 는 읽지도 쓰지도 않는다 (firebase · juso 요청 전부 abort).
· 이 기기(localStorage)에 이름이 제각각인 고객 6명을 심고
  사장(3535) → 📄 CJ 송장 접수 → 엑셀을 받아 22번째 열(받는분성명)을 확인한다.
· 명단 붙여넣기 미리보기(📥 엑셀·CSV)도 같은 이름을 쓰는지 함께 본다.
  (v17 화면에서 그 칸은 접혀 있어서 index.html 안의 cjName 을 그대로 돌리는
   _tests/cj_name_unit.py 가 대신 검사한다.)

    LD_LIBRARY_PATH=/workspace/.local/chromedeps/usr/lib/x86_64-linux-gnu python3 _tests/cj_name_e2e.py
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8807
os.makedirs(SHOTS, exist_ok=True)

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr')

# 이름 규칙 확인용 고객 — (id, name, fb, 기대 송장 이름)
PEOPLE = [
    ('cn1', '', 'Jiffy Onnum', 'Jiffy'),                # 이름 없음 → 페북 5글자
    ('cn2', 'ลูบี่', 'Jantraporn Masosot', 'Jantr'),      # 태국어 이름 → 페북 5글자
    ('cn3', '넨', '', '넨님'),                            # 한 글자 → 님
    ('cn4', '라리타', 'Lalita S.', '라리타'),              # 보통 이름 그대로
    ('cn5', '', 'สุวิตรา เฮืองฮุง', 'สุวิต'),             # 페북도 태국어뿐 → 3글자
    ('cn6', '', '', '고객님'),                            # 둘 다 없음
]

SEED = """(people) => {
  const items = people.map((p, i) => ({
    id: p[0], fb: p[2], name: p[1], phone: '010-1234-000' + i, zip: '1264' + i,
    address: '경기도 여주시 세종로 ' + (100 + i) + ' 2층',
    msg: '외국인사진필수', raw: '이름 규칙 확인용',
    approved: true, ownerAt: new Date().toISOString(), hold: false,
    paid: true, amount: 20000, photos: [], addrImgs: [], addrThumbs: []
  }));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(x => x.id)));
  items.forEach(x => localStorage.setItem('fbcs_item_' + x.id, JSON.stringify(x)));
  localStorage.setItem('fbcs_hidden', '[]');
}
"""


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

bad = []


def ok(cond, msg):
    print(('OK   ' if cond else 'FAIL ') + msg)
    if not cond:
        bad.append(msg)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={'width': 1280, 'height': 950}, accept_downloads=True)
    ctx.route('**/*', lambda r: r.abort() if any(b in r.request.url for b in BLOCK) else r.continue_())
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.on('console', lambda m: errs.append(m.text[:160]) if m.type == 'error'
          and 'ERR_FAILED' not in m.text else None)

    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)          # 사장님용
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(1200)

    pg.evaluate(SEED, [list(x) for x in PEOPLE])
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_timeout(1500)

    # 📄 CJ 송장 접수 → 엑셀
    pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
    with pg.expect_download(timeout=30000) as dl:
        pg.click('button[data-act="cj"]')
    d = dl.value
    path = os.path.join(SHOTS, 'cjname_' + d.suggested_filename)
    d.save_as(path)

    import openpyxl
    ws = openpyxl.load_workbook(path).active
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    names = [r[21] for r in rows if r[0]]
    print('엑셀 받는분성명:', names)
    ok(len(names) == len(PEOPLE), '송장 %d행 (기대 %d)' % (len(names), len(PEOPLE)))
    for want in [x[3] for x in PEOPLE]:
        ok(want in names, '송장에 %r 있음' % want)
    def thai_base(s):        # 태국어 소리표시는 앞 글자에 붙는다 — 글자 수로 세지 않는다
        marks = set('\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d\u0e4e')
        return sum(1 for ch in s if '\u0e00' <= ch <= '\u0e7f' and ch not in marks)

    ok(all(thai_base(n) <= 3 for n in names),
       '태국어 이름은 3글자까지 %s' % [(n, thai_base(n)) for n in names if thai_base(n)])
    ok(all(len(n) >= 2 for n in names), '두 글자 이상 (한 글자 없음)')
    ok(not errs, 'JS 오류 없음 %s' % (errs[:3] or ''))
    pg.screenshot(path=os.path.join(SHOTS, 'cjname_export.png'))
    ctx.close()
    br.close()

print()
if bad:
    print('❌ 실패 %d건' % len(bad))
    for b in bad:
        print('   ·', b)
    raise SystemExit(1)
print('✅ 앱에서 끝까지 확인 — 이름 규칙 그대로 송장에 들어감')
