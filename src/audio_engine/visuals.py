# -*- coding: utf-8 -*-
"""程序化视觉：封面、情绪曲线、频谱、结构图、波形图。

全部由 PIL / NumPy / Matplotlib 绘制，不使用任何 AI 图像生成工具。
"""
from __future__ import annotations

import argparse
import os
import wave

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import score

FONT_TITLE = r"C:\Windows\Fonts\STXINGKA.TTF"
FONT_KAI = r"C:\Windows\Fonts\STKAITI.TTF"
FONT_HEI = r"C:\Windows\Fonts\msyh.ttc"
FONT_HEI_B = r"C:\Windows\Fonts\msyhbd.ttc"

INK = (27, 31, 30)
PAPER = (237, 230, 214)
CINNABAR = (170, 52, 42)
INDIGO = (43, 86, 104)
GOLD = (186, 148, 62)
MIST = (208, 214, 210)


def _smooth_noise(n: int, octaves: int = 5, seed: int = 0, persist: float = 0.55) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        pts = max(3, n // (2 ** (octaves - o)))
        xs = np.linspace(0, n - 1, pts)
        ys = rng.normal(0, 1, pts)
        out += amp * np.interp(np.arange(n), xs, ys)
        total += amp
        amp *= persist
    out /= total
    return out


def paper(w: int, h: int) -> Image.Image:
    rng = np.random.default_rng(9)
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:] = PAPER
    base += rng.normal(0, 3.2, (h, w, 1))
    yy = np.linspace(0, 1, h)[:, None, None]
    base *= (1.02 - 0.06 * yy)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def mountain_layer(w: int, h: int, base_y: float, color: tuple, seed: int,
                   height: float = 180.0, blur: float = 0.0) -> Image.Image:
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    n1 = _smooth_noise(w, 6, seed, 0.58)
    n2 = _smooth_noise(w, 4, seed + 3, 0.5)
    curve = base_y - height * (0.55 * n1 + 0.45 * n2)
    pts = [(x, float(curve[x])) for x in range(w)]
    d.polygon(pts + [(w, h), (0, h)], fill=color + (255,))
    if blur > 0:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return layer


