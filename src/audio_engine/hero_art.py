# -*- coding: utf-8 -*-
"""生成展示页无字头图（与封面同一套视觉语言）。"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cover_art as ca

def make(path, w=1920, h=1080):
    W, H = w * 2, h * 2
    img = ca.paper(W, H).convert("RGBA")
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    cx, cy, r = W * 0.835, H * 0.185, W * 0.037
    sd.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25], fill=(166, 48, 38, 36))
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(166, 48, 38, 215))
    img = Image.alpha_composite(img, sun.filter(ImageFilter.GaussianBlur(W * 0.0016)))
    img = Image.alpha_composite(img, ca.layer(W, H, H * 0.640, H * 0.060, (150, 166, 168), 112, 21, W * 0.007, 9))
    img = Image.alpha_composite(img, ca.layer(W, H, H * 0.715, H * 0.062, (74, 100, 106), 185, 22, W * 0.0028, 9))
    img = Image.alpha_composite(img, ca.layer(W, H, H * 0.800, H * 0.045, (36, 48, 49), 238, 23, 0, 9))
    water = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water)
    wd.rectangle([0, H * 0.845, W, H], fill=(26, 36, 38, 235))
    img = Image.alpha_composite(img, water)
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(8)
    for i in range(120):
        yy = H * 0.848 + i * H * 0.00125
        if yy > H:
            break
        x0 = rng.uniform(-W * 0.05, W)
        ln = rng.uniform(W * 0.03, W * 0.26)
        a = int(max(6, 46 - i * 0.32))
        d.line([(x0, yy), (x0 + ln, yy)], fill=(210, 220, 214, a), width=1 if i % 3 else 2)
    for i in range(26):
        yy = H * 0.852 + i * H * 0.0055
        ln = W * (0.018 + 0.0022 * i) * (1 - 0.02 * i)
        d.line([(cx - ln, yy), (cx + ln, yy)], fill=(196, 120, 92, max(4, 40 - i)), width=3)
    ca.draw_boat(d, W * 0.285, H * 0.876, s=W / 1920 * 1.15, color=(14, 18, 18, 255))
    ca.birds(d, W * 0.60, H * 0.175, 4, W / 1920 * 1.0)
    img.convert("RGB").resize((w, h), Image.LANCZOS).save(path, quality=94)

if __name__ == "__main__":
    make(sys.argv[1])
    print("ok")