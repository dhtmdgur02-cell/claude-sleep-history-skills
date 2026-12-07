#!/usr/bin/env python3
"""storyboard.json → 유튜브용 .srt (수면용 장편)

  python3 scripts/make_srt.py --storyboard storyboard.json --out out/final.srt

컷(15~25초)의 실측 오디오 구간을 문장 단위로 나눠 큐를 만든다.
v3 storyboard는 컷마다 `captionText`(그 컷이 읽는 문장)를 갖고 있으므로,
문단을 여러 컷으로 나눠도 자막이 컷 밖으로 새지 않는다.
한 큐는 2줄 × 22자 이내. 문단 호흡(pauseSec) 구간에는 자막을 넣지 않는다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load_json, srt_time  # noqa: E402

MAX_LINE = 22
CUE_MAX = MAX_LINE * 2       # 한 큐 최대 글자(2줄)
MIN_SEC = 1.4                # 수면 시청자는 자막을 빨리 읽지 않는다 — 너무 짧은 큐는 합친다


def wrap_two_lines(text: str) -> str:
    """한 큐를 균형 잡힌 2줄로 나눈다. 한 줄에 들어가면 그대로."""
    text = text.strip()
    if len(text) <= MAX_LINE:
        return text
    words = text.split()
    if len(words) < 2:
        return text
    best, best_diff = "", 10**9
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) > MAX_LINE or len(b) > MAX_LINE:
            continue
        diff = abs(len(a) - len(b))
        if diff < best_diff:
            best, best_diff = f"{a}\n{b}", diff
    return best or text


def split_long_clause(clause: str) -> list[str]:
    """2줄로도 안 들어가는 긴 절을 단어 경계에서 균형 있게 쪼갠다."""
    words = clause.split()
    pieces: list[str] = []
    buf: list[str] = []
    for w in words:
        if buf and len(" ".join(buf + [w])) > CUE_MAX:
            pieces.append(" ".join(buf))
            buf = [w]
        else:
            buf.append(w)
    if buf:
        pieces.append(" ".join(buf))
    return [wrap_two_lines(p) for p in pieces]


def split_cues(text: str) -> list[str]:
    """문장 → 큐. 긴 문장은 쉼표 경계에서 나눈다."""
    text = " ".join(text.split())
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    cues: list[str] = []
    for s in sentences:
        if len(s) <= CUE_MAX:
            cues.append(wrap_two_lines(s))
            continue
        clauses = [c for c in re.split(r"(?<=[,·])\s*", s) if c]
        buf = ""
        for c in clauses:
            joined = f"{buf} {c}".strip()
            if len(joined) <= CUE_MAX:
                buf = joined
            else:
                if buf:
                    cues.append(wrap_two_lines(buf))
                buf = ""
                if len(c) <= CUE_MAX:
                    buf = c
                else:
                    cues.extend(split_long_clause(c))
        if buf:
            cues.append(wrap_two_lines(buf))
    cues = [c for c in cues if c.strip()]
    # 12자 미만의 토막 큐("1444년 봄,")는 다음 큐와 합친다 — 자막이 깜빡이듯 바뀌지 않게
    merged: list[str] = []
    for c in cues:
        if merged and len(merged[-1].replace("\n", " ")) < 12:
            merged[-1] = merged[-1].replace("\n", " ") + " " + c.replace("\n", " ")
        else:
            merged.append(c)
    return [wrap_two_lines(c) if "\n" not in c else c for c in merged]


def timed_cues(cues: list[str], start: float, end: float) -> list[tuple[float, float, str]]:
    """글자 수 비율로 큐 구간을 나눈다. 큐 사이 간격 없이 이어 붙인다(수면 시청 부담 감소)."""
    total = max(0.6, end - start)
    while len(cues) > 1 and total / len(cues) < MIN_SEC:
        merged: list[str] = []
        i = 0
        while i < len(cues):
            if i + 1 < len(cues):
                merged.append(cues[i].replace("\n", " ") + " " + cues[i + 1].replace("\n", " "))
                i += 2
            else:
                merged.append(cues[i])
                i += 1
        cues = merged
    if not cues:
        return []

    weights = [max(1, len(c.replace("\n", ""))) for c in cues]
    wsum = sum(weights)
    out: list[tuple[float, float, str]] = []
    t = start
    for i, c in enumerate(cues):
        if i == len(cues) - 1:
            e = end
        else:
            e = t + total * weights[i] / wsum
        out.append((t, e, c))
        t = e
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-tail", action="store_true",
                    help="씬 끝 호흡(pauseSec)까지 큐 시간에 포함(기본은 오디오 끝까지만)")
    args = ap.parse_args()

    b = load_json(args.storyboard)
    fps = b["meta"]["fps"]

    entries: list[tuple[float, float, str]] = []
    for ch in b["chapters"]:
        for sc in ch["scenes"]:
            # v3: 컷(cut)마다 나눈 captionText를 우선 쓴다. 없으면 문단 전체(displayText).
            text = (sc.get("captionText") or sc.get("displayText") or "").strip()
            if not text:
                continue
            start = sc["startFrame"] / fps
            if args.keep_tail:
                dur = sc["durationInFrames"] / fps
            else:
                dur = sc.get("audioFrames", sc["durationInFrames"]) / fps
            entries.extend(timed_cues(split_cues(text), start, start + max(0.6, dur)))

    # 큐가 겹치지 않게 정리
    cleaned: list[tuple[float, float, str]] = []
    for i, (s, e, t) in enumerate(entries):
        if i + 1 < len(entries) and e > entries[i + 1][0]:
            e = max(s + 0.5, entries[i + 1][0] - 0.02)
        if e > s:
            cleaned.append((s, e, t))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for i, (s, e, txt) in enumerate(cleaned, 1):
            f.write(f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{txt}\n\n")

    print(f"{len(cleaned)}개 큐 → {out}")
    if cleaned:
        print(f"첫 큐 {srt_time(cleaned[0][0])} · 마지막 큐 {srt_time(cleaned[-1][1])} "
              f"(영상 {b['meta']['totalSec']:.1f}초)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
