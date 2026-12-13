# -*- coding: utf-8 -*-
"""把乐谱数据导出为标准 MIDI 文件（SMF Format 1）。"""
from __future__ import annotations

import struct

import score
import vocal_score

PPQ = 480

CHANNELS = {
    "flute": (0, 73),
    "zheng": (1, 107),
    "strings": (2, 48),
    "bass": (3, 32),
    "pad": (4, 89),
    "vocal": (5, 53),   # Voice Oohs，附歌词元事件
}

DRUM_MAP = {
    "drum_big": 35,
    "drum_small": 38,
    "woodblock": 76,
    "cymbal": 49,
    "cymbal_rev": 49,
    "gong": 52,
    "gong_soft": 52,
    "riser": 49,
}


def _vlq(n: int) -> bytes:
    out = bytearray([n & 0x7F])
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _track(events: list[tuple[int, int, bytes]]) -> bytes:
    events.sort(key=lambda e: (e[0], e[1]))
    body = bytearray()
    last = 0
    for tick, _, payload in events:
        body += _vlq(tick - last) + payload
        last = tick
    body += _vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(body)) + bytes(body)


def export(path: str, with_vocal: bool = False) -> None:
    notes, sections = score.build()

    def tick(t: float) -> int:
        cur = sections[0]
        for s in sections:
            if t >= s.start - 1e-9:
                cur = s
        beat = (t - cur.start) * cur.bpm / 60.0
        base = sum(sec.beats for sec in sections[:sections.index(cur)])
        return int(round((base + beat) * PPQ))

    tempo_events: list[tuple[int, int, bytes]] = [
        (0, 0, b"\xff\x51\x03" + int(60_000_000 / sections[0].bpm).to_bytes(3, "big")),
        (0, 0, b"\xff\x58\x04\x04\x02\x18\x08"),
        (0, 0, b"\xff\x03" + bytes([len("湘江一日".encode())]) + "湘江一日".encode()),
    ]
    for s in sections[1:]:
        tempo_events.append((tick(s.start), 0,
                             b"\xff\x51\x03" + int(60_000_000 / s.bpm).to_bytes(3, "big")))

    by_part: dict[str, list[tuple[int, int, bytes]]] = {}
    for part, (ch, prog) in CHANNELS.items():
        by_part[part] = [(0, 0, bytes([0xC0 | ch, prog]))]
    by_part["perc"] = []

    for n in notes:
        if n.part == "fx":
            continue
        if n.part == "perc":
            key = DRUM_MAP.get(n.art, 49)
            ch = 9
        else:
            ch = CHANNELS[n.part][0]
            key = n.midi
        vel = max(1, min(127, int(round(n.vel * 127))))
        on = tick(n.t)
        off = tick(n.t + n.dur)
        by_part[n.part].append((on, 1, bytes([0x90 | ch, key, vel])))
        by_part[n.part].append((off, 0, bytes([0x80 | ch, key, 0])))

    if with_vocal:
        # 人声轨：音符 + 歌词（FF 05 元事件，UTF-8）
        for t, dur, midi, ch_, onset, final, vel, _p in vocal_score.events():
            on = tick(t)
            off = tick(t + dur)
            v = max(1, min(127, int(round(vel * 127))))
            by_part["vocal"].append((on, 1, bytes([0x95, int(midi), v])))
            by_part["vocal"].append((off, 0, bytes([0x85, int(midi), 0])))
            txt = ch_.encode("utf-8")
            by_part["vocal"].append((on, 2, b"\xff\x05" + _vlq(len(txt)) + txt))

    tracks = [_track(tempo_events)]
    parts = (("vocal", "flute", "zheng", "strings", "bass", "pad", "perc") if with_vocal
             else ("flute", "zheng", "strings", "bass", "pad", "perc"))
    for part in parts:
        tracks.append(_track(by_part[part]))
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    with open(path, "wb") as f:
        f.write(header)
        for t in tracks:
            f.write(t)


if __name__ == "__main__":
    import sys
    export("湘江一日.mid", with_vocal="--with-vocal" in sys.argv)
    print("ok")
