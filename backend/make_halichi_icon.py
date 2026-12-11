# language: Python 3.11, file: backend/make_halichi_icon.py, target: Windows 11
"""Generates the high-DPI luxury gold-on-obsidian HALICHI STUDIO app icon (.ico & .png)."""
from __future__ import annotations

import os
from pathlib import Path

HQ_ROOT = Path(__file__).resolve().parent.parent
PUBLIC_DIR = HQ_ROOT / "public"
ICO_PATH = PUBLIC_DIR / "halichi-icon.ico"
PNG_PATH = PUBLIC_DIR / "halichi-icon.png"


def generate_halichi_icon() -> tuple[Path, Path]:
    from PIL import Image, ImageDraw, ImageFont

    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer dark emerald-obsidian rounded squircle
    pad = 20
    radius = 112
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(14, 24, 30, 255),
        outline=(229, 197, 142, 255),
        width=16,
    )

    # Subtle inner metallic ring
    inner = 48
    draw.rounded_rectangle(
        [inner, inner, size - inner, size - inner],
        radius=radius - 26,
        outline=(229, 197, 142, 80),
        width=4,
    )

    # Center editorial gold "H" monogram
    font = None
    for fpath in (
        r"C:\Windows\Fonts\georgiab.ttf",
        r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if os.path.isfile(fpath):
            try:
                font = ImageFont.truetype(fpath, 300)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()

    text = "H"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (size - tw) / 2 - bbox[0]
    ty = (size - th) / 2 - bbox[1] - 10

    # Soft shadow behind H
    draw.text((tx + 6, ty + 8), text, font=font, fill=(0, 0, 0, 140))
    draw.text((tx, ty), text, font=font, fill=(236, 206, 152, 255))

    # Live emerald status dot in top-right corner so the icon stands out on any wallpaper
    dot_cx, dot_cy, dot_r = size - 102, 102, 34
    draw.ellipse(
        [dot_cx - dot_r - 8, dot_cy - dot_r - 8, dot_cx + dot_r + 8, dot_cy + dot_r + 8],
        fill=(14, 24, 30, 255),
    )
    draw.ellipse(
        [dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r],
        fill=(52, 211, 153, 255),
    )

    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    img_256 = img.resize((256, 256), Image.Resampling.LANCZOS)
    img_256.save(PNG_PATH, format="PNG")
    img.save(
        ICO_PATH,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    return ICO_PATH, PNG_PATH


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ico, png = generate_halichi_icon()
    print(f"Generated: {ico} & {png}")
