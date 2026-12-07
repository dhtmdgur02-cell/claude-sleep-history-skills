"""수면용 역사·교양 롱폼 제작 보조 스크립트 공용 함수. 표준 라이브러리만 사용한다."""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

# 수면 낭독 기준 음절/초 (차분한 저음 0.90~0.95배속, 문장 사이 호흡은 pause_sec로 따로 더한다)
SYL_PER_SEC = 4.3
DEFAULT_PAUSE_SEC = 1.2          # 문단 뒤 호흡(초). 대본에 pause_sec가 있으면 그 값을 쓴다
AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".aac", ".flac")
PUNCT = set(" \t\n\r.,!?;:'\"()[]{}·…~-—_/\\|<>@#$%^&*+=`‘’“”→←↑↓※")


def load_json(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str | Path, data: dict) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, p)


def syl_count(text: str) -> int:
    """음절 수 근사. 한글·숫자는 1, 영문은 0.6으로 센다(공백·문장부호 제외)."""
    total = 0.0
    for ch in text:
        if ch in PUNCT:
            continue
        if "가" <= ch <= "힣":
            total += 1.0
        elif ch.isdigit():
            total += 1.0
        elif ch.isalpha():
            total += 0.6
    return int(round(total))


def est_sec(text: str, rate: float = SYL_PER_SEC) -> float:
    """실측 전 길이 추정(초). 호흡(pause_sec)은 포함하지 않는다."""
    return round(syl_count(text) / rate, 3)


def pause_of(paragraph: dict) -> float:
    """문단의 호흡 길이(초). 없으면 기본값."""
    val = paragraph.get("pause_sec", DEFAULT_PAUSE_SEC)
    try:
        val = float(val)
    except (TypeError, ValueError):
        return DEFAULT_PAUSE_SEC
    return max(0.2, min(5.0, val))


def read_env(path: str | Path = ".env") -> None:
    """`.env`를 읽어 환경변수에 넣는다. 이미 있는 값은 덮지 않는다."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def ffprobe_duration(path: str | Path) -> float | None:
    """ffprobe로 실제 길이(초)를 읽는다. 실패하면 None."""
    try:
        out = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            capture_output=True, text=True, timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    raw = out.stdout.strip().splitlines()
    if not raw:
        return None
    try:
        val = float(raw[0])
    except ValueError:
        return None
    return round(val, 3) if val > 0 else None


def ffprobe_size(path: str | Path) -> tuple[int, int] | None:
    """ffprobe로 (width, height)를 읽는다. 실패하면 None."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height",
             "-of", "csv=p=0:s=x", str(path)],
            capture_output=True, text=True, timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    raw = out.stdout.strip().splitlines()
    if not raw:
        return None
    try:
        w, h = raw[0].split("x")[:2]
        return int(w), int(h)
    except (ValueError, IndexError):
        return None


def find_audio(audio_dir: str | Path, file_id: str) -> Path | None:
    for ext in AUDIO_EXTS:
        p = Path(audio_dir) / f"{file_id}{ext}"
        if p.exists() and p.stat().st_size > 0:
            return p
    return None


def frames_for(sec: float, fps: int, extra: int = 0) -> int:
    return int(math.ceil(sec * fps - 1e-9)) + extra


def sec_to_frames(sec: float, fps: int) -> int:
    """초 → 프레임(올림). 호흡 길이 계산용."""
    return int(math.ceil(max(0.0, sec) * fps - 1e-9))


def total_est_sec(script: dict) -> float:
    """대본 전체 추정 길이(초) — 문단 호흡 포함."""
    total = 0.0
    for ch in script["chapters"]:
        for p in ch["paragraphs"]:
            total += est_sec(p.get("tts_text", "")) + pause_of(p)
    return total


def flatten(script: dict):
    """(chapter, paragraph) 순서대로 순회."""
    for ch in script["chapters"]:
        for p in ch["paragraphs"]:
            yield ch, p


def split_sentences(text: str) -> list[str]:
    """낭독 텍스트를 문장 단위로 나눈다(마침표·물음표 뒤 공백)."""
    parts = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    return [p.strip() for p in parts if p.strip()]


def cut_shares(cuts: list[dict]) -> list[float]:
    """컷별 오디오 배분 비율. share가 없으면 균등, 있으면 정규화한다."""
    if not cuts:
        return [1.0]
    raw = []
    for c in cuts:
        try:
            val = float(c.get("share", 0) or 0)
        except (TypeError, ValueError):
            val = 0.0
        raw.append(val if val > 0 else 0.0)
    if sum(raw) <= 0:
        return [1.0 / len(cuts)] * len(cuts)
    total = sum(raw)
    return [r / total for r in raw]


def split_text_by_share(text: str, shares: list[float]) -> list[str]:
    """문단 텍스트를 컷 수만큼 나눈다(자막 싱크용).

    문장 경계를 지키면서 목표 글자 수(shares 비율)에 가장 가까운 곳에서 자른다.
    문장이 하나뿐이면 쉼표, 그것도 없으면 글자 수 비율로 자른다.
    """
    text = " ".join((text or "").split())
    if not text:
        return ["" for _ in shares]
    if len(shares) == 1:
        return [text]

    sentences = split_sentences(text)
    n = len(shares)
    if len(sentences) < n:
        # 문장이 컷보다 적으면 쉼표 절로 한 번 더 나눈다
        clauses: list[str] = []
        for s in sentences or [text]:
            parts = [p.strip() for p in re.split(r"(?<=[,·])\s*", s) if p.strip()]
            clauses.extend(parts or [s])
        sentences = clauses
    if len(sentences) < n:
        return [text] + [""] * (n - 1)

    total_len = sum(len(s) for s in sentences)
    out: list[str] = []
    idx = 0
    acc = 0.0
    for i, share in enumerate(shares):
        acc += share * total_len
        if i == n - 1:
            take = sentences[idx:]
        else:
            take = []
            seen = 0
            while idx + len(take) < len(sentences) - 1:
                nxt = len(sentences[idx + len(take)])
                if seen + nxt / 2 > acc:
                    break
                seen += nxt
                take.append(sentences[idx + len(take)])
            if not take:
                take = [sentences[idx]]
        out.append(" ".join(take))
        idx += len(take)
    return out


def cut_audio_frames(audio_frames: int, shares: list[float]) -> list[int]:
    """컷별 오디오 프레임 — 합이 정확히 audio_frames가 되게 나눈다."""
    n = len(shares)
    if n == 1:
        return [audio_frames]
    frames = [int(round(audio_frames * s)) for s in shares]
    frames[-1] += audio_frames - sum(frames)
    frames = [max(1, f) for f in frames]
    frames[-1] += audio_frames - sum(frames)
    return frames


def paragraph_sec(paragraph: dict) -> float:
    """문단의 추정 길이(초) — 낭독 + 호흡."""
    return est_sec(paragraph.get("tts_text", "")) + pause_of(paragraph)


def die(msg: str, code: int = 2) -> None:
    print(f"오류: {msg}", file=sys.stderr)
    raise SystemExit(code)


def hhmmss(sec: float) -> str:
    sec = max(0, int(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
