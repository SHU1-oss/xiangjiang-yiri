# -*- coding: utf-8 -*-
"""《湘江一日》乐谱数据：A 羽五声调式，六个段落，约 3 分 35 秒。

所有音高、节奏、力度均为人工设定；伴奏型由规则生成后逐音固定，
导出的 MIDI 与总谱与此处数据完全一致。
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Section:
    key: str
    title: str
    bpm: float
    bars: int
    mood: str
    start: float = 0.0
    beats: int = 0
    dur: float = 0.0


@dataclass
class Note:
    part: str
    t: float          # 绝对时间（秒）
    dur: float        # 时值（秒）
    midi: int
    vel: float        # 0—1
    art: str = ""     # normal / harmonic / tremolo


SECTION_DEFS = [
    ("s1", "晨雾·江面", 60, 8, "静—雾起，水声与远处锣声"),
    ("s2", "江面·主题", 72, 10, "舒展—女声主歌 A，竹笛齐奏"),
    ("s3", "稻浪·劳作", 96, 12, "流动—主歌 B，板鼓与筝推进"),
    ("s4", "远山·号角", 104, 16, "高涨—副歌，大鼓、锣与高音笛全奏"),
    ("s5", "归舟·回声", 80, 12, "回落—再现，织体变薄"),
    ("s6", "灯影·余音", 56, 10, "消散—无词吟唱，水声回归"),
]


def make_sections() -> list[Section]:
    out: list[Section] = []
    t = 0.0
    for key, title, bpm, bars, mood in SECTION_DEFS:
        beats = bars * 4
        dur = beats * 60.0 / bpm
        out.append(Section(key, title, bpm, bars, mood, start=t, beats=beats, dur=dur))
        t += dur
    return out


SECTIONS = make_sections()
SEC_INDEX = {s.key: i for i, s in enumerate(SECTIONS)}
TOTAL = SECTIONS[-1].start + SECTIONS[-1].dur


def st(key: str, beat: float) -> float:
    """段落内拍位 → 绝对秒。"""
    s = SECTIONS[SEC_INDEX[key]]
    return s.start + beat * 60.0 / s.bpm


def sd(key: str, beats: float) -> float:
    s = SECTIONS[SEC_INDEX[key]]
    return beats * 60.0 / s.bpm


# 主题：8 小节（每小节 4 拍）
THEME = [
    (0, 1, 69), (1, 1, 72), (2, 1, 74), (3, 1, 76),
    (4, 1.5, 76), (5.5, 0.5, 74), (6, 1, 72), (7, 1, 69),
    (8, 1, 72), (9, 0.5, 74), (9.5, 0.5, 76), (10, 1.5, 79), (11.5, 0.5, 76),
    (12, 2, 74), (14, 1, 72), (15, 1, 69),
    (16, 1, 69), (17, 0.5, 72), (17.5, 0.5, 74), (18, 1, 76), (19, 1, 79),
    (20, 2, 81), (22, 1, 79), (23, 1, 76),
    (24, 1, 74), (25, 0.5, 76), (25.5, 0.5, 74), (26, 1.5, 72), (27.5, 0.5, 69),
    (28, 1, 72), (29, 1, 74), (30, 2, 76),
]

CHORDS = {
    "A": [45, 52, 57, 60, 64],   # A2 E3 A3 C4 E4
    "C": [48, 55, 60, 64, 67],   # C3 G3 C4 E4 G4
    "D": [50, 57, 62, 67, 69],   # D3 A3 D4 G4 A4
    "E": [40, 47, 52, 59, 64],   # E2 B2 E3 B3 E4
    "G": [43, 50, 55, 62, 67],   # G2 D3 G3 D4 G4
}


def _add(notes: list[Note], part: str, key: str, beat: float, dur: float,
         midi: int, vel: float, art: str = "normal") -> None:
    notes.append(Note(part, st(key, beat), sd(key, dur), int(midi), float(vel), art))


def _chords(notes: list[Note], key: str, bar_from: int, bar_to: int, names: list[str],
            vel: float, attack_sec: float = 0.5) -> None:
    for bar in range(bar_from, bar_to):
        name = names[bar - bar_from]
        for midi in CHORDS[name]:
            _add(notes, "strings", key, bar * 4, 4.0, midi, vel)


def _bass(notes: list[Note], key: str, bar: int, beats: float, midi: int, vel: float) -> None:
    _add(notes, "bass", key, bar * 4, beats, midi, vel)


def build() -> tuple[list[Note], list[Section]]:
    n: list[Note] = []

    # ------------------------------------------------ S1 晨雾（8 小节，60bpm）
    _add(n, "pad", "s1", 0, 32, 45, 0.40)          # A2 长音
    _add(n, "pad", "s1", 0, 32, 52, 0.26)          # E3
    for beat, midi, vel in [(2, 57, 0.30), (6, 64, 0.26), (10, 62, 0.26),
                            (14, 69, 0.24), (18, 60, 0.26), (24, 67, 0.22)]:
        _add(n, "zheng", "s1", beat, 4.0, midi, vel, "harmonic")
    for beat, dur, midi, vel in [(8, 2, 69, 0.34), (10, 1, 72, 0.30), (11, 1, 74, 0.30),
                                 (16, 2, 76, 0.36), (18, 1, 74, 0.30), (19, 1, 72, 0.28),
                                 (24, 4, 69, 0.32), (30, 2, 76, 0.26)]:
        _add(n, "flute", "s1", beat, dur, midi, vel)
    _add(n, "perc", "s1", 0, 1, 0, 0.22, "gong_soft")
    _add(n, "perc", "s1", 28, 1, 0, 0.18, "cymbal_rev")

    # ------------------------------------------------ S2 江面（10 小节，72bpm）
    for beat, dur, midi in THEME:
        _add(n, "flute", "s2", beat, dur, midi, 0.56)
    # 第二遍主题（第 9—10 小节只留终止）
    for beat, dur, midi in [(32, 1.5, 74), (33.5, 0.5, 72), (34, 2, 69)]:
        _add(n, "flute", "s2", beat, dur, midi, 0.50)

    roots = ["A", "A", "C", "A", "A", "C", "D", "E", "A", "A"]
    _chords(n, "s2", 0, 10, roots, 0.34)
    pattern = [0, 2, 1, 3, 2, 1, 2, 3]
    for bar, name in enumerate(roots):
        tones = CHORDS[name]
        for i, idx in enumerate(pattern):
            _add(n, "zheng", "s2", bar * 4 + i * 0.5, 1.2, tones[idx], 0.30 + 0.05 * (i % 2))
        _bass(n, "s2", bar, 4, tones[0] - 12, 0.42)
    _add(n, "perc", "s2", 0, 1, 0, 0.20, "gong_soft")
    _add(n, "perc", "s2", 36, 1, 0, 0.16, "cymbal_rev")

    # ------------------------------------------------ S3 稻浪（12 小节，96bpm）
    flute_s3 = [
        (0, 1, 76, 0.52), (1, 1, 74, 0.48), (2, 1, 72, 0.48), (3, 1, 69, 0.50),
        (4, 0.5, 72, 0.44), (4.5, 0.5, 74, 0.46), (5, 1, 76, 0.50), (6, 2, 79, 0.52),
        (16, 1, 79, 0.54), (17, 1, 81, 0.56), (18, 1, 79, 0.52), (19, 1, 76, 0.50),
        (20, 1.5, 74, 0.48), (21.5, 0.5, 72, 0.42), (22, 1, 74, 0.46), (23, 1, 76, 0.48),
        (24, 0.5, 76, 0.46), (24.5, 0.5, 79, 0.50), (25, 0.5, 81, 0.54), (25.5, 0.5, 79, 0.48),
        (26, 1, 76, 0.48), (27, 1, 74, 0.46), (28, 2, 72, 0.46),
        (32, 1, 69, 0.48), (33, 1, 72, 0.50), (34, 1, 74, 0.52), (35, 1, 76, 0.54),
        (36, 1, 79, 0.56), (37, 1, 81, 0.58), (38, 2, 79, 0.54),
    ]
    for beat, dur, midi, vel in flute_s3:
        _add(n, "flute", "s3", beat, dur, midi, vel)

    roots3 = ["A", "A", "A", "A", "C", "C", "D", "D", "A", "A", "E", "E"]
    _chords(n, "s3", 0, 12, roots3, 0.22, attack_sec=0.2)
    for bar, name in enumerate(roots3):
        tones = CHORDS[name]
        seq = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 1, 2, 1]
        for i, idx in enumerate(seq):
            _add(n, "zheng", "s3", bar * 4 + i * 0.25, 0.7, tones[idx], 0.26 + 0.06 * (i % 4 == 0))
    # 低音脉冲：每小节 8 个八分音符
    for bar, name in enumerate(roots3):
        root = CHORDS[name][0] - 12
        for i in range(8):
            midi = root if i % 2 == 0 else root + 7
            _add(n, "bass", "s3", bar * 4 + i * 0.5, 0.42, midi, 0.40 if i % 2 == 0 else 0.32)
    # 打击：板鼓 + 木鱼 + 小镲
    for bar in range(12):
        for beat, vel in [(0, 0.5), (1.5, 0.34), (2, 0.42), (3.5, 0.36)]:
            _add(n, "perc", "s3", bar * 4 + beat, 0.2, 0, vel, "drum_small")
        for beat, vel in [(1, 0.26), (2.75, 0.22), (3.75, 0.24)]:
            _add(n, "perc", "s3", bar * 4 + beat, 0.2, 0, vel, "woodblock")
        for i, beat in enumerate((0.5, 1.5, 2.5, 3.5)):
            _add(n, "perc", "s3", bar * 4 + beat, 0.15, 0, 0.10 if i % 2 else 0.14, "shaker")
        if bar % 2 == 1:
            _add(n, "perc", "s3", bar * 4, 0.3, 0, 0.24, "cymbal")

    # ------------------------------------------------ S4 远山（16 小节，104bpm）
    for beat, dur, midi in THEME:
        _add(n, "flute", "s4", beat, dur, midi + 7, 0.66)
    flute_s4_tail = [
        (32, 1, 84, 0.70), (33, 1, 86, 0.72), (34, 1, 84, 0.68), (35, 1, 81, 0.64),
        (36, 2, 79, 0.60), (38, 1, 76, 0.56), (39, 1, 74, 0.52),
        (40, 1, 76, 0.58), (41, 1, 79, 0.62), (42, 2, 81, 0.64),
        (44, 4, 76, 0.50),
    ]
    for beat, dur, midi, vel in flute_s4_tail:
        _add(n, "flute", "s4", beat, dur, midi, vel)

    roots4 = ["A", "A", "C", "C", "D", "D", "E", "E", "A", "A", "C", "C", "D", "E", "A", "A"]
    _chords(n, "s4", 0, 16, roots4, 0.40, attack_sec=0.35)
    for bar, name in enumerate(roots4):
        tones = CHORDS[name]
        for i in range(16):
            idx = 4 if i % 8 in (2, 6) else (2 if i % 2 == 0 else 3)
            _add(n, "zheng", "s4", bar * 4 + i * 0.25, 0.45, tones[idx], 0.24 + 0.05 * (i % 4 == 0))
        root = tones[0] - 12
        for i in range(8):
            midi = root if i % 2 == 0 else root + 12
            _add(n, "bass", "s4", bar * 4 + i * 0.5, 0.38, midi, 0.44 if i % 2 == 0 else 0.34)
    for bar in range(16):
        _add(n, "perc", "s4", bar * 4, 0.5, 0, 0.62 if bar % 2 == 0 else 0.52, "drum_big")
        if bar % 8 == 4:
            _add(n, "perc", "s4", bar * 4, 0.5, 0, 0.46, "drum_big")
        _add(n, "perc", "s4", bar * 4 + 2, 0.3, 0, 0.34, "drum_small")
        _add(n, "perc", "s4", bar * 4 + 1, 0.3, 0, 0.22, "woodblock")
        _add(n, "perc", "s4", bar * 4 + 3, 0.3, 0, 0.24, "woodblock")
        _add(n, "perc", "s4", bar * 4 + 1.5, 0.2, 0, 0.11, "shaker")
        _add(n, "perc", "s4", bar * 4 + 3.5, 0.2, 0, 0.13, "shaker")
        if bar % 2 == 0:
            _add(n, "perc", "s4", bar * 4, 0.4, 0, 0.26, "cymbal")
    for bar in (0, 4, 8, 12):
        _add(n, "perc", "s4", bar * 4, 1.0, 0, 0.50 if bar else 0.44, "gong")
    _add(n, "perc", "s4", 60, 1.0, 0, 0.34, "gong")

    # ------------------------------------------------ S5 归舟（12 小节，80bpm）
    for beat, dur, midi in THEME:
        if dur >= 1:
            _add(n, "flute", "s5", beat, dur * 0.92, midi, 0.46)
    roots5 = ["A", "A", "C", "A", "A", "C", "D", "E", "A", "A", "A", "A"]
    _chords(n, "s5", 0, 12, roots5, 0.28, attack_sec=0.7)
    for bar, name in enumerate(roots5):
        tones = CHORDS[name]
        seq = [0, 2, 1, 3, 2, 4, 3, 2]
        for i, idx in enumerate(seq):
            _add(n, "zheng", "s5", bar * 4 + i * 0.5, 1.4, tones[idx], 0.26)
        root = tones[0] - 12
        _add(n, "bass", "s5", bar * 4, 4, root, 0.34)
    for bar in range(12):
        _add(n, "perc", "s5", bar * 4, 0.2, 0, 0.20, "woodblock")
        if bar % 2 == 1:
            _add(n, "perc", "s5", bar * 4 + 2, 0.2, 0, 0.18, "drum_small")

    # ------------------------------------------------ S6 灯影（10 小节，56bpm）
    _add(n, "pad", "s6", 0, 40, 45, 0.34)
    _add(n, "pad", "s6", 0, 40, 52, 0.22)
    for beat, midi, vel in [(0, 57, 0.26), (6, 64, 0.24), (12, 69, 0.22),
                            (20, 64, 0.22), (28, 57, 0.22), (34, 69, 0.18)]:
        _add(n, "zheng", "s6", beat, 5.0, midi, vel, "harmonic")
    for beat, dur, midi, vel in [(4, 4, 69, 0.32), (12, 4, 76, 0.30), (20, 3, 74, 0.28),
                                 (25, 4, 72, 0.28), (32, 6, 69, 0.26)]:
        _add(n, "flute", "s6", beat, dur, midi, vel)
    _add(n, "perc", "s6", 0, 1, 0, 0.18, "gong_soft")
    _add(n, "perc", "s6", 38, 1, 0, 0.20, "gong")

    # ------------------------------------------------ 过渡：上行噪声与反向镲
    for key, beat, seconds in (("s2", 36, 3.2), ("s3", 44, 3.0), ("s4", 60, 4.0), ("s5", 44, 3.5)):
        n.append(Note("fx", st(key, beat) - seconds, seconds, 0, 0.30, "riser"))
    for key, beat in (("s2", 0), ("s3", 0), ("s4", 0), ("s5", 0), ("s6", 0)):
        n.append(Note("perc", st(key, beat) - 0.6, 1.6, 0, 0.22, "cymbal_rev"))

    n.sort(key=lambda x: x.t)
    return n, SECTIONS


if __name__ == "__main__":
    notes, secs = build()
    print("总时长 %.2f 秒（%d 分 %02d 秒）" % (TOTAL, int(TOTAL // 60), int(TOTAL % 60)))
    from collections import Counter
    print("音符数：", Counter(x.part for x in notes))