def ink_texture(img: Image.Image, strength: float = 0.10, seed: int = 3) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    h, w = arr.shape[:2]
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, (h, w, 1))
    small = rng.normal(0, 1, (h // 12 + 1, w // 12 + 1, 1))
    small_img = Image.fromarray(((small[:, :, 0] * 40) + 128).clip(0, 255).astype(np.uint8))
    small_img = small_img.resize((w, h), Image.BICUBIC)
    fib = (np.asarray(small_img).astype(np.float32)[:, :, None] - 128) / 128.0
    arr += (noise * 0.4 + fib) * 255 * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def draw_boat(d: ImageDraw.ImageDraw, x: float, y: float, s: float = 1.0,
              color: tuple = INK) -> None:
    d.polygon([(x - 60 * s, y), (x + 66 * s, y), (x + 48 * s, y + 12 * s),
               (x - 42 * s, y + 12 * s)], fill=color)
    d.line([(x - 30 * s, y), (x - 2 * s, y - 46 * s)], fill=color, width=max(2, int(3 * s)))
    d.line([(x - 2 * s, y - 46 * s), (x + 34 * s, y - 4 * s)], fill=color, width=max(2, int(2 * s)))
    d.ellipse([(x - 10 * s, y - 24 * s), (x + 4 * s, y - 10 * s)], fill=color)
    d.line([(x + 8 * s, y - 6 * s), (x - 26 * s, y + 20 * s)], fill=color, width=max(1, int(2 * s)))


def draw_birds(d: ImageDraw.ImageDraw, x: float, y: float, n: int = 5, s: float = 1.0) -> None:
    for i in range(n):
        bx = x + i * 26 * s
        by = y + (i % 3) * 9 * s
        w = 7 * s
        d.arc([bx - w, by - w * 0.6, bx, by + w * 0.6], 300, 360, fill=INK, width=2)
        d.arc([bx, by - w * 0.6, bx + w, by + w * 0.6], 180, 240, fill=INK, width=2)


def make_cover(path: str, w: int = 1920, h: int = 1080) -> None:
    W, H = (w * 2, h * 2)
    img = paper(W, H)
    img = Image.alpha_composite(img.convert("RGBA"),
                                mountain_layer(W, H, H * 0.52, MIST, 11, height=H * 0.16, blur=6))
    img = Image.alpha_composite(img, mountain_layer(W, H, H * 0.60, (120, 138, 141), 12,
                                                    height=H * 0.19, blur=3))
    img = Image.alpha_composite(img, mountain_layer(W, H, H * 0.70, (62, 84, 92), 13,
                                                    height=H * 0.17, blur=1.2))
    img = Image.alpha_composite(img, mountain_layer(W, H, H * 0.80, INK, 14,
                                                    height=H * 0.13, blur=0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = W * 0.74, H * 0.28, W * 0.055
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CINNABAR + (235,))
    rng = np.random.default_rng(21)
    for i in range(90):
        yy = H * 0.80 + i * H * 0.0022
        if yy > H:
            break
        x0 = rng.uniform(0, W * 0.7)
        ln = rng.uniform(W * 0.05, W * 0.42)
        alpha = int(60 - i * 0.4)
        d.line([(x0, yy), (x0 + ln, yy)], fill=(70, 96, 104, max(8, alpha)), width=2)
    draw_boat(d, W * 0.30, H * 0.855, s=W / 1920 * 1.25)
    draw_birds(d, W * 0.60, H * 0.20, n=4, s=W / 1920 * 1.1)
    img = ink_texture(img.convert("RGB"), 0.07, 5).convert("RGBA")
    d = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_TITLE, int(W * 0.115))
    tx, ty = W * 0.095, H * 0.30
    d.text((tx + 6, ty + 8), "湘江一日", font=title_font, fill=(0, 0, 0, 60))
    d.text((tx, ty), "湘江一日", font=title_font, fill=INK + (255,))
    sub_font = ImageFont.truetype(FONT_KAI, int(W * 0.026))
    d.text((tx + 10, ty + W * 0.135), "歌曲 · 一部湘江的十二小时", font=sub_font,
           fill=(52, 62, 60, 235))
    small = ImageFont.truetype(FONT_HEI, int(W * 0.0165))
    d.text((tx + 12, ty + W * 0.185), "A 羽五声调式 ｜ 女声 · 竹笛 · 筝 · 弦乐 · 打击乐 ｜ 3′35″",
           font=small, fill=(72, 84, 82, 220))
    sx, sy, ss = W * 0.115, ty + W * 0.235, W * 0.052
    d.rectangle([sx, sy, sx + ss, sy + ss], fill=CINNABAR + (255,))
    seal_font = ImageFont.truetype(FONT_KAI, int(ss * 0.34))
    for i, ch in enumerate("湘江一日"):
        d.text((sx + ss * 0.18, sy + ss * (0.10 + i * 0.22)), ch, font=seal_font, fill=(250, 244, 230, 255))
    foot = ImageFont.truetype(FONT_HEI, int(W * 0.0145))
    d.text((W * 0.115, H * 0.925), "何利书 · 计算机学院 计科 2409 班 ｜ 2026", font=foot,
           fill=(48, 58, 56, 210))
    d.text((W - W * 0.115 - d.textlength("程序化生成 · 无 AI 图像工具", font=foot), H * 0.925),
           "程序化生成 · 无 AI 图像工具", font=foot, fill=(48, 58, 56, 200))
    img.convert("RGB").resize((w, h), Image.LANCZOS).save(path, quality=95)


def read_wav(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16))
    ints = np.where(ints >= 2 ** 23, ints - 2 ** 24, ints)
    return ints.reshape(-1, ch).astype(np.float64) / (2 ** 23 - 1), sr


def setup_cn_font() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
    plt.rcParams["axes.unicode_minus"] = False


def make_mood_chart(path: str, wav: str) -> None:
    setup_cn_font()
    x, sr = read_wav(wav)
    mono = x.mean(axis=1)
    hop = int(0.25 * sr)
    n = len(mono) // hop
    rms = np.array([np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    rms_db = 20 * np.log10(rms + 1e-9)
    rms_n = np.clip((rms_db + 40) / 28, 0, 1)
    t = np.arange(n) * 0.25
    fig, ax = plt.subplots(figsize=(13, 5.6), dpi=140)
    ax.set_facecolor("#F4EFE4")
    fig.patch.set_facecolor("#F4EFE4")
    colors = ["#B9C7C6", "#8FB0B4", "#C9A227", "#AA342A", "#7E9C9E", "#9C8E7A"]
    for i, s in enumerate(score.SECTIONS):
        ax.axvspan(s.start, s.start + s.dur, color=colors[i], alpha=0.16, lw=0)
        ax.text(s.start + s.dur / 2, 1.06, s.title, ha="center", va="bottom", fontsize=10.5, color="#2B3A38")
        ax.text(s.start + s.dur / 2, 0.99, f"{s.bpm} BPM", ha="center", va="top", fontsize=8.5, color="#5B6B68")
    ax.plot(t, rms_n, color="#AA342A", lw=1.8, label="实际响度曲线（0.25s 窗口）")
    design = [0.18, 0.52, 0.66, 0.95, 0.45, 0.16]
    xs, ys = [], []
    for (y0, s) in zip(design, score.SECTIONS):
        xs += [s.start, s.start + s.dur]
        ys += [y0, y0]
    ax.plot(xs, ys, color="#2B5668", lw=2.0, ls="--", label="设计情绪曲线")
    ax.set_xlim(0, score.TOTAL)
    ax.set_ylim(0, 1.15)
    ax.set_xlabel("时间（秒）", fontsize=10)
    ax.set_ylabel("情绪强度（归一化）", fontsize=10)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.grid(axis="y", ls=":", color="#8C9A96", alpha=0.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False, fontsize=9)
    ax.set_title("《湘江一日》情绪曲线与段落结构", fontsize=14, color="#1B1F1E", pad=14)
    plt.tight_layout()
    plt.savefig(path, facecolor="#F4EFE4")
    plt.close(fig)


def make_structure_chart(path: str) -> None:
    setup_cn_font()
    notes, _ = score.build()
    import vocal_score
    v_events = vocal_score.events()
    rows = [("人声", "vocal"), ("竹笛", "flute"), ("筝", "zheng"), ("弦乐", "strings"),
            ("低音", "bass"), ("打击乐", "perc")]
    counts = {}
    for _label, part in rows:
        counts[part] = []
        for s in score.SECTIONS:
            if part == "vocal":
                c = sum(1 for e in v_events if s.start <= e[0] < s.start + s.dur)
            else:
                c = sum(1 for n in notes if n.part == part and s.start <= n.t < s.start + s.dur)
            counts[part].append(c)
    fig, ax = plt.subplots(figsize=(13, 5.0), dpi=140)
    fig.patch.set_facecolor("#F4EFE4")
    ax.set_facecolor("#F4EFE4")
    for i, s in enumerate(score.SECTIONS):
        ax.axvspan(s.start, s.start + s.dur, color="#D9D2C0" if i % 2 else "#E6DFCD", alpha=0.55, lw=0)
        ax.text(s.start + s.dur / 2, len(rows) + 0.12, s.title, ha="center", fontsize=9.5, color="#3A4845")
    for r, (label, key) in enumerate(rows):
        mx = max(counts[key]) or 1
        for i, s in enumerate(score.SECTIONS):
            c = counts[key][i]
            ratio = c / mx
            alpha = 0.10 + 0.75 * (ratio ** 0.6) if c else 0.0
            if c == 0:
                continue
            ax.add_patch(Rectangle((s.start, len(rows) - 1 - r - 0.34), s.dur, 0.68,
                                   facecolor="#2B5668", alpha=alpha, edgecolor="none"))
            if c >= 10:
                ax.text(s.start + s.dur / 2, len(rows) - 1 - r, str(c), ha="center", va="center",
                        fontsize=7.5, color="#F4EFE4" if alpha > 0.45 else "#2B5668")
    band = [0.15, 0.18, 0.16, 0.14, 0.12, 0.13]
    for i, s in enumerate(score.SECTIONS):
        ax.add_patch(Rectangle((s.start, -0.75), s.dur, 0.36, facecolor="#7E9C9E", alpha=0.5, edgecolor="none"))
        ax.text(s.start + s.dur / 2, -0.57, "环境声", ha="center", va="center", fontsize=7.5, color="#1B1F1E")
    ax.set_yticks([len(rows) - 0.64 - r for r in range(len(rows))])
    ax.set_yticklabels([r[0] for r in rows], fontsize=10)
    ax.set_xlim(0, score.TOTAL)
    ax.set_ylim(-0.9, len(rows) + 0.55)
    ax.set_xlabel("时间（秒）")
    ax.grid(axis="x", ls=":", color="#8C9A96", alpha=0.6)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.set_title("配器进入图：每格数字为该段音符数，颜色越深表示声部越活跃", fontsize=12.5, pad=14)
    plt.tight_layout()
    plt.savefig(path, facecolor="#F4EFE4")
    plt.close(fig)


def make_wave_chart(path: str, wav: str) -> None:
    setup_cn_font()
    x, sr = read_wav(wav)
    mono = x.mean(axis=1)
    step = max(1, len(mono) // 12000)
    t = np.arange(0, len(mono), step) / sr
    fig, ax = plt.subplots(figsize=(13, 3.6), dpi=140)
    fig.patch.set_facecolor("#F4EFE4")
    ax.set_facecolor("#F4EFE4")
    ax.plot(t, mono[::step], color="#2B5668", lw=0.35)
    for s in score.SECTIONS:
        ax.axvline(s.start, color="#AA342A", lw=0.8, ls="--", alpha=0.7)
        ax.text(s.start + 1, 0.86, s.title.split("·")[0], fontsize=8.5, color="#AA342A")
    ax.set_xlim(0, score.TOTAL)
    ax.set_ylim(-1, 1)
    ax.set_xlabel("时间（秒）")
    ax.set_yticks([-1, 0, 1])
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_title("母带波形与段落切分（48kHz / 24bit / 立体声）", fontsize=12, pad=10)
    plt.tight_layout()
    plt.savefig(path, facecolor="#F4EFE4")
    plt.close(fig)


def make_spectrum_chart(path: str, wav: str) -> None:
    setup_cn_font()
    x, sr = read_wav(wav)
    mono = x.mean(axis=1)
    fig, ax = plt.subplots(figsize=(13, 5.2), dpi=140)
    fig.patch.set_facecolor("#F4EFE4")
    ax.specgram(mono, NFFT=2048, Fs=sr, noverlap=1024, cmap="magma", vmin=-120, vmax=-20)
    ax.set_yscale("symlog", linthresh=200)
    ax.set_ylim(40, 16000)
    for s in score.SECTIONS:
        ax.axvline(s.start, color="#EDE6D6", lw=0.8, alpha=0.6)
        ax.text(s.start + 1, 12000, s.title.split("·")[0], color="#EDE6D6", fontsize=8.5)
    ax.set_xlabel("时间（秒）")
    ax.set_ylabel("频率（Hz，对数刻度）")
    ax.set_title("母带频谱瀑布图：旋律线、低频脉冲与高频空气感", fontsize=12, pad=10)
    plt.tight_layout()
    plt.savefig(path, facecolor="#F4EFE4")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--wav", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    import cover_art
    cover_art.make(os.path.join(args.out, "01_封面_1920x1080.png"))
    cover_art.make(os.path.join(args.out, "01b_封面_方版1080.png"), 1080, 1080)
    make_mood_chart(os.path.join(args.out, "02_情绪曲线与段落.png"), args.wav)
    make_structure_chart(os.path.join(args.out, "03_配器结构图.png"))
    make_wave_chart(os.path.join(args.out, "04_母带波形与段落.png"), args.wav)
    make_spectrum_chart(os.path.join(args.out, "05_频谱瀑布图.png"), args.wav)
    print("ok")


if __name__ == "__main__":
    main()
