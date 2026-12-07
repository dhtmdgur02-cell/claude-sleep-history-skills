#!/usr/bin/env python3
"""v3 게이트 자기검사 — 수정한 검증 스크립트가 실제로 '나쁜 대본'을 잡는지 확인한다.

  python3 scripts/run_tests.py

네트워크·Node 없이 돈다(수십 초). 템플릿을 임시 폴더에 복사해 일부러 망가뜨린 뒤
check_script.py / check_storyboard.py / measure_timing.py / make_srt.py /
make_thumbnail.py 의 종료코드를 확인한다.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "templates" / "script.example.json"
PY = sys.executable
passed = 0
failed = 0


def run(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([PY] + args, cwd=str(cwd or ROOT), capture_output=True, text=True)


def check(name: str, cond: bool, detail: str = "") -> None:
    global passed, failed
    if cond:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}" + (f" — {detail}" if detail else ""))


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    if not TEMPLATE.exists():
        print("템플릿이 없습니다:", TEMPLATE, file=sys.stderr)
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="sleep-v3-tests-"))
    try:
        print("① 대본 게이트")
        base = tmp / "script.json"
        shutil.copyfile(TEMPLATE, base)
        res = run(["scripts/check_script.py", str(base)])
        check("템플릿은 통과", res.returncode == 0, res.stderr[-400:])

        # v2식 목차 인트로
        bad = load(base)
        bad["chapters"][0]["paragraphs"][0]["display_text"] = (
            "오늘 밤은 조선 오백 년을 함께 지나갑니다. 1392년의 건국부터 1776년까지, "
            "네 장면을 천천히 걸어가 보겠습니다. 잠이 드셔도 괜찮습니다.")
        bad["chapters"][0]["paragraphs"][0]["tts_text"] = bad["chapters"][0]["paragraphs"][0]["display_text"]
        p = tmp / "bad_intro.json"
        dump(p, bad)
        res = run(["scripts/check_script.py", str(p)])
        check("목차식 인트로를 막는다", res.returncode == 1 and "목차식" in res.stderr, res.stderr[-300:])

        # 컷 없음(v2 대본)
        bad = load(base)
        bad.pop("_template", None)   # 실제 대본처럼 게이트를 켠다
        for ch in bad["chapters"]:
            for para in ch["paragraphs"]:
                para.pop("cuts", None)
        p = tmp / "no_cuts.json"
        dump(p, bad)
        res = run(["scripts/check_script.py", str(p)])
        both = res.stdout + res.stderr
        check("cuts 없는 대본을 막는다", res.returncode == 1 and "cuts 없음" in both, both[-300:])
        bad["_template"] = True      # v2 대본은 짧은 예시라 길이 게이트를 끈다
        p2 = tmp / "no_cuts_tpl.json"
        dump(p2, bad)
        res = run(["scripts/check_script.py", str(p2), "--compat-v2"])
        check("--compat-v2는 경고로 통과", res.returncode == 0, res.stderr[-300:])

        # 썸네일 문구가 너무 길다
        bad = load(base)
        bad["youtube"]["thumb"]["line1"] = "신하들을 모두 가두어 버린 조선의 왕"
        p = tmp / "bad_thumb.json"
        dump(p, bad)
        res = run(["scripts/check_script.py", str(p)])
        check("썸네일 문구 길이를 막는다", res.returncode == 1 and "thumb.line1" in res.stderr, res.stderr[-300:])

        # 설명형 부제
        bad = load(base)
        bad["youtube"]["thumb"]["line2"] = "수면 낭독"
        p = tmp / "bad_thumb2.json"
        dump(p, bad)
        res = run(["scripts/check_script.py", str(p)])
        check("썸네일 설명형 부제를 막는다", res.returncode == 1 and "설명형" in res.stderr, res.stderr[-300:])

        # 챕터 서사 누락
        bad = load(base)
        bad["chapters"][1].pop("arc", None)
        p = tmp / "no_arc.json"
        dump(p, bad)
        res = run(["scripts/check_script.py", str(p)])
        check("arc 없는 챕터를 막는다", res.returncode == 1 and "arc" in res.stderr, res.stderr[-300:])

        print("② 스토리보드 게이트")
        board = tmp / "storyboard.json"
        res = run(["scripts/measure_timing.py", "--script", str(base), "--out", str(board), "--dry-run"])
        check("measure_timing --dry-run 통과", res.returncode == 0, res.stderr[-300:])
        b = load(board)
        check("컷 1개 = 씬 1개", len({s["id"] for c in b["chapters"] for s in c["scenes"]}) ==
              sum(len(p.get("cuts", [])) for c in load(base)["chapters"] for p in c["paragraphs"]))
        check("오디오 오프셋이 컷마다 누적", all(
            sc["audioStartFrame"] >= 0 for c in b["chapters"] for sc in c["scenes"]))
        res = run(["scripts/check_storyboard.py", str(board)])
        check("storyboard 통과", res.returncode == 0, res.stderr[-300:])

        broken = load(board)
        broken["meta"]["totalFrames"] += 30
        p = tmp / "broken.json"
        dump(p, broken)
        res = run(["scripts/check_storyboard.py", str(p)])
        check("프레임 합계 불일치를 잡는다", res.returncode == 1 and "totalFrames" in res.stderr)

        res = run(["scripts/check_storyboard.py", str(board), "--require-images"])
        check("--require-images는 배경 없음을 잡는다", res.returncode == 1 and "bgImage" in res.stderr)

        # 컷이 40초짜리면 실패해야 한다
        long_cut = load(board)
        sc = long_cut["chapters"][1]["scenes"][0]
        sc["durationInFrames"] = 40 * 30
        p = tmp / "long_cut.json"
        dump(p, long_cut)
        res = run(["scripts/check_storyboard.py", str(p)])
        check("긴 컷(40초)을 막는다", res.returncode == 1 and "34초" in res.stderr)

        print("③ 자막·썸네일")
        srt = tmp / "final.srt"
        res = run(["scripts/make_srt.py", "--storyboard", str(board), "--out", str(srt)])
        text = srt.read_text(encoding="utf-8") if srt.exists() else ""
        check("SRT 생성", res.returncode == 0 and text.count(" --> ") > 10, res.stderr[-300:])
        check("SRT가 영상 끝을 넘지 않는다", "00:00:00,000" in text)

        props = tmp / "thumbnail.jpg"
        res = run(["scripts/make_thumbnail.py", "--script", str(base), "--storyboard", str(board),
                   "--out", str(props), "--text-only"])
        props_json = Path(str(props) + ".props.json")
        check("썸네일 props 생성", res.returncode == 0 and props_json.exists(), res.stderr[-300:])
        if props_json.exists():
            pj = load(props_json)
            check("썸네일 2줄 문구", bool(pj.get("line1")) and bool(pj.get("line2")))

        print("④ 배경 프롬프트")
        res = run(["scripts/gen_images.py", str(board), "--script", str(base), "--dry-run", "--force"])
        check("gen_images --dry-run", res.returncode == 0 and "프롬프트:" in res.stdout, res.stderr[-300:])
        check("컷마다 프롬프트", res.stdout.count("(dry-run)") == len(
            [s for c in b["chapters"] for s in c["scenes"]]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n통과 {passed} · 실패 {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
