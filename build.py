#!/usr/bin/env python3
"""Dream Delivery 독립 웹앱(PWA) 빌드.

피클 미니앱 `Dream Delivery · จัดส่ง & CS (FB)` 의 페이지(_src/base.html)에
PWA 설치 정보 · 매장 비밀번호 · 클라우드 실시간 공유 · CJ 송장 엑셀 · 명단 업로드를 덧붙여
GitHub Pages 에 올릴 index.html 한 장을 만든다.

    python3 build.py      →  index.html
"""
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, '_src')


def read(name):
    with open(os.path.join(SRC, name), encoding='utf-8') as f:
        return f.read()


def once(hay, old, new, label):
    n = hay.count(old)
    if n != 1:
        sys.exit('앵커를 찾지 못했습니다 (%s): %d회' % (label, n))
    return hay.replace(old, new)


def main():
    html = read('base.html')
    css = read('addon.css')
    role_css = read('role.css')
    body_add = read('addon-body.html')
    store = read('store.js')
    cloud = read('cloud.js')
    extra = read('extra.js')
    role = read('role.js')

    # ── 1. <head>: PWA 메타 · 아이콘 · 덧붙임 스타일 ──────────────────
    head_add = f"""<meta name="app-version" content="v46" />
<link rel="manifest" href="./manifest.webmanifest?v=46" />
<meta name="theme-color" content="#0d6b60" />
<meta name="description" content="드림스튜디오빈티지 페북 주문·CS·택배 보드 — 사장 확인 · 직원 등록 · CJ 송장 엑셀 · 날짜별 보관함 · 여러 기기 실시간 공유" />
<meta name="application-name" content="Dream Delivery" />
<meta name="mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="default" />
<meta name="apple-mobile-web-app-title" content="Dream Delivery" />
<link rel="icon" href="./icon-192.png?v=icon1" />
<link rel="apple-touch-icon" sizes="180x180" href="./icon-180.png?v=icon1" />
<link rel="apple-touch-icon" sizes="192x192" href="./icon-192.png?v=icon1" />
<style>
{css}
</style>
<style>
{role_css}
</style>
</head>"""
    html = once(html, '<html lang="ko" data-wide>', '<html lang="ko" data-wide data-app-version="v46">', 'html-ver')
    html = once(html, '</head>', head_add, 'head')

    # ── 2. <body> 맨 앞: 잠금 화면 · 설정 ────────────────────────────
    html = once(html, '<body>\n', '<body>\n' + body_add + '\n', 'body')

    # ── 3. 상단 연결 줄 ─────────────────────────────────────────────
    cloudbar = """<div class="wrap">
  <div class="cloudbar" id="cloudBar" role="status" aria-live="polite">
    <span class="cbdot" id="cloudDot"></span>
    <span id="cloudText">☁️ 연결 중…</span>
    <span class="cbsp" id="cloudSp"></span>
  </div>
"""
    html = once(html, '<div class="wrap">\n', cloudbar, 'wrap')

    # ── 4. 머리 아래: 설치 · 설정 버튼 (좁은 화면에서 제목을 밀지 않게) ──
    anchor = '''        <div class="sign-date" id="signDate">-</div>
      </div>
    </div>'''
    actions = '''        <div class="sign-date" id="signDate">-</div>
      </div>
    </div>
    <div class="dd-actions">
      <button type="button" class="iconbtn" id="ddInstall" hidden>&#8853; 설치</button>
      <button type="button" class="iconbtn" id="ddGear" data-i18n="gear" aria-label="설정">&#9881;&#65039; 설정</button>
    </div>'''
    html = once(html, anchor, actions, 'sign-top')

    # ── 5. 아래 고정 바: prompt: 링크 → 진짜 버튼 ───────────────────
    old_bar = re.search(r'<a class="btn" href="prompt:[^"]*">.*?</a>\n\s*<a class="btn primary" href="prompt:[^"]*">.*?</a>', html, re.S)
    if not old_bar:
        sys.exit('아래 고정 바(prompt: 링크)를 찾지 못했습니다')
    new_bar = (
        '<button type="button" class="btn" id="addrVerifyBtn">'
        '<span data-i18n="act_verify">🔍 주소 검증</span><span class="th">ตรวจที่อยู่</span></button>\n'
        '    <button type="button" class="btn primary" id="cjXlsxBtn">'
        '<span data-i18n="act_invoice">📄 CJ 송장 엑셀</span><span class="th">ไฟล์ใบปะหน้า</span></button>'
    )
    html = html[:old_bar.start()] + new_bar + html[old_bar.end():]

    # ── 6. 직원 등록 탭: 엑셀·CSV 업로드 ───────────────────────────
    upload = """<details class="xlimp" id="xlImp">
      <summary>📥 엑셀 · CSV로 명단 한꺼번에 추가<span class="xlsub">PC에서 시트 그대로 올리면 됩니다</span></summary>
      <div class="xlbody">
        <p class="xlhelp">첫 줄에 <b>페북ID · 받는분 · 전화 · 우편번호 · 주소 · 배송메세지</b> 제목이 있으면 그 열을 찾아 읽고, 제목이 없으면 <b>이름 → 전화 → 주소</b> 순서로 읽습니다. 추가한 고객은 <b>👀 사장 확인</b>에 쌓이니 거기서 검수·승인하세요.</p>
        <label class="btn ghost xlfile">📄 파일 선택 (xlsx · csv)
          <input type="file" id="xlFile" accept=".xlsx,.csv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" style="display:none" />
        </label>
        <textarea class="in xlta" id="xlPaste" spellcheck="false" placeholder="또는 구글시트·엑셀에서 줄을 복사해 여기에 붙여넣기 (Ctrl+V)"></textarea>
        <div class="rowbtn">
          <button type="button" class="btn" id="xlPreviewBtn">👀 미리보기</button>
          <button type="button" class="btn primary" id="xlAddBtn">➕ 보드에 추가</button>
        </div>
        <div class="xlmsg" id="xlMsg"></div>
        <div id="xlPreview" hidden></div>
      </div>
    </details>
    <div class="hint" data-i18n="add_tab_hint">"""
    html = once(html, '<div class="hint" data-i18n="add_tab_hint">', upload, 'upload')

    # ── 7. 저장 호출을 클라우드 경유로 (앱 본체 스크립트 안에서만) ────
    cut = html.index('<script>\n(function(){')
    head_part, app_part = html[:cut], html[cut:]

    # 2026-12-15: 앱 본체 IIFE 가 끝나는 `})();</script>` 까지만 손본다.
    # 그 뒤(아이폰 홈 화면 추가 안내 배너 등)는 앱 본체가 아니라서 건드리면 안 된다.
    END_ANCHOR = '})();\n</script>'
    if END_ANCHOR not in app_part:
        sys.exit('앱 본체 끝(})();</script>)을 찾지 못했습니다')
    _end = app_part.index(END_ANCHOR) + len(END_ANCHOR)
    app_script, tail_part = app_part[:_end], app_part[_end:]

    for old, new, label in (
        ('localStorage.setItem(', 'lsSet(', 'lsSet'),
        ('localStorage.removeItem(', 'lsRemove(', 'lsRemove'),
    ):
        if old not in app_script:
            sys.exit('앱 본체에서 %s 를 찾지 못했습니다' % old)
        app_script = app_script.replace(old, new)
    # 클라우드 계층이 쓰는 원본 API 는 이 파일에 없다 (별도 <script>) — 확인만
    if 'lsSet(K_ITEM' not in app_script and 'lsSet(' not in app_script:
        sys.exit('저장 호출 치환이 적용되지 않았습니다')

    # ── 8. 앱 본체 끝(})();) 앞에 덧붙임 코드 삽입 ──────────────────
    #      (extra.js 다음에 role.js — 직원(1515)·사장(3535) 화면이 앱 함수를 그대로 쓴다)
    idx = app_script.rindex('})();')
    app_script = app_script[:idx] + extra + '\n' + role + '\n' + app_script[idx:]
    app_part = app_script + tail_part

    # ── 9. 클라우드 계층을 앱 본체 앞에 ────────────────────────────
    cloud_block = '<script>\n' + store + '\n</script>\n<script>\n' + cloud + '\n</script>\n'
    html = head_part + cloud_block + app_part

    with open(os.path.join(BASE, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html)
    print('index.html %d bytes' % len(html.encode('utf-8')))


if __name__ == '__main__':
    main()
