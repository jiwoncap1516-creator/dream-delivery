#!/usr/bin/env python3
"""🤖 v23 — 보드에 추가 시 사진·글 전체 1차 GPT 분석 점검

· Firebase · 행안부(juso) · OpenAI 요청은 이 테스트 안에서만 가로챈다.
  → 운영 Firestore(`shops/dream-delivery/**`)는 읽지도 쓰지도 않는다 (이 기기 저장만).
  · OpenAI 는 가짜 응답으로 바꿔 **실제 과금 없이** 경로·요청 모양·저장 결과를 확인한다.

확인 항목
 1. 글만 추가 → 글을 GPT 에 보내 1차 분석 (이름·전화·우편번호·주소·요청사항)
 2. 사진만 추가 → 사진을 GPT 에 보내 1차 분석 (공용 키만 있는 직원 폰 = localStorage 키 없음)
 3. 사진 + 글 → 둘 다 함께 GPT 에 보냄
 4. 공용 키가 늦게 오면 기다렸다가(__ddEnsureAiKey 재시도) 분석
 5. 키가 아예 없으면 조용히 넘기지 않고 '건너뛰고 검사만' 안내 + 2차 검수(ai2)는 저장
 6. 실패(500)는 토스트로 알림 + 사장 확인(3535) ✏️ 수정 안 🤖 AI 다시 읽기 정상 동작
 7. 390px 가로 넘침 0 · 콘솔 오류 0 · 사전(th/en) 키 누락 0
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8815
os.makedirs(SHOTS, exist_ok=True)
PHOTO = os.path.join(BASE, '_tests', 'mid_photo.jpg')

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr')
SHARED_KEY = 'sk-proj-SHAREDKEY1234567890abcdefghijklmnop'

CALLS = []          # OpenAI 로 나간 요청 본문
MODE = {'fail': 0, 'reread': 0}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()


def ai_answer(body):
    """요청 본문(사진 장수 + 글)을 보고 가짜 GPT 응답을 만든다."""
    parts = body['messages'][1]['content']
    txt = ' '.join(p.get('text', '') for p in parts if p.get('type') == 'text')
    nimg = sum(1 for p in parts if p.get('type') == 'image_url')
    if '재시도손님' in txt:
        MODE['reread'] += 1
        if MODE['reread'] <= 1:
            return {'name': '재시도손님', 'phone': '010-6666-7777', 'zip': '04524',
                    'address': '서울특별시 중구 세종대로 110', 'memo': '문 앞'}
        return {'name': '재시도손님', 'phone': '010-6666-7777', 'zip': '48058',
                'address': '부산광역시 해운대구 센텀중앙로 97', 'memo': '경비실'}
    if '글만손님' in txt:
        return {'name': '글만손님', 'phone': '01082866462', 'zip': '59679',
                'address': '전라남도 여수시 신월로 561-8 신월금호타운 3동 1201호',
                'memo': '공동현관 비밀번호 0527*'}
    if nimg and '[사진 밑 글' in txt:
        return {'name': '섞음손님', 'phone': '010-3333-4444', 'zip': '12345',
                'address': '경기도 성남시 분당구 판교역로 235', 'memo': '공동현관 1234*'}
    if nimg:
        return {'name': '사진만', 'phone': '010-5555-6666', 'zip': '04524',
                'address': '서울특별시 중구 세종대로 110', 'memo': '경비실 맡김'}
    m = re.search(r'01[016789][\s.\-]?\d{3,4}[\s.\-]?\d{4}', txt)
    ph = ''
    if m:
        d = re.sub(r'\D', '', m.group(0))
        ph = d[:3] + '-' + d[3:-4] + '-' + d[-4:]
    return {'name': '글손님', 'phone': ph, 'zip': '', 'address': '', 'memo': ''}


def mkctx(br, w, h, shared_key=None):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    if shared_key:
        ctx.add_init_script("window.__ddSharedAiKey='%s';" % shared_key)

    def route(r):
        url = r.request.url
        if url.startswith('https://api.openai.com/'):
            body = json.loads(r.request.post_data or '{}')
            CALLS.append({'body': body, 'auth': r.request.headers.get('authorization', '')})
            if MODE['fail'] > 0:
                MODE['fail'] -= 1
                r.fulfill(status=500, content_type='application/json',
                          body=json.dumps({'error': {'message': 'mock server error'}}))
                return
            ans = ai_answer(body)
            r.fulfill(status=200, content_type='application/json', body=json.dumps(
                {'choices': [{'message': {'content': json.dumps(ans, ensure_ascii=False)}}]},
                ensure_ascii=False))
            return
        if any(b in url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
    ctx.route('**/*', route)
    return ctx


def unlock(pg, pin):
    pg.goto('http://127.0.0.1:%d/' % PORT, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=20000)
    pg.wait_for_timeout(600)


def last_item(pg, fb):
    return pg.evaluate("""(fb) => {
      const ids = JSON.parse(localStorage.getItem('fbcs_new_ids') || '[]');
      for (const id of ids) {
        const c = JSON.parse(localStorage.getItem('fbcs_item_' + id) || 'null');
        if (c && c.fb === fb) return c;
      }
      return null;
    }""", fb)


def over_x(pg, w=390):
    return pg.evaluate("""(w) => {
      const bad = [];
      document.querySelectorAll('#ddRole *').forEach(e => {
        const r = e.getBoundingClientRect();
        if (r.width > 0 && r.right > w + 1.5) bad.push((e.className || e.tagName) + ' ' + Math.round(r.right));
      });
      return {sw: document.documentElement.scrollWidth, bad: bad.slice(0, 4)};
    }""", w)


PASS, FAIL = [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


errs = []


def wire(pg, tag):
    pg.on('pageerror', lambda e: errs.append('pageerror(%s): %s' % (tag, e)))

    def onconsole(m):
        if m.type != 'error':
            return
        if 'ERR_FAILED' in m.text or 'ERR_ABORTED' in m.text:
            return
        if 'status of 500' in m.text:
            return      # [4] 에서 일부러 돌려준 500 응답 — 테스트가 기대하는 것
        errs.append('console(%s): %s' % (tag, m.text))
    pg.on('console', onconsole)


with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])

    # ══════════════════════════════════════════════════════════════
    # 1) 직원 390px — 공용 키만 있는 폰 (localStorage dd_openai_key 없음)
    # ══════════════════════════════════════════════════════════════
    print('\n[1] 직원 390px · 공용 키 — 글만 / 사진만 / 사진+글')
    ctx = mkctx(br, 390, 844, shared_key=SHARED_KEY)
    pg = ctx.new_page()
    wire(pg, 'staff')
    unlock(pg, '1515')
    ok('localStorage 에 개인 키 없음 (직원 폰)', pg.evaluate("!localStorage.getItem('dd_openai_key')"))
    ok('공용 키로 DD_AI.enabled()', pg.evaluate("window.DD_AI && window.DD_AI.enabled()"))

    # (a) 글만
    CALLS.clear()
    pg.fill('#dFb', '글만테스트')
    pg.fill('#dRaw', '글만손님\n전라남도 여수시 신월로 561-8, 신월금호타운 3동 1201호\n010-8286-6462\n공동현관 비밀번호 0527*')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(2200)
    it = last_item(pg, '글만테스트')
    ok('글만 추가 — 카드 생김', bool(it))
    body = CALLS[0]['body'] if CALLS else {}
    parts = (body.get('messages') or [{}, {'content': []}])[1].get('content', []) if CALLS else []
    nimg = sum(1 for x in parts if x.get('type') == 'image_url')
    txt = ' '.join(x.get('text', '') for x in parts if x.get('type') == 'text')
    ok('GPT 호출됨 (model=gpt-4o-mini)', bool(CALLS) and body.get('model') == 'gpt-4o-mini', body.get('model'))
    ok('글만: 사진 없이 글만 전송', len(CALLS) == 1 and nimg == 0, nimg)
    ok('글 내용(raw) 이 프롬프트에 들어감', '공동현관 비밀번호 0527*' in txt and '신월로 561-8' in txt)
    ok('Authorization = 공용 키 Bearer', bool(CALLS) and CALLS[0]['auth'] == 'Bearer ' + SHARED_KEY, CALLS[0]['auth'][:20] if CALLS else '')
    if it:
        ar = it.get('aiRead') or {}
        ok('aiRead 저장 (model·src=text)', ar.get('model') == 'gpt-4o-mini' and ar.get('src') == 'text', ar.get('src'))
        ok('이름 채움', it.get('name') == '글만손님', it.get('name'))
        ok('전화 010-8286-6462 로 정규화', it.get('phone') == '010-8286-6462', it.get('phone'))
        ok('우편번호 59679', it.get('zip') == '59679', it.get('zip'))
        ok('도로명 주소 채움', '신월로 561-8' in str(it.get('address')), it.get('address'))
        ok('요청사항 = 공동현관 비번 + 외국인사진필수',
           '공동현관 비밀번호 0527*' in str(it.get('msg')) and '외국인사진필수' in str(it.get('msg')), it.get('msg'))
        ok('2차 검수(ai2) 저장', isinstance(it.get('ai2'), dict), it.get('ai2'))
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(400)
    ship_txt = pg.inner_text('#dLbody_ship')
    ok('발송 요청 카드에 ✅ AI 분석 완료', 'AI 분석 완료' in ship_txt)
    ok('카드에 우편번호·주소 표시', '59679' in ship_txt and '신월로 561-8' in ship_txt)
    pg.click('#ddRole .d-tile[data-board="ship"]')
    pg.wait_for_timeout(200)

    # (b) 사진만
    CALLS.clear()
    pg.fill('#dFb', '사진만테스트')
    pg.set_input_files('#dFile', PHOTO)
    pg.wait_for_function("() => document.querySelectorAll('#dShots img').length >= 1", timeout=20000)
    pg.click('#dAddBtn')
    pg.wait_for_timeout(2600)
    it = last_item(pg, '사진만테스트')
    ok('사진만 추가 — 카드 생김', bool(it))
    body = CALLS[0]['body'] if CALLS else {}
    parts = (body.get('messages') or [{}, {'content': []}])[1].get('content', []) if CALLS else []
    nimg = sum(1 for x in parts if x.get('type') == 'image_url')
    ok('사진만: GPT 호출 + 사진 1장', bool(CALLS) and nimg == 1, nimg)
    ok('사진이 dataURL 로 전송', any(str(x.get('image_url', {}).get('url', '')).startswith('data:image/')
                               for x in parts if x.get('type') == 'image_url'))
    if it:
        ar = it.get('aiRead') or {}
        ok('aiRead src=photo', ar.get('model') == 'gpt-4o-mini' and ar.get('src') == 'photo', ar.get('src'))
        ok('사진만 — 이름·전화·우편번호·주소 채움',
           it.get('name') == '사진만' and it.get('phone') == '010-5555-6666' and it.get('zip') == '04524'
           and '세종대로 110' in str(it.get('address')),
           (it.get('name'), it.get('phone'), it.get('zip'), it.get('address')))
        ok('사진만 — 요청사항 = 경비실 맡김 + 외국인사진필수',
           '경비실 맡김' in str(it.get('msg')) and '외국인사진필수' in str(it.get('msg')), it.get('msg'))
        ok('사진만 — 2차 검수(ai2) 저장', isinstance(it.get('ai2'), dict))

    # (c) 사진 + 글
    CALLS.clear()
    pg.fill('#dFb', '섞음테스트')
    pg.fill('#dRaw', '섞음손님 010-3333-4444 경기도 성남시 분당구 판교역로 235 101동 502호 공동현관 1234*')
    pg.set_input_files('#dFile', PHOTO)
    pg.wait_for_function("() => document.querySelectorAll('#dShots img').length >= 1", timeout=20000)
    pg.click('#dAddBtn')
    pg.wait_for_timeout(2600)
    it = last_item(pg, '섞음테스트')
    body = CALLS[0]['body'] if CALLS else {}
    parts = (body.get('messages') or [{}, {'content': []}])[1].get('content', []) if CALLS else []
    nimg = sum(1 for x in parts if x.get('type') == 'image_url')
    txt = ' '.join(x.get('text', '') for x in parts if x.get('type') == 'text')
    ok('사진+글: 사진과 글을 함께 전송', bool(CALLS) and nimg == 1 and '[사진 밑 글' in txt and '섞음손님' in txt, (nimg, '[사진 밑 글' in txt))
    if it:
        ok('사진+글 — aiRead src=both', (it.get('aiRead') or {}).get('src') == 'both', (it.get('aiRead') or {}).get('src'))
        ok('사진+글 — 값 채움', it.get('zip') == '12345' and '판교역로 235' in str(it.get('address')), (it.get('zip'), it.get('address')))
        ok('사진+글 — 요청사항 = 공동현관 1234* + 외국인사진필수',
           '공동현관 1234*' in str(it.get('msg')) and '외국인사진필수' in str(it.get('msg')), it.get('msg'))
        warns = [w.get('k') for w in ((it.get('ai2') or {}).get('warns') or [])]
        ok('사진+글 — GPT 가 채운 주소로 2차 배지 다시 계산 (시·도 경고 없음)', 'prov' not in warns, warns)
    # Authorization 헤더 확인 (공용 키가 Bearer 로)
    auth = pg.evaluate("localStorage.getItem('dd_openai_key')")
    ok('개인 키를 저장하지 않았음 (공용 키 그대로)', auth is None)

    ox = over_x(pg)
    ok('390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.screenshot(path=os.path.join(SHOTS, 'v23_staff_ship_390.png'), full_page=True)

    # 사전 키 (e_ai_again) 3개 언어
    miss = pg.evaluate("""() => {
      const D = window.DD_DICT; const out = [];
      ['ko','th','en'].forEach(l => { if (!D[l].e_ai_again) out.push(l + ':e_ai_again'); });
      ['th','en'].forEach(l => Object.keys(D[l]).forEach(k => { if (/[\\uAC00-\\uD7A3]/.test(String(D[l][k]))) out.push(l + ':' + k); }));
      return out;
    }""")
    ok('e_ai_again 사전 3개 언어 · 태국어/영어에 한국어 0', not miss, miss[:6])
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # 2) 공용 키가 늦게 오면 기다렸다 분석 (__ddEnsureAiKey 재시도)
    # ══════════════════════════════════════════════════════════════
    print('\n[2] 공용 키 늦게 도착 — 기다렸다 분석')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    wire(pg, 'late')
    unlock(pg, '1515')
    pg.evaluate("""() => {
      window.__ddAiKeyOffline = false;
      let n = 0;
      window.__ddEnsureAiKey = function () {
        n++;
        if (n < 2) return Promise.resolve('');
        return new Promise(res => setTimeout(() => {
          window.__ddSharedAiKey = '""" + SHARED_KEY + """';
          res(window.__ddSharedAiKey);
        }, 300));
      };
    }""")
    CALLS.clear()
    pg.fill('#dFb', '지연테스트')
    pg.fill('#dRaw', '지연손님\n서울 중구 세종대로 110\n010-7777-8888')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(500)
    it0 = last_item(pg, '지연테스트')
    ok('아직 키 없음 → 바로 건너뛰지 않고 기다림', bool(it0) and not it0.get('aiRead'))
    pg.wait_for_timeout(4200)
    it = last_item(pg, '지연테스트')
    ok('키가 오면 1차 분석 실행 (aiRead 저장)', bool(it) and bool((it.get('aiRead') or {}).get('model')), (it or {}).get('aiRead'))
    ok('늦게 와도 GPT 호출 1번', len(CALLS) == 1, len(CALLS))
    ok('2차 검수(ai2) 저장', bool(it) and isinstance(it.get('ai2'), dict))
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # 3) 키가 아예 없으면 — 건너뛰고 검사만 (조용히 넘기지 않는다)
    # ══════════════════════════════════════════════════════════════
    print('\n[3] 키 없음 (오프라인) — 건너뛰고 2차 검수만')
    ctx = mkctx(br, 390, 844)
    pg = ctx.new_page()
    wire(pg, 'nokey')
    unlock(pg, '1515')
    CALLS.clear()
    pg.fill('#dFb', '키없음테스트')
    pg.fill('#dRaw', '노키 010-1234-5678 서울특별시 중구 세종대로 110')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(700)
    tst = pg.inner_text('#toast')
    it = last_item(pg, '키없음테스트')
    ok('토스트로 건너뜀 안내', '건너뛰' in tst or 'AI' in tst, tst)
    ok('GPT 호출 없음', len(CALLS) == 0, len(CALLS))
    ok('aiRead 없음', bool(it) and not it.get('aiRead'))
    ok('2차 검수(ai2)는 저장', bool(it) and isinstance(it.get('ai2'), dict))
    ctx.close()

    # ══════════════════════════════════════════════════════════════
    # 4) 실패는 토스트로 알림 + 사장 3535 ✏️ 수정 안 🤖 AI 다시 읽기
    # ══════════════════════════════════════════════════════════════
    print('\n[4] 실패 알림 + 사장 확인 🤖 다시 읽기')
    ctx = mkctx(br, 390, 844, shared_key=SHARED_KEY)
    pg = ctx.new_page()
    wire(pg, 'owner')
    unlock(pg, '1515')
    CALLS.clear()
    MODE['fail'] = 1
    pg.fill('#dFb', '재시도테스트')
    pg.fill('#dRaw', '재시도손님 010-6666-7777 서울 중구 세종대로 110')
    pg.click('#dAddBtn')
    pg.wait_for_timeout(1600)
    it = last_item(pg, '재시도테스트')
    tst = pg.inner_text('#toast')
    ok('실패해도 조용히 넘기지 않고 토스트', ('실패' in tst) or ('AI' in tst), tst)
    ok('실패 시 aiRead 없음', bool(it) and not it.get('aiRead'))
    ok('실패해도 2차 검수(ai2) 저장', bool(it) and isinstance(it.get('ai2'), dict))
    ok('실패 request 1번 (500 은 재시도 안 함)', len(CALLS) == 1, len(CALLS))

    # 사장 3535
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=20000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=20000)
    pg.wait_for_timeout(1200)
    idx = pg.evaluate("""() => {
      const cards = Array.from(document.querySelectorAll('#dLbody_rev .d-ord'));
      return cards.findIndex(c => c.innerText.includes('재시도테스트'));
    }""")
    ok('사장 확인 보드에 카드', idx >= 0, idx)
    card = '#dLbody_rev .d-ord[data-id="%s"]' % it['id'] if it else ''
    pg.click(card + ' [data-act="edit"]')
    pg.wait_for_timeout(350)
    lab = pg.inner_text(card + ' .d-ed [data-act="ai"]')
    ok('수정 안 버튼 = 🤖 AI 주소 읽기 (아직 판독 전)', 'AI 주소 읽기' in lab, lab)
    MODE['fail'] = 0
    pg.click(card + ' .d-ed [data-act="ai"]')
    pg.wait_for_timeout(1800)
    it2 = last_item(pg, '재시도테스트')
    ok('다시 읽기 → aiRead 저장', bool((it2 or {}).get('aiRead')), (it2 or {}).get('aiRead'))
    ok('다시 읽기 → 값 채움 (서울·04524)', (it2 or {}).get('zip') == '04524' and '세종대로 110' in str((it2 or {}).get('address')),
       ((it2 or {}).get('zip'), (it2 or {}).get('address')))
    field = pg.input_value(card + ' .d-ed input[data-f="address"]')
    ok('열려 있던 수정 칸에도 새 주소가 들어감', '세종대로 110' in field, field)
    lab2 = pg.inner_text(card + ' .d-ed [data-act="ai"]')
    ok('판독 뒤 버튼 = 🤖 AI 다시 읽기', '다시 읽기' in lab2, lab2)
    # 한 번 더 (응답이 바뀐 주소) → 덮어쓰기 정상
    pg.click(card + ' .d-ed [data-act="ai"]')
    pg.wait_for_timeout(1800)
    it3 = last_item(pg, '재시도테스트')
    ok('🤖 AI 다시 읽기 → 새 결과로 갱신 (부산·48058)', (it3 or {}).get('zip') == '48058' and '센텀중앙로 97' in str((it3 or {}).get('address')),
       ((it3 or {}).get('zip'), (it3 or {}).get('address')))
    field2 = pg.input_value(card + ' .d-ed input[data-f="address"]')
    ok('수정 칸 주소도 새 값', '센텀중앙로 97' in field2, field2)
    pg.click(card + ' .d-ed [data-act="edit-cancel"]')
    pg.wait_for_timeout(300)
    ok('판독 후 카드에 주소·우편번호 표시',
       '48058' in pg.inner_text(card) and '센텀중앙로 97' in pg.inner_text(card))
    ox = over_x(pg)
    ok('사장 화면 390px 가로 넘침 0', ox['sw'] <= 390 and not ox['bad'], ox)
    pg.screenshot(path=os.path.join(SHOTS, 'v23_owner_rev_390.png'), full_page=True)
    ctx.close()
    br.close()

bad = [e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]
print('\n콘솔/페이지 오류: %d건' % len(bad))
for e in bad[:10]:
    print('  -', e)
print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
if FAIL or bad:
    for f in FAIL:
        print('  ❌', f)
    sys.exit(1)
print('모두 통과 ✅')
