# -*- coding: utf-8 -*-
"""《湘江一日》封面：宣纸、远山、江面、孤舟。纯程序化绘制。"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_TITLE = r"C:\Windows\Fonts\STXINGKA.TTF"
FONT_KAI = r"C:\Windows\Fonts\STKAITI.TTF"
FONT_HEI = r"C:\Windows\Fonts\msyh.ttc"
FONT_HEI_B = r"C:\Windows\Fonts\msyhbd.ttc"

INK = (24, 28, 27)
PAPER = (238, 231, 215)
CINNABAR = (166, 48, 38)
MIST = (200, 210, 208)


def smooth_noise(n, octaves=4, seed=0, persist=0.5):
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        pts = max(4, n // (2 ** (octaves + 1 - o)))
        xs = np.linspace(0, n - 1, pts)
        ys = rng.normal(0, 1, pts)
        out += amp * np.interp(np.arange(n), xs, ys)
        total += amp
        amp *= persist
    return out / total


def ridge(w, base, amp, seed, points=9, detail=0.05):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, w - 1, points)
    ys = base - amp * (0.45 + 0.55 * rng.random(points))
    x = np.arange(w)
    idx = np.clip(np.searchsorted(xs, x) - 1, 0, points - 2)
    x0, x1 = xs[idx], xs[idx + 1]
    y0, y1 = ys[idx], ys[idx + 1]
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    tt = (1 - np.cos(np.pi * t)) / 2
    curve = y0 * (1 - tt) + y1 * tt
    curve += smooth_noise(w, 3, seed + 11) * amp * detail
    return curve


def paper(w, h):
    rng = np.random.default_rng(5)
    base = np.zeros((h, w, 3), np.float32)
    base[:] = PAPER
    base += rng.normal(0, 2.4, (h, w, 1))
    yy = np.linspace(0, 1, h)[:, None, None]
    base *= (1.03 - 0.07 * yy ** 2)
    fib = rng.normal(0, 1, (h // 10 + 1, w // 10 + 1))
    fib = np.asarray(Image.fromarray(((fib * 30) + 128).clip(0, 255).astype(np.uint8))
                     .resize((w, h), Image.BICUBIC), np.float32)
    base += (fib[:, :, None] - 128) * 0.28
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def layer(w, h, base, amp, color, alpha, seed, blur, points=8):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    curve = ridge(w, base, amp, seed, points)
    d.polygon([(x, float(curve[x])) for x in range(w)] + [(w, h), (0, h)], fill=color + (alpha,))
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return img


def draw_boat(d, x, y, s, color):
    d.polygon([(x - 52 * s, y), (x + 54 * s, y), (x + 40 * s, y + 9 * s),
               (x - 34 * s, y + 9 * s)], fill=color)
    d.line([(x - 26 * s, y), (x - 4 * s, y - 38 * s)], fill=color, width=max(2, int(2.6 * s)))
    d.line([(x - 4 * s, y - 38 * s), (x + 28 * s, y - 3 * s)], fill=color, width=max(1, int(1.6 * s)))
    d.ellipse([(x - 12 * s, y - 22 * s), (x + 1 * s, y - 9 * s)], fill=color)
    d.line([(x + 8 * s, y - 4 * s), (x - 22 * s, y + 16 * s)], fill=color, width=max(1, int(1.6 * s)))


def birds(d, x, y, n, s):
    for i in range(n):
        bx = x + i * 24 * s
        by = y + (i % 3) * 8 * s
        w = 6 * s
        d.arc([bx - w, by - w * 0.55, bx, by + w * 0.55], 300, 360, fill=INK + (150,), width=2)
        d.arc([bx, by - w * 0.55, bx + w, by + w * 0.55], 180, 240, fill=INK + (150,), width=2)


def make(path, w=1920, h=1080):
    W, H = w * 2, h * 2
    img = paper(W, H).convert("RGBA")
    # 日轮（带柔边）
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    cx, cy, r = W * 0.835, H * 0.185, W * 0.037
    sd.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25], fill=CINNABAR + (36,))
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CINNABAR + (215,))
    sun = sun.filter(ImageFilter.GaussianBlur(W * 0.0016))
    img = Image.alpha_composite(img, sun)
    # 远、中、近三层山
    img = Image.alpha_composite(img, layer(W, H, H * 0.640, H * 0.060, (150, 166, 168), 112, 21, W * 0.007, 6))
    img = Image.alpha_composite(img, layer(W, H, H * 0.715, H * 0.062, (74, 100, 106), 185, 22, W * 0.0028, 7))
    img = Image.alpha_composite(img, layer(W, H, H * 0.800, H * 0.045, (36, 48, 49), 238, 23, 0, 8))
    # 江面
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
        wdt = 1 if i % 3 else 2
        d.line([(x0, yy), (x0 + ln, yy)], fill=(210, 220, 214, a), width=wdt)
    # 日影
    for i in range(26):
        yy = H * 0.852 + i * H * 0.0055
        ln = W * (0.018 + 0.0022 * i) * (1 - 0.02 * i)
        d.line([(cx - ln, yy), (cx + ln, yy)], fill=(196, 120, 92, max(4, 40 - i)), width=3)
    draw_boat(d, W * 0.285, H * 0.876, s=W / 1920 * 1.15, color=(14, 18, 18, 255))
    # 船影
    d.line([(W * 0.285 - 40, H * 0.888), (W * 0.285 + 40, H * 0.888)], fill=(200, 210, 205, 26), width=6)
    birds(d, W * 0.60, H * 0.175, 4, W / 1920 * 1.0)

    # 文字
    d = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_TITLE, int(W * 0.098))
    tx, ty = W * 0.075, H * 0.115
    d.text((tx + W * 0.004, ty + W * 0.005), "湘江一日", font=title_font, fill=(0, 0, 0, 42))
    d.text((tx, ty), "湘江一日", font=title_font, fill=INK + (255,))
    d.line([(tx + 6, ty + W * 0.118), (tx + W * 0.40, ty + W * 0.118)], fill=(60, 70, 66, 90), width=2)
    sub = ImageFont.truetype(FONT_KAI, int(W * 0.0255))
    d.text((tx + 8, ty + W * 0.135), "配乐与声音设计 · 一部湘江的十二小时", font=sub, fill=(44, 54, 52, 235))
    desc = ImageFont.truetype(FONT_HEI, int(W * 0.0158))
    d.text((tx + 10, ty + W * 0.183), "A 羽五声调式 ｜ 竹笛 · 筝 · 弦乐 · 民族打击乐 ｜ 3′31″",
           font=desc, fill=(66, 78, 75, 225))
    d.text((tx + 10, ty + W * 0.212), "六个段落：晨雾 · 江面 · 稻浪 · 远山 · 归舟 · 灯影",
           font=desc, fill=(66, 78, 75, 215))
    # 印章
    ss = W * 0.046
    sx, sy = tx + 4, ty + W * 0.262
    d.rectangle([sx, sy, sx + ss, sy + ss], fill=CINNABAR + (255,))
    seal = ImageFont.truetype(FONT_KAI, int(ss * 0.24))
    for i, ch in enumerate("湘江一日"):
        d.text((sx + ss * 0.24, sy + ss * (0.06 + i * 0.205)), ch, font=seal, fill=(248, 242, 228, 255))
    # 竖排题句
    vf = ImageFont.truetype(FONT_KAI, int(W * 0.0205))
    poem = "雾起湘江"
    for i, ch in enumerate(poem):
        d.text((W * 0.928, H * 0.100 + i * W * 0.0245), ch, font=vf, fill=(48, 58, 56, 200))
    poem2 = "日落归舟"
    for i, ch in enumerate(poem2):
        d.text((W * 0.891, H * 0.120 + i * W * 0.0245), ch, font=vf, fill=(48, 58, 56, 160))
    # 页脚
    foot = ImageFont.truetype(FONT_HEI, int(W * 0.0128))
    d.text((W * 0.075, H * 0.045), "何利书 ｜ 计算机学院 计科 2409 班 ｜ 2026", font=foot,
           fill=(70, 80, 76, 190))
    right = "程序化生成 · 未使用 AI 图像工具"
    d.text((W * 0.925 - d.textlength(right, font=foot), H * 0.045), right, font=foot,
           fill=(70, 80, 76, 170))
    img.convert("RGB").resize((w, h), Image.LANCZOS).save(path, quality=96)


if __name__ == "__main__":
    import sys
    make(sys.argv[1])
    if len(sys.argv) > 2:
        make(sys.argv[2], 1080, 1080)
