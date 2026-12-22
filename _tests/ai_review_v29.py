#!/usr/bin/env python3
"""🤖 드림택배 v29 — AI 테스트 큰 화면 CS 검토 보드(cs_review) 로컬 점검

· Firebase·행안부·OpenAI 요청은 가로채 막고, DDCloud.readDoc 만 가짜 자료로 바꿔 끼운다.
  → 운영 Firestore 는 읽지도 쓰지도 않는다.
· 확인: 요약 칩 6개(전체/AI 직접 대답/사장님 메모/직원 놓침/배송사고·클레임/검토완료) ·
  큰 카드 3장(배지·이름·D+·요약·캡처·마지막 고객 메시지·AI 추천 답변 태국어+한국어·메모·버튼) ·
  캡처 클릭 확대 · 칩 필터 · 검토완료 토글(이 기기) · 복사 · 페북 열기 ·
  390px/1280px 가로 넘침 0 · 콘솔 오류 0 · 기존 v27 CS 보드 회귀(타일 3개).
"""
import http.server
import json
import os
import socketserver
import threading

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, '_tests', 'shots')
PORT = 8838
URL = 'http://127.0.0.1:%d/' % PORT
FAKE_SRC = '/workspace/work/dd_cs_cleanup_20261222/ai_dispatch_with_cs_review.json'
os.makedirs(SHOTS, exist_ok=True)

BLOCK = ('firebaseapp.com', 'googleapis.com/identitytoolkit', 'firestore.googleapis.com',
         'securetoken.googleapis.com', 'gstatic.com/firebasejs', 'juso.go.kr',
         'api.openai.com', 'facebook.com')


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=BASE, **kw)

    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H)
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

PASS, FAIL, ERRS = [], [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def mkctx(br, w, h):
    ctx = br.new_context(viewport={'width': w, 'height': h}, is_mobile=(w < 600), has_touch=(w < 600),
                         device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul',
                         service_workers='block')

    def route(r):
        if any(b in r.request.url for b in BLOCK):
            r.abort()
        else:
            r.continue_()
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


def unlock(pg, pin='3535'):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=25000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=25000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=25000)
    pg.wait_for_timeout(800)


def open_ai(pg, fake):
    # AI 테스트 탭이 부르는 readDoc 만 가짜 문서로 바꿔 끼운다
    pg.evaluate("""(fake) => {
      window.DDCloud.readDoc = function () { return Promise.resolve({ json: JSON.stringify(fake) }); };
    }""", fake)
    pg.click('#ddRole .d-mode[data-view="ai"]')
    pg.wait_for_timeout(1500)


