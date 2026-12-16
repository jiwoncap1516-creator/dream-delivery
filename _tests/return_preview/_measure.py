#!/usr/bin/env python3
"""시안 레이아웃 높이 확인용(개발 중에만) — python3 _measure.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=2)
    pg = ctx.new_page()
    for n in ("preview_main", "preview_owner", "preview_staff", "preview_owner_help"):
        pg.goto("file://" + os.path.join(HERE, n + ".html"))
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        r = pg.evaluate("""()=>{const q=s=>document.querySelector(s),
          b=e=>e?Math.round(e.getBoundingClientRect().height):null,
          o=e=>e?[Math.round(e.getBoundingClientRect().right),Math.round(e.getBoundingClientRect().left)]:null;
          const doc=document.documentElement;
          return {sheet:b(q('.sheet')),head:b(q('.sh-h')),body:b(q('.sh-b')),filters:b(q('.filters')),
            road:b(q('.road')||q('.road-open')),sec:b(q('.sec')),card:b(q('.card')),help:b(q('.help')),
            bodyScroll:q('.sh-b')?q('.sh-b').scrollHeight:null, bodyClient:q('.sh-b')?q('.sh-b').clientHeight:null,
            pageScroll:doc.scrollWidth, over:[...document.querySelectorAll('.sheet *')].filter(e=>e.getBoundingClientRect().right>391).map(e=>e.className||e.tagName).slice(0,8)};}""")
        print(n, r)
    br.close()
