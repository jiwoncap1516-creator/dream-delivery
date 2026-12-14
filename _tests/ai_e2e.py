#!/usr/bin/env python3
"""🤖 OpenAI 보조 판독 검증.

  1. 설정에서 키 저장 → localStorage `dd_openai_key` 에만 있고 Firestore 로는 안 감
  2. 주소 사진이 있는 고객 카드에 '🤖 AI 주소 읽기' 버튼이 생김
  3. OpenAI 응답을 가짜로 받아(네트워크 가로채기) 이름·전화·주소·우편번호·메모가 채워지고
     '🤖 AI 1차 판독 완료' 배지가 남는지, aiRead 가 저장되는지
  4. 키가 없을 때 → 설정으로 안내
"""
import http.server
import json
import os
import socketserver
import threading
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8794
URL = os.environ.get('E2E_URL') or ('http://127.0.0.1:%d/' % PORT)
PROJ = 'dream-karrot-shop'
KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'
DOCS = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/'
        'shops/dream-delivery' % PROJ)
os.makedirs(SHOTS, exist_ok=True)

FAKE_KEY = 'sk-proj-DUMMYKEY1234567890abcdefghijklmnop'
AI_JSON = {
    'name': '테스트수취인',
    'phone': '010-9876-5432',
    'zip': '04524',
    'address': '서울특별시 중구 세종대로 110 서울특별시청 9층',
    'memo': '경비실 맡김 · 현관 비번 1234',
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(('127.0.0.1', PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()


def fs_kv_values():
    req = urllib.request.Request(
        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
        data=b'{"returnSecureToken":true}', headers={'Content-Type': 'application/json'})
    tok = json.loads(urllib.request.urlopen(req).read())['idToken']
    req = urllib.request.Request(DOCS + '/kv?pageSize=300',
                                 headers={'Authorization': 'Bearer ' + tok})
    docs = json.loads(urllib.request.urlopen(req).read()).get('documents', [])
    out = []
    for d in docs:
        f = d.get('fields', {})
        out.append((f.get('k', {}).get('stringValue', ''), f.get('v', {}).get('stringValue', '')))
    return out


def main():
    if not os.environ.get('E2E_URL'):
        serve()
    errors = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR')
        pg = ctx.new_page()
        pg.on('console', lambda m: errors.append((m.type, m.text[:160])) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(('pageerror', str(e)[:200])))

        # 가짜 OpenAI (실제 호출 없이 응답 모양만 검증)
        seen = {}

        def fake_openai(route):
            req = route.request
            seen['auth'] = req.headers.get('authorization', '')
            seen['body'] = json.loads(req.post_data or '{}')
            route.fulfill(status=200, content_type='application/json', body=json.dumps({
                'id': 'chatcmpl-test', 'object': 'chat.completion',
                'choices': [{'index': 0, 'finish_reason': 'stop',
                             'message': {'role': 'assistant',
                                         'content': json.dumps(AI_JSON, ensure_ascii=False)}}]
            }, ensure_ascii=False))

        pg.route('https://api.openai.com/**', fake_openai)

        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_selector('#pinGate.on', timeout=15000)
        for d in '1214':
            pg.click('#pinPad button[data-k="%s"]' % d)
        pg.wait_for_selector('#pinGate', state='hidden', timeout=15000)
        pg.wait_for_function(
            "() => document.querySelectorAll('#kpis .kpi-v')[0] && document.querySelectorAll('#kpis .kpi-v')[0].textContent === '35'",
            timeout=25000)
        print('  ✅ 35건 보드로 열림')

        # ── 1. 키 저장 ─────────────────────────────────────
        pg.click('#ddGear')
        pg.wait_for_selector('#ddSettings.on')
        pg.fill('#ddOaKey', FAKE_KEY)
        pg.click('#ddOaSave')
        pg.wait_for_selector('#ddOaMsg.ok')
        print('  ✅ 설정에서 키 저장:', pg.inner_text('#ddOaMsg'))
        stored = pg.evaluate("localStorage.getItem('dd_openai_key')")
        if stored != FAKE_KEY:
            raise SystemExit('❌ localStorage 에 키가 저장되지 않았다')
        print('  ✅ localStorage dd_openai_key 저장 확인')
        synced = [k for k, v in fs_kv_values() if 'openai' in k.lower() or 'sk-' in (v or '')[:80]]
        if synced:
            raise SystemExit('❌ 키가 Firestore 로 갔다: %s' % synced)
        print('  ✅ Firestore kv 에 키 없음 (기기 전용)')
        pg.screenshot(path=os.path.join(SHOTS, '07_settings_ai.png'))
        pg.click('#ddSetClose')

        # ── 2. 사진 있는 고객 추가 ─────────────────────────
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (600, 400), (255, 255, 255))
        dr = ImageDraw.Draw(im)
        dr.text((30, 40), 'Pang\n010-4427-5659\n57104\n전남 함평군 함영로 2573', fill=(0, 0, 0))
        tmp = os.path.join(SHOTS, 'addr_sample.png')
        im.save(tmp)
        png = open(tmp, 'rb').read()
        pg.click('button[data-tab="add"]')
        pg.set_input_files('#addAddrPhotos', files=[
            {'name': 'addr.png', 'mimeType': 'image/png', 'buffer': png}])
        pg.wait_for_timeout(700)
        pg.fill('#addFb', 'Ai Test Customer')
        pg.click('#addBtn')
        pg.wait_for_timeout(900)
        pg.click('button[data-tab="owner"]')
        pg.wait_for_timeout(600)
        who = pg.inner_text('#addrWho')
        if 'Ai Test' not in who:
            raise SystemExit('❌ 추가한 고객 카드로 오지 않았다: %s' % who)
        print('  ✅ 사진 있는 고객 카드 열림:', who)

        # ── 3. AI 주소 읽기 ─────────────────────────────────
        pg.wait_for_selector('.aibar .ai-btn', timeout=8000)
        pg.click('.aibar .ai-btn')
        pg.wait_for_selector('.aibadge', timeout=15000)
        badge = pg.inner_text('.aibadge')
        if 'AI 1차 판독 완료' not in badge:
            raise SystemExit('❌ 배지 문구가 다르다: %s' % badge)
        print('  ✅ 배지:', badge.strip())

        if not seen.get('body'):
            raise SystemExit('❌ OpenAI 요청이 나가지 않았다')
        b = seen['body']
        if b.get('model') != 'gpt-4o-mini':
            raise SystemExit('❌ 모델이 gpt-4o-mini 가 아니다: %s' % b.get('model'))
        img = b['messages'][1]['content'][1]['image_url']['url']
        if not img.startswith('data:image/'):
            raise SystemExit('❌ 사진이 dataURL 로 안 갔다: %s' % img[:40])
        if seen.get('auth') != 'Bearer ' + FAKE_KEY:
            raise SystemExit('❌ Authorization 헤더가 다르다')
        print('  ✅ 요청 확인 — model=gpt-4o-mini · 사진 dataURL · Bearer 키')

        cur = pg.evaluate("""() => {
            const v = Array.from(document.querySelectorAll('#addrCard input.in')).map(e=>e.value);
            const t = Array.from(document.querySelectorAll('#addrCard textarea.in')).map(e=>e.value);
            return {name: v[0], phone: v[1], zip: v[2], address: t[0], msg: t[1]};
        }""")
        print('     채워진 값:', cur)
        for k, want in (('name', AI_JSON['name']), ('phone', AI_JSON['phone']),
                        ('zip', AI_JSON['zip']), ('address', AI_JSON['address'])):
            if cur[k] != want:
                raise SystemExit('❌ %s 가 %r 이 아니라 %r' % (k, want, cur[k]))
        if AI_JSON['memo'].split(' ')[0] not in (cur['msg'] or ''):
            raise SystemExit('❌ 메모가 안 들어갔다: %r' % cur['msg'])
        print('  ✅ 이름·전화·우편번호·주소·메모 자동 입력')

        rec = pg.evaluate("""() => {
            const id = document.querySelector('#addrCard .ticket .t-id').textContent.trim();
            return JSON.parse(localStorage.getItem('fbcs_item_'+id)||'{}');
        }""")
        if not rec.get('aiRead') or rec['aiRead'].get('model') != 'gpt-4o-mini':
            raise SystemExit('❌ aiRead 가 저장되지 않았다: %s' % rec.get('aiRead'))
        print('  ✅ aiRead 저장 (피클 최종 검수용):', json.dumps(rec['aiRead']['result'], ensure_ascii=False))
        pg.screenshot(path=os.path.join(SHOTS, '08_ai_filled.png'))

        # ── 4. 키 삭제 후 안내 ─────────────────────────────
        pg.click('#ddGear')
        pg.click('#ddOaDel')
        pg.wait_for_timeout(300)
        pg.click('#ddSetClose')
        pg.click('.aibar .ai-btn')
        pg.wait_for_timeout(500)
        opened = pg.eval_on_selector('#ddSettings', 'el=>!el.hidden')
        msg = pg.inner_text('#ddOaMsg')
        if not opened or '키' not in msg:
            raise SystemExit('❌ 키 없이 눌렀을 때 설정 안내가 없다 (opened=%s msg=%s)' % (opened, msg))
        print('  ✅ 키가 없으면 설정으로 안내:', msg)
        pg.screenshot(path=os.path.join(SHOTS, '09_ai_nokey.png'))

        # 테스트 고객 id 저장 (정리용)
        tid = pg.evaluate("""() => {
            const ids = JSON.parse(localStorage.getItem('fbcs_new_ids')||'[]');
            return ids.filter(i=>i.indexOf('m_')===0);
        }""")
        json.dump({'test_ids': tid}, open(os.path.join(BASE, '_tests', 'test_ids.json'), 'w'))
        print('  테스트 고객 id:', tid)
        if errors:
            for e in errors:
                print('   콘솔', e)
            raise SystemExit('❌ 콘솔 에러 %d건' % len(errors))
        print('\n🤖 AI 보조 기능 검증 통과 · 콘솔 에러 0건')
        br.close()


if __name__ == '__main__':
    main()
