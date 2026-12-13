# -*- coding: utf-8 -*-
"""《湘江一日》人声合成器：共振峰（formant）模型，全部自研。

不使用任何 AI 歌声模型或真人采样，音色为原创的"清亮偏冷、气声偏多"女声。

信号链
    声门源（锯齿相位 + 一阶低通 + jitter）
      → 声道（5 个二阶谐振器级联，按韵母取 F1—F5）
      → 气声（带限噪声，按音节比例混入）
      → 包络（声母段 + 韵母段 + 韵尾）

演唱处理
    - 字头上滑（scoop）约 30—50 音分；
    - 颤音 4.9 Hz，延迟 0.22 s 起振，深度 10—26 音分；
    - 长音尾部轻微下滑，模拟气息收束。
"""
from __future__ import annotations

import numpy as np
from scipy import signal

from synth import SR

# ---------------------------------------------------------------- 韵母表

# 女声共振峰（Hz）：F1、F2、F3、F4 与带宽（Hz）
VOWELS: dict[str, tuple[float, float, float, float, tuple[float, float, float, float]]] = {
    "a": (850.0, 1220.0, 2810.0, 3500.0, (80.0, 90.0, 120.0, 140.0)),
    "o": (500.0, 900.0, 2650.0, 3400.0, (75.0, 85.0, 120.0, 140.0)),
    "e": (610.0, 1900.0, 2800.0, 3600.0, (70.0, 100.0, 120.0, 140.0)),
    "i": (310.0, 2790.0, 3310.0, 3700.0, (60.0, 90.0, 130.0, 140.0)),
    "u": (370.0, 950.0, 2670.0, 3400.0, (65.0, 85.0, 120.0, 140.0)),
    "v": (300.0, 2200.0, 2950.0, 3600.0, (60.0, 95.0, 125.0, 140.0)),
    "r": (490.0, 1350.0, 1690.0, 3300.0, (70.0, 95.0, 130.0, 140.0)),
    "n": (280.0, 1100.0, 2400.0, 3300.0, (90.0, 110.0, 130.0, 140.0)),
    "m": (260.0, 1000.0, 2300.0, 3200.0, (90.0, 110.0, 130.0, 140.0)),
}

# 韵母 → [(单元音, 时长占比)]
FINALS: dict[str, list[tuple[str, float]]] = {
    "a": [("a", 1.0)], "o": [("o", 1.0)], "e": [("e", 1.0)],
    "i": [("i", 1.0)], "u": [("u", 1.0)], "v": [("v", 1.0)], "er": [("r", 1.0)],
    "ai": [("a", 0.62), ("i", 0.38)], "ei": [("e", 0.62), ("i", 0.38)],
    "ao": [("a", 0.62), ("u", 0.38)], "ou": [("o", 0.6), ("u", 0.4)],
    "an": [("a", 0.72), ("n", 0.28)], "en": [("e", 0.72), ("n", 0.28)],
    "ang": [("a", 0.72), ("n", 0.28)], "eng": [("e", 0.72), ("n", 0.28)],
    "ong": [("o", 0.72), ("n", 0.28)], "in": [("i", 0.75), ("n", 0.25)],
    "ing": [("i", 0.75), ("n", 0.25)], "un": [("u", 0.72), ("n", 0.28)],
    "ia": [("i", 0.32), ("a", 0.68)], "ie": [("i", 0.3), ("e", 0.7)],
    "iao": [("i", 0.25), ("a", 0.45), ("u", 0.3)],
    "iu": [("i", 0.35), ("o", 0.25), ("u", 0.4)],
    "ua": [("u", 0.3), ("a", 0.7)], "uo": [("u", 0.3), ("o", 0.7)],
    "ui": [("u", 0.35), ("e", 0.25), ("i", 0.4)],
    "uan": [("u", 0.28), ("a", 0.48), ("n", 0.24)],
    "ian": [("i", 0.28), ("e", 0.45), ("n", 0.27)],
    "iang": [("i", 0.26), ("a", 0.48), ("n", 0.26)],
    "iong": [("v", 0.3), ("o", 0.44), ("n", 0.26)],
    "ue": [("v", 0.32), ("e", 0.68)],
    "van": [("v", 0.3), ("a", 0.45), ("n", 0.25)],
    "uang": [("u", 0.28), ("a", 0.46), ("n", 0.26)],
    "m": [("m", 1.0)],
}

