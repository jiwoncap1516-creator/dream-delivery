#!/usr/bin/env python3
"""🔄 반송·교환·오배송·수거 시안 캡처 (390px · 2x).

    LD_LIBRARY_PATH=... python3 _tests/return_preview/shoot.py

남기는 파일 (이 폴더):
  return_main_390.png        직원 첫 화면 — 3칸 그대로 + 💬 CS 중요 배지
  return_board_owner_390.png 사장님 · 💬 CS 큰 팝업
  return_board_staff_390.png 직원(태국어) · 💬 CS 큰 팝업
  return_board_owner_help_390.png  (보너스) 하단 도움말 펼침
  return_board_owner_full_390.png  (보너스) 팝업 전체 길이
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))


def shoot(pg, name, full=False):
    pg.goto("file://" + os.path.join(HERE, name + ".html"), wait_until="load")
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(900)
    out = {
        "preview_main": "return_main_390.png",
        "preview_owner": "return_board_owner_390.png",
        "preview_staff": "return_board_staff_390.png",
        "preview_owner_help": "return_board_owner_help_390.png",
    }[name]
    pg.screenshot(path=os.path.join(HERE, out))
    return out


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                             has_touch=True, device_scale_factor=2)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        for n in ("preview_main", "preview_owner", "preview_staff", "preview_owner_help"):
            print("shot", shoot(pg, n))

        # 보너스: 팝업 전체 길이 (스크롤 없이 한 장)
        pg.goto("file://" + os.path.join(HERE, "preview_owner_full.html"), wait_until="load")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(700)
        el = pg.query_selector(".sheet")
        el.screenshot(path=os.path.join(HERE, "return_board_owner_full_390.png"))
        print("shot return_board_owner_full_390.png", el.bounding_box())
        print("errors", errs[:5])
        br.close()


if __name__ == "__main__":
    main()
