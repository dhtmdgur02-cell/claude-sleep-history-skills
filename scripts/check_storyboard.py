#!/usr/bin/env python3
"""storyboard.json 일관성 게이트 — v3 컷 구조.

  python3 scripts/check_storyboard.py output/x/storyboard.json
  python3 scripts/check_storyboard.py output/x/storyboard.json --require-images

검사 항목
  · 프레임 합계·구간 연속성·오디오 파일 존재(문단별/챕터별 모두)
  · 컷 길이 15~25초(34초 초과는 오류)
  · 컷 수가 영상 길이에 맞는가 (20분 → 50~70컷)
  · 각 컷의 imagePrompt·bgImage (--require-images면 bgImage 없음이 오류)
  · 컷이 같은 오디오 파일을 순서대로 나눠 쓰는가(audioStartFrame 누적)

종료코드 0=통과.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import find_audio, load_json  # noqa: E402

SCENE_TYPES = {
    "narration", "chapter_title", "history_timeline", "figure_portrait",
    "classic_quote", "map_summary", "key_facts", "closing_reflection",
    "evidence_card", "timeline_inset", "map_inset",
}
THEMES = {"ink-ivory", "ink-gold"}
MIN_SEC, MAX_SEC = 1200, 5400        # 20~90분
CUT_MIN, CUT_MAX = 15.0, 25.0
CUT_WARN_MIN, CUT_WARN_MAX = 13.0, 28.0
CUT_HARD_MAX = 34.0
CUT_ABS_MIN = 8.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("--audio-dir", default=None)
    ap.add_argument("--require-images", action="store_true",
                    help="②-5 이후 검수: bgImage가 없는 컷을 오류로 처리")
    args = ap.parse_args()

    b = load_json(args.storyboard)
    errors: list[str] = []
    warns: list[str] = []

    meta = b.get("meta") or {}
    fps = meta.get("fps", 30)
    for k in ("title", "fps", "width", "height", "totalFrames", "audioBase", "theme"):
        if k not in meta:
            errors.append(f"meta.{k} 없음")
    if meta.get("width") != 1920 or meta.get("height") != 1080:
        errors.append("1920×1080이 아님")
    if meta.get("theme") and meta["theme"] not in THEMES:
        errors.append(f"theme '{meta['theme']}' 사용 불가 (가능: {', '.join(sorted(THEMES))})")
    if not isinstance(fps, (int, float)) or fps <= 0:
        errors.append("meta.fps 오류")
        fps = 30

    total = 0
    n_scenes = 0
    n_cards = 0
    n_missing_img = 0
    n_missing_prompt = 0
    cut_lens: list[float] = []
    prev_audio: str | None = None
    prev_audio_end = 0

    for ch in b.get("chapters", []):
        cid = ch.get("id", "?")
        if ch.get("startFrame") != total:
            errors.append(f"{cid}: startFrame {ch.get('startFrame')} ≠ 누적 {total}")
        if not ch.get("title"):
            errors.append(f"{cid}: title 없음")
        ch_frames = 0
        prev_audio = None
        for sc in ch.get("scenes", []):
            sid = sc.get("id", "?")
            n_scenes += 1
            if sc.get("startFrame") != total + ch_frames:
                errors.append(f"{sid}: startFrame {sc.get('startFrame')} ≠ 누적 {total + ch_frames}")
            stype = sc.get("type")
            if stype not in SCENE_TYPES:
                errors.append(f"{sid}: type '{stype}' 사용 불가")
            elif stype not in ("narration", "chapter_title"):
                n_cards += 1

            d = sc.get("durationInFrames", 0)
            if not isinstance(d, int) or d <= 0:
                errors.append(f"{sid}: durationInFrames 오류")
            else:
                secs = d / fps
                cut_lens.append(secs)
                if secs > CUT_HARD_MAX:
                    errors.append(f"{sid}: 컷 {secs:.1f}초 — 34초 초과(15~25초로 쪼개세요)")
                elif secs > CUT_WARN_MAX:
                    warns.append(f"{sid}: 컷 {secs:.1f}초 — 25초 초과")
                elif secs < CUT_ABS_MIN:
                    warns.append(f"{sid}: 컷 {secs:.1f}초 — too short")
                elif secs < CUT_WARN_MIN:
                    warns.append(f"{sid}: 컷 {secs:.1f}초 — 15초 미만")

            if not sc.get("audio"):
                errors.append(f"{sid}: audio 없음")
            if sc.get("audioFrames", d) > d:
                errors.append(f"{sid}: audioFrames가 컷 길이보다 김")
            if "pauseSec" not in sc:
                warns.append(f"{sid}: pauseSec 없음 (measure_timing.py로 다시 생성하세요)")
            if "captionText" not in sc:
                warns.append(f"{sid}: captionText 없음 — SRT가 문단 전체를 한 컷에 몰아넣습니다")

            # 같은 오디오 파일을 순서대로 나눠 쓰는가
            audio = sc.get("audio")
            start = sc.get("audioStartFrame", 0)
            if audio and prev_audio == audio:
                if start != prev_audio_end:
                    errors.append(f"{sid}: audioStartFrame {start} ≠ 이전 컷 끝 {prev_audio_end}")
            elif audio and start != 0 and not prev_audio:
                warns.append(f"{sid}: audioStartFrame {start} — 문단 첫 컷은 0이어야 합니다")
            if audio:
                prev_audio = audio
                prev_audio_end = start + sc.get("audioFrames", d)

            if not sc.get("imagePrompt"):
                n_missing_prompt += 1
            if not sc.get("bgImage"):
                n_missing_img += 1
                if args.require_images:
                    errors.append(f"{sid}: bgImage 없음 — gen_images.py를 먼저 실행하세요")
            if sc.get("bgImage") and not str(sc["bgImage"]).startswith("images/"):
                warns.append(f"{sid}: bgImage '{sc['bgImage']}' — 'images/<슬러그>/<파일>' 형식 권장")

            if args.audio_dir:
                if find_audio(args.audio_dir, sid) is None and \
                   find_audio(args.audio_dir, Path(str(audio or '')).stem) is None:
                    errors.append(f"{sid}: 오디오 파일 없음 ({audio})")
            ch_frames += d

        if ch_frames != ch.get("durationInFrames"):
            errors.append(f"{cid}: 컷 합 {ch_frames} ≠ 챕터 길이 {ch.get('durationInFrames')}")
        total += ch_frames

    if total != meta.get("totalFrames"):
        errors.append(f"컷 합 {total} ≠ meta.totalFrames {meta.get('totalFrames')}")
    if len(b.get("chapters", [])) < 2:
        errors.append("챕터가 2개 미만입니다")

    sec = total / fps
    is_tpl = bool(meta.get("template"))
    print(f"{meta.get('title', '')}")
    print(f"{len(b.get('chapters', []))}챕터 · {n_scenes}컷(카드 {n_cards}) · {sec / 60:.1f}분 "
          f"({total}프레임 @ {fps}fps) · 테마 {meta.get('theme', '?')}")
    if cut_lens:
        print(f"  컷 평균 {sum(cut_lens) / len(cut_lens):.1f}초 (목표 15~25초) · "
              f"최단 {min(cut_lens):.1f}s · 최장 {max(cut_lens):.1f}s")

    if not is_tpl and sec > 0:
        lo, hi = sec / 26, sec / 13
        if not (lo <= n_scenes <= hi):
            warns.append(f"컷 {n_scenes}개 — {sec / 60:.0f}분 영상 권장 {int(lo)}~{int(hi)}컷")
        if n_scenes < sec / 40:
            errors.append(f"컷 {n_scenes}개 — 컷이 너무 적습니다(15~25초당 1컷)")
    if n_cards and n_scenes and n_cards / n_scenes > 0.6:
        warns.append(f"카드 컷이 {n_cards}/{n_scenes} — narration 컷을 6할 이상 두세요")

    tb = meta.get("thumbnail") or {}
    for key in ("line1", "line2"):
        line = (tb.get(key) or "").strip()
        if line and not (4 <= sum(1 for c in line if not c.isspace()) <= 11):
            warns.append(f"meta.thumbnail.{key} '{line}' — 6~10자 권장")

    if meta.get("template"):
        print("템플릿 파일 — 길이 게이트는 건너뜁니다(실제 storyboard는 20~90분).")
    elif sec > MAX_SEC:
        errors.append(f"길이 {sec / 60:.1f}분 — 90분 초과")
    elif sec < MIN_SEC:
        warns.append(f"길이 {sec / 60:.1f}분 — 20분 미만")

    if n_missing_img:
        print(f"  배경 삽화 없음 {n_missing_img}/{n_scenes}컷 — ②-5 gen_images.py가 채웁니다")
    if n_missing_prompt:
        warns.append(f"imagePrompt 없는 컷 {n_missing_prompt}개 — 씬과 그림이 어긋날 수 있습니다")

    for w in warns:
        print(f"경고: {w}")
    for e in errors:
        print(f"오류: {e}", file=sys.stderr)
    if errors:
        print(f"\n실패: 오류 {len(errors)}건", file=sys.stderr)
        return 1
    print(f"통과 (경고 {len(warns)}건)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
