#!/usr/bin/env python3
"""문단별(또는 챕터별) TTS 생성 — ElevenLabs / Gemini. 수면 낭독 프리셋.

  set -a; source .env; set +a

  # 발음 확인용 1개
  python3 scripts/tts.py --script script.json --out audio --only ch00_p01

  # 전체
  python3 scripts/tts.py --script script.json --out audio

  # 네트워크 없이 계획만
  python3 scripts/tts.py --script script.json --out audio --dry-run

같은 텍스트·목소리·모델이면 기존 파일을 재사용한다(과금 절약). --force로 강제 재생성.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    SYL_PER_SEC, est_sec, load_json, pause_of, read_env, save_json, syl_count,
)

ELEVEN_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRY_DELAYS = (2, 6, 15)

# 수면 낭독 기본값 — 낮고 고른 톤, 천천히, 감정 기복 없이
DEFAULT_SPEED = "0.92"
DEFAULT_STABILITY = "0.68"
DEFAULT_GEMINI_STYLE = "차분하고 낮은 목소리로, 아주 천천히, 감정을 누르고 낭독합니다."


def build_tasks(script: dict, mode: str) -> list[dict]:
    """[{id, text, prev, next}] 생성 목록."""
    tasks: list[dict] = []
    for ch in script["chapters"]:
        paras = ch["paragraphs"]
        if mode == "chapter":
            text = " ".join(p["tts_text"].strip() for p in paras)
            tasks.append({
                "id": ch["id"],
                "text": text,
                "prev": "",
                "next": "",
                "paras": [p["id"] for p in paras],
            })
        else:
            for i, p in enumerate(paras):
                tasks.append({
                    "id": p["id"],
                    "text": p["tts_text"].strip(),
                    "prev": paras[i - 1]["tts_text"].strip()[-1500:] if i > 0 else "",
                    "next": paras[i + 1]["tts_text"].strip()[:1500] if i + 1 < len(paras) else "",
                    "paras": [p["id"]],
                })
    return tasks


def job_hash(provider: str, model: str, voice: str, text: str, speed: str) -> str:
    raw = f"{provider}|{model}|{voice}|{speed}|{text}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:16]


def http_json(url: str, body: dict, headers: dict, timeout: int = 300) -> bytes:
    req = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def eleven(text: str, prev: str, nxt: str, path: Path, speed: str) -> None:
    key = os.environ.get("ELEVENLABS_API_KEY")
    voice = os.environ.get("ELEVENLABS_VOICE_ID")
    model = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    if not key or not voice:
        raise SystemExit("ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID 가 없습니다.")

    body: dict = {"text": text, "model_id": model}
    v3 = model.startswith("eleven_v3")
    if not v3:
        settings = {
            "stability": float(os.environ.get("ELEVEN_STABILITY", DEFAULT_STABILITY)),
            "similarity_boost": 0.75,
            "style": float(os.environ.get("ELEVEN_STYLE", "0")),
            # 수면 낭독은 존재감을 낮춘다: 부스트를 끄면 고음이 덜 튄다
            "use_speaker_boost": os.environ.get("ELEVEN_SPEAKER_BOOST", "false").lower() == "true",
        }
        if speed:
            settings["speed"] = float(speed)
        body["voice_settings"] = settings
        if prev:
            body["previous_text"] = prev
        if nxt:
            body["next_text"] = nxt

    url = ELEVEN_URL.format(voice_id=voice) + "?output_format=mp3_44100_128"
    data = http_json(url, body, {"xi-api-key": key, "Accept": "audio/mpeg"})
    if not data or data[:4] == b'{"e':
        raise RuntimeError(f"예상치 못한 응답: {data[:200]!r}")
    path.write_bytes(data)


def gemini(text: str, path: Path) -> None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY 가 없습니다.")
    model = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    voice = os.environ.get("GEMINI_VOICE", "Kore")
    style = os.environ.get("GEMINI_STYLE", DEFAULT_GEMINI_STYLE).strip()
    prompt = f"{style} {text}".strip() if style else text

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}},
            },
        },
    }
    url = GEMINI_URL.format(model=model) + f"?key={key}"
    raw = http_json(url, body, {})
    resp = json.loads(raw)
    try:
        inline = resp["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(inline["data"])
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"오디오 응답 없음: {json.dumps(resp, ensure_ascii=False)[:300]}") from e

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(pcm)


def with_retry(fn, label: str) -> None:
    last: Exception | None = None
    for attempt, delay in enumerate((0,) + RETRY_DELAYS):
        if delay:
            print(f"    재시도 {attempt}/{len(RETRY_DELAYS)} — {delay}s 대기")
            time.sleep(delay)
        try:
            fn()
            return
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            last = RuntimeError(f"HTTP {e.code}: {detail}")
            if e.code in (401, 402, 403):
                raise SystemExit(f"{label}: {last} — 키·크레딧을 확인하세요.") from e
            if e.code == 429 or 500 <= e.code < 600:
                continue
            raise
        except (urllib.error.URLError, TimeoutError, RuntimeError) as e:
            last = e
            continue
    raise RuntimeError(f"{label}: 재시도 실패 — {last}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--out", required=True, help="오디오 출력 폴더")
    ap.add_argument("--provider", choices=["elevenlabs", "gemini"], default=None)
    ap.add_argument("--mode", choices=["paragraph", "chapter"], default="paragraph")
    ap.add_argument("--only", action="append", default=[], help="특정 id만 (여러 번 사용)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sleep", type=float, default=0.8)
    ap.add_argument("--env", default=".env")
    args = ap.parse_args()

    read_env(args.env)
    provider = args.provider or os.environ.get("TTS_PROVIDER") or (
        "elevenlabs" if os.environ.get("ELEVENLABS_API_KEY") else
        "gemini" if os.environ.get("GEMINI_API_KEY") else ""
    )
    if not provider and not args.dry_run:
        print("TTS_PROVIDER 또는 API 키가 없습니다. .env를 확인하세요.", file=sys.stderr)
        return 2

    if provider == "elevenlabs":
        model = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
        voice = os.environ.get("ELEVENLABS_VOICE_ID", "")
        speed = os.environ.get("ELEVEN_SPEED", DEFAULT_SPEED).strip()
        ext = ".mp3"
    else:
        model = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
        voice = os.environ.get("GEMINI_VOICE", "Kore")
        speed = ""          # Gemini는 속도 파라미터 대신 스타일 문장으로 조절한다
        ext = ".wav"

    script = load_json(args.script)
    tasks = build_tasks(script, args.mode)
    if args.only:
        wanted = set(args.only)
        tasks = [t for t in tasks if t["id"] in wanted]
        missing = wanted - {t["id"] for t in tasks}
        if missing:
            print(f"경고: 찾지 못한 id {sorted(missing)}", file=sys.stderr)
    if args.limit:
        tasks = tasks[: args.limit]
    if not tasks:
        print("생성할 항목이 없습니다.", file=sys.stderr)
        return 2

    # 발음 사고를 미리 막는다: 숫자·영문 약어가 남아 있으면 알린다
    for t in tasks:
        if re.search(r"\d|[A-Z]{2,}", t["text"]):
            print(f"경고: {t['id']} tts_text에 숫자/영문 약어가 남아 있습니다 — "
                  f"한글 읽기로 바꾸면 발음이 안정됩니다", file=sys.stderr)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / "_cache.json"
    cache = load_json(cache_path) if cache_path.exists() else {}

    print(f"provider={provider} mode={args.mode} model={model} "
          f"voice={voice or '(기본)'} speed={speed or '(스타일 문장)'}")
    print(f"항목 {len(tasks)}개 → {out_dir}")

    total_syl = 0
    total_pause = 0.0
    made = cached = 0
    failures: list[str] = []

    # 문단 id → pause_sec (요약 계산용)
    pause_by_id = {p["id"]: pause_of(p) for ch in script["chapters"] for p in ch["paragraphs"]}

    for i, t in enumerate(tasks, 1):
        text = t["text"]
        total_syl += syl_count(text)
        total_pause += sum(pause_by_id.get(pid, 0.0) for pid in t["paras"])
        path = out_dir / f"{t['id']}{ext}"
        h = job_hash(provider, model, voice, text, speed)
        head = f"[{i:02d}/{len(tasks)}] {t['id']} {len(text)}자"

        if not args.dry_run and not args.force and path.exists() and cache.get(t["id"]) == h:
            print(f"{head} — 캐시 사용")
            cached += 1
            continue
        if args.dry_run:
            print(f"{head} — (dry-run) 약 {est_sec(text):.1f}초 예상")
            continue

        try:
            if provider == "elevenlabs":
                with_retry(lambda: eleven(text, t["prev"], t["next"], path, speed), t["id"])
            else:
                with_retry(lambda: gemini(text, path), t["id"])
        except RuntimeError as e:
            print(f"{head} — 실패: {e}", file=sys.stderr)
            failures.append(t["id"])
            continue

        cache[t["id"]] = h
        save_json(cache_path, cache)
        made += 1
        size_kb = path.stat().st_size / 1024
        print(f"{head} — 완료 {size_kb:.0f}KB, 약 {est_sec(text):.1f}초 예상")
        if args.sleep:
            time.sleep(args.sleep)

    est = total_syl / SYL_PER_SEC + total_pause
    print(f"\n생성 {made} · 캐시 {cached} · 실패 {len(failures)} · "
          f"입력 {total_syl}음절 (호흡 포함 약 {est / 60:.1f}분)")
    if failures:
        print(f"실패 목록: {failures}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
