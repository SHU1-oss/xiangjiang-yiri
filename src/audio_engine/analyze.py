# -*- coding: utf-8 -*-
"""母带体检：分段落电平、频谱重心、波形与频谱图导出。"""
from __future__ import annotations

import argparse
import json
import os
import wave

import numpy as np

import score


def read_wav24(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        assert w.getsampwidth() == 3
        raw = w.readframes(w.getnframes())
        ch = w.getnchannels()
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
    ints = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int32) << 16))
    ints = np.where(ints >= 2 ** 23, ints - 2 ** 24, ints)
    return ints.reshape(-1, ch).astype(np.float64) / (2 ** 23 - 1)


def db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-12))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wav", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    x = read_wav24(args.wav)
    sr = 48000
    mono = x.mean(axis=1)
    secs = score.SECTIONS
    rows = []
    for s in secs:
        seg = mono[int(s.start * sr):int((s.start + s.dur) * sr)]
        if len(seg) == 0:
            continue
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1 / sr)
        centroid = float((spec * freqs).sum() / (spec.sum() + 1e-9))
        rows.append({"section": s.title, "start": round(s.start, 1), "dur": round(s.dur, 1),
                     "rms_dbfs": round(db(np.sqrt(np.mean(seg ** 2))), 2),
                     "peak_dbfs": round(db(np.max(np.abs(seg))), 2),
                     "centroid_hz": round(centroid, 1)})
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    # 频段能量
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono))))
    freqs = np.fft.rfftfreq(len(mono), 1 / sr)
    bands = [(20, 120), (120, 500), (500, 2000), (2000, 6000), (6000, 16000)]
    tot = np.sum(spec ** 2) + 1e-9
    print("频段能量占比：")
    for lo, hi in bands:
        m = (freqs >= lo) & (freqs < hi)
        print(f"  {lo:>5}-{hi:<5} Hz  {100 * np.sum(spec[m] ** 2) / tot:5.1f}%")
    # 静音检测
    win = int(0.5 * sr)
    cs = np.cumsum(mono ** 2)
    n_win = len(cs) // win
    sums = cs[win - 1:n_win * win:win].copy()
    sums[1:] -= cs[: (n_win - 1) * win:win]
    rms = np.sqrt(sums / win)
    silent = np.where(20 * np.log10(rms + 1e-12) < -60)[0]
    print("低于 -60dBFS 的 0.5s 窗口数：", len(silent))
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "母带体检.json"), "w", encoding="utf-8") as f:
        json.dump({"sections": rows, "bands_pct": [
            {"range": f"{lo}-{hi}Hz",
             "pct": round(float(100 * np.sum(spec[(freqs >= lo) & (freqs < hi)] ** 2) / tot), 2)}
            for lo, hi in bands]}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
