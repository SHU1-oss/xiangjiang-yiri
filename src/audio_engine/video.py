# -*- coding: utf-8 -*-
"""《湘江一日》展演视频渲染：水墨背景 + 音频驱动可视化 + 段落字幕。

全部由 NumPy / PIL / FFmpeg 程序化生成，不使用任何 AI 图像或视频工具。
"""
from __future__ import annotations

import argparse
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import cover_art as ca
import score
import vocal_score

W, H = 1920, 1080
FPS = 25
SR = 48000
FFMPEG = os.environ.get(
    "FFMPEG_BIN",
    r"D:\ai自主进行的环境配置和应用程序安装\tools\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe",
)
FONT_TITLE = r"C:\Windows\Fonts\STXINGKA.TTF"
FONT_KAI = r"C:\Windows\Fonts\STKAITI.TTF"
FONT_HEI = r"C:\Windows\Fonts\msyh.ttc"
FONT_HEI_B = r"C:\Windows\Fonts\msyhbd.ttc"

INK = (22, 26, 25)
PAPER = (238, 232, 217)
CINNABAR = (170, 52, 42)

PALETTES = {
    "s1": dict(sky=((224, 220, 208), (200, 202, 196)), sun=(0.80, 0.36, 54, (196, 108, 74)),
               far=(150, 162, 164), mid=(84, 102, 106), near=(30, 40, 41),
               water=((58, 70, 70), (22, 28, 29)), stars=0.0),
    "s2": dict(sky=((232, 230, 216), (206, 212, 205)), sun=(0.72, 0.27, 50, (198, 120, 82)),
               far=(158, 172, 172), mid=(76, 98, 104), near=(26, 36, 38),
               water=((54, 66, 66), (21, 27, 28)), stars=0.0),
    "s3": dict(sky=((238, 236, 222), (214, 220, 210)), sun=(0.60, 0.16, 46, (206, 140, 88)),
               far=(164, 176, 174), mid=(74, 96, 100), near=(24, 34, 36),
               water=((56, 68, 66), (23, 29, 29)), stars=0.0),
    "s4": dict(sky=((240, 226, 198), (222, 202, 176)), sun=(0.50, 0.30, 58, (182, 76, 52)),
               far=(168, 156, 142), mid=(92, 88, 82), near=(30, 32, 31),
               water=((62, 58, 50), (24, 22, 20)), stars=0.0),
    "s5": dict(sky=((216, 204, 190), (178, 174, 168)), sun=(0.38, 0.40, 46, (176, 88, 62)),
               far=(150, 148, 142), mid=(84, 88, 88), near=(28, 32, 32),
               water=((48, 52, 52), (17, 21, 21)), stars=0.0),
    "s6": dict(sky=((44, 54, 60), (26, 34, 38)), sun=(0.78, 0.18, 40, (222, 220, 204)),
               far=(56, 68, 72), mid=(34, 44, 48), near=(14, 18, 19),
               water=((26, 34, 36), (9, 12, 13)), stars=1.0),
}


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch = w.getframerate(), w.getnchannels()
        raw = w.readframes(w.getnframes())
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16))
    ints = np.where(ints >= 2 ** 23, ints - 2 ** 24, ints)
    return ints.reshape(-1, ch).astype(np.float64) / (2 ** 23 - 1), sr


