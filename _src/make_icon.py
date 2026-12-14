#!/usr/bin/env python3
"""Dream Delivery 앱 아이콘 (192 · 512 · maskable 여백 포함).

같은 집안(드림 정산·내수 계산기)과 같은 결: 진한 청록 바탕 + 흰 글리프 하나.
여기서는 '택배 상자 + 빨간 테이프 + 지게차 화살표' 로 배달을 그린다.
"""
import os
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAL = (13, 107, 96, 255)
WHITE = (255, 253, 248, 255)
RED = (177, 58, 26, 255)
S = 4  # supersample


def draw(size, pad_ratio=0.14):
    img = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W = size * S
    d.rectangle([0, 0, W, W], fill=TEAL)

    # 상자 몸통
    pad = int(W * pad_ratio)
    left, right = pad, W - pad
    top, bottom = int(W * 0.30), int(W * 0.80)
    d.rounded_rectangle([left, top, right, bottom], radius=int(W * 0.03), fill=WHITE)

    # 위 뚜껑(비스듬한 윗면) — 배송 상자 느낌
    lid_h = int(W * 0.10)
    d.polygon([(left, top), (right, top), (right - int(W * 0.05), top - lid_h),
               (left + int(W * 0.05), top - lid_h)], fill=WHITE)
    # 뚜껑 경계선(청록 얇은 선)
    d.line([(left, top), (right, top)], fill=TEAL, width=int(W * 0.012))

    # 빨간 테이프 (세로 한 줄)
    tape_w = int(W * 0.10)
    cx = W // 2
    d.rectangle([cx - tape_w // 2, top - lid_h, cx + tape_w // 2, bottom], fill=RED)

    # 오른쪽 아래 화살표(배달 방향) — 기둥 + 촉
    ax = int(W * 0.655)
    ay = int(W * 0.60)
    a = int(W * 0.062)
    shaft = int(W * 0.055)
    d.rectangle([ax - a, ay - shaft // 2, ax + a, ay + shaft // 2], fill=TEAL)
    d.polygon([(ax + a - int(W * 0.012), ay - a), (ax + a + int(W * 0.055), ay),
               (ax + a - int(W * 0.012), ay + a)], fill=TEAL)

    img = img.resize((size, size), Image.LANCZOS)
    return img


def maskable(size):
    """maskable: 안전 영역(80%) 안에 글리프가 들어가게 여백을 더 준다."""
    return draw(size, pad_ratio=0.26)


def main():
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192)):
        draw(size).save(os.path.join(BASE, name))
    draw(1024, pad_ratio=0.20).save(os.path.join(BASE, "icon-source.png"))
    print("icons written")


if __name__ == "__main__":
    main()
