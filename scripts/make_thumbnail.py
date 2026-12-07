#!/usr/bin/env python3
"""16:9 썸네일 만들기 — AI 배경(thumbPrompt) + 2줄 문구를 Remotion으로 합성.

  # 배경 생성 + 문구 합성 한 번에
  python3 scripts/make_thumbnail.py --script output/x/script.json \
      --storyboard output/x/storyboard.json --out output/x/out/thumbnail.jpg

  # 배경은 이미 있고 문구만 다시 합성
  python3 scripts/make_thumbnail.py ... --no-generate

  # 네트워크·렌더 없이 props만 확인(테스트)
  python3 scripts/make_thumbnail.py ... --text-only

동작
  1) script.json의 youtube.thumb.prompt로 1280×720 배경을 만든다(없으면 재사용)
     → video/public/images/<slug>/_thumbnail.jpg, storyboard.meta.thumbnail.bgImage에 기록
  2) 문구(props)를 <out>.props.json에 쓴다
  3) video/에서 `npx remotion still src/index.ts Thumbnail`로 문구를 얹는다
     (node·npx가 없거나 렌더가 실패하면 배경만 남기고 명령을 알려 준다)

문구 규칙(v3): 최대 2줄 · 줄당 6~10자 · "수면 낭독/잠들기 전" 같은 설명형 부제 금지.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_images  # noqa: E402
from common import (  # noqa: E402
    die, ffprobe_size, load_json, read_env, save_json,
)

BANNED_THUMB = ["수면 낭독", "수면낭독", "잠들기 전", "잠들기전", "자면서 듣는", "오디오북"]


def korean_len(text: str) -> int:
    return sum(1 for ch in text if not ch.isspace())


def main() -> int:
    ap = argparse.ArgumentParser(description="썸네일(16:9) 배경 + 2줄 문구 합성")
    ap.add_argument("--script", required=True)
    ap.add_argument("--storyboard", default=None)
    ap.add_argument("--out", required=True, help="최종 썸네일 경로 (예: output/x/out/thumbnail.jpg)")
    ap.add_argument("--images-dir", default=None,
                    help="배경 저장 폴더 (기본 video/public/images/<slug>)")
    ap.add_argument("--video-dir", default="video", help="Remotion 프로젝트 폴더")
    ap.add_argument("--provider", choices=["pollinations", "huggingface"], default="pollinations")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--force", action="store_true", help="배경을 다시 생성")
    ap.add_argument("--no-generate", action="store_true", help="배경 생성 생략(있는 파일 사용)")
    ap.add_argument("--no-render", action="store_true", help="Remotion 합성 생략(props만)")
    ap.add_argument("--text-only", action="store_true",
                    help="네트워크·렌더 없이 props만 쓰기(오프라인 검사용)")
    args = ap.parse_args()

    read_env()
    script = load_json(args.script)
    slug = script.get("slug") or "sleep-longform"
    yt = script.get("youtube") or {}
    thumb = yt.get("thumb") or {}
    line1 = (thumb.get("line1") or "").strip()
    line2 = (thumb.get("line2") or "").strip()
    prompt = (thumb.get("prompt") or "").strip()

    if not line1:
        die("youtube.thumb.line1이 없습니다 — 썸네일 문구 1줄(6~10자)")
    for label, line in (("line1", line1), ("line2", line2)):
        if not line:
            continue
        for bad in BANNED_THUMB:
            if bad in line:
                die(f"youtube.thumb.{label}에 설명형 부제 '{bad}' — 썸네일에서 빼세요")
        if not (4 <= korean_len(line) <= 11):
            print(f"경고: thumb.{label} '{line}' — {korean_len(line)}자 (6~10자 권장)", file=sys.stderr)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    images_dir = Path(args.images_dir) if args.images_dir else Path("video/public/images") / slug
    images_dir.mkdir(parents=True, exist_ok=True)

    # storyboard가 있으면 meta.thumbnail을 갱신한다
    board_path = Path(args.storyboard) if args.storyboard else None
    board = load_json(board_path) if board_path and board_path.exists() else None
    rel = f"images/{slug}/_thumbnail.jpg"
    bg_path = images_dir / "_thumbnail.jpg"

    if not args.text_only and not args.no_generate:
        if not prompt:
            die("youtube.thumb.prompt가 없습니다 — 16:9 인물·결정적 순간 프롬프트를 쓰세요")
        if bg_path.exists() and not args.force:
            print(f"배경 재사용: {bg_path} (--force로 다시 생성)")
        else:
            key_pl = os.environ.get("POLLINATIONS_API_KEY", "").strip()
            key_hf = os.environ.get("HUGGINGFACE_API_KEY", "").strip() or \
                os.environ.get("HF_TOKEN", "").strip()
            provider, delay = gen_images.make_provider(
                args.provider, args.width, args.height, 0, key_pl or None, key_hf or None)
            full = gen_images.with_style(prompt, gen_images.THUMB_SUFFIX,
                                         gen_images.THUMB_PROMPT_MAX)
            print(f"배경 생성 · {args.width}×{args.height} · {provider.describe()}")
            print(f"  {full}")
            path, status = gen_images.generate(provider, full, bg_path.with_suffix(""), delay)
            if path is None:
                die(f"배경 생성 실패: {status}")
            bg_path = path
            rel = f"images/{slug}/{path.name}"
            print(f"  완료 {status}")

    props = {"bgImage": rel if (bg_path.exists() or args.text_only) else "",
             "line1": line1, "line2": line2}
    props_path = out_path.with_suffix(out_path.suffix + ".props.json")
    save_json(props_path, props)
    print(f"props: {props_path}")

    if board is not None:
        meta = board.setdefault("meta", {})
        meta.setdefault("thumbnail", {})
        meta["thumbnail"].update({"line1": line1, "line2": line2, "bgImage": props["bgImage"]})
        save_json(board_path, board)
        print(f"storyboard 갱신: meta.thumbnail.bgImage = {props['bgImage']}")

    if args.text_only:
        print("text-only — 배경 생성·렌더를 하지 않았습니다")
        return 0

    if args.no_render:
        if bg_path.exists():
            shutil.copyfile(bg_path, out_path.with_name(out_path.stem + "-bg" + out_path.suffix))
            print(f"배경만 저장: {out_path.with_name(out_path.stem + '-bg' + out_path.suffix)}")
        print("렌더 생략 — 문구를 얹으려면:")
        print(f"  cd {args.video_dir} && npx remotion still src/index.ts Thumbnail ../{out_path} "
              f"--props=../{props_path}")
        return 0

    npx = shutil.which("npx")
    if not npx:
        print("npx가 없습니다 — Node.js를 설치한 뒤 다시 실행하거나 위 명령을 직접 실행하세요.", file=sys.stderr)
        if bg_path.exists():
            shutil.copyfile(bg_path, out_path.with_name(out_path.stem + "-bg" + out_path.suffix))
        return 3

    if not Path(args.video_dir).exists():
        die(f"Remotion 프로젝트 폴더가 없습니다: {args.video_dir}")

    cmd = [npx, "remotion", "still", "src/index.ts", "Thumbnail",
           str(Path("..") / out_path), f"--props={Path('..') / props_path}"]
    print("렌더:", " ".join(cmd))
    try:
        res = subprocess.run(cmd, cwd=args.video_dir, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:
        res = None
    if res is None or res.returncode != 0:
        tail = (res.stderr or res.stdout or "")[-800:] if res else "시간 초과"
        print(f"Remotion 렌더 실패:\n{tail}", file=sys.stderr)
        if bg_path.exists():
            shutil.copyfile(bg_path, out_path.with_name(out_path.stem + "-bg" + out_path.suffix))
            print(f"배경만 저장했습니다: {out_path.with_name(out_path.stem + '-bg' + out_path.suffix)}")
        return 3

    size = ffprobe_size(out_path)
    if size is None:
        print("경고: 결과 파일 크기를 읽지 못했습니다(ffprobe). 파일은 만들어졌습니다.")
    elif size != (1280, 720):
        print(f"경고: {size[0]}×{size[1]} — 유튜브 썸네일은 1280×720을 권장합니다", file=sys.stderr)
    else:
        print(f"완료: {out_path} (1280×720, {out_path.stat().st_size // 1024}KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
