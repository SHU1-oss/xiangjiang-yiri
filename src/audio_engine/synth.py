# -*- coding: utf-8 -*-
"""《湘江一日》程序化合成引擎。

全部音色由 NumPy/SciPy 实时合成，不加载任何第三方采样或录音，
也不调用任何云端 AI 音乐服务。所有随机过程使用固定种子，渲染可复现。
"""
from __future__ import annotations

import numpy as np
from scipy import signal

SR = 48000
SEED = 20261213
RNG = np.random.default_rng(SEED)


def midi_hz(m: float) -> float:
    """MIDI 音高转频率（A4 = 69 = 440Hz）。"""
    return 440.0 * 2.0 ** ((m - 69.0) / 12.0)


def _env(n: int, a: float, d: float, s: float, r: float) -> np.ndarray:
    """线性起音 + 指数衰减到延音电平 + 末端释放。"""
    env = np.full(n, s, dtype=np.float64)
    an = min(int(a * SR), n)
    if an > 0:
        env[:an] = np.linspace(0.0, 1.0, an) ** 0.75
    dn = min(int(d * SR), max(0, n - an))
    if dn > 0:
        env[an:an + dn] = s + (1.0 - s) * np.exp(-np.linspace(0.0, 3.2, dn))
    rn = min(int(r * SR), n)
    if rn > 0:
        env[n - rn:] *= np.linspace(1.0, 0.0, rn) ** 1.25
    return env


def _sos(kind, freq, order=2):
    nyq = SR / 2.0
    if isinstance(freq, (list, tuple)):
        wn = [f / nyq for f in freq]
        return signal.butter(order, wn, btype=kind, output="sos")
    return signal.butter(order, freq / nyq, btype=kind, output="sos")


def _noise(n: int, lo: float = 40.0, hi: float = 16000.0, seed: int | None = None) -> np.ndarray:
    rng = np.random.default_rng(SEED if seed is None else seed)
    x = rng.normal(0.0, 1.0, n)
    x = signal.sosfilt(_sos("band", [lo, hi]), x)
    return x / (np.max(np.abs(x)) + 1e-9)


