"""Contact sheets: native-resolution tiles (no resampling) with a caption strip."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _font(size=12):
    for name in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def contact_sheet(parents: list[dict], path: Path, title: str, caption, cols: int = 8,
                  gap: int = 6, cap_h: int = 16):
    if not parents:
        return
    n = parents[0]["image"].shape[0]
    rows = -(-len(parents) // cols)
    head = 26
    W = cols * n + (cols + 1) * gap
    H = head + rows * (n + cap_h + gap) + gap
    sheet = Image.new("L", (W, H), 96)          # mid-grey frame so black/white edges are visible
    d = ImageDraw.Draw(sheet)
    f, fs = _font(16), _font(11)
    d.text((gap, 4), title + f"   [{len(parents)} parents, view 0, gray frame = outside canvas]",
           fill=255, font=f)
    for k, r in enumerate(parents):
        y = head + (k // cols) * (n + cap_h + gap)
        x = gap + (k % cols) * (n + gap)
        sheet.paste(Image.fromarray(np.asarray(r["image"], dtype=np.uint8)), (x, y))
        d.text((x + 2, y + n + 1), caption(r)[:44], fill=255, font=fs)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
