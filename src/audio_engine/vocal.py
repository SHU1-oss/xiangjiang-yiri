# -*- coding: utf-8 -*-
"""《湘江一日》人声合成器：共振峰（formant）模型，全部自研。

不使用任何 AI 歌声模型或真人采样，音色为原创的"清亮偏冷、气声偏多"女声。

信号链
    声门源（脉冲串 + 单极点低通 + jitter）
      → 声道（5 个二阶带通并联，按韵母取 F1—F5）
      → 气声（带限噪声，经同一声道整形，并受声门周期调制）
      → 包络（声母段 + 韵母段 + 韵尾）

为什么用并联而不是级联
    级联谐振器的裙边是 -12 dB/oct，四个相乘就是 -48 dB/oct，4 kHz 以上会被压掉
    40—60 dB，实际听感是"一根正弦加一点泛音"。并联带通的裙边只有 -6 dB/oct，
    相邻共振峰之间用交替符号相加，高频不会塌掉，谐波分布更接近真实人声。

演唱处理
    - 字头上滑（scoop）约 30—50 音分；
    - 颤音 4.9 Hz，延迟 0.22 s 起振，深度 10—26 音分；
    - 高音区 F1 向基频靠拢（共振峰调谐），与真实女高音的元音中性化一致；
    - 长音尾部轻微下滑，模拟气息收束。
"""
from __future__ import annotations

import numpy as np
from scipy import signal

from synth import SR

# ---------------------------------------------------------------- 韵母表

# 女声共振峰（Hz）：F1—F5 与带宽（Hz）
VOWELS: dict[str, tuple[float, float, float, float, float, tuple[float, float, float, float, float]]] = {
    "a": (850.0, 1220.0, 2810.0, 3500.0, 4500.0, (190.0, 170.0, 250.0, 330.0, 420.0)),
    "o": (500.0, 900.0, 2650.0, 3400.0, 4500.0, (140.0, 170.0, 240.0, 320.0, 420.0)),
    "e": (610.0, 1900.0, 2800.0, 3600.0, 4500.0, (140.0, 180.0, 250.0, 330.0, 420.0)),
    "i": (310.0, 2790.0, 3310.0, 3700.0, 4500.0, (120.0, 190.0, 260.0, 340.0, 420.0)),
    "u": (370.0, 950.0, 2670.0, 3400.0, 4500.0, (120.0, 160.0, 240.0, 320.0, 420.0)),
    "v": (300.0, 2200.0, 2950.0, 3600.0, 4500.0, (120.0, 180.0, 250.0, 330.0, 420.0)),
    "r": (490.0, 1350.0, 1690.0, 3300.0, 4500.0, (130.0, 170.0, 220.0, 320.0, 420.0)),
    "n": (280.0, 1100.0, 2400.0, 3300.0, 4500.0, (120.0, 160.0, 230.0, 320.0, 420.0)),
    "m": (260.0, 1000.0, 2300.0, 3200.0, 4500.0, (120.0, 160.0, 230.0, 320.0, 420.0)),
}

N_FORMANT = 5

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

# ---------------------------------------------------------------- 可调参数
# 这些量直接决定"清晰度 vs 气声"的平衡，按声学指标扫描后定值。
SRC_POLE_A = 0.970        # 声门源单极点（越大越暗；0.970 ≈ 233 Hz 拐点）
SRC_POLE_B = 0.0          # 第二级单极点；取 0 表示只用一级，源谱约 -6 dB/oct
SRC_LOWPASS = 11000.0     # 声源低通截止（Hz）
FORMANT_GAINS = (1.00, 1.00, 0.82, 0.66, 0.52)   # F1—F5 并联支路增益
FORMANT_SIGNS = (1.0, -1.0, 1.0, -1.0, 1.0)      # 交替符号：相邻共振峰之间相加
AIR_MIX = 0.075           # 气声相对谐波的能量配比
ONSET_GAINS = {"stop": 0.46, "affric": 0.36, "fric": 0.28}   # 声母段电平
F1_TUNE_START = 500.0     # 基频高于此值后，F1 开始向基频靠拢
F1_TUNE_DIV = 400.0       # 靠拢速度
F1_TUNE_MAX = 0.85        # 靠拢上限
F1_TUNE_RATIO = 0.92      # F1 调谐目标 = F1_TUNE_RATIO × 基频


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


def _bp_coef(f: float, bw: float) -> tuple[float, float, float, float]:
    """峰值增益归一的二阶带通系数：(b0, a1, a2, 幅度归一系数)。

    传递函数 H(z) = amp·(1 - z⁻²) / (1 + a1·z⁻¹ + a2·z⁻²)，在 f 处幅度为 1。
    """
    r = np.exp(-np.pi * bw / SR)
    th = 2.0 * np.pi * f / SR
    a1 = -2.0 * r * np.cos(th)
    a2 = r * r
    amp = (1.0 - r) * np.sqrt(max(1.0 - 2.0 * r * np.cos(2.0 * th) + r * r, 1e-12)) \
        / (2.0 * np.sin(th) + 1e-12)
    return amp, a1, a2, r


def _tune_f1(f1: float, b1: float, f0: float) -> tuple[float, float]:
    """高音区共振峰调谐：F1 向基频靠拢，并相应加宽带宽。"""
    if f0 <= F1_TUNE_START:
        return f1, b1
    k = min(F1_TUNE_MAX, (f0 - F1_TUNE_START) / F1_TUNE_DIV)
    target = max(f1, F1_TUNE_RATIO * f0)
    return f1 + (target - f1) * k, b1 + 60.0 * k