def _norm(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = np.max(np.abs(x)) + 1e-12
    return x * (peak / m)


# ---------------------------------------------------------------- 乐器音源

def flute(freq: float, dur: float, vel: float = 1.0, bright: float = 1.0) -> np.ndarray:
    """竹笛：谐波叠加 + 延迟颤音 + 气声，带轻微起音噪声。"""
    n = int((dur + 0.45) * SR)
    t = np.arange(n) / SR
    depth = 0.0042 * np.clip((t - 0.22) / 0.55, 0.0, 1.0)
    f = freq * (1.0 + depth * np.sin(2 * np.pi * 4.75 * t + 0.6))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.zeros(n)
    for k in range(1, 11):
        if freq * k > 16500:
            break
        amp = (1.0 / k ** 1.5) * (0.45 + 0.55 * np.exp(-((k - 1) / 2.4) ** 2)) * (bright ** (k - 1))
        sig += amp * np.sin(k * ph + 0.11 * k * k)
    # 2.2kHz 附近轻微共振，模拟笛管腔体
    body = signal.sosfilt(_sos("band", [1800, 3200]), sig)
    sig = 0.75 * sig + 0.35 * body
    sig = signal.sosfilt(_sos("highpass", 150), sig)
    env = _env(n, 0.055, 0.16, 0.86, 0.38)
    sig *= env
    # 气声：起音更明显，持续段保留一层薄噪声
    air = _noise(n, 1200, 9000) * (0.22 * env + 0.06 * np.exp(-t / 0.05))
    chiff = _noise(n, 2500, 10500) * np.exp(-t / 0.012) * 0.30
    sig = sig + air + chiff
    return _norm(sig, 1.0) * vel


def pluck(freq: float, dur: float, vel: float = 1.0, decay: float = 2.4, bright: float = 0.68) -> np.ndarray:
    """筝/琵琶类拨弦：谐波衰减 + 拨片瞬态。"""
    n = int((dur + 0.5) * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k in range(1, 17):
        fk = freq * k
        if fk > 15500:
            break
        amp = (1.0 / k ** (1.15 + 0.55 * (1.0 - bright)))
        dk = decay * (0.75 + 0.5 * k ** 0.85)
        sig += amp * np.exp(-dk * t) * np.sin(2 * np.pi * fk * t + 0.28 * k)
    click = _noise(n, 1500, 11000) * np.exp(-t / 0.005) * 0.42
    sig = sig + click
    env = _env(n, 0.004, 0.02, 0.92, 0.25)
    sig *= env
    return _norm(sig, 1.0) * vel


def zheng_harmonic(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """泛音奏法：基频弱、八度与十二度突出，长衰减。"""
    n = int((dur + 1.2) * SR)
    t = np.arange(n) / SR
    sig = (
        0.25 * np.exp(-2.0 * t) * np.sin(2 * np.pi * freq * t)
        + 1.00 * np.exp(-1.35 * t) * np.sin(2 * np.pi * freq * 2 * t + 0.4)
        + 0.35 * np.exp(-1.9 * t) * np.sin(2 * np.pi * freq * 3 * t + 1.1)
    )
    env = _env(n, 0.006, 0.05, 0.9, 0.6)
    return _norm(sig * env, 1.0) * vel


def strings(freq: float, dur: float, vel: float = 1.0, attack: float = 0.55,
            release: float = 0.9, cutoff: float = 5200.0) -> np.ndarray:
    """弦乐群：三路失谐锯齿波叠加 + 慢起音 + 低通。"""
    n = int((dur + release + 0.15) * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for det, ph0 in ((-0.0048, 0.0), (0.0, 1.7), (0.0053, 3.1)):
        f = freq * (1.0 + det) * (1.0 + 0.0021 * np.sin(2 * np.pi * 3.2 * t + ph0))
        ph = 2 * np.pi * np.cumsum(f) / SR
        for k in range(1, 10):
            if freq * k > 13000:
                break
            sig += (1.0 / k ** 1.18) * np.sin(k * ph + 0.35 * k + ph0)
    sig /= 3.0
    sig = signal.sosfilt(_sos("lowpass", min(cutoff, 9000)), sig)
    sig = signal.sosfilt(_sos("highpass", 70), sig)
    # 弓毛摩擦噪声：少量 2.6–9.5kHz，增加群感与真实度
    sig = sig + _noise(n, 2600, 9500) * 0.07 * np.clip(t / 0.6, 0.0, 1.0)
    env = _env(n, attack, 0.35, 0.82, release)
    return _norm(sig * env, 1.0) * vel


def bass(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """低音：正弦为主，叠加少量二、三次谐波。"""
    n = int((dur + 0.25) * SR)
    t = np.arange(n) / SR
    sig = (
        np.sin(2 * np.pi * freq * t)
        + 0.28 * np.sin(2 * np.pi * freq * 2 * t + 0.2)
        + 0.10 * np.sin(2 * np.pi * freq * 3 * t + 0.9)
    )
    env = _env(n, 0.025, 0.22, 0.88, 0.22)
    return _norm(sig * env, 1.0) * vel


def pad(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """气声铺底：正弦 + 八度 + 五度，长起音。"""
    n = int((dur + 1.6) * SR)
    t = np.arange(n) / SR
    sig = (
        np.sin(2 * np.pi * freq * t)
        + 0.5 * np.sin(2 * np.pi * freq * 1.5 * t + 0.6)
        + 0.35 * np.sin(2 * np.pi * freq * 2 * t + 1.2)
    )
    sig = signal.sosfilt(_sos("lowpass", 1800), sig)
    env = _env(n, 1.2, 0.6, 0.85, 1.4)
    return _norm(sig * env, 1.0) * vel


# ---------------------------------------------------------------- 打击乐

def drum_big(vel: float = 1.0, freq: float = 78.0) -> np.ndarray:
    """大鼓：音高下滑 + 鼓皮噪声。"""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f = freq * (0.55 + 0.45 * np.exp(-t / 0.07))
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.22) + 0.55 * np.sin(2 * np.pi * 47.0 * t) * np.exp(-t / 0.40)
    skin = _noise(n, 60, 900) * np.exp(-t / 0.045) * 0.35
    return _norm(body + skin, 1.0) * vel


def drum_small(vel: float = 1.0) -> np.ndarray:
    """板鼓：短促、明亮。"""
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * 420 * t) + 0.5 * np.sin(2 * np.pi * 780 * t)) * np.exp(-t / 0.035)
    noise = _noise(n, 900, 6000) * np.exp(-t / 0.018)
    return _norm(0.7 * tone + 0.6 * noise, 1.0) * vel


def woodblock(vel: float = 1.0) -> np.ndarray:
    """木鱼：两个共振峰。"""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    sig = (
        0.7 * np.sin(2 * np.pi * 1180 * t) * np.exp(-t / 0.022)
        + 0.4 * np.sin(2 * np.pi * 1960 * t) * np.exp(-t / 0.014)
    )
    return _norm(sig, 1.0) * vel


def gong(vel: float = 1.0, freq: float = 96.0) -> np.ndarray:
    """锣：非谐分音 + 噪声闪烁，长衰减。"""
    n = int(4.2 * SR)
    t = np.arange(n) / SR
    ratios = [1.0, 1.47, 1.93, 2.41, 2.96, 3.62, 4.35]
    amps = [1.0, 0.62, 0.48, 0.34, 0.26, 0.16, 0.10]
    decs = [0.55, 0.75, 0.95, 1.2, 1.5, 1.9, 2.3]
    sig = np.zeros(n)
    for r, a, d in zip(ratios, amps, decs):
        sig += a * np.exp(-t / (1.6 / d)) * np.sin(2 * np.pi * freq * r * t + r)
    shimmer = _noise(n, 2500, 11000) * np.exp(-t / 0.9) * 0.18
    env = np.clip(t / 0.01, 0, 1) * np.exp(-t / 3.2)
    return _norm((sig + shimmer) * env, 1.0) * vel


def cymbal(vel: float = 1.0) -> np.ndarray:
    """小镲/碰铃：高频噪声 + 金属分音。"""
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    sig = _noise(n, 5000, 15000) * np.exp(-t / 0.35)
    for f, a in ((3140, 0.35), (4870, 0.22), (7020, 0.14)):
        sig += a * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5)
    return _norm(sig, 1.0) * vel


def riser(seconds: float, f0: float = 260.0, f1: float = 7200.0, seed: int = 31) -> np.ndarray:
    """上行噪声，用于段落推进。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    noise = _noise(n, 80, 14000, seed=seed)
    low = signal.sosfilt(_sos("band", [f0, max(f0 * 2, f1 * 0.45)]), noise)
    high = signal.sosfilt(_sos("band", [max(f0 * 4, f1 * 0.35), f1]), noise)
    w = np.linspace(0, 1, n) ** 2
    sig = low * (1 - w) + high * w
    env = np.linspace(0, 1, n) ** 2.2
    return _norm(sig * env, 0.85)


def shaker(vel: float = 1.0) -> np.ndarray:
    """沙锤：高频噪声，短促。"""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    sig = _noise(n, 3800, 13500) * (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.038)
    return _norm(sig, 1.0) * vel


# ---------------------------------------------------------------- 环境声

def water_bed(seconds: float, seed: int = 11) -> np.ndarray:
    """江面水声：粉红噪声 + 缓慢起伏 + 气泡音。"""
    n = int(seconds * SR)
    rng = np.random.default_rng(seed)
    white = rng.normal(0, 1, n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1.0 / np.maximum(freqs, 20.0) ** 0.55
    pink = np.fft.irfft(spec, n)
    pink = signal.sosfilt(_sos("lowpass", 1400), pink)
    t = np.arange(n) / SR
    swell = 0.72 + 0.18 * np.sin(2 * np.pi * 0.055 * t + 0.4) + 0.10 * np.sin(2 * np.pi * 0.017 * t + 2.1)
    sig = pink * swell
    # 气泡：稀疏上行滑音
    bubbles = np.zeros(n)
    pos = 0
    while pos < n - SR:
        pos += int(rng.uniform(0.35, 1.6) * SR)
        ln = int(rng.uniform(0.05, 0.11) * SR)
        if pos + ln >= n:
            break
        tt = np.arange(ln) / SR
        f0 = rng.uniform(380, 900)
        f1 = f0 * rng.uniform(1.6, 2.4)
        ph = 2 * np.pi * np.cumsum(np.linspace(f0, f1, ln)) / SR
        bubbles[pos:pos + ln] += np.sin(ph) * np.hanning(ln) * rng.uniform(0.05, 0.12)
    sig = sig + bubbles
    return _norm(sig, 0.6)


def wind_bed(seconds: float, seed: int = 23) -> np.ndarray:
    """山风：低频噪声缓慢起伏。"""
    n = int(seconds * SR)
    x = _noise(n, 90, 1200, seed=seed)
    t = np.arange(n) / SR
    mod = 0.55 + 0.25 * np.sin(2 * np.pi * 0.031 * t) + 0.12 * np.sin(2 * np.pi * 0.077 * t + 1.3)
    return _norm(x * mod, 0.5)


# ---------------------------------------------------------------- 空间与总线

def make_ir(seconds: float = 3.4, decay: float = 1.35, seed: int = 5) -> np.ndarray:
    """合成混响脉冲响应：左右去相关 + 早反射。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    ir = rng.normal(0, 1, (n, 2)) * np.exp(-t / decay)[:, None]
    ir = signal.sosfilt(_sos("band", [110, 6200]), ir, axis=0)
    # 早反射
    for delay_ms, gain in ((17, 0.35), (29, 0.28), (41, 0.22), (57, 0.16), (73, 0.12)):
        idx = int(delay_ms * SR / 1000)
        ir[idx:idx + 1] += gain
    ir /= np.sqrt(np.sum(ir ** 2, axis=0, keepdims=True))
    return ir


def add_reverb(x: np.ndarray, ir: np.ndarray, send: float = 0.3, predelay_ms: float = 18.0) -> np.ndarray:
    """把单声道/立体声干声送进立体声卷积混响，返回与输入等长的湿声。"""
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    pd = int(predelay_ms * SR / 1000)
    wet = np.zeros_like(x)
    for ch in range(2):
        src = np.concatenate([np.zeros(pd), x[:, ch] * send])
        cnv = signal.fftconvolve(src, ir[:, ch])[:len(x)]
        wet[:, ch] = cnv
    return wet


def pingpong_delay(x: np.ndarray, time_s: float, feedback: float = 0.32, mix: float = 0.16) -> np.ndarray:
    """立体声乒乓延迟，给旋律加一点空间纵深。"""
    n = len(x)
    d = int(time_s * SR)
    out = x.copy()
    tap = x.copy()
    for i in range(1, 4):
        tap = np.roll(tap, d)
        tap[:d] = 0
        gain = mix * (feedback ** (i - 1))
        if i % 2 == 1:
            out[:, 1] += tap[:, 0] * gain
        else:
            out[:, 0] += tap[:, 1] * gain
    return out


class Mix:
    """多轨混音缓冲：按秒定位、等功率声像、自动裁剪。"""

    def __init__(self, seconds: float):
        self.length = int((seconds + 6.0) * SR)
        self.buf = np.zeros((self.length, 2), dtype=np.float64)

    def add(self, sig: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
        if sig.ndim == 1:
            theta = (np.clip(pan, -1, 1) + 1.0) * np.pi / 4.0
            stereo = np.stack([sig * np.cos(theta), sig * np.sin(theta)], axis=1)
        else:
            stereo = sig
        i0 = max(0, int(start_s * SR))
        n = min(len(stereo), self.length - i0)
        if n > 0:
            self.buf[i0:i0 + n] += stereo[:n] * gain

    def render(self, fade_out: float = 3.0) -> np.ndarray:
        out = self.buf.copy()
        if fade_out > 0:
            nf = int(fade_out * SR)
            out[-nf:] *= np.linspace(1, 0, nf)[:, None]
        return out


def lufs(x: np.ndarray) -> float:
    """ITU-R BS.1770 积分响度（近似实现，用于母带定标）。"""
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    a1 = [1.0, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]
    a2 = [1.0, -1.99004745483398, 0.99007225036621]
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)
    ms = np.mean(y ** 2, axis=1)
    win, hop = int(0.4 * SR), int(0.1 * SR)
    if len(ms) < win:
        return float(-0.691 + 10 * np.log10(np.mean(ms) + 1e-12))
    nb = 1 + (len(ms) - win) // hop
    blocks = np.array([np.mean(ms[i * hop:i * hop + win]) for i in range(nb)])
    lv = -0.691 + 10 * np.log10(np.maximum(blocks, 1e-12))
    gate = lv > -70
    if not gate.any():
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(blocks[gate])) - 10
    g2 = gate & (lv > rel)
    use = g2 if g2.any() else gate
    return float(-0.691 + 10 * np.log10(np.mean(blocks[use])))


def master(x: np.ndarray, target_peak_db: float = -1.0,
           target_lufs: float = -13.65) -> np.ndarray:
    """母带：高通、三段均衡、空气感激励、压缩、响度归一、软限幅。"""
    x = signal.sosfilt(_sos("highpass", 26), x, axis=0)
    # 静态均衡：补低频下潜、让出 360Hz、提 3.2kHz 存在感、6.5kHz 以上加空气
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    lf = np.maximum(f, 1.0)
    gain = np.ones_like(f)
    gain *= 10 ** (2.6 / (1 + np.exp((lf - 85.0) / 45.0)) / 20)
    gain *= 10 ** (-2.2 * np.exp(-((np.log(lf / 360.0)) ** 2) / 0.55) / 20)
    gain *= 10 ** (2.0 / (1 + np.exp(-(lf - 3200.0) / 900.0)) / 20)
    gain *= 10 ** (4.5 / (1 + np.exp(-(lf - 6500.0) / 1800.0)) / 20)
    gain *= 10 ** (2.5 / (1 + np.exp(-(lf - 12000.0) / 3000.0)) / 20)
    for ch in range(x.shape[1]):
        spec = np.fft.rfft(x[:, ch])
        x[:, ch] = np.fft.irfft(spec * gain, n)
    # 高频激励：3kHz 以上软饱和后取 5kHz 以上成分，补足 8–16k 的谐波
    hp = signal.sosfilt(_sos("highpass", 3000), x, axis=0)
    exc = signal.sosfilt(_sos("highpass", 5000), np.tanh(hp * 3.0), axis=0)
    x = x + 0.12 * exc
    # 简易前馈压缩：阈值 -22dB，比率 2:1，起音 12ms，释放 180ms
    mono = np.max(np.abs(x), axis=1)
    env = np.zeros_like(mono)
    a_att = np.exp(-1.0 / (0.012 * SR))
    a_rel = np.exp(-1.0 / (0.180 * SR))
    prev = 0.0
    for i in range(len(mono)):
        v = mono[i]
        prev = a_att * prev + (1 - a_att) * v if v > prev else a_rel * prev + (1 - a_rel) * v
        env[i] = prev
    thr = 10 ** (-22 / 20)
    ratio = 2.0
    gain = np.ones_like(env)
    mask = env > thr
    gain[mask] = (thr + (env[mask] - thr) / ratio) / np.maximum(env[mask], 1e-9)
    x = x * gain[:, None]
    # 响度归一到目标值，再软限幅并锁定峰值
    cur = lufs(x)
    x = x * 10 ** ((target_lufs - cur) / 20.0)
    x = np.tanh(x * 1.02) / 1.02
    peak = np.max(np.abs(x)) + 1e-12
    x = x / peak * (10 ** (target_peak_db / 20.0))
    return x
