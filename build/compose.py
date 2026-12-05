#!/usr/bin/env python3
"""Compose the 4 December 2026 front page of THE WORLD TODAY.

This script rebuilds the entry image for the make.fun competition
"news-image-20261204" from the three illustrations kept in ``assets/``
plus programmatic newspaper typography.  It is a rebuild tool kept in
the repository for provenance: the deliverable entrypoint is main.ts,
which ships the finished ``entry.png`` that this script produces.

Layout sketch (canvas is 1024 x 1024):

    masthead rules + THE WORLD TODAY + red dateline
    hero photograph (Sarov) spanning the full text width
    headline + two-line standfirst
    two half-width panels (Kyiv, Moscow) with headline and body copy
    black "ALSO TODAY" ticker band along the bottom edge

Run it with:  python3 build/compose.py
The result is written to ``entry.png`` next to this script's folder.
"""

from __future__ import annotations

import hashlib
import io
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Locations and canvas constants
# ---------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSET_DIR = os.path.join(ROOT, "assets")
OUT_PATH = os.path.join(ROOT, "entry.png")

PAGE_W = 1024
PAGE_H = 1024
EDGE = 28                      # outer margin on the left and right
COL_W = PAGE_W - 2 * EDGE      # usable width for full-width blocks
GUTTER = 26                    # gap between the two panels
PANEL_W = (COL_W - GUTTER) // 2

PAPER = (239, 233, 219)
INK = (26, 23, 19)
DATELINE_RED = (166, 31, 31)
BAND = (17, 17, 21)
BAND_TEXT = (245, 243, 238)

HERO_FILE = "media-generation-hero-sarov-0-279c0032-ee50-4ffe-9a6a-19337817fc48.webp"
KYIV_FILE = "media-generation-panel-kyiv-0-28842bc9-98e7-4585-ac93-4c73a7ea62e2.webp"
DESK_FILE = "media-generation-panel-transcript-0-d87de773-98ab-4277-bd0e-e271d1cd827d.webp"

# ---------------------------------------------------------------------------
# Copy for the day (sourced per BRIEF.md; every claim double-sourced)
# ---------------------------------------------------------------------------

PAPER_NAME = "THE WORLD TODAY"
DATE_LINE = "FRIDAY \u00b7 4 DECEMBER 2026"

HERO_HEADLINE = "BLAST AT RUSSIA'S NUCLEAR WEAPONS LAB"
HERO_STANDFIRST = (
    "An explosion and fire kill five at the secret Sarov research centre "
    "\u2014 officials say a gunpowder charge detonated and no radiation "
    "leaked, as the IAEA seeks answers."
)

LEFT_HEADLINE = "KYIV UNDER FIRE AGAIN"
LEFT_BODY = (
    "Ballistic missiles hit the capital on Friday evening, killing two "
    "and wounding a dozen, as Russian strikes enter a third straight day"
)

RIGHT_HEADLINE = "MOSCOW'S 'FAKE CALL' FUROR"
RIGHT_BODY = (
    "Russia circulates a bogus transcript of a purported Macron\u2013Burnham "
    "call; London and Paris call it a forgery as Moscow summons both "
    "ambassadors"
)

TICKER = (
    "ALSO TODAY \u2014 Trump defends Nvidia's Jensen Huang: 'nothing criminal' "
    "in his Senate testimony \u00b7 Gaza stabilisation force could enter within "
    "a month, peace board chief says \u00b7 Death toll rises to 62 in "
    "Indonesia's Papua unrest \u00b7 Venezuela's Edmundo Gonz\u00e1lez returns "
    "from exile"
)

# ---------------------------------------------------------------------------
# Font handling: try the nicer faces first, fall back to what exists
# ---------------------------------------------------------------------------

