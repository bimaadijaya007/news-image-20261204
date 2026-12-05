#!/usr/bin/env python3
"""Compose the 4 December 2026 news front-page image (1024x1024) for the
make.fun news-image-20261204 entry. All text is rendered here so the date and
headlines are crisp; the three panels are original generated illustrations in
../assets. Output: ../entry.png (PNG if it fits the 1 MiB gate, else JPEG
bytes under the same name, which the gate accepts by first bytes)."""
from PIL import Image, ImageDraw, ImageFont
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W = H = 1024
PAPER = (247, 242, 231)
INK = (26, 26, 26)
ACCENT = (154, 32, 32)
DARK = (24, 28, 38)

def font(path, size):
    return ImageFont.truetype(path, size)

def fit_crop(img, tw, th):
    """Center-crop img to the target aspect, then resize to (tw, th)."""
    sw, sh = img.size
    ta = tw / th
    sa = sw / sh
    if sa > ta:
        nw = int(sh * ta)
        x0 = (sw - nw) // 2
        img = img.crop((x0, 0, x0 + nw, sh))
    else:
        nh = int(sw / ta)
        y0 = (sh - nh) // 2
        img = img.crop((0, y0, sw, y0 + nh))
    return img.resize((tw, th), Image.LANCZOS)

def centered(draw, cx, y, text, fnt, fill):
    w = draw.textlength(text, font=fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)
    return y + fnt.size

def fit_font(draw, text, path, size, maxw):
    """Largest size at or below `size` that fits `maxw`."""
    while size > 10:
        fnt = font(path, size)
        if draw.textlength(text, font=fnt) <= maxw:
            return fnt
        size -= 1
    return font(path, 10)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def main():
    hero = Image.open(os.path.join(ASSETS, "media-generation-hero-sarov-0-279c0032-ee50-4ffe-9a6a-19337817fc48.webp")).convert("RGB")
    kyiv = Image.open(os.path.join(ASSETS, "media-generation-panel-kyiv-0-28842bc9-98e7-4585-ac93-4c73a7ea62e2.webp")).convert("RGB")
    transcript = Image.open(os.path.join(ASSETS, "media-generation-panel-transcript-0-d87de773-98ab-4277-bd0e-e271d1cd827d.webp")).convert("RGB")

    page = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(page)
    M = 28            # page margin
    CW = W - 2 * M    # content width = 968

    # ---- masthead ----
    d.line([(M, 18), (W - M, 18)], fill=INK, width=3)
    centered(d, W / 2, 26, "THE WORLD TODAY", font(SERIF_B, 62), INK)
    d.line([(M, 104), (W - M, 104)], fill=INK, width=3)
    centered(d, W / 2, 112, "FRIDAY · 4 DECEMBER 2026", font(SANS_B, 30), ACCENT)

    # ---- hero image + headline ----
    hy = 150
    page.paste(fit_crop(hero, CW, 368), (M, hy))
    d.rectangle([M, hy, M + CW, hy + 368], outline=INK, width=2)
    y = hy + 378
    head = "BLAST AT RUSSIA'S NUCLEAR WEAPONS LAB"
    hfnt = fit_font(d, head, SERIF_B, 41, CW)
    centered(d, W / 2, y, head, hfnt, INK)
    y += 52
    sub = ("An explosion and fire kill five at the secret Sarov research centre — officials say "
           "a gunpowder charge detonated and no radiation leaked, as the IAEA seeks answers.")
    for ln in wrap(d, sub, font(SANS, 20), CW - 60):
        centered(d, W / 2, y, ln, font(SANS, 20), (60, 60, 60))
        y += 26

    # ---- two panels ----
    py = 648
    pw = (CW - 16) // 2  # 476
    ph = 160
    panels = [
        (kyiv, "KYIV UNDER FIRE AGAIN",
         "Ballistic missiles hit the capital on Friday evening, killing two and wounding a dozen, as Russian strikes enter a third straight day"),
        (transcript, "MOSCOW'S 'FAKE CALL' FUROR",
         "Russia circulates a bogus transcript of a purported Macron–Burnham call; London and Paris call it a forgery as Moscow summons both ambassadors"),
    ]
    for i, (img, head, cap) in enumerate(panels):
        x = M + i * (pw + 16)
        page.paste(fit_crop(img, pw, ph), (x, py))
        d.rectangle([x, py, x + pw, py + ph], outline=INK, width=2)
        cy = py + ph + 8
        centered(d, x + pw / 2, cy, head, font(SERIF_B, 23), INK)
        cy += 32
        for ln in wrap(d, cap, font(SANS, 17), pw - 16):
            centered(d, x + pw / 2, cy, ln, font(SANS, 17), (60, 60, 60))
            cy += 22

    # ---- also today strip ----
    sy = 912
    d.rectangle([M, sy, W - M, sy + 76], fill=DARK)
    also = ("ALSO TODAY — Trump defends Nvidia's Jensen Huang: 'nothing criminal' in his Senate testimony · "
            "Gaza stabilisation force could enter within a month, peace board chief says · "
            "Death toll rises to 62 in Indonesia's Papua unrest · "
            "Venezuela's Edmundo González returns from exile")
    lines = wrap(d, also, font(SANS_B, 17), CW - 32)
    ty = sy + (76 - len(lines) * 22) // 2
    for ln in lines:
        centered(d, W / 2, ty, ln, font(SANS_B, 17), (245, 240, 225))
        ty += 22

    out = os.path.join(ROOT, "entry.png")
    page.save(out, "PNG", optimize=True)
    size = os.path.getsize(out)
    if size > 1048576:
        page.save(out, "JPEG", quality=90, optimize=True)
        size = os.path.getsize(out)
    print(f"entry.png: {page.size[0]}x{page.size[1]}, {size} bytes, format={'PNG' if open(out,'rb').read(3)==bytes([0x89,0x50,0x4e]) else 'JPEG'}")

if __name__ == "__main__":
    main()
