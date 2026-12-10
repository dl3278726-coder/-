#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генератор текстур для OpenGL 3.3 клиента «ИСИПИ · Протокол Удержания».
Создаёт:
  assets/title.png      — заголовок «ИСИПИ» + подзаголовок (прозрачный фон)
  assets/floor_tile.png — тайловая бетонная плита камеры содержания с шевронами
Запуск: python3 tools/make_assets.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def make_title(path):
    W, H = 2048, 640
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f_big = ImageFont.truetype(FONT_BOLD, 300)
    f_small = ImageFont.truetype(FONT_MONO, 88)
    f_micro = ImageFont.truetype(FONT_MONO, 44)

    def center_text(y, text, font, fill, shadow=(0, 0, 0, 220), dx=0, dy=0):
        bbox = d.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0]
        x = (W - w) // 2 + dx
        d.text((x + 6, y + 6), text, font=font, fill=shadow)
        d.text((x, y), text, font=font, fill=fill)

    # подзаголовок сверху
    center_text(18, "З О Н А - 1 9", f_micro, (242, 194, 48, 255))
    # главный заголовок
    center_text(96, "И С И П И", f_big, (245, 243, 234, 255))
    # линия
    d.rectangle([W // 2 - 520, 452, W // 2 + 520, 458], fill=(242, 194, 48, 255))
    # подзаголовок снизу
    center_text(486, "П Р О Т О К О Л   У Д Е Р Ж А Н И Я", f_small, (232, 230, 223, 255))
    img.save(path)
    print("title:", path, img.size)


def make_floor(path):
    S = 1024
    img = Image.new("RGB", (S, S), (16, 17, 20))
    d = ImageDraw.Draw(img)
    # бетонная плитка 2x2 с швами
    half = S // 2
    for gy in range(2):
        for gx in range(2):
            x0, y0 = gx * half, gy * half
            base = 22 + ((gx * 7 + gy * 13) % 3) * 3
            d.rectangle([x0 + 6, y0 + 6, x0 + half - 6, y0 + half - 6],
                        fill=(base, base + 1, base + 5))
            # болты по углам
            for (bx, by) in [(x0 + 34, y0 + 34), (x0 + half - 34, y0 + 34),
                             (x0 + 34, y0 + half - 34), (x0 + half - 34, y0 + half - 34)]:
                d.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=(38, 39, 44), outline=(8, 8, 10))
    # швы
    d.line([(0, half), (S, half)], fill=(6, 6, 8), width=10)
    d.line([(half, 0), (half, S)], fill=(6, 6, 8), width=10)
    # шевроны жёлто-чёрные по верхней и нижней кромке тайла
    chev_h = 46
    stripe_w = 92
    for y_band in (0, S - chev_h):
        d.rectangle([0, y_band, S, y_band + chev_h], fill=(12, 12, 12))
        x = -stripe_w
        while x < S + stripe_w:
            d.polygon([(x, y_band + chev_h), (x + stripe_w // 2, y_band),
                       (x + stripe_w, y_band + chev_h)], fill=(190, 158, 44))
            x += stripe_w * 2
    # стёртый трафарет SCP
    f = ImageFont.truetype(FONT_BOLD, 150)
    d.text((S // 2 - 88, S // 2 - 78), "SCP", font=f, fill=(30, 31, 36))
    f2 = ImageFont.truetype(FONT_MONO, 46)
    d.text((S // 2 - 120, S // 2 + 66), "З О Н А - 1 9", font=f2, fill=(28, 29, 34))
    # шум
    noise = Image.effect_noise((S, S), 26).convert("L")
    img = Image.composite(Image.new("RGB", (S, S), (34, 34, 38)), img, noise.point(lambda v: v // 5))
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(path)
    print("floor:", path, img.size)


if __name__ == "__main__":
    make_title(os.path.join(ASSETS, "title.png"))
    make_floor(os.path.join(ASSETS, "floor_tile.png"))