# 声母 → (类型, 中心频率)
ONSETS = {
    "b": ("stop", 700.0), "p": ("stop", 900.0), "d": ("stop", 3200.0),
    "t": ("stop", 4000.0), "g": ("stop", 1900.0), "k": ("stop", 2600.0),
    "m": ("nasal", 0.0), "n": ("nasal", 0.0), "l": ("liquid", 0.0),
    "r": ("liquid", 0.0), "f": ("fric", 4800.0), "h": ("fric", 2000.0),
    "s": ("fric", 6200.0), "sh": ("fric", 4200.0), "x": ("fric", 5200.0),
    "z": ("affric", 5200.0), "c": ("affric", 6000.0), "zh": ("affric", 3600.0),
    "ch": ("affric", 4200.0), "j": ("affric", 4800.0), "q": ("affric", 5400.0),
}

SEED = 20261213


# ---------------------------------------------------------------- 基础构件

def _butter(kind, freq, order=2):
    nyq = SR / 2.0
    if isinstance(freq, (list, tuple)):
        wn = [f / nyq for f in freq]
        return signal.butter(order, wn, btype=kind, output="sos")
    return signal.butter(order, freq / nyq, btype=kind, output="sos")


def _noise(n: int, lo: float, hi: float, rng: np.random.Generator) -> np.ndarray:
    x = rng.normal(0.0, 1.0, n)
    x = signal.sosfilt(_butter("band", [lo, min(hi, SR / 2 - 500.0)]), x)
    return x / (np.max(np.abs(x)) + 1e-9)


def _formant(x: np.ndarray, key: str, f0: float = 0.0) -> np.ndarray:
    """5 个二阶谐振器级联，模拟声道共鸣。

    高音区（f0 > 340 Hz）把 F1 向 520 Hz 靠拢：这是真实女声在高音区
    元音中性化的现象，也能避免 F1 落在基频以下而"听不见"。
    """
    f1, f2, f3, f4, (b1, b2, b3, b4) = VOWELS[key]
    if f0 > 340.0:
        k = min(0.5, (f0 - 340.0) / 800.0)
        f1 = f1 + (520.0 - f1) * k
        b1 = b1 + 40.0 * k
    out = x
    stages = ((f1, b1, 1.0), (f2, b2, 1.55), (f3, b3, 1.45), (f4, b4, 1.05))
    for f, bw, gain in stages:
        r = np.exp(-np.pi * bw / SR)
        th = 2.0 * np.pi * f / SR
        a1 = -2.0 * r * np.cos(th)
        a2 = r * r
        out = signal.lfilter([gain * (1.0 - a1 - a2)], [1.0, a1, a2], out)
    return out


def _f0_curve(n: int, f0: float, vib_depth: float, vib_delay: float,
              scoop: float, tail_dip: float) -> np.ndarray:
    t = np.arange(n) / SR
    cents = np.zeros(n)
    if scoop > 0:
        k = min(n, int(0.075 * SR))
        cents[:k] += -scoop * (1.0 - np.linspace(0.0, 1.0, k)) ** 1.5
    ramp = np.clip((t - vib_delay) / 0.35, 0.0, 1.0)
    cents += vib_depth * ramp * np.sin(2.0 * np.pi * 4.9 * t + 0.7)
    if tail_dip > 0:
        k = min(n, int(0.16 * SR))
        cents[-k:] += -tail_dip * np.linspace(0.0, 1.0, k) ** 2
    return f0 * 2.0 ** (cents / 1200.0)


def _formant_tv(x: np.ndarray, f_traj: list[np.ndarray],
                bw_traj: list[np.ndarray], block: int = 60) -> np.ndarray:
    """时变共振峰滤波：每 block 个采样（5 ms）更新一次系数，滤波器状态延续。

    相比"分段滤波再拼接"，没有起点瞬态，也没有重叠区相位抵消。
    """
    n = len(x)
    gains = (1.0, 1.55, 1.45, 1.05)
    out = np.zeros(n)
    zi = [np.zeros(2) for _ in range(4)]
    for i in range(0, n, block):
        seg = x[i:i + block]
        y = seg
        for j in range(4):
            f = float(f_traj[j][i])
            bw = float(bw_traj[j][i])
            r = np.exp(-np.pi * bw / SR)
            th = 2.0 * np.pi * f / SR
            a1 = -2.0 * r * np.cos(th)
            a2 = r * r
            b = gains[j] * (1.0 - a1 - a2)
            y, zi[j] = signal.lfilter([b], [1.0, a1, a2], y, zi=zi[j])
        out[i:i + block] = y
    return out