def background(sec_key: str) -> np.ndarray:
    p = PALETTES[sec_key]
    w, h = W + 60, H
    top, bot = p["sky"]
    yy = np.linspace(0, 1, h)[:, None, None]
    sky = np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy
    img = np.repeat(sky, w, axis=1)
    img += np.random.default_rng(3).normal(0, 2.0, (h, w, 1))
    img = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    sx, sy, sr, sc = p["sun"]
    sun = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    sd.ellipse([sx * W - sr * 1.5, sy * H - sr * 1.5, sx * W + sr * 1.5, sy * H + sr * 1.5], fill=sc + (28,))
    sd.ellipse([sx * W - sr, sy * H - sr, sx * W + sr, sy * H + sr], fill=sc + (225,))
    img = Image.alpha_composite(img, sun.filter(ImageFilter.GaussianBlur(4)))

    for base, amp, col, alpha, seed, blur, pts in [
        (0.640, 0.062, p["far"], 120, 31, 5, 9),
        (0.720, 0.060, p["mid"], 190, 32, 2, 8),
        (0.805, 0.046, p["near"], 242, 33, 0, 7),
    ]:
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        curve = ca.ridge(w, H * base, H * amp, seed, pts, 0.05)
        d.polygon([(x, float(curve[x])) for x in range(w)] + [(w, h), (0, h)], fill=col + (alpha,))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer)

    ar = np.asarray(img.convert("RGB")).astype(np.float32)
    wtop, wbot = p["water"]
    y0 = int(H * 0.835)
    tt = np.linspace(0, 1, h - y0)[:, None, None]
    grad = np.array(wtop, np.float32) * (1 - tt) + np.array(wbot, np.float32) * tt
    ar[y0:] = ar[y0:] * 0.15 + grad * 0.85
    # 水汽带
    band = np.linspace(0, 1, int(H * 0.075))[:, None, None]
    ys = int(y0 - H * 0.075)
    ar[ys:y0] = ar[ys:y0] * (1 - band * 0.55) + np.array([226, 226, 214], np.float32) * band * 0.55
    img = Image.fromarray(np.clip(ar, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    if p["stars"] > 0:
        sd = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(7)
        for _ in range(90):
            x, y = rng.uniform(0, w), rng.uniform(0, H * 0.55)
            r = rng.uniform(0.6, 1.8)
            a = int(rng.uniform(60, 190))
            sd.ellipse([x - r, y - r, x + r, y + r], fill=(232, 236, 228, a))
    return np.asarray(img.convert("RGB"))


def bands(wav, n_frames, n_bands=72):
    x, sr = read_wav(wav)
    mono = x.mean(axis=1)
    edges = np.geomspace(55, 13500, n_bands + 1)
    freqs = np.fft.rfftfreq(2048, 1 / sr)
    idx = [np.where((freqs >= edges[i]) & (freqs < edges[i + 1]))[0] for i in range(n_bands)]
    win = np.hanning(2048)
    out = np.zeros((n_frames, n_bands), np.float32)
    for i in range(n_frames):
        s = int(i / FPS * sr)
        seg = mono[s:s + 2048]
        if len(seg) < 2048:
            seg = np.pad(seg, (0, 2048 - len(seg)))
        spec = np.abs(np.fft.rfft(seg * win))
        for b in range(n_bands):
            if len(idx[b]):
                out[i, b] = spec[idx[b]].mean()
    ref = np.percentile(out, 88, axis=0) + 1e-6
    out = np.clip(out / ref, 0, 1) ** 0.8
    smooth = np.zeros_like(out)
    prev = np.zeros(n_bands, np.float32)
    for i in range(n_frames):
        prev = np.where(out[i] > prev, prev * 0.55 + out[i] * 0.45, prev * 0.88 + out[i] * 0.12)
        smooth[i] = prev
    return smooth, mono


def active_parts(notes, n_frames):
    flags = {}
    for part in ("flute", "zheng", "strings", "bass", "perc"):
        arr = np.zeros(n_frames, bool)
        for n in notes:
            if n.part == part:
                i0 = max(0, int(n.t * FPS))
                i1 = min(n_frames, int((n.t + n.dur) * FPS) + 1)
                arr[i0:i1] = True
        flags[part] = arr
    return flags


def vocal_flags(n_frames):
    """人声活动区间（用于右侧声部指示）。"""
    arr = np.zeros(n_frames, bool)
    for ev in vocal_score.events():
        i0 = max(0, int(ev[0] * FPS))
        i1 = min(n_frames, int((ev[0] + ev[1]) * FPS) + 1)
        arr[i0:i1] = True
    return arr


def lyric_lines() -> list[tuple[float, float, str]]:
    """按 8 字一句切分歌词，返回 (起始秒, 结束秒, 文本)。"""
    out = []
    for key in ("s2", "s3", "s4", "s5"):
        rows = [r for r in vocal_score.SECTIONS[key][0] if r[0] != "啊"]
        for i in range(0, len(rows), 8):
            blk = rows[i:i + 8]
            t0 = score.st(key, blk[0][3])
            t1 = score.st(key, blk[-1][3]) + score.sd(key, blk[-1][4])
            out.append((t0, t1, "".join(r[0] for r in blk)))
    return out


def text_img(text, font_path, size, color, pad=12):
    font = ImageFont.truetype(font_path, size)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    box = d.textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0] + pad * 2, box[3] - box[1] + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - box[0], pad - box[1]), text, font=font, fill=color)
    return img