SERIF_DISPLAY = [
    "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Black.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
SERIF_BOLD = [
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
SANS_BOLD = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
SANS_PLAIN = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(candidates, size):
    """Return the first candidate font that loads at the given size."""
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def shrink_to_fit(draw, text, candidates, start_size, max_width):
    """Largest font (starting at start_size) whose text fits max_width."""
    size = start_size
    while size > 10:
        font = load_font(candidates, size)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 1
    return load_font(candidates, size)


def centred(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
    return y + font.size


def wrap_words(draw, text, font, max_width):
    """Greedy word wrap; returns the list of lines."""
    lines = []
    current = ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def centred_block(draw, cx, y, text, candidates, size, max_width, leading, fill):
    """Wrap a paragraph and draw it centred line by line; returns end y."""
    font = load_font(candidates, size)
    for line in wrap_words(draw, text, font, max_width):
        w = draw.textlength(line, font=font)
        draw.text((cx - w / 2, y), line, font=font, fill=fill)
        y += leading
    return y


# ---------------------------------------------------------------------------
# Photograph placement
# ---------------------------------------------------------------------------

def fill_crop(image, target_w, target_h, focus_x=0.5, focus_y=0.5):
    """Crop an image so it fills the target box, honouring a focal point."""
    src_w, src_h = image.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w = round(src_w * scale)
    new_h = round(src_h * scale)
    resized = image.resize((new_w, new_h), Image.LANCZOS)
    left = int((new_w - target_w) * focus_x)
    top = int((new_h - target_h) * focus_y)
    left = max(0, min(left, new_w - target_w))
    top = max(0, min(top, new_h - target_h))
    return resized.crop((left, top, left + target_w, top + target_h))


def place_photo(page, draw, filename, box, focus_x=0.5, focus_y=0.5):
    x, y, w, h = box
    with Image.open(os.path.join(ASSET_DIR, filename)) as raw:
        photo = fill_crop(raw.convert("RGB"), w, h, focus_x, focus_y)
    page.paste(photo, (x, y))
    draw.rectangle([x - 1, y - 1, x + w, y + h], outline=(35, 32, 27), width=2)


# ---------------------------------------------------------------------------
# Page assembly
# ---------------------------------------------------------------------------

def build_page():
    page = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    draw = ImageDraw.Draw(page)
    mid = PAGE_W // 2

    # Masthead: rule, nameplate, rule, red dateline.
    draw.rectangle([EDGE, 14, PAGE_W - EDGE, 17], fill=INK)
    name_font = shrink_to_fit(draw, PAPER_NAME, SERIF_DISPLAY, 84, COL_W)
    centred(draw, mid, 24, PAPER_NAME, name_font, INK)
    draw.rectangle([EDGE, 116, PAGE_W - EDGE, 119], fill=INK)
    date_font = load_font(SANS_BOLD, 30)
    centred(draw, mid, 127, DATE_LINE, date_font, DATELINE_RED)

    # Hero photograph and its headline block.
    place_photo(page, draw, HERO_FILE, (EDGE, 164, COL_W, 364), 0.55, 0.40)
    head_font = shrink_to_fit(draw, HERO_HEADLINE, SERIF_BOLD, 46, COL_W)
    centred(draw, mid, 542, HERO_HEADLINE, head_font, INK)
    centred_block(draw, mid, 596, HERO_STANDFIRST, SANS_PLAIN, 20, 920, 27, INK)

    # Two panels side by side.
    panel_top = 664
    panel_h = 152
    left_x = EDGE
    right_x = EDGE + PANEL_W + GUTTER
    place_photo(page, draw, KYIV_FILE, (left_x, panel_top, PANEL_W, panel_h), 0.5, 0.42)
    place_photo(page, draw, DESK_FILE, (right_x, panel_top, PANEL_W, panel_h), 0.5, 0.45)
    for col_x, headline, body in (
        (left_x, LEFT_HEADLINE, LEFT_BODY),
        (right_x, RIGHT_HEADLINE, RIGHT_BODY),
    ):
        cx = col_x + PANEL_W // 2
        title_font = shrink_to_fit(draw, headline, SERIF_BOLD, 26, PANEL_W)
        centred(draw, cx, panel_top + panel_h + 12, headline, title_font, INK)
        centred_block(
            draw, cx, panel_top + panel_h + 48, body,
            SANS_PLAIN, 17, PANEL_W - 4, 22, INK,
        )

    # Bottom ticker band.
    band_top = 936
    draw.rectangle([0, band_top, PAGE_W, PAGE_H - 8], fill=BAND)
    ticker_font = load_font(SANS_BOLD, 18)
    lines = wrap_words(draw, TICKER, ticker_font, COL_W - 16)
    if len(lines) > 4:  # drop a point so the band never overflows
        ticker_font = load_font(SANS_BOLD, 16)
        lines = wrap_words(draw, TICKER, ticker_font, COL_W - 16)
    leading = ticker_font.size + 4
    y = band_top + (PAGE_H - 8 - band_top - leading * len(lines)) // 2
    for line in lines:
        w = draw.textlength(line, font=ticker_font)
        draw.text((mid - w / 2, y), line, font=ticker_font, fill=BAND_TEXT)
        y += leading

    return page


def save_entry(page):
    """Save as PNG; if that busts the 1 MiB cap, save JPEG bytes instead."""
    buffer = io.BytesIO()
    page.save(buffer, format="PNG", optimize=True)
    data = buffer.getvalue()
    if len(data) > 1_048_576:
        buffer = io.BytesIO()
        page.save(buffer, format="JPEG", quality=90)
        data = buffer.getvalue()
    with open(OUT_PATH, "wb") as fh:
        fh.write(data)
    return data


def main():
    page = build_page()
    data = save_entry(page)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {OUT_PATH}")
    print(f"size: {len(data)} bytes  sha256: {digest}")
    if len(data) > 1_048_576:
        print("ERROR: entry exceeds the 1 MiB cap", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
