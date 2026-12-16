#!/usr/bin/env python3
"""CJ 받는분성명 규칙 단위 검사 — Dream Delivery 앱(cjName) · 아침 출고 스캔(Python) 같은 표.

· _tests/cj_name_cases.json 의 표를
  ① work/morning-dispatch/build_dispatch.py `cj_name`
  ② work/dream-delivery-pwa/_src/extra.js `cjName`  (Chromium 에서 실제로 돌린다)
  ③ 빌드된 index.html 의 `cjName`                    (②와 같은 코드인지 = 빌드가 최신인지)
 에 각각 넣고 같은 답이 나오는지 본다.
· 네트워크·Firestore 를 전혀 쓰지 않는다 (파일만 읽는다).

    python3 _tests/cj_name_unit.py
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.dirname(BASE)          # work/  (morning-dispatch 가 있는 곳)
CASES = os.path.join(BASE, '_tests', 'cj_name_cases.json')

START = 'var THAI_RE = /[\\u0E00-\\u0E7F]/;'
END = '/* ── 도로명없음'


def region(path):
    """파일에서 이름 규칙 블록(cjName·cutThai·latinPrefix·cjNameFinal)만 떼어 낸다."""
    with open(path, encoding='utf-8') as f:
        src = f.read()
    a = src.find(START)
    b = src.find(END, a)
    if a < 0 or b < 0:
        sys.exit('이름 규칙 블록을 찾지 못했습니다: %s' % path)
    return src[a:b]


def py_name():
    sys.path.insert(0, os.path.join(WORK, 'morning-dispatch'))
    import build_dispatch
    return build_dispatch.cj_name


def js_name(page, code, tag):
    page.set_content('<!doctype html><html><body></body></html>')
    page.add_script_tag(content='(function(){\n' + code + '\nwindow.__cjName = cjName;\n})();')
    if page.evaluate('typeof window.__cjName') != 'function':
        sys.exit('%s: cjName 을 읽지 못했습니다' % tag)
    return lambda name, fb: page.evaluate('([n,f]) => window.__cjName({name:n, fb:f})', [name, fb])


def main():
    cases = json.load(open(CASES, encoding='utf-8'))['cases']
    src_code = region(os.path.join(BASE, '_src', 'extra.js'))
    out_code = region(os.path.join(BASE, 'index.html'))
    bad = []

    if ' '.join(out_code.split()) != ' '.join(src_code.split()):
        bad.append('index.html 이 _src/extra.js 와 다릅니다 — python3 build.py 로 다시 빌드하세요')

    py = py_name()
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page()
        fns = [('python(아침 스캔)', lambda n, f: py({'name': n, 'fb': f})),
               ('js(_src/extra.js)', js_name(pg, src_code, '_src')),
               ('js(index.html)', js_name(pg, out_code, 'index.html'))]
        for c in cases:
            got = [(tag, fn(c['name'], c['fb'])) for tag, fn in fns]
            vals = [g for _, g in got]
            mark = 'OK  ' if all(v == c['want'] for v in vals) else 'FAIL'
            if mark == 'FAIL':
                bad.append('%r + fb %r → 기대 %r / %s'
                           % (c['name'], c['fb'], c['want'], vals))
            print('%s %-16s fb=%-22r → %-8r  (%s)'
                  % (mark, repr(c['name'])[1:-1][:16], c['fb'], vals[0], c['why']))
        br.close()

    print()
    if bad:
        print('❌ 실패 %d건' % len(bad))
        for b in bad:
            print('   ·', b)
        sys.exit(1)
    print('✅ 이름 규칙 %d건 통과 — 앱(js) · 아침 스캔(python) 같은 답' % len(cases))


if __name__ == '__main__':
    main()
