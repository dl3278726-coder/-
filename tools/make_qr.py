"""QR-код для быстрой установки APK на телефон.

Запуск:  python -m tools.make_qr
Результат: docs/apk-qr.png
"""
from __future__ import annotations

from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "apk-qr.png"

URL = "https://github.com/dl3278726-coder/-/releases/download/apk-v1.0.0/arena10-debug.apk"

NAVY = (11, 16, 36)
MUTED = (110, 118, 140)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def main() -> None:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=4,
    )
    qr.add_data(URL)
    qr.make(fit=True)
    code = qr.make_image(fill_color=NAVY, back_color="white").convert("RGB")

    width = max(code.width + 80, 720)
    height = code.height + 190
    canvas = Image.new("RGB", (width, height), "white")
    canvas.paste(code, ((width - code.width) // 2, 40))

    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.truetype(FONT_BOLD, 34)
    hint_font = ImageFont.truetype(FONT_REGULAR, 20)

    title = "Арена десяти зон · APK"
    box = draw.textbbox((0, 0), title, font=title_font)
    draw.text(
        ((width - (box[2] - box[0])) / 2, code.height + 70),
        title,
        font=title_font,
        fill=NAVY,
    )

    hint = "Наведите камеру телефона — скачается arena10-debug.apk"
    box = draw.textbbox((0, 0), hint, font=hint_font)
    draw.text(
        ((width - (box[2] - box[0])) / 2, code.height + 118),
        hint,
        font=hint_font,
        fill=MUTED,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT)
    print("saved:", OUT, canvas.size)


if __name__ == "__main__":
    main()