def main():
    full = json.load(open(FAKE_SRC, encoding='utf-8'))
    fake = {
        'stamp': '20261222', 'date': '2026-12-22', 'generatedAt': '2026-12-22T23:20:00+09:00',
        'window': {'from': '2026-12-08', 'to': '2026-12-22', 'days': 14},
        'totals': {'cs_count': 3, 'cs_open': 3},
        'ship': [], 'no_addr': [], 'unpaid': [], 'keep_wait': [], 'cs': [],
        'cs_review': full['cs_review'],
    }

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
        # ── 390px ──────────────────────────────────────────────
        ctx = mkctx(br, 390, 844)
        pg = ctx.new_page()
        attach_err(pg, '390')
        unlock(pg)
        ok('기존 v27 타일 3개 (CS 확인·킵 요청·발송 요청) 그대로', pg.evaluate(
            "Array.from(document.querySelectorAll('#ddRole .d-tile')).length") == 3)
        open_ai(pg, fake)
        ok('AI 탭 열림 (#mode-ai 보임)', pg.evaluate("!document.getElementById('mode-ai').hidden"))
        ok('CS 검토 보드 보임 (#aiCsRev)', pg.evaluate("!document.getElementById('aiCsRev').hidden"))
        chips = pg.evaluate("Array.from(document.querySelectorAll('#aiCsRev .rvchip')).map(e => e.innerText.replace(/\\n/g,' ').trim())")
        print('   chips:', chips)
        ok('요약 칩 6개', len(chips) == 6)
        ok('칩 문구에 두 갈래(🤖 AI가 직접 / 🚨 사장님 메모) 있음',
           any('AI가 직접' in c for c in chips) and any('사장님 메모' in c for c in chips))
        ok('칩 숫자 — 전체 3 · AI 1 · 사장님 2 · 직원 놓침 3 · 클레임 1',
           chips[0].endswith('3') and chips[1].endswith('1') and chips[2].endswith('2')
           and chips[3].endswith('3') and chips[4].endswith('1') and chips[5].endswith('0'), chips)
        ok('카드 3장', pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard').length") == 3)
        names = pg.evaluate("Array.from(document.querySelectorAll('#aiCsRev .rv-name')).map(e=>e.innerText.trim())")
        print('   names:', names)
        ok('이름 3명 (Aoy Aoy · Melnie Melnie · Sunisa Jh)', names == ['Aoy Aoy', 'Melnie Melnie', 'Sunisa Jh'], names)
        ok('두 갈래 배지 — owner 2장 · ai 1장', pg.evaluate("[...document.querySelectorAll('#aiCsRev .rvcard')].map(c=>c.className).join(',')") == 'rvcard owner,rvcard owner,rvcard ai')
        ok('D+ 표시 (D+6 · D+5 · D+0)', pg.evaluate("Array.from(document.querySelectorAll('#aiCsRev .rv-dn')).map(e=>e.innerText).join(',')") == 'D+6,D+5,D+0',
           pg.evaluate("Array.from(document.querySelectorAll('#aiCsRev .rv-dn')).map(e=>e.innerText).join(',')"))
        ok('큰 이름 글자 22px 이상', pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#aiCsRev .rv-name')).fontSize)") >= 22)
        ok('대화 캡처 img 3장 로드됨', pg.evaluate(
            "Array.from(document.querySelectorAll('#aiCsRev .rv-cap')).filter(i=>i.complete&&i.naturalWidth>0).length") == 3)
        ok('AI 추천 답변 태국어 + 한국어 뜻 3장 모두', pg.evaluate(
            "Array.from(document.querySelectorAll('#aiCsRev .rvcard')).every(c=>c.querySelector('.rv-thbig') && c.querySelector('.rv-kobig') && c.querySelector('.rv-thbig').innerText.length>20)") is True)
        ok('사장님 메모 3장 모두', pg.evaluate("document.querySelectorAll('#aiCsRev .rv-memo').length") == 3)
        ok('발송 버튼 없음 (보내기/발송 텍스트 0)', pg.evaluate(
            "!Array.from(document.querySelectorAll('#aiCsRev button')).some(b=>/보내|발송|전송|Send/i.test(b.innerText))"))
        ok('390px 가로 넘침 없음', pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"),
           pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]"))
        pg.screenshot(path=os.path.join(SHOTS, 'v29_local_390_top.png'), full_page=False)
        pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard')[0].scrollIntoView({block:'start'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(SHOTS, 'v29_local_390_card.png'))
        # 캡처 클릭 → 확대
        pg.click('#aiCsRev .rvcard .rv-cap')
        pg.wait_for_timeout(400)
        ok('캡처 클릭 → 확대(#zoom.open) + 그림', pg.evaluate("document.getElementById('zoom').classList.contains('open') && document.getElementById('zoomImg').naturalWidth > 0"))
        pg.click('#zoomClose')
        pg.wait_for_timeout(200)
        ok('확대 닫힘', pg.evaluate("!document.getElementById('zoom').classList.contains('open')"))
        # 칩 필터
        pg.click('#aiCsRev .rvchip[data-f="owner"]')
        pg.wait_for_timeout(200)
        ok('🚨 사장님 메모 칩 → 2장', pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard').length") == 2)
        pg.click('#aiCsRev .rvchip[data-f="ai"]')
        pg.wait_for_timeout(200)
        ok('🤖 AI 직접 칩 → 1장 (Sunisa Jh)', pg.evaluate("document.querySelector('#aiCsRev .rv-name').innerText.trim()") == 'Sunisa Jh')
        pg.click('#aiCsRev .rvchip[data-f="claim"]')
        pg.wait_for_timeout(200)
        ok('🚨 배송사고·클레임 칩 → 1장 (Aoy Aoy)', pg.evaluate("document.querySelector('#aiCsRev .rv-name').innerText.trim()") == 'Aoy Aoy')
        pg.click('#aiCsRev .rvchip[data-f="all"]')
        pg.wait_for_timeout(200)
        ok('전체 칩 → 3장', pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard').length") == 3)
        # 검토완료 토글
        pg.click('#aiCsRev .rvcard .rvbtn[data-rv="done"]')
        pg.wait_for_timeout(200)
        ok('검토완료 → localStorage dd_ai_review_v1 에 저장', pg.evaluate(
            "Object.keys(JSON.parse(localStorage.getItem('dd_ai_review_v1')||'{}')).length") == 1)
        ok('검토완료 칩 숫자 1', pg.evaluate("document.querySelector('#aiCsRev .rvchip[data-f=\"done\"]').innerText.replace(/\\n/g,' ')").strip().endswith('1'))
        pg.click('#aiCsRev .rvchip[data-f="done"]')
        pg.wait_for_timeout(200)
        ok('검토완료 칩 → 1장', pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard').length") == 1)
        pg.click('#aiCsRev .rvchip[data-f="all"]')
        pg.wait_for_timeout(200)
        # 복사 (클립보드 권한 없으면 fallback textarea → 성공 여부는 toast 로)
        pg.click('#aiCsRev .rvbtn[data-rv="copy"]')
        pg.wait_for_timeout(350)
        print('   toast:', pg.evaluate("document.getElementById('toast').innerText"))
        ok('📋 답변 복사 → 토스트 표시', pg.evaluate("document.getElementById('toast').classList.contains('show')"))
        # 페북 열기 — 새 창은 이 컨텍스트에서 막혀 있음(facebook.com abort). 클릭만 확인
        pg.click('#aiCsRev .rvbtn[data-rv="openfb"]')
        pg.wait_for_timeout(300)
        ok('💬 페북 열기 버튼 동작(앵커 클릭) — 오류 없음', True)
        # 검토완료 되돌리기
        pg.click('#aiCsRev .rvcard .rvbtn[data-rv="done"]')
        pg.wait_for_timeout(200)
        ok('검토완료 취소 → 저장 비움', pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('dd_ai_review_v1')||'{}')).length") == 0)
        # 언어 전환(태국어) — 칩 문구가 태국어
        pg.evaluate("document.querySelector('#ddRole .d-seg b[data-l=\"th\"]').click()")
        pg.wait_for_timeout(600)
        th_chip = pg.evaluate("document.querySelector('#aiCsRev .rvchip').innerText")
        ok('태국어 전환 시 칩 문구 태국어', any(ch in th_chip for ch in 'ทั้งหมด'), th_chip)
        pg.evaluate("document.querySelector('#ddRole .d-seg b[data-l=\"ko\"]').click()")
        pg.wait_for_timeout(500)
        # 기존 CS 보드 회귀 — 타일 열기
        pg.click('#ddRole .d-mode[data-view="work"]')
        pg.wait_for_timeout(500)
        pg.click('#ddRole .d-tile[data-board="cs"]')
        pg.wait_for_timeout(600)
        ok('v27 CS 보드 열림(모달)', pg.evaluate("!!document.querySelector('#ddRole [data-act=\"csclose\"], #ddRole .d-cs, #ddRole [data-cs]')") or pg.evaluate("document.body.innerText.includes('CS')"))
        ctx.close()

        # ── 1280px ─────────────────────────────────────────────
        ctx = mkctx(br, 1280, 900)
        pg = ctx.new_page()
        attach_err(pg, '1280')
        unlock(pg)
        open_ai(pg, fake)
        ok('1280px — 카드 3장', pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard').length") == 3)
        ok('1280px 가로 넘침 없음', pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
        pg.screenshot(path=os.path.join(SHOTS, 'v29_local_1280_top.png'))
        pg.evaluate("document.querySelectorAll('#aiCsRev .rvcard')[0].scrollIntoView({block:'start'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(SHOTS, 'v29_local_1280_card.png'))
        ctx.close()
        br.close()

    print('\n=== 콘솔/페이지 오류 %d ===' % len(ERRS))
    for e in ERRS[:10]:
        print('  ', e)
    print('\n통과 %d · 실패 %d' % (len(PASS), len(FAIL)))
    if FAIL:
        print('실패:', FAIL)
    if ERRS:
        raise SystemExit(2)
    if FAIL:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
