# -*- coding: utf-8 -*-
"""导出《湘江一日》主题总谱（缩编）为 MusicXML 4.0。

含竹笛旋律、筝的和声缩谱、低音三个声部，覆盖第二段（主题）与第四段（高潮）。
"""
from __future__ import annotations

from xml.sax.saxutils import escape

import score

DIV = 4  # 每个四分音符 4 个 divisions


def _measures(events: list[tuple[float, float, int]], count: int) -> list[list[tuple]]:
    """把（段落内拍位、时值、音高）切成逐小节的序列。"""
    out = []
    for m in range(count):
        lo, hi = m * 4.0, m * 4.0 + 4.0
        evs = sorted((b - lo, d, p) for (b, d, p) in events if lo - 1e-9 <= b < hi - 1e-9)
        seq = []
        pos = 0.0
        groups: dict[float, list] = {}
        for onset, dur, pitch in evs:
            groups.setdefault(round(onset, 4), []).append((dur, pitch))
        for onset in sorted(groups):
            if onset > pos + 1e-6:
                seq.append(("rest", pos, onset - pos, None))
            if onset < pos - 1e-6:
                continue
            d = min(max(g[0] for g in groups[onset]), 4.0 - onset)
            if d <= 1e-6:
                continue
            for _dur, pitch in groups[onset]:
                seq.append(("note", onset, d, pitch))
            pos = onset + d
        if pos < 4.0 - 1e-6:
            seq.append(("rest", pos, 4.0 - pos, None))
        out.append(seq)
    return out


def _type_of(dur_beats: float) -> tuple[str, int]:
    d = round(dur_beats * 4)
    table = {16: ("whole", 0), 12: ("half", 1), 8: ("half", 0), 6: ("quarter", 1),
             4: ("quarter", 0), 3: ("eighth", 1), 2: ("eighth", 0), 1: ("16th", 0)}
    return table.get(d, ("quarter", 0))


def _note_xml(kind: str, dur: float, pitch: int | None, chord: bool = False) -> str:
    dur_div = max(1, int(round(dur * DIV)))
    if kind == "rest":
        return f"<note><rest/><duration>{dur_div}</duration><voice>1</voice></note>"
    name, dot = _type_of(dur)
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    pc = pitch % 12
    octave = pitch // 12 - 1
    alter = 1 if "#" in names[pc] else 0
    al = f"<alter>{alter}</alter>" if alter else ""
    chord_tag = "<chord/>" if chord else ""
    dot_tag = "<dot/>" if dot else ""
    stem = "" if chord else "<stem>up</stem>"
    return (f"<note>{chord_tag}<pitch><step>{names[pc][0]}</step>{al}"
            f"<octave>{octave}</octave></pitch><duration>{dur_div}</duration>"
            f"<voice>1</voice><type>{name}</type>{dot_tag}{stem}</note>")