def _formant(x: np.ndarray, key: str, f0: float = 0.0) -> np.ndarray:
    """静态并联带通组：5 个共振峰按交替符号相加。"""
    f1, f2, f3, f4, f5, bws = VOWELS[key]
    f1, b1 = _tune_f1(f1, bws[0], f0)
    fs = (f1, f2, f3, f4, f5)
    out = np.zeros_like(x)
    for f, bw, g, s in zip(fs, (b1, bws[1], bws[2], bws[3], bws[4]),
                           FORMANT_GAINS, FORMANT_SIGNS):
        amp, a1, a2, _r = _bp_coef(f, bw)
        out += signal.lfilter([s * g * amp, 0.0, -s * g * amp], [1.0, a1, a2], x)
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
    """时变并联带通组：每 block 个采样（5 ms）更新一次系数，滤波器状态延续。

    相比"分段滤波再拼接"，没有起点瞬态，也没有重叠区相位抵消。
    """
    n = len(x)
    out = np.zeros(n)
    zi = [np.zeros(2) for _ in range(N_FORMANT)]
    for i in range(0, n, block):
        seg = x[i:i + block]
        acc = np.zeros(len(seg))
        for j in range(N_FORMANT):
            amp, a1, a2, _r = _bp_coef(float(f_traj[j][i]), float(bw_traj[j][i]))
            g = FORMANT_GAINS[j] * FORMANT_SIGNS[j] * amp
            y, zi[j] = signal.lfilter([g, 0.0, -g], [1.0, a1, a2], seg, zi=zi[j])
            acc += y
        out[i:i + block] = acc
    return out


def _glottal(n: int, f0_curve: np.ndarray, rng: np.random.Generator,
             breath: float) -> tuple[np.ndarray, np.ndarray]:
    """声门源：脉冲串经单极点低通（约 -6 dB/oct，贴近辐射声压谱），再叠加受
    声门周期调制的气声噪声。

    同时返回气声噪声（气声强弱随声门开合起伏，听感上"长在元音里"而不是
    "浮在元音上"）。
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
    voiced = signal.lfilter([1.0], [1.0, -SRC_POLE_A], impulses)
    if SRC_POLE_B > 0.0:
        voiced = signal.lfilter([1.0], [1.0, -SRC_POLE_B], voiced)
    voiced = signal.sosfilt(_butter("highpass", 70.0), voiced)
    voiced = signal.sosfilt(_butter("lowpass", SRC_LOWPASS), voiced)
    voiced = voiced / (np.max(np.abs(voiced)) + 1e-9)

    # 气声：开相末段最强，闭相最弱
    gate = 0.55 + 0.45 * np.cos(2.0 * np.pi * (phase - 0.15))
    air_low = _noise(n, 1100.0, 7000.0, rng) * breath
    air_high = _noise(n, 4500.0, 13000.0, rng) * breath * 0.5
    air = (air_low + air_high) * gate
    return voiced, air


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

    f0_curve = _f0_curve(n_v, f0, vib_depth, 0.22, scoop, tail_dip)
    voiced, air = _glottal(n_v, f0_curve, rng, breath)

    bounds: list[tuple[int, int, str]] = []
    acc = 0.0
    for i, (unit, ratio) in enumerate(units):
        s = int(acc * n_v)
        acc += ratio
        e = n_v if i == len(units) - 1 else int(acc * n_v)
        bounds.append((s, e, unit))

    def _key(u: str) -> str:
        return "n" if u in ("n", "m") else u

    # 每个单元音的 5 个共振峰与带宽（含高音区 F1 调谐）
    unit_vals = []
    for _, _, u in bounds:
        v = VOWELS[_key(u)]
        f1, b1 = _tune_f1(v[0], v[5][0], f0)
        unit_vals.append((f1, v[1], v[2], v[3], v[4],
                          (b1, v[5][1], v[5][2], v[5][3], v[5][4])))
    f_traj = [np.full(n_v, unit_vals[0][k]) for k in range(N_FORMANT)]
    bw_traj = [np.full(n_v, unit_vals[0][N_FORMANT][k]) for k in range(N_FORMANT)]
    w = max(24, int(0.060 * SR))
    for i in range(1, len(bounds)):
        b = bounds[i][0]
        a0, a1 = max(0, b - w), min(n_v, b + w)
        t = np.linspace(0.0, 1.0, max(1, a1 - a0))
        prev, cur = unit_vals[i - 1], unit_vals[i]
        for k in range(N_FORMANT):
            f_traj[k][a0:a1] = prev[k] * (1.0 - t) + cur[k] * t
            bw_traj[k][a0:a1] = (prev[N_FORMANT][k] * (1.0 - t)
                                 + cur[N_FORMANT][k] * t)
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

    vbody = (seg + air * AIR_MIX) * env
    rms = np.sqrt(np.mean(vbody ** 2)) + 1e-9
    vbody = vbody * (0.085 / rms) * vel

    body = np.zeros(n_o + n_v)
    body[n_o:] = vbody
    if n_o > 0 and o_kind:
        osig = _onset_sig(o_kind, o_center, o_dur, rng, f0)
        n_oo = min(n_o, len(osig))
        body[:n_oo] += osig[:n_oo] * ONSET_GAINS.get(o_kind, 0.22)

    out = body
    n_in = min(len(out), int(0.004 * SR))
    out[:n_in] *= np.linspace(0.0, 1.0, n_in) ** 2
    pk = np.max(np.abs(out)) + 1e-9
    if pk > 0.55:
        out *= 0.55 / pk
    return out