def _glottal(n: int, f0_curve: np.ndarray, rng: np.random.Generator,
             breath: float) -> tuple[np.ndarray, np.ndarray]:
    """声门源：脉冲串经两级单极点低通（约 −12 dB/oct），贴近真实声门谱。

    同时返回气声噪声（部分经声道、部分直达高频）。
    """
    phase = np.cumsum(f0_curve) / SR
    jit = rng.normal(0.0, 1.0, n)
    jit = signal.sosfilt(_butter("lowpass", 45.0), jit)
    jit = jit / (np.max(np.abs(jit)) + 1e-9)
    phase = phase + 0.0011 * jit

    # 每个周期边界放一个脉冲（分数位置分配到相邻采样，减少相位噪声）
    idx = np.nonzero(np.diff(np.floor(phase)) > 0)[0] + 1
    impulses = np.zeros(n)
    if len(idx):
        amp = 1.0 + rng.normal(0.0, 0.05, len(idx))
        frac = phase[idx] - np.floor(phase[idx])
        np.add.at(impulses, idx, amp * (1.0 - frac))
        np.add.at(impulses, np.minimum(idx + 1, n - 1), amp * frac)
    voiced = signal.lfilter([1.0], [1.0, -0.945], impulses)
    voiced = signal.lfilter([1.0], [1.0, -0.945], voiced)
    voiced = signal.sosfilt(_butter("highpass", 70.0), voiced)
    voiced = signal.sosfilt(_butter("lowpass", 7500.0), voiced)
    voiced = voiced / (np.max(np.abs(voiced)) + 1e-9)

    air_low = _noise(n, 1100.0, 7000.0, rng) * breath
    air_high = _noise(n, 4500.0, 13000.0, rng) * breath * 0.5
    return voiced, air_low + air_high


def _env(n: int, a_ms: float, r_ms: float, hold: float = 1.0) -> np.ndarray:
    env = np.full(n, hold)
    an = min(n, int(a_ms * SR / 1000.0))
    if an > 0:
        env[:an] *= np.sin(np.linspace(0.0, np.pi / 2, an)) ** 0.9
    rn = min(n, int(r_ms * SR / 1000.0))
    if rn > 0:
        env[-rn:] *= 0.5 + 0.5 * np.cos(np.linspace(0.0, np.pi, rn))
    return env


def _onset_sig(kind: str, center: float, dur: float, rng: np.random.Generator,
               pitch_hz: float) -> np.ndarray:
    """声母段波形。"""
    n = max(8, int(dur * SR))
    if kind == "stop":
        sig = np.zeros(n)
        burst = max(4, min(n, int(0.010 * SR)))
        noise = _noise(burst, max(400.0, center * 0.5), min(center * 2.2, 11000.0), rng)
        sig[-burst:] = noise * np.linspace(0.0, 1.0, burst) ** 0.35
        sig[-burst:] *= np.exp(-np.linspace(0.0, 2.6, burst))
        return sig
    if kind == "affric":
        sig = np.zeros(n)
        b = max(4, int(min(n, 0.008 * SR)))
        sig[:b] = _noise(b, max(500.0, center * 0.6), min(center * 2.0, 11000.0), rng) * 0.9
        f = n - b
        if f > 0:
            sig[b:] = _noise(f, max(600.0, center * 0.55), min(center * 1.9, 11000.0), rng)
            sig[b:] *= _env(f, 2.0, 14.0, 0.75)
        return sig
    if kind == "fric":
        sig = _noise(n, max(500.0, center * 0.45), min(center * 1.8, 11000.0), rng)
        return sig * _env(n, 8.0, 18.0, 0.9)
    if kind in ("nasal", "liquid"):
        f0c = np.full(n, pitch_hz)
        v, _ = _glottal(n, f0c, rng, 0.03)
        key = "m" if kind == "nasal" else "r"
        out = _formant(v, key)
        return out * _env(n, 12.0, 16.0, 0.55) / (np.max(np.abs(out)) + 1e-9)
    return np.zeros(0)