def build_xml() -> str:
    melody_s2 = list(score.THEME)
    melody_s2 += [(32, 1.5, 74), (33.5, 0.5, 72), (34, 2, 69)]
    melody_s4 = [(b + 40, d, p + 7) for (b, d, p) in score.THEME]
    melody_s4 += [(72, 1, 84), (73, 1, 86), (74, 1, 84), (75, 1, 81),
                  (76, 2, 79), (78, 1, 76), (79, 1, 74),
                  (80, 1, 76), (81, 1, 79), (82, 2, 81), (84, 4, 76),
                  (88, 2, 74), (90, 2, 76), (92, 4, 69)]
    roots2 = ["A", "A", "C", "A", "A", "C", "D", "E", "A", "A"]
    roots4 = ["A", "A", "C", "C", "D", "D", "E", "E", "A", "A", "C", "C", "D", "E", "A", "A"]

    chord_ev = []
    for bar, name in enumerate(roots2 + roots4):
        for midi in (score.CHORDS[name][0] + 12, score.CHORDS[name][3], score.CHORDS[name][4]):
            chord_ev.append((bar * 4.0, 4.0, midi))
    bass_ev = [(bar * 4.0, 4.0, score.CHORDS[name][0] - 12)
               for bar, name in enumerate(roots2 + roots4)]
    melody_ev = melody_s2 + melody_s4

    m_mel = _measures(melody_ev, 26)
    m_chd = _measures(chord_ev, 26)
    m_bas = _measures(bass_ev, 26)

    def render(seq: list[tuple]) -> str:
        xml = ""
        last_onset = None
        for kind, onset, dur, pitch in seq:
            chord = kind == "note" and onset == last_onset
            xml += _note_xml(kind, dur, pitch, chord=chord)
            last_onset = onset
        return xml

    parts = []
    part_defs = [("P1", "竹笛", "G", 2, 73), ("P2", "筝（和声缩谱）", "G", 2, 107),
                 ("P3", "低音", "F", 4, 33)]
    for idx, (pid, name, sign, line, prog) in enumerate(part_defs):
        body = ""
        for m in range(26):
            attrs = ""
            if m == 0:
                attrs = (f"<attributes><divisions>{DIV}</divisions>"
                         "<key><fifths>0</fifths><mode>minor</mode></key>"
                         "<time><beats>4</beats><beat-type>4</beat-type></time>"
                         f"<clef><sign>{sign}</sign><line>{line}</line></clef></attributes>")
            direction = ""
            if idx == 0 and m == 0:
                direction = ("<direction placement=\"above\"><direction-type>"
                             "<words font-weight=\"bold\">第二段 江面·主题（♩=72）</words>"
                             "</direction-type><sound tempo=\"72\"/></direction>")
            if idx == 0 and m == 10:
                direction = ("<direction placement=\"above\"><direction-type>"
                             "<words font-weight=\"bold\">第四段 远山·号角（♩=104）</words>"
                             "</direction-type><sound tempo=\"104\"/></direction>")
            seq = (m_mel, m_chd, m_bas)[idx][m]
            body += (f"<measure number=\"{m + 1}\">{attrs}{direction}"
                     f"{render(seq)}</measure>")
        parts.append(f"<part id=\"{pid}\">{body}</part>")
        part_defs[idx] = (pid, name, sign, line, prog)

    part_list = "".join(
        f"<score-part id=\"{pid}\"><part-name>{escape(name)}</part-name>"
        f"<midi-instrument id=\"{pid}-I1\"><midi-channel>{i + 1}</midi-channel>"
        f"<midi-program>{prog}</midi-program></midi-instrument></score-part>"
        for i, (pid, name, _s, _l, prog) in enumerate(part_defs))

    head = ('<?xml version="1.0" encoding="UTF-8"?>'
            '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
            '"http://www.musicxml.org/dtds/partwise.dtd">'
            '<score-partwise version="4.0">'
            '<work><work-title>湘江一日 · 主题总谱（缩编）</work-title></work>'
            '<movement-title>湘江一日 · 主题总谱（缩编）</movement-title>'
            '<defaults><scaling><millimeters>7.0</millimeters><tenths>40</tenths></scaling>'
            '<page-layout><page-height>1200</page-height><page-width>1697</page-width>'
            '<page-margins type="both"><left-margin>80</left-margin><right-margin>80</right-margin>'
            '<top-margin>80</top-margin><bottom-margin>80</bottom-margin></page-margins>'
            '</page-layout></defaults>'
            '<identification>'
            '<creator type="composer">何利书</creator>'
            '<creator type="arranger">程序化生成（audio_engine/musicxml_export.py）</creator>'
            '<encoding><software>湘江一日 audio_engine</software>'
            '<encoding-date>2026-12-13</encoding-date></encoding>'
            '<rights>原创作品，A 羽五声调式</rights>'
            '</identification>'
            f'<part-list>{part_list}</part-list>')
    return head + "".join(parts) + "</score-partwise>"


if __name__ == "__main__":
    with open("湘江一日_主题总谱.musicxml", "w", encoding="utf-8") as f:
        f.write(build_xml())
    print("ok")
