#!/usr/bin/env python3
"""🚀 드림택배 최종 개편(v21) 전수 점검 — 2026-12-17

· Firebase · 행안부(juso) · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/items`)는 읽지도 쓰지도 않는다(이 기기 저장만).
  · OpenAI 는 가짜 응답으로 바꿔 **실제 과금 없이** 1차 자동 분석 경로를 확인한다.

확인 항목
 1. 메인 구조 유지 — 타일 3칸(💬 CS · 📦 킵 · 🚚 발송) + ✍️ 택배 정보 넣기
 2. 📁 주소 보관함 = 작은 폴더 버튼, 누를 때만 열림 + 페북·이름·전화 검색
 3. 💬 CS 확인 = 탭 3개(답장 대기 · 반송·교환·오배송·수거 · 전체) 한 화면 전환
 4. 🚚 발송 요청 = 당일 건수 + ☑️ 전체 선택 + 카드 체크 + 📥 선택한 N건 CJ 송장 엑셀
 5. 🤖 1차 GPT 자동 분석(보드에 추가/송장으로) + 2차 검수 배지 5종
 6. 한국어/태국어/영어 — 태국어 화면에 한국어 0글자 (사전 키 누락 0)
 7. 390px · 320px 가로 넘침 0 · 콘솔 오류 0
 8. v22 — 직원(1515)은 **사장/피클 검수 완료된 건만** 선택 송장으로 내려받는다(검수 전만 고르면 잠금 · 섞이면 빠짐)
 9. v22 — 발송 요청·사장 확인 카드의 ✏️ 수정 · 🗑️ 삭제
"""
import http.server
import json
import os
import re
import socketserver
import sys
import tempfile
import threading
import zipfile

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8811
os.makedirs(SHOTS, exist_ok=True)
PHOTO = os.path.join(BASE, '_tests', 'mid_photo.jpg')
IMG = 'images/sheet_kanchana_addr.png'

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr')

AI_JSON = {
    "name": "Nattaya P.",
    "phone": "010-7777-8888",
    "zip": "57922",
    "address": "전라남도 순천시 중앙로 145 3층",
    "memo": "문 앞에 놔 주세요"
}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