def synth_syllable(dur: float, midi: int, onset: str, final: str,
                   vel: float = 1.0, seed: int = 0,
                   vib_depth: float = 18.0, breath: float = 0.26,
                   scoop: float = 38.0, tail_dip: float = 0.0) -> np.ndarray:
    """合成一个音节，返回单声道波形（含 0.22 s 余韵）。"""
    rng = np.random.default_rng(SEED + seed)
    f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)

    units = FINALS.get(final, FINALS["a"])
    o_kind, o_center = ONSETS.get(onset, ("", 0.0)) if onset else ("", 0.0)

    o_dur = {"stop": 0.040, "fric": 0.070, "affric": 0.085,
             "nasal": 0.060, "liquid": 0.058}.get(o_kind, 0.0)
    o_dur = min(o_dur, dur * 0.35)

    # 韵母比谱面多唱 0.18 s：与下一字自然重叠，避免"字字断开"
    v_dur = max(0.06, dur - o_dur + 0.18)
    n_v = int(v_dur * SR)
    n_o = int(o_dur * SR)
    total = n_o + n_v

    f0_curve = _f0_curve(n_v, f0, vib_depth, 0.22, scoop, tail_dip)
    voiced, air = _glottal(n_v, f0_curve, rng, breath)

    seg = np.zeros(n_v)
    bounds: list[tuple[int, int, str]] = []
    acc = 0.0
    for i, (unit, ratio) in enumerate(units):
        s = int(acc * n_v)
        acc += ratio
        e = n_v if i == len(units) - 1 else int(acc * n_v)
        bounds.append((s, e, unit))
    # 共振峰轨迹：单元内恒定，边界 ±30 ms 线性过渡
    def _key(u: str) -> str:
        return "n" if u in ("n", "m") else u

    unit_vals = []
    for _, _, u in bounds:
        v = list(VOWELS[_key(u)])
        bands = list(v[4])
        if f0 > 340.0:
            k = min(0.5, (f0 - 340.0) / 800.0)
            v[0] = v[0] + (520.0 - v[0]) * k
            bands[0] = bands[0] + 40.0 * k
        unit_vals.append((v[0], v[1], v[2], v[3], tuple(bands)))
    f_traj = [np.full(n_v, unit_vals[0][k]) for k in range(4)]
    bw_traj = [np.full(n_v, unit_vals[0][4][k]) for k in range(4)]
    w = max(24, int(0.060 * SR))
    for i in range(1, len(bounds)):
        b = bounds[i][0]
        a0, a1 = max(0, b - w), min(n_v, b + w)
        t = np.linspace(0.0, 1.0, max(1, a1 - a0))
        prev, cur = unit_vals[i - 1], unit_vals[i]
        for k in range(4):
            f_traj[k][a0:a1] = prev[k] * (1.0 - t) + cur[k] * t
            bw_traj[k][a0:a1] = prev[4][k] * (1.0 - t) + cur[4][k] * t
    seg = _formant_tv(voiced, f_traj, bw_traj)
    # 共振峰轨迹变化时谐振器会出现极窄的瞬态尖峰，用软限幅压掉
    rms_seg = np.sqrt(np.mean(seg ** 2)) + 1e-9
    seg = np.tanh(seg / (2.2 * rms_seg)) * (2.2 * rms_seg)
    seg = seg / (np.sqrt(np.mean(seg ** 2)) + 1e-9) * 0.06
    main = units[-1][0]
    key_main = "n" if main in ("n", "m") else main
    air = 0.72 * _formant(air, key_main, f0) + 0.28 * air
    air = air / (np.sqrt(np.mean(air ** 2)) + 1e-9) * 0.06

    env = _env(n_v, 32.0, min(260.0, max(140.0, dur * 320.0)), 1.0)
    if units[-1][0] in ("n", "m"):
        k = int(min(n_v, 0.14 * SR))
        env[-k:] *= np.linspace(1.0, 0.55, k)

    vbody = (seg + air * 0.22) * env
    rms = np.sqrt(np.mean(vbody ** 2)) + 1e-9
    vbody = vbody * (0.085 / rms) * vel

    body = np.zeros(n_o + n_v)
    body[n_o:] = vbody
    if n_o > 0 and o_kind:
        osig = _onset_sig(o_kind, o_center, o_dur, rng, f0)
        n_oo = min(n_o, len(osig))
        gain = 0.30 if o_kind in ("stop", "affric") else 0.22
        body[:n_oo] += osig[:n_oo] * gain

    out = body
    n_in = min(len(out), int(0.004 * SR))
    out[:n_in] *= np.linspace(0.0, 1.0, n_in) ** 2
    pk = np.max(np.abs(out)) + 1e-9
    if pk > 0.55:
        out *= 0.55 / pk
    return out
