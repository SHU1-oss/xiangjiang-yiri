# -*- coding: utf-8 -*-
"""渲染《湘江一日》：分轨、母带、MP3、工程清单。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import wave
from collections import Counter, defaultdict

import numpy as np

import score
import synth
import vocal_score
from synth import SR

FFMPEG = os.environ.get(
    "FFMPEG_BIN",
    r"D:\ai自主进行的环境配置和应用程序安装\tools\node_modules\@ffmpeg-installer\win32-x64\ffmpeg.exe",
)

PARTS = {
    # part: (增益, 声像, 混响送出)
    "flute":   (0.95, -0.18, 0.42),
    "zheng":   (0.78,  0.26, 0.30),
    "strings": (0.52,  0.00, 0.40),
    "bass":    (0.72,  0.00, 0.06),
    "perc":    (0.60,  0.06, 0.24),
    "pad":     (0.46,  0.00, 0.50),
    "fx":      (0.26,  0.00, 0.40),
    "vocal":   (2.30,  0.00, 0.34),
}

PART_CN = {
    "flute": "竹笛", "zheng": "筝", "strings": "弦乐", "bass": "低音",
    "perc": "打击乐", "pad": "铺底", "fx": "环境声", "vocal": "人声",
}

# 交付总长：乐曲在 211.11s 收束，另留约 4 秒混响尾音，便于自然结束
FINAL_SEC = 215.0


def write_wav(path: str, x: np.ndarray, bits: int = 24) -> None:
    x = np.clip(x, -1.0, 1.0)
    if bits == 24:
        ints = np.round(x * (2 ** 23 - 1)).astype("<i4")
        payload = ints.reshape(-1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    elif bits == 16:
        ints = np.round(x * 32767).astype("<i2")
        payload = ints.tobytes()
    else:
        raise ValueError(bits)
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(bits // 8)
        w.setframerate(SR)
        w.writeframes(payload)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _vocal_chain(x: np.ndarray) -> np.ndarray:
    """人声处理链：高通 → 齿音控制 → 存在感微调 → 轻压缩。"""
    from scipy import signal as sg

    x = sg.sosfilt(synth._sos("highpass", 110), x, axis=0)
    # 去齿音（5.2—9 kHz 轻压）与低频气声。
    # 声道模型换成并联带通后，人声高频本身就足，齿音与气声都要收一点。
    x = x - 0.26 * sg.sosfilt(synth._sos("band", [5200, 9000]), x, axis=0)
    x = x - 0.30 * sg.sosfilt(synth._sos("lowpass", 95), x, axis=0)
    # 存在感：2.1—3.9 kHz 只做轻微补偿
    x = x + 0.16 * sg.sosfilt(synth._sos("band", [2100, 3900]), x, axis=0)
    # 极高频略收，避免气声过"沙"
    x = x - 0.22 * sg.sosfilt(synth._sos("highpass", 10500), x, axis=0)

    # 轻压缩（2.5:1，阈值 -20 dB，起音 10 ms、释放 150 ms）
    mono = np.abs(x).max(axis=1)
    a_att = np.exp(-1.0 / (0.010 * SR))
    a_rel = np.exp(-1.0 / (0.150 * SR))
    ea = sg.lfilter([1 - a_att], [1, -a_att], mono)
    er = sg.lfilter([1 - a_rel], [1, -a_rel], mono)
    env = np.maximum(ea, er)
    thr = 10 ** (-20 / 20)
    ratio = 2.5
    gain = np.ones_like(env)
    m = env > thr
    gain[m] = (thr + (env[m] - thr) / ratio) / env[m]
    gain = np.minimum(gain, 1.0)
    gain = sg.lfilter([0.05], [1, -0.95], gain)
    return x * gain[:, None]


def _note_audio(note: score.Note) -> np.ndarray:
    """按音色与奏法分派合成函数。"""
    if note.part == "perc":
        if note.art == "drum_big":
            return synth.drum_big(note.vel)
        if note.art == "drum_small":
            return synth.drum_small(note.vel)
        if note.art == "woodblock":
            return synth.woodblock(note.vel)
        if note.art == "shaker":
            return synth.shaker(note.vel)
        if note.art == "cymbal":
            return synth.cymbal(note.vel)
        if note.art == "cymbal_rev":
            return synth.cymbal(note.vel)[::-1].copy()
        if note.art == "gong":
            return synth.gong(note.vel, 96.0)
        if note.art == "gong_soft":
            return synth.gong(note.vel, 82.0)
        return synth.cymbal(note.vel)
    if note.art == "riser":
        return synth.riser(note.dur, seed=31)
    f = synth.midi_hz(note.midi)
    if note.part == "flute":
        return synth.flute(f, note.dur, note.vel)
    if note.part == "zheng":
        if note.art == "harmonic":
            return synth.zheng_harmonic(f, note.dur, note.vel)
        return synth.pluck(f, note.dur, note.vel)
    if note.part == "strings":
        return synth.strings(f, note.dur, note.vel)
    if note.part == "bass":
        return synth.bass(f, note.dur, note.vel)
    if note.part == "pad":
        return synth.pad(f, note.dur, note.vel)
    raise ValueError(note.part)


def render_stems(notes: list[score.Note],
                 with_vocal: bool = True) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    total = score.TOTAL + 5.0
    dry: dict[str, np.ndarray] = {p: np.zeros((int(total * SR), 2)) for p in PARTS}
    rng = np.random.default_rng(77)
    jitter = {"flute": 0.010, "zheng": 0.007, "strings": 0.014, "bass": 0.008,
              "pad": 0.02, "perc": 0.0, "fx": 0.0}
    for note in notes:
        if note.dur <= 0 or (note.part != "perc" and note.midi <= 0):
            continue
        sig = _note_audio(note)
        gain, pan, _ = PARTS[note.part]
        j = rng.normal(0, jitter.get(note.part, 0.008)) if jitter.get(note.part, 0) else 0.0
        v = note.vel
        if note.part in ("flute", "zheng", "strings"):
            v *= 1.0 + rng.normal(0, 0.035)
        theta = (pan + 1.0) * np.pi / 4.0
        stereo = np.stack([sig * np.cos(theta), sig * np.sin(theta)], axis=1)
        i0 = max(0, int((note.t + j) * SR))
        n = min(len(stereo), len(dry[note.part]) - i0)
        if n > 0:
            dry[note.part][i0:i0 + n] += stereo[:n] * gain * v

    # 环境声床：整曲连续，首尾淡入淡出
    bed = synth.water_bed(score.TOTAL + 3.0, seed=11)
    bed = np.concatenate([bed, np.zeros(int(2.0 * SR))])[:len(dry["fx"])]
    t = np.arange(len(bed)) / SR
    fade = np.clip(t / 6.0, 0, 1) * np.clip((score.TOTAL + 2.5 - t) / 3.5, 0, 1)
    dry["fx"][:, 0] += bed * fade * 0.38
    dry["fx"][:, 1] += np.roll(bed, 240) * fade * 0.38

    wind = synth.wind_bed(score.SECTIONS[0].dur + 2.0, seed=23)
    i0 = 0
    n = min(len(wind), len(dry["fx"]))
    dry["fx"][i0:i0 + n, 0] += wind[:n] * 0.26
    dry["fx"][i0:i0 + n, 1] += wind[:n] * 0.26
    s6 = score.SECTIONS[-1]
    wind2 = synth.wind_bed(s6.dur + 1.0, seed=24)
    i0 = int(s6.start * SR)
    n = min(len(wind2), len(dry["fx"]) - i0)
    dry["fx"][i0:i0 + n, 0] += wind2[:n] * 0.20
    dry["fx"][i0:i0 + n, 1] += wind2[:n] * 0.20

    # 段落动态自动化：在段落交界处 1.5 秒平滑过渡
    gains = {"s1": 0.94, "s2": 1.0, "s3": 1.12, "s4": 1.06, "s5": 0.94, "s6": 0.92}
    auto = np.ones(len(dry["flute"]))
    for s in score.SECTIONS:
        g = gains[s.key]
        i0 = int(s.start * SR)
        ramp = int(1.5 * SR)
        i1 = min(len(auto), i0 + int(s.dur * SR))
        auto[i0:i1] = g
        a0 = max(0, i0 - ramp)
        auto[a0:i0] = np.linspace(auto[a0] if a0 else g, g, i0 - a0)
    for part in dry:
        dry[part] *= auto[:, None]

    if with_vocal:
        # 人声轨：渲染 → 处理 → 叠入总线；竹笛与筝按人声活动度让位。
        # 竹笛与人声音域完全重叠（A4—E6 对 A4—A5），是最大的掩蔽源，
        # 所以让位必须做足：人声活动度按 90 分位归一（唱到常规音量即让位到位）。
        from scipy import signal as sg

        vox = vocal_score.render()
        n = len(dry["vocal"])
        if len(vox) < n:
            vox = np.pad(vox, ((0, n - len(vox)), (0, 0)))
        vox = _vocal_chain(vox[:n])
        dyn = np.ones(n)
        for s in score.SECTIONS:
            dyn[int(s.start * SR):min(n, int((s.start + s.dur) * SR))] = \
                {"s2": 1.00, "s3": 1.00, "s4": 1.26, "s5": 0.92, "s6": 0.78}.get(s.key, 1.0)
        a_dyn = np.exp(-1.0 / (0.5 * SR))
        dyn = sg.lfilter([1 - a_dyn], [1, -a_dyn], dyn)
        dry["vocal"] += vox * PARTS["vocal"][0] * dyn[:, None]
        act = np.abs(vox).mean(axis=1)
        a_sm = np.exp(-1.0 / (0.15 * SR))
        act = sg.lfilter([1 - a_sm], [1, -a_sm], act)
        ref = np.percentile(act[act > 1e-5], 90) if (act > 1e-5).any() else 1.0
        act = np.clip(act / (1.15 * ref + 1e-9), 0.0, 1.0)
        dry["flute"] *= (1.0 - 0.55 * act)[:, None]
        dry["zheng"] *= (1.0 - 0.30 * act)[:, None]
    # 纯器乐版（with_vocal=False）：不叠入人声，也不做让位，
    # 竹笛与筝恢复完整电平，由竹笛与筝承担主旋律。

    ir = synth.make_ir()
    wet: dict[str, np.ndarray] = {}
    for part, buf in dry.items():
        send = PARTS[part][2]
        wet[part] = buf + synth.add_reverb(buf, ir, send=send)
    return wet, dry


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="输出根目录（作品包）")
    ap.add_argument("--with-vocal", action="store_true",
                    help="附带人声版（默认交付为纯器乐版，不渲染人声）")
    args = ap.parse_args()
    root = args.out

    notes, sections = score.build()
    print(f"音符总数 {len(notes)}，总时长 {score.TOTAL:.2f}s")
    wet, dry = render_stems(notes, with_vocal=args.with_vocal)

    bus = sum(wet.values())[: int(FINAL_SEC * SR)]
    final = synth.master(bus)[: int(FINAL_SEC * SR)]
    # 首尾淡入淡出：起点 30ms 淡入，最后 2 秒余弦淡出，确保首尾采样归零
    n_in = int(0.03 * SR)
    final[:n_in] *= np.linspace(0.0, 1.0, n_in)[:, None]
    n_out = int(2.0 * SR)
    final[-n_out:] *= (0.5 + 0.5 * np.cos(np.linspace(0.0, np.pi, n_out)))[:, None]

    audio_dir = os.path.join(root, "01_音频成品")
    stems_wet = os.path.join(root, "02_工程文件", "stems_wet")
    stems_dry = os.path.join(root, "02_工程文件", "stems_dry")
    for d in (audio_dir, stems_wet, stems_dry):
        os.makedirs(d, exist_ok=True)

    master_wav = os.path.join(audio_dir, "湘江一日_母带_48k24bit.wav")
    write_wav(master_wav, final, 24)
    mp3 = os.path.join(audio_dir, "湘江一日_母带_320kbps.mp3")
    subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", master_wav,
                    "-codec:a", "libmp3lame", "-b:a", "320k", mp3], check=True)

    for part, buf in wet.items():
        if part == "vocal" and not args.with_vocal:
            continue  # 纯器乐版不输出人声分轨
        write_wav(os.path.join(stems_wet, f"{part}_{PART_CN[part]}_wet.wav"), buf[: len(final)], 24)
    for part, buf in dry.items():
        if part == "vocal" and not args.with_vocal:
            continue
        write_wav(os.path.join(stems_dry, f"{part}_{PART_CN[part]}_dry.wav"), buf[: len(final)], 24)

    # 总线校验：分轨求和与母带前总线的差异
    pre = bus[: len(final)]
    diff = np.max(np.abs(np.sum([wet[p][: len(final)] for p in wet], axis=0) - pre))

    peak_db = 20 * np.log10(np.max(np.abs(final)) + 1e-12)
    rms_db = 20 * np.log10(np.sqrt(np.mean(final ** 2)) + 1e-12)
    info = {
        "title": "湘江一日",
        "duration_sec": round(len(final) / SR, 3),
        "sample_rate": SR,
        "bit_depth": 24,
        "channels": 2,
        "peak_dbfs": round(float(peak_db), 2),
        "rms_dbfs": round(float(rms_db), 2),
        "lufs": round(float(synth.lufs(final)), 1),
        "notes": len(notes),
        "notes_by_part": dict(Counter(n.part for n in notes)),
        "sections": [
            {"key": s.key, "title": s.title, "bpm": s.bpm, "bars": s.bars,
             "start": round(s.start, 2), "dur": round(s.dur, 2), "mood": s.mood}
            for s in sections
        ],
        "stem_sum_diff": float(diff),
        "files": {
            "master_wav": {"sha256": sha256(master_wav), "bytes": os.path.getsize(master_wav)},
            "master_mp3": {"sha256": sha256(mp3), "bytes": os.path.getsize(mp3)},
        },
    }
    with open(os.path.join(root, "02_工程文件", "工程清单.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: info[k] for k in ("duration_sec", "peak_dbfs", "rms_dbfs", "stem_sum_diff")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
