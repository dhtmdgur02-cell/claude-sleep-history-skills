#!/usr/bin/env python3
"""수면 역사 롱폼 script.json 게이트 — v3.

  python3 scripts/check_script.py output/x/script.json

v3에서 새로 검사하는 것:
  ① 콜드 오픈 — 도입이 '목차 읊기'가 아니라 25초 안의 후킹 + 질문 하나인가
  ② 컷 분할 — 15~25초당 1컷, 20분 영상이면 50~70컷인가(컷마다 image_prompt 필수)
  ③ 챕터 서사 — 매 챕터가 [위기/질문 → 갈등·사료 → 반전 → 다음 떡밥] 구조인가
  ④ 썸네일·제목 — 2줄·6~10자 썸네일 문구, 제목과 상호 보완, 설명형 부제 금지

종료코드 0=통과, 1=오류 있음. `_template: true`면 길이·편수·컷 수 게이트를 건너뛴다.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    cut_shares, est_sec, load_json, pause_of, syl_count, total_est_sec,
)

SCENE_TYPES = {
    "narration",          # 카드 없이 그림만 (v3 기본)
    "chapter_title",      # 챕터 표지 (3~6초짜리 짧은 컷에만)
    "history_timeline",   # 연표 카드
    "figure_portrait",    # 인물·사건 그림
    "classic_quote",      # 사료·고전 인용문
    "map_summary",        # 지도·세력 요약 카드
    "key_facts",          # 핵심 3줄
    "closing_reflection", # 여운·마무리
    "evidence_card",      # v3: 종이 질감 사료 카드(원문·한자·연도)
    "timeline_inset",     # v3: 오른쪽 세로 연표 인셋
    "map_inset",          # v3: 도식 지도 인셋
}
CARD_TYPES = SCENE_TYPES - {"narration", "chapter_title"}
FRAMES = {"korean-history", "world-history", "eastern-philosophy", "mystery"}
SOURCE_TYPES = {"fact", "chronicle", "interpretation", "legend"}

MIN_SEC, MAX_SEC = 1200, 5400          # 20분 ~ 90분
PILOT_SEC = (1500, 2400)               # 파일럿 권장 25~40분
BODY_CHAPTERS = (6, 10)
INTRO_MAX_SEC = 30.0                   # 콜드 오픈은 25초 + 여유
CUT_MIN_SEC, CUT_MAX_SEC = 15.0, 25.0
CUT_WARN_MIN, CUT_WARN_MAX = 13.0, 28.0
CUT_HARD_MAX = 34.0

# v2의 '오늘 밤의 지도' 식 도입 — v3에서 전면 금지
BANNED_INTRO = [
    "오늘 밤의 지도", "오늘 밤은", "지나갈", "지나갑니다", "천천히 걸어",
    "서두르지 않으셔도", "잠이 드셔도", "이야기를 시작하기 전에", "함께 걸어가",
    "몇 개의 장면", "네 장면을 골랐습니다", "오늘 밤 함께",
]
# 썸네일에 넣으면 안 되는 설명형 부제
BANNED_THUMB = ["수면 낭독", "수면낭독", "잠들기 전", "잠들기전", "자면서 듣는", "오디오북"]

BANNED = [
    "결론적으로", "요약하자면", "시사하는 바", "주목할 만", "주목됩니다",
    "다양한 측면", "라고 할 수 있겠습니다", "매우 ", "극히 ", "상당히 ",
    "알아보겠습니다", "지금부터 시작", "충격", "경악", "소름", "섬뜩",
    "공포", "폭로", "최초 공개", "믿기 힘든", "상상도 못한", "당신은 몰랐",
    "절대 ", "무조건", "지금 바로", "역대급", "구독", "좋아요", "알림 설정",
    "끝까지 보세요", "놓치면 후회",
]

HANGUL = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ]")
ENGLISH_PROMPT = re.compile(r"^[A-Za-z0-9 ,.'\-()/:;%&+]+$")


def korean_chars(text: str) -> int:
    """띄어쓰기·문장부호를 뺀 글자 수(한글·숫자·영문)."""
    return sum(1 for ch in text if not ch.isspace())


def check_screen(pid: str, screen: dict, errors: list[str], warns: list[str]) -> None:
    st = screen.get("type")
    if st not in SCENE_TYPES:
        errors.append(f"{pid}: screen.type '{st}' 사용 불가")
        return
    if st == "history_timeline" or st == "timeline_inset":
        nodes = screen.get("nodes") or []
        if not (3 <= len(nodes) <= 5):
            errors.append(f"{pid}: {st} 노드는 3~5개")
        for node in nodes:
            if not node.get("when") or not node.get("label"):
                errors.append(f"{pid}: {st} 노드에 when/label 필요")
    elif st == "key_facts":
        if not screen.get("facts"):
            errors.append(f"{pid}: key_facts에 facts 없음")
        if len(screen.get("facts") or []) > 3:
            errors.append(f"{pid}: key_facts는 3줄 이하")
    elif st == "figure_portrait":
        if not (screen.get("image") or screen.get("alt")):
            errors.append(f"{pid}: figure_portrait에 image 또는 alt 필요")
        if not screen.get("caption"):
            warns.append(f"{pid}: figure_portrait에 caption 권장")
    elif st == "classic_quote":
        if not screen.get("quote"):
            errors.append(f"{pid}: classic_quote에 quote 없음")
        if not screen.get("attribution"):
            errors.append(f"{pid}: classic_quote에 attribution 필요")
    elif st == "map_summary":
        regions = screen.get("regions") or []
        if not screen.get("image") and not (2 <= len(regions) <= 4):
            errors.append(f"{pid}: map_summary에 image 또는 regions 2~4개 필요")
    elif st == "map_inset":
        regions = screen.get("regions") or []
        if not (2 <= len(regions) <= 5):
            errors.append(f"{pid}: map_inset에 regions 2~5개 필요")
    elif st == "evidence_card":
        if not screen.get("original") and not screen.get("translation"):
            errors.append(f"{pid}: evidence_card에 original 또는 translation 필요")
        if not screen.get("attribution"):
            errors.append(f"{pid}: evidence_card에 attribution(출처) 필요")
    elif st == "chapter_title":
        if not screen.get("title"):
            errors.append(f"{pid}: chapter_title에 title 없음")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--lenient", action="store_true", help="길이 범위를 경고로만 처리")
    ap.add_argument("--compat-v2", action="store_true",
                    help="cuts가 없는 v2 대본을 경고로만 통과(권장하지 않음)")
    args = ap.parse_args()

    s = load_json(args.script)
    is_tpl = bool(s.get("_template"))
    errors: list[str] = []
    warns: list[str] = []

    for key in ("slug", "title", "target_runtime_sec", "frame", "thesis",
                "cold_open", "youtube", "chapters", "key_numbers", "sources", "disclaimer"):
        if key not in s:
            errors.append(f"필수 키 없음: {key}")
    if errors:
        for e in errors:
            print(f"오류: {e}", file=sys.stderr)
        return 1

    if s["frame"] not in FRAMES:
        errors.append(f"frame '{s['frame']}' 사용 불가 (가능: {', '.join(sorted(FRAMES))})")

    try:
        target = int(s["target_runtime_sec"])
    except (TypeError, ValueError):
        target = 0
        errors.append("target_runtime_sec가 숫자가 아닙니다")
    if target and not (MIN_SEC <= target <= MAX_SEC):
        errors.append(f"target_runtime_sec {target}s — {MIN_SEC // 60}~{MAX_SEC // 60}분만 허용")
    elif target and not is_tpl and not (PILOT_SEC[0] <= target <= PILOT_SEC[1]):
        warns.append(f"목표 {target // 60}분 — 파일럿은 25~40분, 정규는 40~80분을 권장")

    if len(s["thesis"]) > 60:
        warns.append(f"thesis가 {len(s['thesis'])}자입니다 (60자 이내 권장)")

    chapters = s["chapters"]
    if not chapters:
        print("오류: chapters 비어 있음", file=sys.stderr)
        return 1

    def chapter_sec(ch: dict) -> float:
        return sum(est_sec(p.get("tts_text", "")) + pause_of(p) for p in ch.get("paragraphs", []))

    # ── 콜드 오픈 ─────────────────────────────────────────────
    cold = s.get("cold_open") or {}
    if not cold:
        errors.append("cold_open 없음 — 0~25초 후킹과 질문을 설계해야 합니다")
    else:
        if not cold.get("hook_question"):
            errors.append("cold_open.hook_question 없음")
        if not cold.get("first_scene"):
            errors.append("cold_open.first_scene 없음 (첫 문장의 시간·장소)")
        if cold.get("ends_by_sec") and float(cold["ends_by_sec"]) > 25:
            errors.append(f"cold_open.ends_by_sec {cold['ends_by_sec']} — 25초 이내여야 합니다")

    roles = [c.get("role") for c in chapters]
    if roles[0] != "intro":
        errors.append("첫 챕터 role은 intro여야 합니다")
    if roles[-1] != "outro":
        errors.append("마지막 챕터 role은 outro여야 합니다")
    if any(r not in ("intro", "chapter", "outro") for r in roles):
        errors.append("role은 intro·chapter·outro 중 하나여야 합니다")
    n_body = sum(1 for r in roles if r == "chapter")
    if not is_tpl and not (BODY_CHAPTERS[0] <= n_body <= BODY_CHAPTERS[1]):
        errors.append(f"본문 챕터가 {n_body}개입니다 ({BODY_CHAPTERS[0]}~{BODY_CHAPTERS[1]}개)")

    intro = chapters[0]
    intro_sec = chapter_sec(intro)
    intro_text = "".join(p.get("display_text", "") for p in intro.get("paragraphs", []))
    if intro_sec > INTRO_MAX_SEC:
        errors.append(f"인트로가 {intro_sec:.1f}초 — 콜드 오픈은 25초 안에 질문을 던지고 1장으로 넘어가야 합니다")
    if len(intro.get("paragraphs", [])) > 2:
        warns.append("인트로 문단이 3개 이상 — 후킹은 1~2문단으로 짧게")
    if "?" not in intro_text:
        errors.append("인트로에 질문(?)이 없습니다 — 25초 안에 '대체 왜 그랬을까?' 한 번")
    for phrase in BANNED_INTRO:
        if phrase in intro_text:
            errors.append(f"인트로에 목차식 표현 '{phrase}' — v3는 '오늘 밤의 지도' 같은 인트로를 쓰지 않습니다")
    hook = (cold or {}).get("hook_question", "").rstrip("?？")
    if hook and hook not in intro_text.replace("?", ""):
        warns.append(f"cold_open.hook_question('{hook}')이 인트로 본문에 그대로 나오지 않습니다")

    # ── 서사 구조 ─────────────────────────────────────────────
    body = [c for c in chapters if c.get("role") == "chapter"]
    for i, ch in enumerate(body):
        arc = ch.get("arc") or {}
        for key, label in (("crisis", "위기/질문"), ("evidence", "갈등·사료"), ("turn", "반전/해소")):
            if not arc.get(key):
                errors.append(f"{ch.get('id')}: arc.{key}({label}) 없음 — 챕터 서사 4단계를 적으세요")
        if i < len(body) - 1 + 1 and i < len(body) - 1 and not arc.get("hook"):
            errors.append(f"{ch.get('id')}: arc.hook(다음 떡밥) 없음 — 다음 챕터로 넘기는 한 문장")

    # ── 출처 ────────────────────────────────────────────────
    sources = s["sources"]
    if not is_tpl and len(sources) < 3:
        errors.append(f"출처가 {len(sources)}건입니다 (최소 3건, 챕터마다 근거 1건 이상)")
    src_ids: set[str] = set()
    for src in sources:
        sid = src.get("id", "?")
        if sid in src_ids:
            errors.append(f"출처 id 중복: {sid}")
        src_ids.add(sid)
        for k in ("id", "claim", "as_of", "publisher", "type"):
            if not src.get(k):
                errors.append(f"출처 {sid}: {k} 없음")
        if src.get("type") and src["type"] not in SOURCE_TYPES:
            errors.append(f"출처 {sid}: type '{src['type']}' 사용 불가 "
                          f"(fact·chronicle·interpretation·legend)")
        if src.get("type") == "interpretation" and not src.get("basis"):
            errors.append(f"출처 {sid}: 해석(interpretation)에는 basis(근거 사료·연구)가 필요합니다")
        if not src.get("url") and not src.get("ref"):
            warns.append(f"출처 {sid}: url도 ref도 없습니다 (설명란에 남길 근거)")

    for kn in s.get("key_numbers", []):
        if kn.get("source_ref") not in src_ids:
            errors.append(f"key_numbers '{kn.get('label')}': source_ref가 sources에 없음")
        if not kn.get("as_of"):
            errors.append(f"key_numbers '{kn.get('label')}': as_of 없음")

    # ── 문단·컷 ──────────────────────────────────────────────
    seen_ids: set[str] = set()
    n_paras = 0
    n_cuts = 0
    n_card_cuts = 0
    n_pause_missing = 0
    ch_stats: list[tuple[str, str, int]] = []
    cut_len_problems: list[tuple[float, str]] = []

    for ch in chapters:
        cid = ch.get("id", "?")
        if not cid.startswith("ch"):
            errors.append(f"챕터 id 형식 오류: {cid}")
        if not ch.get("title"):
            errors.append(f"{cid}: title 없음")
        paras = ch.get("paragraphs") or []
        if len(paras) < 1:
            errors.append(f"{cid}: 문단이 없습니다")
        if not is_tpl and ch.get("role") == "chapter" and not (4 <= len(paras) <= 16):
            warns.append(f"{cid}: 문단 {len(paras)}개 — 본문 챕터는 6~12개 권장")

        ch_syl = 0
        ch_pause = 0.0
        for p in paras:
            pid = p.get("id", "?")
            n_paras += 1
            if not pid.startswith(cid + "_p"):
                errors.append(f"{pid}: id가 챕터와 맞지 않음 ({cid}_pNN)")
            if pid in seen_ids:
                errors.append(f"{pid}: 중복 id")
            seen_ids.add(pid)

            screen = p.get("screen") or {}
            check_screen(pid, screen, errors, warns)

            disp = p.get("display_text") or ""
            tts = p.get("tts_text") or ""
            if len(disp) < 20:
                errors.append(f"{pid}: display_text가 너무 짧음")
            if not disp.strip().endswith((".", "?", "!", "다.", "요.")):
                warns.append(f"{pid}: display_text가 문장으로 끝나지 않음")
            if len(tts) < 20:
                errors.append(f"{pid}: tts_text가 너무 짧음")

            if re.search(r"\d", tts):
                errors.append(f"{pid}: tts_text에 아라비아 숫자 — 한글 읽기로 바꾸세요")
            if re.search(r"[A-Z]{2,}", tts):
                errors.append(f"{pid}: tts_text에 영문 약어 — 한 글자씩 읽기로 바꾸세요")
            if re.search(r"[%▲▼]", tts):
                errors.append(f"{pid}: tts_text에 기호(%·▲·▼) — 말로 풀어 쓰세요")
            if re.search(r"[*#]", disp + tts):
                errors.append(f"{pid}: 마크다운 기호(*,#) 금지")
            if "!" in tts:
                errors.append(f"{pid}: tts_text에 느낌표 — 수면 낭독은 감탄을 쓰지 않습니다")
            if tts.count("?") > 2:
                warns.append(f"{pid}: 물음표 {tts.count('?')}개 — 한 문단에 1개 이하 권장")

            if "pause_sec" not in p:
                n_pause_missing += 1
            else:
                pause = pause_of(p)
                if not (0.4 <= pause <= 5.0):
                    errors.append(f"{pid}: pause_sec {pause} — 0.4~5.0초만 허용")

            syl = syl_count(tts)
            if not is_tpl and not (110 <= syl <= 280):
                warns.append(f"{pid}: {syl}음절(약 {syl / 4.3:.0f}초) — 문단은 130~240음절 권장")
            for sent in re.split(r"(?<=[.!?])\s+", tts):
                if len(sent) > 80:
                    warns.append(f"{pid}: 한 문장이 {len(sent)}자 — 80자 이내로 자르세요")

            # ── 컷 ────────────────────────────────────────────
            para_sec = est_sec(tts) + pause_of(p)
            synthesized = False
            cuts = p.get("cuts")
            if not cuts:
                msg = f"{pid}: cuts 없음 — 15~25초마다 컷 1개(배경 삽화 1장)가 v3의 핵심입니다"
                if args.compat_v2 or is_tpl:
                    warns.append(msg)
                else:
                    errors.append(msg)
                cuts = [{"id": f"{pid}c1", "image_prompt": p.get("image_prompt", "")}]
                synthesized = True

            shares = cut_shares(cuts)
            given = [float(c.get("share", 0) or 0) for c in cuts]
            if any(g > 0 for g in given) and abs(sum(given) - 1.0) > 0.05:
                warns.append(f"{pid}: cuts share 합이 {sum(given):.2f} — 1.0으로 맞추세요(비율만 맞으면 됩니다)")

            expect_min = max(1, int(para_sec // 26) if para_sec >= 26 else 1)
            expect_max = max(1, int(-(-para_sec // 12)))  # ceil
            if not is_tpl and not synthesized and not (expect_min <= len(cuts) <= expect_max):
                errors.append(f"{pid}: 컷 {len(cuts)}개 — {para_sec:.0f}초 문단에는 "
                              f"{expect_min}~{expect_max}개(15~25초당 1컷)가 맞습니다")

            for i, (c, share) in enumerate(zip(cuts, shares)):
                cid2 = c.get("id") or f"{pid}c{i + 1}"
                n_cuts += 1
                if not cid2.startswith(pid + "c"):
                    errors.append(f"{cid2}: 컷 id가 문단과 맞지 않음 ({pid}cN)")
                if cid2 in seen_ids:
                    errors.append(f"{cid2}: 중복 id")
                seen_ids.add(cid2)

                prompt = c.get("image_prompt") or c.get("imagePrompt") or ""
                if not prompt:
                    if synthesized:
                        warns.append(f"{cid2}: image_prompt 없음 — v2 대본은 컷 1개로 처리됩니다")
                    else:
                        errors.append(f"{cid2}: image_prompt 없음 — 컷마다 영문 장면 1문장이 필요합니다")
                elif HANGUL.search(prompt):
                    errors.append(f"{cid2}: image_prompt에 한글 — 영문으로 쓰세요")
                elif not ENGLISH_PROMPT.match(prompt):
                    warns.append(f"{cid2}: image_prompt에 영문 밖 문자 — 결과가 흔들릴 수 있습니다")
                elif len(prompt) < 15:
                    warns.append(f"{cid2}: image_prompt가 너무 짧습니다")
                elif len(prompt) > 400:
                    warns.append(f"{cid2}: image_prompt가 {len(prompt)}자 — 1문장으로 줄이세요")
                elif re.search(r"\b(text|letters|words|writing|caption)\b",
                                re.sub(r"no (text|letters|words|writing)|without (text|letters|words)", "", prompt, flags=re.I), re.I):
                    warns.append(f"{cid2}: image_prompt가 글자를 요구합니다 — 모델이 깨진 글자를 그립니다")

                if c.get("screen"):
                    check_screen(cid2, c["screen"], errors, warns)
                ctype = (c.get("screen") or p.get("screen") or {}).get("type")
                if ctype in CARD_TYPES:
                    n_card_cuts += 1
                if ctype == "chapter_title" and share * para_sec > 8:
                    warns.append(f"{cid2}: chapter_title 컷이 {share * para_sec:.0f}초 — 표지는 3~6초만")

                cut_sec = para_sec * share
                cut_len_problems.append((cut_sec, cid2))
                if cut_sec > CUT_HARD_MAX:
                    if synthesized:
                        warns.append(f"{cid2}: 컷 {cut_sec:.0f}초 — v2 대본은 컷이 길어 그림이 오래 멈춥니다")
                    else:
                        errors.append(f"{cid2}: 컷 {cut_sec:.0f}초 — 34초 초과, 컷을 더 나누세요")
                elif not is_tpl and (cut_sec < CUT_WARN_MIN or cut_sec > CUT_WARN_MAX):
                    warns.append(f"{cid2}: 컷 {cut_sec:.0f}초 — 목표 15~25초")

            ch_syl += syl
            ch_pause += pause_of(p)

        ch_sec = ch_syl / 4.3 + ch_pause
        ch_stats.append((cid, ch.get("role", "?"), round(ch_sec)))
        if not is_tpl:
            if ch.get("role") == "chapter" and not (900 <= ch_syl <= 2200):
                warns.append(f"{cid}: {ch_syl}음절({ch_sec / 60:.1f}분) — 챕터 900~2,200음절 권장")
            if ch.get("role") == "outro" and not (400 <= ch_syl <= 1100):
                warns.append(f"{cid}(아웃트로): {ch_syl}음절 — 400~1,100음절 권장")

        joined = ch.get("title", "") + "".join(p.get("display_text", "") for p in paras)
        for banned in BANNED:
            if banned in joined:
                errors.append(f"{cid}: 금지 표현 '{banned.strip()}'")

    total_sec = total_est_sec(s)
    if n_pause_missing:
        warns.append(f"pause_sec 없는 문단 {n_pause_missing}개 — 기본 1.2초로 계산했습니다")

    # ── 전체 컷 밀도 ──────────────────────────────────────────
    if not is_tpl:
        lo = total_sec / 26
        hi = total_sec / 13
        if not (lo <= n_cuts <= hi):
            errors.append(f"전체 컷 {n_cuts}개 — {total_sec / 60:.0f}분 영상에는 "
                          f"{int(lo)}~{int(hi)}개(15~25초당 1컷)가 맞습니다")
    if n_cuts and n_card_cuts / n_cuts > 0.6:
        warns.append(f"카드 컷이 {n_card_cuts}/{n_cuts} — 그림만 보여주는 narration 컷을 6할 이상 두세요")

    # ── 제목·썸네일 ───────────────────────────────────────────
    yt = s.get("youtube") or {}
    title = yt.get("title") or ""
    thumb = yt.get("thumb") or {}
    if not title:
        errors.append("youtube.title 없음")
    else:
        if len(title) > 60:
            warns.append(f"제목이 {len(title)}자 — 50자 안팎이 검색에서 잘립니다")
        if "｜" not in title and "|" not in title:
            warns.append("제목에 '｜' 구분자가 없습니다 — [훅]｜[사건 키워드] (채널 태그) 구조 권장")
        if "(밤에 듣는 역사)" not in title:
            warns.append("제목 끝에 채널 성격 태그 '(밤에 듣는 역사)'를 붙이세요")

    line1 = (thumb.get("line1") or "").strip()
    line2 = (thumb.get("line2") or "").strip()
    if not line1:
        errors.append("youtube.thumb.line1 없음 — 썸네일 문구 1줄(6~10자)")
    for label, line in (("line1", line1), ("line2", line2)):
        if not line:
            continue
        n = korean_chars(line)
        if not (4 <= n <= 11):
            errors.append(f"youtube.thumb.{label} '{line}' — {n}자(6~10자 권장, 최대 11자)")
        for bad in BANNED_THUMB:
            if bad in line:
                errors.append(f"youtube.thumb.{label}에 설명형 부제 '{bad}' — 썸네일에서 빼세요")
        if title and line and line in title:
            warns.append(f"썸네일 문구 '{line}'가 제목에 그대로 들어 있습니다 — 서로 보완하게 쓰세요")
    prompt = (thumb.get("prompt") or "").strip()
    if not prompt:
        errors.append("youtube.thumb.prompt 없음 — 16:9 인물·결정적 순간 프롬프트")
    else:
        if HANGUL.search(prompt):
            errors.append("youtube.thumb.prompt에 한글 — 영문으로 쓰세요")
        if len(prompt) < 30:
            warns.append("youtube.thumb.prompt가 너무 짧습니다 — 표정·빛·구도까지 적으세요")
        if re.search(r"\b(text|letters|words|title)\b",
                     re.sub(r"no (text|letters|words|title)|without (text|letters|words)", "", prompt, flags=re.I), re.I):
            warns.append("youtube.thumb.prompt에 글자 요구가 있습니다 — 문구는 렌더러가 그립니다")
        if "16:9" not in prompt and "16:9" not in (thumb.get("aspect") or ""):
            warns.append("youtube.thumb.prompt에 '16:9'를 적어 두세요(썸네일 전용 구도)")
    tags = yt.get("tags") or []
    if not (5 <= len(tags) <= 20):
        warns.append(f"태그 {len(tags)}개 — 10~15개 권장")

    if not s.get("disclaimer"):
        errors.append("disclaimer 없음")

    print(f"{s['title']}")
    print(f"프레임 {s['frame']} · 챕터 {len(chapters)}개(본문 {n_body}) · 문단 {n_paras}개 · "
          f"컷 {n_cuts}개(카드 {n_card_cuts}) · 추정 {total_sec / 60:.1f}분 ({total_sec:.0f}초)")
    print("  " + " · ".join(f"{cid} {sec // 60}:{sec % 60:02d}" for cid, _, sec in ch_stats))
    if total_sec > 0:
        print(f"  컷 평균 {total_sec / max(1, n_cuts):.1f}초 · 20분 기준 권장 50~70컷")
    print(f"  썸네일 '{line1}' / '{line2}' · 제목 {len(title)}자")
    for w in warns:
        print(f"경고: {w}")
    for e in errors:
        print(f"오류: {e}", file=sys.stderr)

    if errors:
        print(f"\n실패: 오류 {len(errors)}건", file=sys.stderr)
        return 1
    if is_tpl:
        print(f"통과 (템플릿 파일 — 길이·편수 게이트 생략, 추정 {total_sec / 60:.1f}분)")
        return 0
    if not args.lenient and not (MIN_SEC <= total_sec <= MAX_SEC):
        print(f"실패: 추정 길이 {total_sec / 60:.1f}분 (허용 {MIN_SEC // 60}~{MAX_SEC // 60}분)",
              file=sys.stderr)
        return 1
    print(f"통과 (경고 {len(warns)}건)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
