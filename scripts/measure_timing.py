#!/usr/bin/env python3
"""오디오 실측(ffprobe) → storyboard.json 생성 — v3 컷(cut) 구조.

  python3 scripts/measure_timing.py --script output/x/script.json \
      --audio output/x/audio --out output/x/storyboard.json

문단 1개 = 오디오 1개, 그 문단의 **컷 1개 = 영상 씬 1개**다.
문단 오디오를 컷 share 비율로 나눠 씬 길이를 만들고, 호흡(pause_sec)은 문단의
마지막 컷에만 붙인다. 그래서 20분 영상이면 50~70개의 씬이 생긴다.

오디오가 없으면 --dry-run으로 음절 기반 추정치를 쓴다(구조 확인용).

이미 만든 storyboard.json이 있으면 씬 id가 같은 bgImage(배경 삽화)를 그대로
가져온다 — ②-5를 다시 돌리지 않아도 된다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    cut_audio_frames, cut_shares, est_sec, ffprobe_duration, find_audio,
    frames_for, load_json, pause_of, save_json, sec_to_frames, split_text_by_share,
    syl_count, total_est_sec,
)

TARGET_MIN_SEC, TARGET_MAX_SEC = 1200, 5400     # 20~90분
CUT_IDEAL_SEC = (15.0, 25.0)                    # 컷 하나가 화면에 머무는 시간
CUT_HARD_MAX_SEC = 34.0                         # 넘으면 게이트 실패(카드가 굳은 화면)


def cut_screen(paragraph: dict, c: dict) -> dict:
    """그 컷의 화면 데이터. 컷에 screen이 없으면 문단 screen을 쓴다."""
    screen = c.get("screen") or paragraph.get("screen") or {"type": "narration"}
    return screen if isinstance(screen, dict) else {"type": "narration"}


def scene_data(paragraph: dict, c: dict) -> dict:
    """screen 데이터 + imagePrompt 통로(gen_images.py가 쓴다)."""
    screen = cut_screen(paragraph, c)
    data = {k: v for k, v in screen.items() if k != "type"}
    prompt = (c.get("image_prompt") or c.get("imagePrompt")
              or paragraph.get("image_prompt") or paragraph.get("imagePrompt"))
    if prompt and not data.get("imagePrompt"):
        data["imagePrompt"] = prompt
    data.pop("image_prompt", None)
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--audio", default=None, help="오디오 폴더 (없으면 --dry-run)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--chapter-gap", type=int, default=60, help="챕터 마지막 컷의 최소 여백 프레임(2초)")
    ap.add_argument("--outro-gap", type=int, default=120, help="아웃트로 마지막 컷 뒤 여백 프레임(4초)")
    ap.add_argument("--audio-base", default=None,
                    help='Remotion public 기준 경로. 기본 "runs/<slug>/audio/"')
    ap.add_argument("--theme", default="ink-ivory")
    ap.add_argument("--bgm", default="assets/bgm/sleep-ambient.mp3")
    ap.add_argument("--bgm-db", type=float, default=-30.0)
    ap.add_argument("--dry-run", action="store_true", help="ffprobe 없이 음절 추정으로 계산")
    ap.add_argument("--lenient", action="store_true", help="총 길이 범위를 경고로만 처리")
    args = ap.parse_args()

    script = load_json(args.script)
    slug = script.get("slug") or "sleep-longform"
    audio_dir = Path(args.audio) if args.audio else None
    if not args.dry_run and (audio_dir is None or not audio_dir.exists()):
        print("오디오 폴더가 없습니다. --audio를 지정하거나 --dry-run을 쓰세요.", file=sys.stderr)
        return 2

    # 이전 storyboard의 bgImage를 id 기준으로 보존한다
    old_images: dict[str, str] = {}
    out_path = Path(args.out)
    if out_path.exists():
        try:
            old = load_json(out_path)
            for ch in old.get("chapters", []):
                for sc in ch.get("scenes", []):
                    if sc.get("bgImage"):
                        old_images[sc.get("id", "")] = sc["bgImage"]
        except (ValueError, OSError):
            old_images = {}

    fps = args.fps
    audio_base = args.audio_base or f"runs/{slug}/audio/"

    chapters_out: list[dict] = []
    cursor = 0
    problems: list[str] = []
    warnings: list[str] = []
    cut_index = 0
    cuts_total = 0
    cut_lens: list[float] = []

    for ch in script["chapters"]:
        ch_id = ch["id"]
        role = ch.get("role", "chapter")
        paras = ch["paragraphs"]

        ch_min_tail = {"outro": args.outro_gap, "chapter": args.chapter_gap}.get(
            role, args.chapter_gap)

        ch_file = None if args.dry_run else find_audio(audio_dir, ch_id)
        chapter_mode = ch_file is not None

        ch_start = cursor
        scenes: list[dict] = []
        ch_cursor = 0

        # 챕터 하나를 한 번에 읽힌 경우: 전체 오디오를 문단 음절 비율로 나눈다
        chapter_audio_frames = 0
        if chapter_mode:
            dur = ffprobe_duration(ch_file)
            if dur is None:
                problems.append(f"{ch_id}: 오디오 길이를 읽지 못했습니다 ({ch_file.name})")
                dur = sum(est_sec(p["tts_text"]) for p in paras)
            chapter_audio_frames = frames_for(dur, fps, 0)
            weights = [max(1, syl_count(p["tts_text"])) for p in paras]
            wsum = sum(weights)
            used = 0
            para_frames: list[int] = []
            for i, p in enumerate(paras):
                if i == len(paras) - 1:
                    para_frames.append(max(1, chapter_audio_frames - used))
                else:
                    d = max(1, int(round(chapter_audio_frames * weights[i] / wsum)))
                    para_frames.append(d)
                used += para_frames[-1]
        else:
            para_frames = []

        for i, p in enumerate(paras):
            pid = p["id"]
            cuts = p.get("cuts") or [{"id": f"{pid}c1", "image_prompt": p.get("image_prompt", "")}]
            shares = cut_shares(cuts)
            texts = split_text_by_share(p.get("display_text", ""), shares)
            is_last_para = i == len(paras) - 1

            # 이 문단의 오디오 전체 길이(프레임)
            if chapter_mode:
                para_audio = para_frames[i]
                audio_name = ch_file.name
                audio_offset_base = sum(para_frames[:i])
                src = ch_file
            else:
                src = None
                if not args.dry_run:
                    src = find_audio(audio_dir, pid)
                    if src is None:
                        problems.append(f"{pid}: 오디오 파일 없음")
                if src is not None:
                    dur = ffprobe_duration(src)
                    if dur is None:
                        problems.append(f"{pid}: 길이를 읽지 못했습니다 ({src.name})")
                        dur = est_sec(p["tts_text"])
                else:
                    dur = est_sec(p["tts_text"])
                para_audio = frames_for(dur, fps, 0)
                audio_name = src.name if src is not None else f"{pid}.mp3"
                audio_offset_base = 0

            part_frames = cut_audio_frames(para_audio, shares)
            offset = 0
            for ci, (c, part, text) in enumerate(zip(cuts, part_frames, texts)):
                is_last_cut = ci == len(cuts) - 1
                tail = 0
                if is_last_cut:
                    tail = sec_to_frames(pause_of(p), fps)
                    if is_last_para:
                        tail = max(tail, ch_min_tail)
                frames = part + tail
                sid = c.get("id") or f"{pid}c{ci + 1}"
                screen = cut_screen(p, c)
                scenes.append({
                    "id": sid,
                    "cutIndex": cut_index,
                    "type": screen.get("type", "narration"),
                    "startFrame": ch_start + ch_cursor,
                    "durationInFrames": frames,
                    "audio": audio_name,
                    "audioStartFrame": audio_offset_base + offset,
                    "audioFrames": part,
                    "pauseSec": round(pause_of(p), 2) if is_last_cut else 0.0,
                    "caption": (c.get("caption") or p.get("caption") or ""),
                    "captionText": text,
                    "imagePrompt": (c.get("image_prompt") or c.get("imagePrompt")
                                    or p.get("image_prompt") or p.get("imagePrompt") or ""),
                    "displayText": p.get("display_text", ""),
                    "data": scene_data(p, c),
                })
                if c.get("motion"):
                    scenes[-1]["motion"] = c["motion"]
                if c.get("particle"):
                    scenes[-1]["particle"] = c["particle"]
                if old_images.get(sid):
                    scenes[-1]["bgImage"] = old_images[sid]

                ch_cursor += frames
                offset += part
                cut_index += 1
                cut_lens.append(frames / fps)

            cuts_total += len(cuts)

        chapters_out.append({
            "id": ch_id,
            "role": role,
            "title": ch["title"],
            "startFrame": ch_start,
            "durationInFrames": ch_cursor,
            "scenes": scenes,
        })
        cursor += ch_cursor

    for sc in [s for ch in chapters_out for s in ch["scenes"]]:
        secs = sc["durationInFrames"] / fps
        if secs > CUT_HARD_MAX_SEC:
            warnings.append(f"{sc['id']}: 컷이 {secs:.1f}초 — 15~25초로 쪼개세요")
        elif secs > CUT_IDEAL_SEC[1]:
            warnings.append(f"{sc['id']}: 컷이 {secs:.1f}초 — 25초 초과")
        elif secs < CUT_IDEAL_SEC[0]:
            warnings.append(f"{sc['id']}: 컷이 {secs:.1f}초 — 15초 미만")

    board = {
        "version": 3,
        "meta": {
            "title": script.get("title", ""),
            "slug": slug,
            "frame": script.get("frame", ""),
            "fps": fps,
            "width": 1920,
            "height": 1080,
            "totalFrames": cursor,
            "totalSec": round(cursor / fps, 3),
            "audioBase": audio_base,
            "theme": args.theme,
            "targetRuntimeSec": script.get("target_runtime_sec", 0),
            "generatedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "estimated": bool(args.dry_run),
            "template": bool(script.get("_template")),
            "thumbnail": {
                "line1": (script.get("youtube", {}).get("thumb", {}) or {}).get("line1", ""),
                "line2": (script.get("youtube", {}).get("thumb", {}) or {}).get("line2", ""),
            },
        },
        "chapters": chapters_out,
        "bgm": {
            "file": args.bgm,
            "startDb": args.bgm_db,
            "duck": {"threshold": 0.03, "ratio": 3, "attackMs": 120, "releaseMs": 1500},
            "license": "직접 표기: 출처/라이선스",
        },
        "disclaimer": script.get("disclaimer", ""),
    }

    save_json(args.out, board)

    avg_cut = (sum(cut_lens) / len(cut_lens)) if cut_lens else 0.0
    print(f"\n{board['meta']['title']}")
    print(f"총 {cursor}프레임 / {cursor / fps / 60:.1f}분 ({cursor / fps:.1f}초), fps {fps}")
    print(f"컷 {cuts_total}개 · 평균 {avg_cut:.1f}초 (목표 15~25초)")
    print("-" * 68)
    for ch in chapters_out:
        st = ch["startFrame"] / fps
        print(f"{int(st) // 60:02d}:{int(st) % 60:02d}  [{ch['role']:7s}] {ch['title']}  "
              f"({ch['durationInFrames'] / fps / 60:.1f}분, 컷 {len(ch['scenes'])})")
    print("-" * 68)
    if args.dry_run:
        print(f"참고: 음절 추정 {total_est_sec(script) / 60:.1f}분 · 실측 전 값입니다")
    if old_images:
        print(f"이전 storyboard에서 배경 삽화 {sum(1 for c in chapters_out for s in c['scenes'] if s.get('bgImage'))}개 경로를 이어받았습니다")
    print(f"storyboard: {args.out}")

    for w in warnings:
        print(f"경고: {w}")
    for p in problems:
        print(f"오류: {p}", file=sys.stderr)

    if problems:
        return 2
    if board["meta"]["template"]:
        print("템플릿 파일 — 길이 게이트 생략")
        return 0
    if not args.lenient and not (TARGET_MIN_SEC <= cursor / fps <= TARGET_MAX_SEC):
        print(f"길이 범위 이탈: {cursor / fps / 60:.1f}분 "
              f"(허용 {TARGET_MIN_SEC // 60}~{TARGET_MAX_SEC // 60}분). "
              f"대본을 조정한 뒤 다시 실행하세요.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