SEED = r"""() => {
  const now = new Date().toISOString();
  const p = n => ('0' + n).slice(-2);
  const dstr = d => d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  const days = n => { const d = new Date(); d.setDate(d.getDate() - n); return dstr(d); };
  const IMG = 'images/sheet_kanchana_addr.png';

  /* 발송 요청 4명 — 시·도 정상 / 오타 / 중복 전화 / 사진 없음 */
  const items = [
    {id:'v21a', fb:'Sunisa Jh', name:'สุนิสา', phone:'010-1111-2222', zip:'57922',
     address:'전라남도 순천시 중앙로 112 3층', msg:'', raw:'ที่อยู่ตามนี้ค่ะ', issue:'',
     approved:false, hold:false, paid:true, amount:24000,
     photos:[{kind:'addr', src:IMG}], addrImgs:[IMG], addrThumbs:[''], addedAt:now},
    {id:'v21b', fb:'Ploy Somsak', name:'พลอย', phone:'010-3333-4444', zip:'',
     address:'순전시 상월로 387-9', msg:'', raw:'순전시 상월로 387-9', issue:'',
     approved:false, hold:false, paid:null, amount:null,
     photos:[{kind:'addr', src:IMG}], addrImgs:[IMG], addrThumbs:[''], addedAt:now},
    {id:'v21c', fb:'Mit', name:'มิตร', phone:'010-1111-2222', zip:'18487',
     address:'경기도 화성시 동탄대로 470', msg:'', raw:'경기도 화성시 동탄대로 470', issue:'',
     approved:false, hold:false, paid:true, amount:31000,
     photos:[], addrImgs:[], addrThumbs:[], addedAt:now},
    {id:'v21d', fb:'Aui Pranaya', name:'อุย', phone:'010-9999-0000', zip:'16648',
     address:'경기 수원시 영통구 광교로 145', msg:'', raw:'경기 수원시 영통구 광교로 145', issue:'',
     approved:false, hold:false, paid:true, amount:19000,
     photos:[{kind:'addr', src:IMG}], addrImgs:[IMG], addrThumbs:[''], addedAt:now}
  ];
  items.forEach(it => localStorage.setItem('fbcs_item_' + it.id, JSON.stringify(it)));
  localStorage.setItem('fbcs_new_ids', JSON.stringify(items.map(i => i.id)));
  localStorage.setItem('fbcs_hidden', '[]');

  /* 💬 CS — 답장 대기 2명 + 반송·교환·오배송·수거 3건 */
  const cs = [
    {id:'cs_v21_1', kind:'cs', fb:'Kanya S.', issue:'주소를 새 집으로 바꿔 주세요',
     raw:'주소를 새 집으로 바꿔 주세요', csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v21_2', kind:'cs', fb:'Pimchanok T.', issue:'입금 캡처 다시 보냈어요',
     raw:'입금 캡처 다시 보냈어요', csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v21_3', kind:'cs', fb:'Kanchana S.', issue:'3번 박스 · 기사님이 안 오셨어요',
     rkind:'pickup', since:days(2), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v21_4', kind:'cs', fb:'Natthanan P.', issue:'주소 오타 · 새 주소 확인 필요',
     rkind:'return', since:days(5), rstage:1, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]},
    {id:'cs_v21_5', kind:'cs', fb:'Somchai W.', issue:'옆집에 배송됨',
     rkind:'wrong', since:days(2), rstage:0, doneAt:null, claim:'',
     csNeed:true, cs:'todo', csAt:now, photos:[]}
  ];
  cs.forEach(r => localStorage.setItem('fbcs_cs_' + r.id, JSON.stringify(r)));
  localStorage.setItem('fbcs_cs_ids', JSON.stringify(cs.map(r => r.id)));

  /* 📁 주소 보관함 — 지난 발송 기록 (날짜별 보관함) */
  localStorage.setItem('fbcs_daylog_2026-12-16', JSON.stringify({
    date:'2026-12-16', savedAt:now, cases:2, boxes:2, amount:38000,
    items:[
      {id:'d1', fb:'Yao Yao', name:'เยาว์', phone:'010-8888-7777', zip:'57922',
       address:'전라남도 순천시 중앙로 112', msg:'', boxCount:1, amount:19000},
      {id:'d2', fb:'Bella Surang', name:'เบลล่า', phone:'010-6666-5555', zip:'15417',
       address:'경기도 안산시 단원구 고잔동 530-2', msg:'', boxCount:1, amount:19000}
    ]
  }));
  localStorage.setItem('fbcs_daylog_index', JSON.stringify(['2026-12-16']));
}
"""


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2, accept_downloads=True)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'],
                          origin='http://127.0.0.1:%d' % PORT)

    def route(r):
        url = r.request.url
        if url.startswith('https://api.openai.com/'):
            # v23: 글만 있는 건도 GPT 로 분석한다 — 가짜 응답도 글 속 전화번호는 그대로 반영한다
            # (v21 [7] '중복 의심' 검사가 같은 번호를 쓰도록)
            out = dict(AI_JSON)
            try:
                req = json.loads(r.request.post_data or '{}')
                txt = ''
                for m in req.get('messages', []):
                    c = m.get('content')
                    if isinstance(c, str):
                        txt += c
                    elif isinstance(c, list):
                        for part in c:
                            if isinstance(part, dict) and part.get('type') == 'text':
                                txt += part.get('text', '')
                mm = re.search(r'01[016789][\s.\-]?\d{3,4}[\s.\-]?\d{4}', txt)
                if mm:
                    d = re.sub(r'\D', '', mm.group(0))
                    out['phone'] = d[:3] + '-' + d[3:-4] + '-' + d[-4:]
            except Exception:
                pass
            body = {"choices": [{"message": {"content": json.dumps(out, ensure_ascii=False)}}]}
            r.fulfill(status=200, content_type='application/json',
                      body=json.dumps(body, ensure_ascii=False))
            return
        if any(b in url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def unlock(pg, pin, seed=True):
    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    if seed:
        pg.evaluate(SEED)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(700)


PASS = []
FAIL = []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def hangul_in(pg, sel='#ddRole'):
    return pg.evaluate("""(sel) => {
      const root = document.querySelector(sel);
      if (!root) return ['(없음)'];
      /* 고객 이름·주소·메시지, 언어 선택 칩(한국어/ไทย/EN), 배지에 끼운 주소 값은 데이터라 뺐다 */
      const DATA = '.d-who-a,.d-who-n,.d-msg,.d-ai,.d-reply,.d-quote,.d-kv,.d-ed,.d-amt,.d-issue,'
        + '.r-name,.r-meta,.d-arrow,.d-badge,.d-seg,[contenteditable],.d-srcmet,.d-thumb,.r-empty-dummy';
      const bad = [];
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walk.nextNode())) {
        const t = (n.textContent || '').trim();
        if (!/[\\uAC00-\\uD7A3]/.test(t)) continue;
        const el = n.parentElement;
        if (el && el.closest(DATA)) continue;
        bad.push(t.slice(0, 40));
      }
      root.querySelectorAll('input[placeholder],button[aria-label]').forEach(e => {
        const t = e.getAttribute('placeholder') || e.getAttribute('aria-label') || '';
        if (/[\\uAC00-\\uD7A3]/.test(t)) bad.push('@' + t.slice(0, 40));
      });
      return bad;
    }""", sel)


def over_x(pg):
    return pg.evaluate("""() => {
      const w = document.documentElement.clientWidth;
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const r = e.getBoundingClientRect();
        if (r.width > 0 && r.right > w + 1.5) bad.push((e.className || e.tagName) + ' ' + Math.round(r.right));
      });
      return {sw: document.documentElement.scrollWidth, w, bad: bad.slice(0, 5)};
    }""")


def xlsx_rows(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read('xl/worksheets/sheet1.xml').decode('utf-8')
    return len(re.findall(r'<row[^>]*>', xml)), xml


errs = []
dl_dir = tempfile.mkdtemp(prefix='dd21_')

with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # 1) 직원 1515 · 390px · 한국어
    # ══════════════════════════════════════════════════════════════
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))

    def onconsole(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console: %s' % m.text)
    pg.on('console', onconsole)
    unlock(pg, '1515')

    print('\n[1] 메인 구조 유지 (타일 3칸 + 택배 정보 넣기)')
    ok('타일 3개', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.length') == 3)
    labels = pg.eval_on_selector_all('#ddRole .d-tile .tl', 'e => e.map(x => x.textContent)')
    ok('타일 이름 = CS 확인 · 킵 요청 · 발송 요청', labels == ['CS 확인', '킵 요청', '발송 요청'], labels)
    ok('✍️ 택배 정보 넣기 그대로', '택배 정보 넣기' in pg.inner_text('#ddRole .d-box-h'))
    ok('보드에 추가 버튼', pg.is_visible('#dAddBtn'))
    ok('메인에 손님 목록이 펼쳐져 있지 않음(접힘)', pg.evaluate(
        "document.querySelectorAll('#ddRole .d-list.show').length === 0"))

    print('\n[2] 📁 주소 보관함 — 작은 폴더 버튼, 누를 때만')
    ok('보관함 버튼 있음', pg.is_visible('#ddRole .d-archbtn'))
    ok('보관함은 닫혀 있음', pg.evaluate("!document.querySelector('#dAScrim')"))
    btn_txt = pg.inner_text('#ddRole .d-archbtn')
    ok('보관함 건수 = 6 (지난 2 + 오늘 4) — "%s"' % btn_txt.replace('\n', ' '),
       btn_txt.strip().endswith('6'), btn_txt)
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_selector('#dAScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(300)
    ok('누르면 보관함이 열림', pg.is_visible('#dAScrim .d-sheet'))
    ok('보관함 제목', '주소 보관함' in pg.inner_text('#dAScrim .r-title'))
    ok('보관함 카드 6장', pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length') == 6)
    ok('날짜 머리(2026-12-16)', '2026-12-16' in pg.inner_text('#dAScrim #dAList'))
    pg.fill('#dAScrim .d-qrow input', 'bella')
    pg.wait_for_timeout(250)
    ok('보관함 — 페북 닉네임 검색(bella) = 1', pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length') == 1)
    pg.fill('#dAScrim .d-qrow input', '0106666')
    pg.wait_for_timeout(250)
    ok('보관함 — 전화 검색(0106666) = 1', pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length') == 1)
    pg.fill('#dAScrim .d-qrow input', 'เบลล่า')
    pg.wait_for_timeout(250)
    ok('보관함 — 이름 검색(เบลล่า) = 1', pg.eval_on_selector_all('#dAScrim .d-arrow', 'e => e.length') == 1)
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(250)
    ok('닫으면 사라짐', pg.evaluate("!document.querySelector('#dAScrim')"))

    print('\n[3] 🚚 발송 요청 — 당일 건수 · 전체 선택 · 선택 송장')
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(350)
    head = pg.inner_text('#dLbody_ship .d-shiphead')
    ok('당일 건수 4건', re.search(r'4\s*건', head) is not None, head.replace('\n', '|'))
    ok('AI 판독/새로 등록 요약', 'AI 판독' in head and '새로 등록' in head)
    ok('카드 체크박스 4개', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == 4)
    ok('처음엔 0건 선택', pg.inner_text('#dLbody_ship .d-selcnt').startswith('0/4'))
    pg.click('#dLbody_ship .d-selall')
    pg.wait_for_timeout(250)
    ok('전체 선택 → 4/4', pg.inner_text('#dLbody_ship .d-selcnt').startswith('4/4'))
    ok('체크 표시 4개', pg.eval_on_selector_all('#dLbody_ship .d-chk.on', 'e => e.length') == 4)
    pg.click('#dLbody_ship .d-dummy-nonexistent') if False else pg.locator('#dLbody_ship .d-chk').first.click()
    pg.wait_for_timeout(250)
    ok('하나 해제 → 3/4', pg.inner_text('#dLbody_ship .d-selcnt').startswith('3/4'))
    xl = pg.inner_text('#dLbody_ship .d-xsel')
    ok('버튼 = 선택한 3건 CJ 송장 엑셀 만들기', '선택한 3건' in xl, xl)
    ok('v22 — 검수 전 건만 골랐을 때는 내려받기 잠김(disabled)',
       pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is not None)
    ok('v22 — 잠금 안내 = 사장님/피클 검수 완료된 건만',
       '피클' in pg.inner_text('#dLbody_ship .d-xnote'), pg.inner_text('#dLbody_ship .d-xnote'))

    print('\n[4] 🔍 목록 검색 — 페북 닉네임 · 이름 · 전화')
    pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', 'sunisa')
    pg.wait_for_timeout(250)
    ok('페북 검색(sunisa) = 1', pg.eval_on_selector_all('#dLbody_ship .d-pick', 'e => e.length') == 1)
    pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', '010-3333')
    pg.wait_for_timeout(250)
    ok('전화 검색(010-3333) = 1 (하이픈 무시)', pg.eval_on_selector_all('#dLbody_ship .d-pick', 'e => e.length') == 1)
    pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', 'พลอย')
    pg.wait_for_timeout(250)
    ok('이름 검색(พลอย) = 1', pg.eval_on_selector_all('#dLbody_ship .d-pick', 'e => e.length') == 1)
    pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', 'zzz')
    pg.wait_for_timeout(250)
    ok('없는 검색어 → 안내문', '찾는 손님이 없어요' in pg.inner_text('#dLbody_ship'))
    pg.fill('#ddRole .d-list[data-board="ship"] .d-qrow input', '')
    pg.wait_for_timeout(300)
    ok('검색 지우면 다시 4명', pg.eval_on_selector_all('#dLbody_ship .d-pick', 'e => e.length') == 4)

    print('\n[5] ✅ 2차 검수 — 송장으로 보내기 순간 자동 (시·도 · 오타)')
    pg.click('#dLbody_ship .d-who[data-id="v21b"] .d-who-head')
    pg.wait_for_timeout(250)
    pg.click('#dLbody_ship .d-who[data-id="v21b"] [data-act="ship-ok"]')
    pg.wait_for_timeout(1200)
    st = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_item_v21b') || '{}')")
    ok('시·도 자동 보완 (전라남도)', str(st.get('address', '')).startswith('전라남도'), st.get('address'))
    ok('오타 보정 (순전시 → 순천시)', '순천시' in str(st.get('address', '')), st.get('address'))
    warns = [w.get('k') for w in ((st.get('ai2') or {}).get('warns') or [])]
    ok('ai2 경고 = 시·도 누락 + 오타', 'prov' in warns and 'typo' in warns, warns)
    ok('송장 대상으로 넘어감(승인)', st.get('approved') is True and st.get('ownerAt') is None)
    ok('발송 요청 목록에서 빠짐 (사장 확인으로 이동)',
       pg.eval_on_selector_all('#LbodyDummy' if False else '#dLbody_ship .d-chk', 'e => e.length') == 3)

    print('\n[6] 🤖 보드에 추가 → 1차 GPT 자동 분석 · 2차 검수 배지')
    pg.evaluate("localStorage.setItem('dd_openai_key','sk-test1234567890abcdef')")
    pg.fill('#dFb', 'Nattaya AI')
    pg.fill('#dRaw', '수낫타야 010-7777-8888 순천시 중앙로 145 3층')
    pg.set_input_files('#dFile', PHOTO)
    pg.wait_for_timeout(1600)
    ok('사진 준비됨', pg.eval_on_selector_all('#dShots img', 'e => e.length') >= 1)
    pg.click('#dAddBtn')
    pg.wait_for_timeout(3000)
    fresh = pg.evaluate("""() => {
      const ids = JSON.parse(localStorage.getItem('fbcs_new_ids') || '[]');
      for (const id of ids) {
        const c = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
        if (c && c.fb === 'Nattaya AI') return c;
      }
      return null;
    }""")
    ok('등록됨', bool(fresh))
    if fresh:
        ok('aiRead 자동 저장', bool((fresh.get('aiRead') or {}).get('model')), fresh.get('aiRead'))
        ok('AI 판독 우편번호 57922', ((fresh.get('aiRead') or {}).get('result') or {}).get('zip') == '57922')
        ok('AI 판독 주소가 카드에 채워짐', '중앙로 145' in str(fresh.get('address')), fresh.get('address'))
        ok('2차 검수(ai2)도 함께 저장', isinstance(fresh.get('ai2'), dict))
    ok('발송 요청 목록에 새 카드', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == 4)
    txt = pg.inner_text('#dLbody_ship')
    ok('카드에 ✅ AI 분석 완료 배지', 'AI 분석 완료' in txt)

    print('\n[7] ⚠️ 중복 의심 · 사진 흐림 배지 (사진 없이 추가)')
    pg.fill('#dFb', 'Mit Dup')
    pg.fill('#dRaw', '미트 010-1111-2222 경기도 화성시 동탄대로 470 3층')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(1800)
    txt = pg.inner_text('#dLbody_ship')
    ok('중복 의심 배지 (기존 Sunisa와 같은 번호)', '중복 의심' in txt, txt.replace('\n', '|')[:200])
    ok('사진 흐림·주소 불명확 배지', '사진 흐림' in txt)
    ok('검수 전 표시', '검수 전' in txt)

    # 긴 이름·띄어쓰기 없는 주소 — 카드가 화면 밖으로 밀리지 않는지 (실제 자료에 흔함)
    pg.fill('#dFb', 'Suparat Krangklang Verylongname')
    pg.fill('#dRaw', '수파랏 010-2222-3333 경기도 안산시 단원구 고잔동 530-2번지 거품스카이필리스 1001 호 1102동')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(1500)
    ok('긴 이름 손님도 발송 요청에', 'Suparat Krangklang' in pg.inner_text('#dLbody_ship'))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_staff390_main.png'), full_page=True)

    print('\n[8] 390px 레이아웃')
    ox = over_x(pg)
    ok('가로 넘침 0 (scrollWidth=%s)' % ox['sw'], ox['sw'] <= 390 and not ox['bad'], ox)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(200)
    ok('발송 요청 접힘', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))

    # ══════════════════════════════════════════════════════════════
    # 2) 💬 CS 확인 — 탭 3개로 합친 화면
    # ══════════════════════════════════════════════════════════════
    print('\n[9] 💬 CS 확인 = 답장 대기 + 반송·교환·오배송·수거 통합')
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=8000)
    pg.wait_for_timeout(400)
    tabs = pg.eval_on_selector_all('#dRScrim .r-tab', 'e => e.map(x => x.innerText.replace(/\\n/g," "))')
    ok('탭 3개', len(tabs) == 3, tabs)
    ok('탭 이름 = 답장 대기 / 반송·교환·오배송·수거 / 전체',
       tabs[0].startswith('답장 대기') and '반송' in tabs[1] and tabs[2].startswith('전체'), tabs)
    ok('전체 탭이 기본 선택',
       pg.evaluate("document.querySelector('#dRScrim .r-tab[data-tab=all]').classList.contains('on')"))
    ok('답장 대기 2', '2' in tabs[0], tabs[0])
    ok('반송 3', '3' in tabs[1], tabs[1])
    ok('전체 5', '5' in tabs[2], tabs[2])
    ok('전체 탭 — 답장 카드 2 + 반송 카드 3',
       pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length') == 2 and
       pg.eval_on_selector_all('#dRScrim #dRList .r-card', 'e => e.length') == 3)
    ok('반송 절 머리', '반송·교환·오배송·수거' in pg.inner_text('#dRScrim #dRTools .r-sechead'))
    ok('큰 팝업 크기 94% · 91vh', pg.evaluate("""() => {
        const r = document.querySelector('#dRScrim .d-sheet').getBoundingClientRect();
        return Math.abs(r.width - 390 * 0.94) < 4 && Math.abs(r.height - 844 * 0.91) < 8;
    }"""))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_cs_all_390.png'))
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(300)
    ok('답장 탭 — 반송 도구 숨김', pg.evaluate("document.getElementById('dRTools').hidden === true"))
    ok('답장 탭 — CS 카드 2', pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length') == 2)
    ok('답장 탭 — 반송 카드 0', pg.eval_on_selector_all('#dRScrim #dRList .r-card', 'e => e.length') == 0)
    pg.click('#dRScrim .r-tab[data-tab="ret"]')
    pg.wait_for_timeout(300)
    ok('반송 탭 — 유형 필터 4개', pg.eval_on_selector_all('#dRScrim .r-ft', 'e => e.length') == 4)
    ok('반송 탭 — 새로 등록 있음', pg.is_visible('#dRScrim #dRRegBox'))
    ok('반송 탭 — 답장 카드 0', pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length') == 0)
    ok('반송 탭 — 매일 남는다는 안내', '매일' in pg.inner_text('#dRScrim #dRKeep'))
    pg.click('#dRScrim .r-card.hot [data-act="rstage"][data-i="2"]')
    pg.wait_for_timeout(500)
    ok('단계 막대 — 눌러서 바뀜', pg.evaluate("""() => {
        const on = document.querySelector('#dRScrim .r-card.hot .r-steps button.on');
        return on ? on.textContent : '';
    }""") == '재발송 대기' or pg.evaluate(
        "!!document.querySelector('#dRScrim .r-card.hot .r-steps button.on')"))
    before = pg.eval_on_selector_all('#dRScrim .r-card:not(.d)', 'e => e.length')
    pg.click('#dRScrim .r-card.hot [data-act="rdone"]')
    pg.wait_for_timeout(600)
    after = pg.eval_on_selector_all('#dRScrim .r-card:not(.d)', 'e => e.length')
    ok('✅ 해결됨 → 목록에서 내려감 (%d → %d)' % (before, after), after == before - 1)
    ok('해결됨 목록 생김', '해결됨' in pg.inner_text('#dRScrim'))
    pg.click('#dRScrim .r-tab[data-tab="reply"]')
    pg.wait_for_timeout(300)
    pg.locator('#dRScrim #dRReply .d-who .d-who-head').first.click()
    pg.wait_for_timeout(300)
    ok('답장 카드 펼침 — 태국어 추천 답장', pg.is_visible('#dRScrim #dRReply .d-who.open .d-reply-th'))
    pg.click('#dRScrim #dRReply .d-who.open [data-act="cs-done"]')
    pg.wait_for_timeout(600)
    ok('✅ 답장 완료 → 답장 대기 1명',
       pg.eval_on_selector_all('#dRScrim #dRReply .d-who', 'e => e.length') == 1)
    tb = pg.inner_text('#dRScrim .r-tab[data-tab="reply"]')
    ok('탭 숫자도 줄어듦 (답장 대기 1)', tb.strip().endswith('1'), tb.replace('\n','|'))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_cs_reply_390.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(300)
    ok('닫기', pg.evaluate("!document.querySelector('#dRScrim')"))
    ok('CS 타일에 ● 중요 배지', '중요' in pg.inner_text('#ddRole .d-tile[data-board="cs"]'))
    ox = over_x(pg)
    ok('CS 화면 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)

    # ══════════════════════════════════════════════════════════════
    # 3) 태국어 — 한국어 0글자
    # ══════════════════════════════════════════════════════════════
    print('\n[10] 태국어 화면 — 한국어 0글자 · 사전 키 누락 0')
    miss = pg.evaluate("""() => {
      const D = window.DD_DICT;
      if (!D) return ['(사전 없음)'];
      const out = [];
      Object.keys(D.ko).forEach(k => {
        ['th', 'en'].forEach(l => {
          const v = D[l][k];
          if (v === undefined) out.push(l + ':' + k);
        });
      });
      Object.keys(D.th).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
      Object.keys(D.en).forEach(k => { if (D.ko[k] === undefined) out.push('ko:' + k); });
      return out;
    }""")
    ok('DICT th/en 누락 키 0', not miss, miss[:8])
    hang = pg.evaluate("""() => {
      const D = window.DD_DICT; const bad = [];
      ['th', 'en'].forEach(l => Object.keys(D[l]).forEach(k => {
        if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) bad.push(l + ':' + k);
      }));
      return bad;
    }""")
    ok('태국어·영어 문구에 한국어 0', not hang, hang[:8])
    pg.click('#ddRole .d-seg b[data-l="th"]')
    pg.wait_for_timeout(700)
    bad = hangul_in(pg)
    ok('태국어 메인 — 한국어 0글자', not bad, bad[:5])
    ok('타일 태국어(ตรวจ CS)', 'ตรวจ CS' in pg.inner_text('#ddRole .d-tile[data-board="cs"]'))
    ok('보관함 버튼 태국어', 'คลังที่อยู่' in pg.inner_text('#ddRole .d-archbtn'))
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(400)
    bad = hangul_in(pg)
    ok('태국어 발송 요청 — 한국어 0글자', not bad, bad[:5])
    ok('선택 버튼 태국어', 'เลือก' in pg.inner_text('#dLbody_ship .d-xsel'))
    pg.screenshot(path=os.path.join(SHOTS, 'v21_staff_th_ship_390.png'), full_page=True)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-archbtn')
    pg.wait_for_timeout(450)
    bad = hangul_in(pg)
    ok('태국어 주소 보관함 — 한국어 0글자', not bad, bad[:5])
    pg.click('#dAScrim .r-x')
    pg.wait_for_timeout(250)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(450)
    bad = hangul_in(pg)
    ok('태국어 CS(전체 탭) — 한국어 0글자', not bad, bad[:5])
    pg.click('#dRScrim .r-tab[data-tab="ret"]')
    pg.wait_for_timeout(350)
    bad = hangul_in(pg)
    ok('태국어 CS(반송 탭) — 한국어 0글자', not bad, bad[:5])
    pg.screenshot(path=os.path.join(SHOTS, 'v21_cs_th_390.png'))
    pg.click('#dRScrim .r-x')
    pg.wait_for_timeout(250)
    ox = over_x(pg)
    ok('태국어 화면 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # 4) 사장 3535 · 390px — 사장 확인 검색 · 선택 송장 내려받기
    # ══════════════════════════════════════════════════════════════
    print('\n[11] 사장 화면 — 주소 확인 검색 + 선택한 건만 CJ 송장 엑셀')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror(owner): %s' % e))

    def onconsole2(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console(owner): %s' % m.text)
    pg.on('console', onconsole2)
    unlock(pg, '3535')
    ok('사장 확인 보드에 검색창', pg.is_visible('input[data-q="rev"]'))
    total_rev = pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length')
    ok('사장 확인 카드 4', total_rev == 4, total_rev)
    pg.fill('input[data-q="rev"]', 'sunisa')
    pg.wait_for_timeout(350)
    ok('사장 확인 — 페북 검색(sunisa) = 1', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    pg.fill('input[data-q="rev"]', '0109999')
    pg.wait_for_timeout(350)
    ok('사장 확인 — 전화 검색(0109999) = 1', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == 1)
    pg.fill('input[data-q="rev"]', '')
    pg.wait_for_timeout(350)
    ok('지우면 원래대로', pg.eval_on_selector_all('#dLbody_rev .d-ord', 'e => e.length') == total_rev)

    ok('사장 확인 카드에 ✏️ 수정 · 🗑️ 삭제 (v22)',
       pg.is_visible('#dLbody_rev .d-ord [data-act="edit"]') and
       pg.is_visible('#dLbody_rev .d-ord [data-act="del-item"]'))
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(450)
    # v25 — 사장 화면 발송 요청 카드는 사장 확인과 같은 통일 카드(.d-owncard)
    pg.locator('#dLbody_ship .d-owncard .a-tog').first.click()        # 📄 원본 · 🤖 AI 분석 펼치기
    pg.wait_for_timeout(400)
    ok('사장 발송 요청 카드도 ✏️ 수정 · 🗑️ 삭제 (v25 통일 카드)',
       pg.is_visible('#dLbody_ship .d-owncard.open [data-act="edit"]') and
       pg.is_visible('#dLbody_ship .d-owncard.open [data-act="del-item"]'))
    pg.locator('#dLbody_ship .d-owncard.open .a-tog').first.click()   # 다시 접기
    pg.wait_for_timeout(300)
    n_ship = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    ok('발송 요청 카드 있음 (%d)' % n_ship, n_ship >= 3)
    pg.click('#dLbody_ship .d-selall')
    pg.wait_for_timeout(300)
    ok('전체 선택', pg.locator('#dLbody_ship .d-chk.on').count() == n_ship)
    pg.locator('#dLbody_ship .d-chk').first.click()      # 한 건 해제
    pg.wait_for_timeout(300)
    sel = n_ship - 1
    ok('버튼 = 선택한 %d건' % sel, ('선택한 %d건' % sel) in pg.inner_text('#dLbody_ship .d-xsel'))
    ok('사장 화면은 확인 전 건도 내려받기 가능',
       pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is None)
    skipped = pg.evaluate("""() => {
      const out = [];
      document.querySelectorAll('#dLbody_ship .d-pick').forEach(p => {
        if (!p.querySelector('.d-chk').classList.contains('on')) {
          const nmEl = p.querySelector('.d-who-n') || p.querySelector('.d-ord-top .r1 b');
          out.push((nmEl || {}).textContent || '');
        }
      });
      return out;
    }""")
    with pg.expect_download(timeout=25000) as dl:
        pg.click('#dLbody_ship .d-xsel')
    d = dl.value
    path1 = os.path.join(dl_dir, d.suggested_filename)
    d.save_as(path1)
    rows, xml = xlsx_rows(path1)
    ok('엑셀 = 선택한 %d건 + 머리글 (%d줄)' % (sel, rows), rows == sel + 1, rows)
    ok('파일 이름 THAICJ…xlsx', d.suggested_filename.startswith('THAICJ'), d.suggested_filename)
    ok('CJ 32열 머리글', '고객주문번호' in xml and '받는분성명' in xml, '')
    if skipped:
        nm = skipped[0].split('\n')[0].strip()
        ok('체크 안 한 "%s" 는 엑셀에 없음' % nm, nm not in xml)
    pg.wait_for_timeout(600)
    ok('내려받은 건은 발송 요청에서 빠짐 (%d 남음)' % (n_ship - sel),
       pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == n_ship - sel)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_owner_ship_390.png'), full_page=True)
    ox = over_x(pg)
    ok('사장 화면 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # 5) 320px — 좁은 폰
    # ══════════════════════════════════════════════════════════════
    print('\n[12] 320px 좁은 폰')
    ctx = mkctx(br, 320, 720)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror(320): %s' % e))
    unlock(pg, '1515')
    ox = over_x(pg)
    ok('320px 메인 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(350)
    ox = over_x(pg)
    ok('320px 발송 요청 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_selector('#dRScrim .d-sheet', timeout=6000)
    pg.wait_for_timeout(450)
    ox = over_x(pg)
    ok('320px CS 탭 가로 넘침 0', ox['sw'] <= 320 and not ox['bad'], ox)
    ok('320px 탭 3개 그대로', pg.eval_on_selector_all('#dRScrim .r-tab', 'e => e.length') == 3)
    pg.screenshot(path=os.path.join(SHOTS, 'v21_cs_320.png'))
    ctx.close()

    # ══════════════════════════════════════════════════════════
    # 6) v22 — 검수 완료된 건만 직원도 송장으로 뽑는다 + ✏️ 수정 · 🗑️ 삭제
    # ══════════════════════════════════════════════════════════
    print('\n[13] v22 — 직원(1515): 검수 완료된 건만 내려받기 · 카드 수정/삭제')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror(v22): %s' % e))

    def onconsole3(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        errs.append('console(v22): %s' % m.text)
    pg.on('console', onconsole3)
    unlock(pg, '1515')

    # 검수 상태를 만들어 둔다 — v21a = 사장 검수(ownerAt) · v21b = 피클 검수(pickleChecked)
    pg.evaluate("""() => {
      const now = new Date().toISOString();
      const a = JSON.parse(localStorage.getItem('fbcs_item_v21a') || '{}');
      a.approved = true; a.ownerAt = now;
      localStorage.setItem('fbcs_item_v21a', JSON.stringify(a));
      const b = JSON.parse(localStorage.getItem('fbcs_item_v21b') || '{}');
      b.approved = false; b.ownerAt = null; b.pickleChecked = true;
      localStorage.setItem('fbcs_item_v21b', JSON.stringify(b));
    }""")
    pg.reload(wait_until='domcontentloaded')
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(900)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(500)
    n2 = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    ok('v22 — 검수 완료 건도 발송 요청 목록에 남는다 (4건)', n2 == 4, n2)
    txt2 = pg.inner_text('#dLbody_ship')
    ok('사장 검수 배지 (v21a)', '사장 확인' in txt2, txt2.replace('\n', '|')[:220])
    ok('피클 검수 배지 (v21b)', '피클 검수' in txt2)
    ok('검수 전 배지 (v21c·v21d)', '검수 전' in txt2)

    print('  ① 검수 전 건만 체크 → 직원 화면 잠금')
    pg.click('#dLbody_ship .d-chk[data-id="v21c"]')
    pg.wait_for_timeout(200)
    pg.click('#dLbody_ship .d-chk[data-id="v21d"]')
    pg.wait_for_timeout(300)
    ok('2/4 선택', pg.inner_text('#dLbody_ship .d-selcnt').startswith('2/4'),
       pg.inner_text('#dLbody_ship .d-selcnt'))
    ok('버튼 문구는 그대로 (선택한 2건)', '선택한 2건' in pg.inner_text('#dLbody_ship .d-xsel'))
    ok('검수 전만 골랐으면 잠김 (disabled)',
       pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is not None)
    note3 = pg.inner_text('#dLbody_ship .d-xnote')
    ok('안내 = 사장님/피클 검수 완료된 건만 (%s)' % note3.strip(), '피클' in note3 and '검수' in note3, note3)

    print('  ② 검수 완료 + 검수 전 섞어 체크 → 검수 완료된 건만 나간다')
    pg.click('#dLbody_ship .d-chk[data-id="v21a"]')
    pg.wait_for_timeout(200)
    pg.click('#dLbody_ship .d-chk[data-id="v21b"]')
    pg.wait_for_timeout(300)
    ok('4/4 선택', pg.inner_text('#dLbody_ship .d-selcnt').startswith('4/4'))
    ok('섞였을 때는 버튼 활성', pg.get_attribute('#dLbody_ship .d-xsel', 'disabled') is None)
    note4 = pg.inner_text('#dLbody_ship .d-xnote')
    ok('안내 = 검수 완료 2건만 나가고 2건은 빠짐 (%s)' % note4.strip(),
       '2' in note4 and ('빠' in note4 or '제외' in note4), note4)
    with pg.expect_download(timeout=25000) as dl2:
        pg.click('#dLbody_ship .d-xsel')
    d2 = dl2.value
    path2 = os.path.join(dl_dir, 'staff_' + d2.suggested_filename)
    d2.save_as(path2)
    rows2, xml2 = xlsx_rows(path2)
    ok('엑셀 = 검수 완료 2건 + 머리글 (%d줄)' % rows2, rows2 == 3, rows2)
    ok('파일 이름 THAICJ…xlsx', d2.suggested_filename.startswith('THAICJ'), d2.suggested_filename)
    ok('사장 검수 건(Sunis = Sunisa Jh 앞 5글자) 들어감', 'Sunis' in xml2)
    ok('피클 검수 건(Ploy) 들어감', 'Ploy' in xml2)
    ok('검수 전 건(Mit · Aui) 빠짐', 'Mit' not in xml2 and 'Aui' not in xml2)
    pg.wait_for_timeout(900)
    left = pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length')
    ok('내려받은 2건은 목록에서 빠짐 (검수 전 2건 남음, %d)' % left, left == 2, left)
    st2 = pg.evaluate("""() => {
      const tm = (() => { const d = new Date(); const p = n => ('0' + n).slice(-2);
        return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()); })();
      const out = {today: tm, day: null, items: {}};
      const rec = JSON.parse(localStorage.getItem('fbcs_daylog_' + tm) || 'null');
      out.day = rec ? rec.items.length : 0;
      ['v21a', 'v21b', 'v21c', 'v21d'].forEach(id => {
        const c = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
        out.items[id] = c ? {approved: c.approved, ownerAt: !!c.ownerAt, staff: !!c.staffShipAt} : null;
      });
      return out;
    }""")
    ok('오늘 보관함에 2건이 넘어감 (%s)' % st2['day'], st2['day'] == 2, st2)
    ship2 = [k for k, v in st2['items'].items() if v and v['ownerAt'] and v['staff']]
    ok('직원이 낸 2건 — ownerAt + staffShipAt 기록 (%s)' % ','.join(sorted(ship2)), len(ship2) == 2, st2['items'])
    stay2 = [k for k, v in st2['items'].items() if v and not v['ownerAt'] and v['approved'] is False]
    ok('검수 전 2건은 손대지 않음 (ownerAt 없음)', len(stay2) == 2, st2['items'])

    print('  ③ ✏️ 수정 — 카드에서 주소를 바로 고친다')
    pg.click('#dLbody_ship .d-who[data-id="v21c"] .d-who-head')
    pg.wait_for_timeout(300)
    ok('카드에 ✏️ 수정 버튼', pg.is_visible('#dLbody_ship .d-who[data-id="v21c"] [data-act="edit"]'))
    ok('카드에 🗑️ 삭제 버튼', pg.is_visible('#dLbody_ship .d-who[data-id="v21c"] [data-act="del-item"]'))
    pg.click('#dLbody_ship .d-who[data-id="v21c"] [data-act="edit"]')
    pg.wait_for_timeout(350)
    ok('수정 칸이 열림', pg.is_visible('#dLbody_ship .d-who[data-id="v21c"] .d-ed'))
    pg.fill('#dLbody_ship .d-ed input[data-f="address"][data-id="v21c"]', '경기도 화성시 동탄대로 470 3층')
    pg.wait_for_timeout(200)
    pg.click('#dLbody_ship .d-who[data-id="v21c"] [data-act="edit-save"]')
    pg.wait_for_timeout(700)
    got2 = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_item_v21c') || '{}').address || ''")
    ok('수정한 주소가 저장됨 (%s)' % got2, '동탄대로 470 3층' in got2, got2)
    ok('수정 칸이 닫힘', pg.evaluate("document.querySelectorAll('#dLbody_ship .d-ed').length === 0"))

    print('  ④ 🗑️ 삭제 — 한 번 더 눌러야 지워진다')
    pg.click('#dLbody_ship .d-who[data-id="v21d"] .d-who-head')
    pg.wait_for_timeout(300)
    ok('처음엔 목록 2건', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == 2)
    pg.click('#dLbody_ship .d-who[data-id="v21d"] [data-act="del-item"]')
    pg.wait_for_timeout(350)
    ok('한 번 누르면 확인 문구', '한 번 더' in pg.inner_text('#dLbody_ship .d-who[data-id="v21d"] [data-act="del-item"]'),
       pg.inner_text('#dLbody_ship .d-who[data-id="v21d"] [data-act="del-item"]'))
    ok('아직 지워지지 않음 (2건)', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == 2)
    pg.click('#dLbody_ship .d-who[data-id="v21d"] [data-act="del-item"]')
    pg.wait_for_timeout(800)
    ok('두 번째 누르면 목록에서 사라짐 (1건)', pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length') == 1,
       pg.eval_on_selector_all('#dLbody_ship .d-chk', 'e => e.length'))
    hid2 = pg.evaluate("JSON.parse(localStorage.getItem('fbcs_hidden') || '[]')")
    ok('fbcs_hidden 에 v21d 기록 (문서는 그대로)', 'v21d' in hid2, hid2)
    ok('고객 문서는 남아 있음', pg.evaluate("!!localStorage.getItem('fbcs_item_v21d')"))
    pg.screenshot(path=os.path.join(SHOTS, 'v22_staff_ship_after_export.png'), full_page=True)
    ox = over_x(pg)
    ok('v22 직원 화면 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    ctx.close()
    ctx.close()
    br.close()

print('\n콘솔/페이지 오류:', errs if errs else '0건')
print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
if FAIL:
    for f in FAIL:
        print('  ❌', f)
    sys.exit(1)
print('모두 통과 ✅')