def paste_fade(frame, timg, xy, alpha):
    if alpha <= 0.01:
        return
    mask = timg.split()[3]
    if alpha < 0.999:
        mask = mask.point(lambda v: int(v * alpha))
    frame.paste(timg, xy, mask)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=float, default=0)
    ap.add_argument("--crf", type=int, default=19)
    ap.add_argument("--with-vocal", action="store_true",
                    help="附带人声版（默认交付为纯器乐版，不画歌词字幕与声部指示）")
    args = ap.parse_args()
    notes, sections = score.build()
    # 以母带实际长度为准，保证末尾混响尾音也进入视频
    with wave.open(args.wav, "rb") as w:
        total = w.getnframes() / w.getframerate()
    dur = min(total, args.limit) if args.limit else total
    n_frames = int(dur * FPS)
    B, mono = bands(args.wav, int(total * FPS))
    live = active_parts(notes, int(total * FPS))
    if args.with_vocal:
        live["vocal"] = vocal_flags(int(total * FPS))
    bgs = {k: background(k) for k in PALETTES}
    lyrics = ([(a, b, text_img(s, FONT_KAI, 52, (250, 246, 235, 238)))
               for a, b, s in lyric_lines()] if args.with_vocal else [])
    sub_title = "歌曲 · 一部湘江的十二小时" if args.with_vocal else "配乐 · 一部湘江的十二小时"
    desc_mid = "女声与民乐" if args.with_vocal else "民族器乐"
    end_line = ("全部音色（含人声）由自研 Python 合成引擎生成 · 无第三方采样 · 无 AI 音频工具"
                if args.with_vocal else
                "全部音色由自研 Python 合成引擎生成 · 无第三方采样 · 无 AI 音频工具")

    proc = subprocess.Popen(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", args.wav, "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-shortest",
         "-movflags", "+faststart", args.out],
        stdin=subprocess.PIPE)
    assert proc.stdin

    f_title = ImageFont.truetype(FONT_TITLE, 150)
    f_sub = ImageFont.truetype(FONT_KAI, 44)
    f_desc = ImageFont.truetype(FONT_HEI, 30)
    f_sec = ImageFont.truetype(FONT_KAI, 46)
    f_sec2 = ImageFont.truetype(FONT_HEI, 24)
    f_time = ImageFont.truetype(FONT_HEI, 26)
    f_mono = ImageFont.truetype(FONT_HEI, 22)
    f_end1 = ImageFont.truetype(FONT_TITLE, 96)
    f_end2 = ImageFont.truetype(FONT_KAI, 34)
    f_end3 = ImageFont.truetype(FONT_HEI, 24)

    rng = np.random.default_rng(4)
    px = rng.uniform(0, W, 70)
    py = rng.uniform(H * 0.1, H * 0.9, 70)
    pv = rng.uniform(4, 14, 70)
    pa = rng.uniform(20, 70, 70)

    for i in range(n_frames):
        t = i / FPS
        si = 0
        for j, s in enumerate(sections):
            if t >= s.start:
                si = j
        s = sections[si]
        off = int(30 + 26 * np.sin(t * 0.035 + si))
        bg = bgs[s.key][:, off:off + W]
        frame = Image.fromarray(bg.copy(), "RGB")
        d = ImageDraw.Draw(frame, "RGBA")

        # 水波横线
        y0 = H * 0.838
        for k in range(26):
            yy = y0 + k * 5.5
            shift = int(40 * np.sin(t * 0.8 + k * 0.35))
            ln = 120 + (k % 6) * 70
            x0 = (k * 137 + shift) % (W + 200) - 150
            d.line([(x0, yy), (x0 + ln, yy)], fill=(228, 236, 230, max(6, 34 - k)), width=2)

        # 频谱：填充的山形轮廓 + 水面倒影
        b = B[min(i, len(B) - 1)]
        b = np.convolve(b, np.array([0.22, 0.56, 0.22]), mode="same")
        base_y = H - 30
        n = len(b)
        xs = [int(90 + k * (W - 180) / (n - 1)) for k in range(n)]
        hs = [int(8 + v * 92) for v in b]
        poly = [(xs[0], base_y)] + [(xs[k], base_y - hs[k]) for k in range(n)] + [(xs[-1], base_y)]
        d.polygon(poly, fill=(128, 178, 172, 60))
        refl = [(xs[k], base_y + hs[k] * 0.45) for k in range(n)][::-1]
        d.polygon([(xs[0], base_y)] + refl + [(xs[-1], base_y)], fill=(128, 178, 172, 22))
        d.line([(xs[k], base_y - hs[k]) for k in range(n)], fill=(236, 240, 228, 100), width=2, joint="curve")
        for k in range(0, n, 2):
            d.line([(xs[k], base_y), (xs[k], base_y - hs[k])], fill=(186, 208, 198, 30), width=1)

        # 波形丝带
        rms = float(np.sqrt(np.mean(mono[int(t * SR):int(t * SR) + 2048] ** 2)))
        pts = []
        for x in range(0, W + 1, 10):
            y = H * 0.872 + 5 * np.sin(x / 140 + t * 1.1) + (rms * 90) * np.sin(x / 37 - t * 2.1)
            pts.append((x, y))
        d.line(pts, fill=(234, 240, 232, 46), width=2, joint="curve")

        # 浮尘
        for k in range(len(px)):
            py[k] -= pv[k] / FPS
            if py[k] < H * 0.1:
                py[k] = H * 0.9
                px[k] = rng.uniform(0, W)
            d.ellipse([px[k], py[k], px[k] + 2.2, py[k] + 2.2], fill=(240, 244, 236, int(pa[k])))

        # 顶部信息
        d.text((70, 48), "湘江一日  ·  Xiangjiang in a Day", font=f_mono, fill=(52, 62, 58, 150))
        tc = f"{int(t // 60):02d}:{int(t % 60):02d} / {int(total // 60):02d}:{int(total % 60):02d}"
        d.text((W - 70 - d.textlength(tc, font=f_time), 48), tc, font=f_time, fill=(52, 62, 58, 170))

        # 段落字幕（左下）
        local = t - s.start
        fade = min(1.0, local / 1.2) * min(1.0, (s.dur - local) / 1.2)
        if t > 7.2:
            lc = (238, 240, 228) if s.key == "s6" else (34, 44, 42)
            lc2 = (206, 212, 202) if s.key == "s6" else (70, 82, 78)
            d.rectangle([70, 112, 77, 172], fill=CINNABAR + (int(220 * fade),))
            d.text((98, 108), s.title, font=f_sec, fill=lc + (int(242 * fade),))
            d.text((100, 166), s.mood, font=f_sec2, fill=lc2 + (int(200 * fade),))
            d.text((100, 200), f"{s.bpm} BPM  ·  {s.bars} 小节", font=f_sec2, fill=lc2 + (int(150 * fade),))

        # 右侧声部指示
        labels = [("笛", "flute"), ("筝", "zheng"), ("弦", "strings"), ("低", "bass"),
                  ("打", "perc")]
        if args.with_vocal:
            labels.append(("声", "vocal"))
        d.text((W - 132, 214), "声部", font=f_sec2, fill=(40, 50, 46, 150))
        for k, (cn, key) in enumerate(labels):
            on = live[key][min(i, len(live[key]) - 1)]
            a = 235 if on else 60
            y = 250 + k * 46
            d.ellipse([W - 120, y, W - 106, y + 14], fill=(CINNABAR if on else (120, 126, 120)) + (a,))
            d.text((W - 92, y - 10), cn, font=f_sec2, fill=(40, 50, 46, a))

        # 歌词字幕（下方居中，淡入淡出）
        for ls, le, timg in lyrics:
            if ls - 0.35 <= t <= le + 0.55:
                a = min(1.0, (t - (ls - 0.35)) / 0.35) * min(1.0, ((le + 0.55) - t) / 0.55)
                paste_fade(frame, timg, ((W - timg.width) // 2, int(H * 0.655)), a)

        # 进度条
        d.rectangle([0, H - 6, W, H], fill=(20, 26, 24, 90))
        d.rectangle([0, H - 6, int(W * t / total), H], fill=CINNABAR + (200,))
        for sec in sections:
            x = int(W * sec.start / total)
            d.line([(x, H - 10), (x, H)], fill=(240, 236, 222, 120), width=2)

        # 片头：宣纸底色上直接落墨，不加暗色蒙版
        if t < 6.8:
            a = 1.0 if t < 5.4 else max(0.0, (6.8 - t) / 1.4)
            d.text((122, H * 0.30), "湘江一日", font=f_title, fill=(26, 31, 30, int(246 * a)))
            d.text((130, H * 0.30 + 192), sub_title, font=f_sub,
                   fill=(44, 54, 51, int(232 * a)))
            d.text((134, H * 0.30 + 264),
                    f"AI 计算机音乐创作 ｜ {desc_mid} ｜ {int(total) // 60}′{int(total) % 60:02d}″", font=f_desc,
                   fill=(60, 72, 68, int(208 * a)))
            d.rectangle([134, H * 0.30 + 322, 134 + 220 * a, H * 0.30 + 328],
                        fill=CINNABAR + (int(230 * a),))

        # 片尾
        if t > total - 9:
            a = min(1.0, (t - (total - 9)) / 1.8)
            ov = Image.new("RGBA", (W, H), (14, 18, 17, int(170 * a)))
            frame = Image.alpha_composite(frame.convert("RGBA"), ov)
            d = ImageDraw.Draw(frame, "RGBA")
            d.text((150, H * 0.34), "湘江一日", font=f_end1, fill=(238, 232, 217, int(250 * a)))
            d.text((154, H * 0.34 + 130), "作曲 / 编曲 / 声音设计：何利书", font=f_end2,
                   fill=(220, 214, 200, int(230 * a)))
            d.text((154, H * 0.34 + 186), end_line,
                   font=f_end3, fill=(196, 192, 180, int(210 * a)))
            d.text((154, H * 0.34 + 226), "计算机学院 计科 2409 班 ｜ 2026", font=f_end3,
                   fill=(186, 182, 170, int(190 * a)))
            frame = frame.convert("RGB")

        proc.stdin.write(frame.tobytes())
        if i % 250 == 0:
            print(f"frame {i}/{n_frames}  {t:6.1f}s", flush=True)

    proc.stdin.close()
    proc.wait()
    print("done", proc.returncode)


if __name__ == "__main__":
    main()
