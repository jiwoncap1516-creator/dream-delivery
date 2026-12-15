#!/usr/bin/env python3
"""v17 라이브 확인 — 읽기 전용 (운영 Firestore 57건·오늘 CS/킵/발송 13건을 건드리지 않는다).

· 누르는 것: 타일 열기/닫기 · 카드 펼치기 · 📋 복사 · 🤖 피클 답변 시키기(클립보드에만) ·
  언어 · 설정 열기/닫기.
· 누르지 않는 것: 상태 버튼(답장 완료·킵·송장 대상·보류·확인) · 아래 바(CJ 송장 엑셀·오늘 마감) ·
  💬 페북 채팅 열기(새 창) — Firestore 에 쓰는 동작은 하나도 하지 않는다.
"""
import os
import sys

from playwright.sync_api import sync_playwright

URL = 'https://jiwoncap1516-creator.github.io/dream-delivery/'
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
os.makedirs(SHOTS, exist_ok=True)


def unlock(pg, pin):
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type(pin, delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_selector('#ddRole:not([hidden])', timeout=45000)
    pg.wait_for_timeout(1500)


errs = []
with sync_playwright() as p:
    br = p.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                         device_scale_factor=2)
    ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='https://jiwoncap1516-creator.github.io')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
    pg.on('console', lambda m: errs.append('console: %s' % m.text) if m.type == 'error' else None)

    print('[live] sw =', pg.request.get(URL + 'sw.js').text().split('\n')[6][:60])
    unlock(pg, '1515')
    print('[live staff] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    print('[live staff] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'))
    print('[live staff] 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"),
          '| 안내 =', pg.inner_text('#ddRole .d-hint'))
    print('[live staff] 5분 문구 =', pg.evaluate("/5분마다|새 메시지 확인/.test(document.body.innerText)"))
    print('[live staff] 연결 줄 =', pg.inner_text('#ddRole .cloudbar'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_v17_staff_clean.png'))

    # 보드 열기 (읽기만)
    for b in ('cs', 'keep', 'ship'):
        n = pg.evaluate("(document.querySelector('.d-tile[data-board=%s] .tn')||{}).textContent" % b)
        pg.click('#ddRole .d-tile[data-board="%s"]' % b)
        pg.wait_for_timeout(600)
        cards = pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length')
        print('[live staff %s] 타일 %s · 카드 %d · 목록 열림 =' % (b, n, cards),
              pg.evaluate("!!document.querySelector('#ddRole .d-list.show[data-board=%s]')" % b))
        if cards:
            pg.locator('#ddRole .d-list.show .d-who-head').first.click()
            pg.wait_for_timeout(500)
            print('   카드 펼침 =', pg.evaluate("!!document.querySelector('#ddRole .d-who.open .d-who-body')"),
                  '| 추천 답장 =', (pg.evaluate("(document.querySelector('#ddRole .d-who.open .d-reply-th')||{}).textContent") or '')[:50],
                  '| 복사·페북 =', pg.eval_on_selector_all('#ddRole .d-who.open .d-acts2 .d-big', 'e => e.map(x => x.innerText.trim())'))
            if b == 'cs':
                pg.click('#ddRole .d-who.open .b-copy')
                pg.wait_for_timeout(600)
                print('   복사 =', pg.evaluate('navigator.clipboard.readText()'), '| 토스트 =', pg.inner_text('#toast'))
                pg.screenshot(path=os.path.join(SHOTS, 'live_v17_staff_card.png'))
        pg.click('#ddRole .d-tile[data-board="%s"]' % b)   # 같은 타일 다시 → 접힘
        pg.wait_for_timeout(400)
        print('   다시 눌러 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))

    # 320px
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(600)
    print('[live staff 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'))
    pg.set_viewport_size({'width': 390, 'height': 844})

    # 사장 3535
    pg.click('#ddRole .d-lock')
    pg.wait_for_selector('#pinGate.on', timeout=45000)
    pg.keyboard.type('3535', delay=30)
    pg.wait_for_selector('#pinGate', state='hidden', timeout=45000)
    pg.wait_for_timeout(1500)
    print('[live owner] 역할 =', pg.evaluate("document.documentElement.getAttribute('data-dd-role')"))
    print('[live owner] 타일 =', pg.eval_on_selector_all('#ddRole .d-tile', 'e => e.map(x => x.innerText.replace(/\\n/g,"|"))'),
          '| 접힘 =', pg.evaluate("document.querySelectorAll('#ddRole .d-list.show').length === 0"))
    print('[live owner] 칩 =', pg.eval_on_selector_all('#ddRole .d-chip', 'e => e.map(x => x.innerText.replace(/\\n/g," "))'),
          '| 검수 카드 =', pg.eval_on_selector_all('#ddRole .d-ord', 'e => e.length'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_v17_owner_clean.png'))
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(700)
    n = pg.eval_on_selector_all('#ddRole .d-list.show .d-who', 'e => e.length')
    print('[live owner] CS 카드 =', n)
    if n:
        pg.locator('#ddRole .d-list.show .d-who-head').first.click()
        pg.wait_for_timeout(500)
        print('[live owner] 추천 답장 =', (pg.evaluate("(document.querySelector('#ddRole .d-who.open .d-reply-th')||{}).textContent") or '')[:60])
        print('[live owner] 한국어 뜻 =', pg.inner_text('#ddRole .d-who.open .d-reply-ko'))
        print('[live owner] 피클 버튼 =', pg.inner_text('#ddRole .d-who.open .d-pkl').replace('\n', ' '))
        pg.click('#ddRole .d-who.open .d-pkl')
        pg.wait_for_timeout(700)
        print('[live owner] 피클 복사문 =', pg.evaluate('navigator.clipboard.readText()').replace('\n', ' / ')[:220])
        print('[live owner] 피클 안내 =', pg.evaluate("!!document.querySelector('#ddRole .d-who.open .d-pkl-note')"))
        pg.screenshot(path=os.path.join(SHOTS, 'live_v17_owner_card.png'))
    pg.click('#ddRole .d-tile[data-board="cs"]')
    pg.wait_for_timeout(500)

    # 설정 (열기만 · 저장 안 함)
    pg.click('#ddRole .d-gear')
    pg.wait_for_timeout(500)
    print('[live owner] 설정 =', pg.evaluate("!document.getElementById('ddSettings').hidden"),
          '| 페북 페이지 칸 =', pg.evaluate("!!document.getElementById('ddFbPage')"))
    pg.click('#ddSetClose')
    pg.wait_for_timeout(300)

    # 사장 320px
    pg.set_viewport_size({'width': 320, 'height': 720})
    pg.wait_for_timeout(600)
    print('[live owner 320] scrollWidth =', pg.evaluate('document.documentElement.scrollWidth'))
    pg.screenshot(path=os.path.join(SHOTS, 'live_v17_owner_320.png'))
    br.close()

print('\n라이브 콘솔/페이지 오류 %d건' % len(errs))
for e in errs[:10]:
    print(' -', e)
