#!/usr/bin/env python3
"""환경 점검 — 렌더 전에 무엇이 빠졌는지 한 번에 본다.

  python3 scripts/check_env.py

필수: python3.10+, ffmpeg, ffprobe, node 18+, npx, video/node_modules
권장: video/public/fonts/Pretendard-*.otf, .env(TTS 키)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ok = True


def say(state: str, label: str, detail: str = "") -> None:
    print(f"  [{state}] {label}" + (f" — {detail}" if detail else ""))


def version(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        line = (out.stdout or out.stderr).strip().splitlines()
        return line[0] if line else "?"
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "?"


def main() -> int:
    global ok
    print("환경 점검")

    major, minor = sys.version_info[:2]
    if (major, minor) >= (3, 10):
        say("OK", "python", f"{major}.{minor}")
    else:
        say("FAIL", "python", f"{major}.{minor} — 3.10 이상 필요")
        ok = False

    for cmd in ("ffmpeg", "ffprobe"):
        path = shutil.which(cmd)
        if path:
            say("OK", cmd, version([cmd, "-version"]))
        else:
            say("FAIL", cmd, "PATH에 없음 — https://ffmpeg.org")
            ok = False

    node = shutil.which("node")
    npx = shutil.which("npx")
    if node:
        v = version([node, "-v"]).lstrip("v")
        try:
            node_major = int(v.split(".")[0])
        except ValueError:
            node_major = 0
        if node_major >= 18:
            say("OK", "node", v)
        else:
            say("FAIL", "node", f"{v} — 18 이상 필요")
            ok = False
    else:
        say("WARN", "node", "PATH에 없음 — 예시 파일 검사는 되지만 렌더·썸네일 합성은 안 됩니다")
    if npx:
        say("OK", "npx", npx)
    elif node:
        say("WARN", "npx", "없음 — npm과 함께 설치되는 것이 보통입니다")

    modules = ROOT / "video" / "node_modules"
    if modules.exists():
        say("OK", "video/node_modules", "설치됨")
    else:
        say("WARN", "video/node_modules", "없음 — `cd video && npm install`")

    fonts_dir = ROOT / "video" / "public" / "fonts"
    fonts = sorted(p.name for p in fonts_dir.glob("Pretendard-*.otf")) if fonts_dir.exists() else []
    if len(fonts) >= 3:
        say("OK", "Pretendard", ", ".join(fonts))
    else:
        say("WARN", "Pretendard", f"{len(fonts)}개 — 한글이 □□□로 나올 수 있습니다(README 2-3절)")

    env = ROOT / ".env"
    if env.exists():
        text = env.read_text(encoding="utf-8", errors="ignore")
        keys = [k for k in ("ELEVENLABS_API_KEY", "GEMINI_API_KEY",
                            "POLLINATIONS_API_KEY", "HUGGINGFACE_API_KEY") if f"{k}=" in text]
        say("OK", ".env", f"{len(keys)}개 키 항목" if keys else "키 항목 없음")
    else:
        say("WARN", ".env", "없음 — TTS·이미지 키를 넣으세요")

    git = shutil.which("git")
    say("OK" if git else "WARN", "git", git or "없음(클론·버전관리 불가)")

    print("\n" + ("필수 항목 통과" if ok else "필수 항목 누락 — 위 FAIL을 해결하세요"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
