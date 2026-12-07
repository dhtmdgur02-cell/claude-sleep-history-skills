#!/usr/bin/env python3
"""씬별 수면용 배경 삽화 생성 → storyboard.json에 bgImage 기록.

  python3 scripts/gen_images.py output/x/storyboard.json \
      --script output/x/script.json \
      --out-dir video/public/images/joseon-500-nights

  # 구조만 확인(네트워크·파일 쓰기 없음)
  python3 scripts/gen_images.py templates/storyboard.example.json --limit 1 --dry-run

표준 라이브러리만 쓴다(외부 패키지 설치 불필요). 무료 경로 두 가지:

  pollinations (기본) — API 키 없이 바로 된다. 익명은 IP당 45초에 1장 제한이라
                        키가 없으면 자동으로 46초 간격으로 천천히 돈다.
                        POLLINATIONS_API_KEY가 있으면 gen.pollinations.ai로
                        키를 붙여 호출한다(제한 없음·로고 없음).
  huggingface         — HUGGINGFACE_API_KEY 필요. FLUX.1-schnell, 무료 토큰은
                        시간당 약 300장 수준.

프롬프트 우선순위(씬마다):
  1) storyboard 씬의 imagePrompt (또는 data.imagePrompt)
  2) --script로 준 script.json의 해당 문단 image_prompt
  3) 챕터 제목 + display_text에서 뽑은 장면 키워드 → 영문 프롬프트 자동 구성
그 뒤 수면용 다크 스타일 접미사를 붙인다.

성공한 씬은 storyboard.json에 "bgImage": "images/<slug>/<id>.jpg"로 남는다.
이미 있는 파일(5KB 이상)은 건너뛰므로 중단 후 다시 실행해도 이어서 만든다.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import zlib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import die, load_json, read_env, save_json  # noqa: E402

# ── 기본값 ────────────────────────────────────────────────────────────────
STYLE_SUFFIX = (
    "cinematic historical painting, rich detail and texture, "
    "warm amber candlelight against deep blue shadows, soft volumetric haze, "
    "muted color grade with amber highlights, painterly, "
    "no text, no watermark, no letters"
)
THUMB_SUFFIX = (
    "cinematic 16:9 historical film still, strong chiaroscuro lighting, "
    "one face half in candlelight, deep shadows, warm gold highlights, "
    "shallow depth of field, high contrast, no text, no letters, no watermark"
)
THUMB_PROMPT_MAX = 380
MIN_BYTES = 5 * 1024                 # 캐시 판정(이보다 작으면 실패 파일로 본다)
MAX_RETRIES = 3                      # 시도 횟수(최초 1회 + 재시도 2회)
REQUEST_TIMEOUT = 180
KEYLESS_INTERVAL = 46.0              # 익명 pollinations: IP당 45초에 1장
DEFAULT_DELAY = 2.5                  # 키가 있을 때 기본 간격(초)
SAFE_MAX_BYTES = 30 * 1024 * 1024

POLLINATIONS_ANON = "https://image.pollinations.ai/prompt/{prompt}"
POLLINATIONS_KEYED = "https://gen.pollinations.ai/image/{prompt}"
HF_FLUX_URL = (
    "https://router.huggingface.co/hf-inference/models/"
    "black-forest-labs/FLUX.1-schnell"
)

# ── 자동 프롬프트용 장면 사전 (한국어 → 영문) ─────────────────────────────
# display_text/챕터 제목에서 이 단어들이 보이면 영문 장면 요소로 옮긴다.
# 완벽한 번역이 아니라 "무엇이 화면에 있어야 하는지"를 정하는 용도다.
KEYWORDS: list[tuple[str, str]] = [
    # 건축·장소
    ("궁궐", "a Korean palace courtyard"), ("경복궁", "Gyeongbokgung palace halls"),
    ("성곽", "an old stone fortress wall"), ("성벽", "an old stone fortress wall"),
    ("성을 쌓", "a fortress under construction at dusk"),
    ("화성", "a planned Korean fortress town"),
    ("종묘", "a quiet ancestral shrine"), ("사직", "an old shrine altar"),
    ("사찰", "a small mountain temple"), ("절", "a small mountain temple"),
    ("암자", "a tiny hermitage on a slope"),
    ("마을", "a small village of tiled roofs"), ("장터", "a night market street"),
    ("시장", "a night market street"), ("저잣거리", "a night market street"),
    ("도성", "the walled capital city"), ("한양", "the old capital Hanyang"),
    ("개경", "the old capital Kaesong"), ("수도", "the old capital city"),
    ("규장각", "a royal library hall"), ("서당", "a village school room"),
    ("창고", "a wooden storehouse"), ("부엌", "a kitchen with a clay stove"),
    ("방", "a dim room with paper walls"), ("문", "an old wooden gate"),
    ("창", "a paper window glowing faintly"),
    # 자연
    ("바다", "a calm dark sea"), ("물길", "a narrow tidal channel"),
    ("강", "a wide slow river at night"), ("나일", "the Nile river at dusk"),
    ("산", "distant mountains in mist"), ("북악", "mountains behind a city"),
    ("숲", "a quiet pine forest"), ("들판", "open fields under moonlight"),
    ("논", "flooded rice paddies at night"), ("사막", "a desert under stars"),
    ("항구", "an old harbour with moored ships"), ("섬", "a small island in calm water"),
    ("비", "soft rain on old tiles"), ("눈", "quiet snowfall at night"),
    ("안개", "thin fog in low light"), ("달", "a pale moon in a dark sky"),
    ("별", "a vast starry sky"), ("새벽", "the first blue of dawn"),
    ("아침", "early morning light"), ("저녁", "late evening dusk"),
    ("밤", "deep night"), ("햇빛", "low warm sunlight"),
    ("겨울", "a cold winter scene"), ("여름", "a humid summer scene"),
    # 사람·사물
    ("왕", "a robed king seen from behind"), ("장수", "an old general in armour"),
    ("장군", "an old general in armour"), ("학자", "a scholar at a low desk"),
    ("백성", "ordinary people in old clothing"), ("사람들", "a few quiet figures"),
    ("성벽을 쌓는", "workers laying stones by hand"), ("손", "close-up of weathered hands"),
    ("아이", "a child asleep"),
    ("배", "old wooden ships on dark water"), ("함대", "a line of war ships"),
    ("돛", "sails against the night sky"), ("노", "oars resting in still water"),

    ("등불", "a single oil lamp glowing"), ("촛불", "candle flames in a dark room"),
    ("불", "a low fire in a brazier"), ("모닥불", "a small campfire"),
    ("책", "old books and bamboo scrolls"), ("종이", "sheets of handmade paper"),
    ("글자", "brush-written characters on paper"),
    ("붓", "a calligraphy brush resting on paper"),
    ("실록", "thick bound royal records"), ("연표", "an old chronicle page"),
    ("지도", "an antique map spread open"), ("그림", "an old ink painting"),
    ("거중기", "a wooden crane lifting stone"),
    ("돌", "cut stone blocks"), ("벽돌", "old fired bricks"),
    ("성문", "a heavy wooden gate at night"), ("다리", "a stone bridge over water"),
    ("길", "an empty road at night"), ("우물", "a stone well in a courtyard"),
]
TYPE_SCENE = {
    "chapter_title": "an empty moonlit historical landscape, wide and quiet",
    "history_timeline": "an old chronicle and an hourglass on a wooden desk",
    "figure_portrait": "a solitary historical figure in dim candlelight",
    "classic_quote": "an old book open beside a small oil lamp",
    "map_summary": "an antique map of coastlines and mountains",
    "key_facts": "a quiet study desk with a few objects in low light",
    "closing_reflection": "a last ember and an empty room before sleep",
}
# 프롬프트가 너무 길면 모델이 흐트러진다. 접미사 포함 400자 이내로 유지한다.
PROMPT_MAX = 400


# ── 프롬프트 구성 ─────────────────────────────────────────────────────────
def first_text(*vals) -> str:
    for v in vals:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def scene_prompt_from_data(scene: dict) -> str:
    data = scene.get("data") or {}
    return first_text(
        scene.get("imagePrompt"), scene.get("image_prompt"),
        data.get("imagePrompt"), data.get("image_prompt"),
    )


def script_prompts(script_path: str | None) -> dict[str, str]:
    """script.json의 문단 id → image_prompt."""
    if not script_path:
        return {}
    p = Path(script_path)
    if not p.exists():
        print(f"경고: --script 파일이 없습니다 ({script_path}) — 건너뜁니다", file=sys.stderr)
        return {}
    out: dict[str, str] = {}
    s = load_json(p)
    for ch in s.get("chapters", []):
        for para in ch.get("paragraphs", []):
            val = first_text(para.get("image_prompt"), para.get("imagePrompt"),
                             (para.get("screen") or {}).get("imagePrompt"))
            if val:
                out[para.get("id", "")] = val
    return out


# 한 글자 사전어는 흔한 다른 낱말 속에서도 걸린다(방식·배경·비교).
# 뒤에 조사·어미가 오는 경우만 그 낱말로 본다.
PARTICLE_START = set("가는를을의에도만과와로부까처이은")


PARTS_MOOD = {
    "deep night", "early morning light", "the first blue of dawn",
    "late evening dusk", "a pale moon in a dark sky", "a vast starry sky",
    "soft rain on old tiles", "quiet snowfall at night", "thin fog in low light",
    "low warm sunlight", "a cold winter scene", "a humid summer scene",
}


def compose_prompt(chapter_title: str, display_text: str, scene_type: str) -> str:
    """챕터 제목 + 문단 본문에서 장면 하나를 골라 영문 프롬프트를 만든다.

    장소를 두 곳 이상 섬으면 모델이 '액자에 걸린 그림' 같은 콜라주를 그린다
    (실제로 흰 테두리 액자가 나왔다). 그래서 **한 장면만** 고른다.
    본문에서 가장 먼저 나오는 요소를 쓴다 — 낭독이 시작하는 장면과 맞는다.
    밤·새벽 같은 분위기어만 걸리면 씬 타입의 기본 장면에 빛으로 덧붙인다.
    """
    text = f"{chapter_title} {display_text}"
    hits: list[tuple[int, int, str]] = []      # (위치, 길이, 영문)
    for ko, en in KEYWORDS:
        if len(ko) == 1:
            m = None
            for cand in re.finditer(re.escape(ko), text):
                nxt = text[cand.end():cand.end() + 1]
                if nxt == "" or nxt.isspace() or nxt in PARTICLE_START:
                    m = cand
                    break
            if m:
                hits.append((m.start(), len(ko), en))
        else:
            pos = text.find(ko)
            if pos >= 0:
                hits.append((pos, len(ko), en))
    base = TYPE_SCENE.get(scene_type, "a quiet historical night scene")
    if not hits:
        return base
    hits.sort(key=lambda h: (h[0], -h[1]))
    pick = hits[0][2]
    if pick in PARTS_MOOD:
        return f"{base}, {pick}"
    return pick


def with_style(prompt: str, suffix: str, limit: int = PROMPT_MAX) -> str:
    """장면 프롬프트에 다크 스타일을 붙인다. 같은 절이 두 번 들어가지 않게 한다."""
    prompt = re.sub(r"\s+", " ", prompt).strip().strip(",")
    if not suffix:
        return prompt[:PROMPT_MAX]
    clauses: list[str] = []
    for part in f"{prompt}, {suffix}".split(","):
        part = part.strip()
        if part and part.lower() not in (c.lower() for c in clauses):
            clauses.append(part)
    joined = ", ".join(clauses)
    if len(joined) <= limit:
        return joined
    # 길면 마지막 쉼표에서 자른다(단어 중간에서 끊기지 않게)
    cut = joined.rfind(",", 0, limit)
    return joined[:cut if cut > 0 else limit].rstrip(", ")


# ── 파일·경로 ─────────────────────────────────────────────────────────────
def public_rel(out_dir: Path, slug: str, name: str) -> str:
    """스토리보드에 적을 public 기준 상대경로.

    out-dir에 `public` 폴더가 있으면 그 뒤 경로를 쓰고(예: images/<slug>/x.jpg),
    없으면 Remotion 규약대로 images/<slug>/를 붙인다.
    """
    parts = out_dir.parts
    if "public" in parts:
        idx = len(parts) - 1 - parts[::-1].index("public")
        tail = parts[idx + 1:]
        return "/".join(tail + (name,))
    return f"images/{slug}/{name}"


def sniff_ext(raw: bytes) -> str | None:
    if raw[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return ".webp"
    return None


def pretty_size(n: int) -> str:
    return f"{n / 1024:.0f}KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:.1f}MB"


# ── HTTP ─────────────────────────────────────────────────────────────────
def http_get(url: str, headers: dict[str, str] | None = None) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return resp.status, resp.read(SAFE_MAX_BYTES), dict(resp.headers)
    except urllib.error.HTTPError as e:
        body = b""
        try:
            body = e.read(4096)
        except Exception:
            pass
        return e.code, body, dict(e.headers or {})
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, str(e).encode("utf-8", "ignore"), {}


def http_post_json(url: str, payload: dict, headers: dict[str, str]) -> tuple[int, bytes, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return resp.status, resp.read(SAFE_MAX_BYTES), dict(resp.headers)
    except urllib.error.HTTPError as e:
        body = b""
        try:
            body = e.read(4096)
        except Exception:
            pass
        return e.code, body, dict(e.headers or {})
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, str(e).encode("utf-8", "ignore"), {}


def retry_after_seconds(headers: dict, body: bytes) -> float | None:
    """402·429 응답에서 대기 시간을 읽는다(헤더 우선, 본문 문구 보조)."""
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return max(0.0, float(str(v).strip()))
            except ValueError:
                pass
    m = re.search(r"retry after (\d+)\s*s", body.decode("utf-8", "ignore"), re.I)
    if m:
        return float(m.group(1)) + 1.0
    m = re.search(r'"retry_after"\s*:\s*(\d+)', body.decode("utf-8", "ignore"))
    if m:
        return float(m.group(1)) + 1.0
    return None


# ── 공급자 ───────────────────────────────────────────────────────────────
class Provider:
    name = "base"

    def __init__(self, width: int, height: int, seed: int) -> None:
        self.width, self.height, self.seed = width, height, seed

    def fetch(self, prompt: str) -> tuple[int, bytes, dict]:
        raise NotImplementedError

    def describe(self) -> str:
        return self.name


class Pollinations(Provider):
    name = "pollinations"

    def __init__(self, width: int, height: int, seed: int, api_key: str | None) -> None:
        super().__init__(width, height, seed)
        self.api_key = api_key

    def fetch(self, prompt: str) -> tuple[int, bytes, dict]:
        q = urllib.parse.quote(prompt, safe="")
        params = {
            "width": str(self.width), "height": str(self.height),
            "model": "flux", "nologo": "true", "seed": str(self.seed),
        }
        if self.api_key:
            url = POLLINATIONS_KEYED.format(prompt=q) + "?" + urllib.parse.urlencode(params)
            headers = {"Authorization": f"Bearer {self.api_key}",
                       "Accept": "image/jpeg,image/png"}
        else:
            url = POLLINATIONS_ANON.format(prompt=q) + "?" + urllib.parse.urlencode(params)
            headers = {"Accept": "image/jpeg,image/png",
                       "User-Agent": "sleep-history-skills/2.0"}
        return http_get(url, headers)

    def describe(self) -> str:
        return "pollinations (gen.pollinations.ai, 키 사용)" if self.api_key else \
               "pollinations (익명, 45초당 1장)"


class HuggingFace(Provider):
    name = "huggingface"

    def __init__(self, width: int, height: int, seed: int, api_key: str) -> None:
        super().__init__(width, height, seed)
        self.api_key = api_key

    def fetch(self, prompt: str) -> tuple[int, bytes, dict]:
        payload = {
            "inputs": prompt,
            "parameters": {
                "width": self.width, "height": self.height,
                "num_inference_steps": 4, "seed": self.seed,
            },
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "image/png,image/jpeg",
            "User-Agent": "sleep-history-skills/2.0",
        }
        return http_post_json(HF_FLUX_URL, payload, headers)

    def describe(self) -> str:
        return "huggingface (FLUX.1-schnell)"


def make_provider(kind: str, width: int, height: int, seed: int,
                  key_pl: str | None, key_hf: str | None) -> tuple[Provider, float]:
    """공급자와 기본 간격(초). make_thumbnail.py도 이 함수를 쓴다."""
    if kind == "huggingface":
        if not key_hf:
            die("HUGGINGFACE_API_KEY가 없습니다. huggingface.co/settings/tokens에서 "
                "무료 토큰을 만들고 .env에 넣으세요. (키 없이 쓰려면 --provider pollinations)")
        return HuggingFace(width, height, seed, key_hf), DEFAULT_DELAY
    provider = Pollinations(width, height, seed, key_pl or None)
    return provider, (DEFAULT_DELAY if key_pl else KEYLESS_INTERVAL)


def generate(provider: Provider, prompt: str, target_base: Path,
             delay: float, verbose: bool = True) -> tuple[Path | None, str]:
    """이미지 1장을 받아 저장한다. (경로, 상태문구)"""
    last_msg = ""
    for attempt in range(1, MAX_RETRIES + 1):
        status, raw, headers = provider.fetch(prompt)
        ctype = headers.get("Content-Type", headers.get("content-type", ""))
        # 200일 때만 쓴다. 혼잡할 때 오는 503 본문은 JPEG 헤더로 시작해도 잘린 파일이라
        # 화면에 초록·분홍 줄이 생긴다(실제로 겪었다).
        if status == 200 and raw:
            ext = sniff_ext(raw)
            if ext is None:
                last_msg = f"이미지 형식이 아님({ctype or '알 수 없음'}, {len(raw)}B)"
            elif len(raw) < 1024:
                last_msg = f"파일이 너무 작음({len(raw)}B)"
            else:
                path = target_base.with_suffix(ext)
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(path.suffix + ".part")
                tmp.write_bytes(raw)
                os.replace(tmp, path)
                return path, f"{path.name} ({pretty_size(len(raw))})"
        elif status in (402, 429) or (status == 503 and b"loading" in raw[:400].lower()):
            wait = retry_after_seconds(headers, raw) or 20.0
            wait = min(max(wait, 3.0), 300.0)
            last_msg = f"HTTP {status} — {wait:.0f}초 대기 후 재시도"
            if verbose:
                print(f"    · {last_msg}", flush=True)
            if attempt < MAX_RETRIES:
                time.sleep(wait)
            continue
        else:
            snippet = re.sub(r"[^\x20-\x7E\uAC00-\uD7A3]", " ",
                             raw[:200].decode("utf-8", "ignore"))
            snippet = re.sub(r"\s+", " ", snippet).strip()[:120]
            last_msg = f"HTTP {status or '연결 실패'} {ctype or ''} {snippet}".strip()

        if attempt < MAX_RETRIES and verbose:
            backoff = delay * (2 ** (attempt - 1))
            print(f"    · {last_msg} — {backoff:.1f}초 후 재시도", flush=True)
            time.sleep(backoff)
    return None, last_msg


# ── main ─────────────────────────────────────────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser(
        description="storyboard.json의 씬마다 수면용 배경 삽화를 만들고 bgImage를 기록한다.")
    ap.add_argument("storyboard", help="storyboard.json 경로")
    ap.add_argument("--script", default=None, help="script.json (문단 image_prompt를 함께 쓴다)")
    ap.add_argument("--out-dir", default=None,
                    help="이미지 저장 폴더 (기본 video/public/images/<slug>)")
    ap.add_argument("--provider", choices=["pollinations", "huggingface"],
                    default="pollinations")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--delay", type=float, default=None,
                    help=f"이미지 사이 간격(초). 기본은 키 있으면 {DEFAULT_DELAY}, "
                         f"익명이면 {KEYLESS_INTERVAL:.0f}")
    ap.add_argument("--limit", type=int, default=0, help="이번에 새로 만들 장수 상한(0=전부)")
    ap.add_argument("--min-bytes", type=int, default=MIN_BYTES,
                    help="이 크기 이상이면 이미 있는 이미지로 보고 건너뛴다")
    ap.add_argument("--force", action="store_true", help="캐시를 무시하고 다시 만든다")
    ap.add_argument("--seed", type=int, default=None, help="고정 시드(기본: 씬마다 다르게)")
    ap.add_argument("--style", default=STYLE_SUFFIX, help="다크 스타일 접미사")
    ap.add_argument("--no-style", action="store_true", help="접미사를 붙이지 않는다")
    ap.add_argument("--dry-run", action="store_true", help="프롬프트·경로만 출력")
    ap.add_argument("--attach", action="store_true",
                    help="네트워크 없이, 이미 있는 파일만 storyboard의 bgImage에 연결한다")
    ap.add_argument("--thumb", nargs="?", const="_thumbnail", default=None, metavar="NAME",
                    help="썸네일 배경만 생성(기본 _thumbnail.jpg). script의 youtube.thumb.prompt 사용")
    args = ap.parse_args()

    read_env()   # .env의 POLLINATIONS_API_KEY / HUGGINGFACE_API_KEY

    board_path = Path(args.storyboard)
    if not board_path.exists():
        die(f"storyboard 없음: {board_path}")
    board = load_json(board_path)
    meta = board.get("meta") or {}
    slug = meta.get("slug") or "sleep-longform"

    out_dir = Path(args.out_dir) if args.out_dir else Path("video/public/images") / slug
    suffix = "" if args.no_style else args.style

    script_map = script_prompts(args.script)

    # 공급자 준비
    key_pl = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    key_hf = os.environ.get("HUGGINGFACE_API_KEY", "").strip() or \
             os.environ.get("HF_TOKEN", "").strip()
    provider, default_delay = make_provider(args.provider, args.width, args.height,
                                            args.seed or 0, key_pl or None, key_hf or None)
    delay = args.delay if args.delay is not None else default_delay

    # ── 썸네일 배경만 뽑기 ────────────────────────────────────────────────
    if args.thumb:
        thumb_prompt = ""
        if args.script:
            sp = Path(args.script)
            if sp.exists():
                try:
                    thumb_prompt = ((load_json(sp).get("youtube") or {}).get("thumb") or {}).get("prompt", "")
                except (ValueError, OSError):
                    thumb_prompt = ""
        if not thumb_prompt:
            thumb_prompt = (meta.get("thumbnail") or {}).get("prompt", "")
        if not thumb_prompt:
            die("썸네일 프롬프트가 없습니다. script.json의 youtube.thumb.prompt를 채우세요.")
        prompt = with_style(thumb_prompt, THUMB_SUFFIX, THUMB_PROMPT_MAX)
        target = out_dir / args.thumb
        print(f"썸네일 배경 · {args.width}×{args.height} · {target}")
        print(f"  프롬프트: {prompt}")
        if args.dry_run:
            print("dry-run — 요청하지 않았습니다")
            return 0
        if target.with_suffix(".jpg").exists() and not args.force:
            print(f"  이미 있음: {target.with_suffix('.jpg')} (--force로 다시)")
            return 0
        path, status = generate(provider, prompt, target, delay)
        if path is None:
            print(f"실패: {status}", file=sys.stderr)
            return 1
        rel = public_rel(out_dir, slug, path.name)
        meta.setdefault("thumbnail", {})["bgImage"] = rel
        board["meta"] = meta
        save_json(board_path, board)
        print(f"  완료 {status} → storyboard meta.thumbnail.bgImage = {rel}")
        return 0

    scenes: list[tuple[dict, str, dict]] = []   # (chapter, scene, prompt)
    for ch in board.get("chapters", []):
        for sc in ch.get("scenes", []):
            sid = sc.get("id", "?")
            prompt = (scene_prompt_from_data(sc)
                      or script_map.get(sid, "")
                      or compose_prompt(ch.get("title", ""), sc.get("displayText", ""),
                                        sc.get("type", "")))
            scenes.append((ch, sc, with_style(prompt, suffix)))

    if not scenes:
        die("storyboard에 씬이 없습니다")

    print(f"{meta.get('title', '(제목 없음)')} · slug {slug}")
    print(f"공급자 {provider.describe()} · {args.width}×{args.height} · 간격 {delay:.1f}초")
    print(f"저장 위치 {out_dir} (public 경로 {public_rel(out_dir, slug, '<scene>.jpg')})")
    print(f"씬 {len(scenes)}개" + (f" · 이번 상한 {args.limit}장" if args.limit else ""))
    print("-" * 70)

    made = skipped = failed = 0
    failures: list[tuple[str, str]] = []
    started = time.time()

    for idx, (ch, sc, prompt) in enumerate(scenes):
        sid = sc.get("id", "?")
        target = out_dir / sid
        existing = None
        if not args.force:
            for ext in (".jpg", ".png", ".webp"):
                p = target.with_suffix(ext)
                if p.exists() and p.stat().st_size >= args.min_bytes:
                    existing = p
                    break

        if existing is not None:
            rel = public_rel(out_dir, slug, existing.name)
            if sc.get("bgImage") != rel:
                sc["bgImage"] = rel
            skipped += 1
            print(f"[{idx + 1}/{len(scenes)}] {sid} — 있음, 건너뜀 ({existing.name})")
            continue

        if args.limit and made >= args.limit:
            print(f"[{idx + 1}/{len(scenes)}] {sid} — 상한 도달, 남김")
            continue

        if args.attach:
            print(f"[{idx + 1}/{len(scenes)}] {sid} — 파일 없음, 그대로 둠")
            continue

        if args.dry_run:
            print(f"[{idx + 1}/{len(scenes)}] {sid} (dry-run)")
            print(f"    파일: {target.with_suffix('.jpg')}")
            print(f"    프롬프트: {prompt}")
            made += 1
            continue

        print(f"[{idx + 1}/{len(scenes)}] {sid} — 생성 중…", end="", flush=True)
        t0 = time.time()
        if args.seed is not None:
            seed = args.seed
        elif args.force:
            # 같은 프롬프트·같은 시드는 같은 그림이 온다(Pollinations 캐시).
            # --force는 "다시 뽑기"이므로 시드를 매번 바꾼다.
            seed = (zlib.crc32(sid.encode()) + random.randrange(1, 999_983)) % 1_000_000
        else:
            seed = zlib.crc32(sid.encode()) % 1_000_000
        provider.seed = seed
        path, status = generate(provider, prompt, target, delay)
        took = time.time() - t0
        if path is not None:
            rel = public_rel(out_dir, slug, path.name)
            sc["bgImage"] = rel
            made += 1
            print(f"\r[{idx + 1}/{len(scenes)}] {sid} — 완료 {status} · {took:.1f}초")
            save_json(board_path, board)     # 중간에 끊겨도 남게 한 장마다 저장
        else:
            failed += 1
            failures.append((sid, status))
            print(f"\r[{idx + 1}/{len(scenes)}] {sid} — 실패: {status}")

        if made and (idx + 1) < len(scenes):
            time.sleep(delay)

    if not args.dry_run and (made or skipped):
        save_json(board_path, board)

    # 프롬프트 확인용 파일(선택) — 나중에 손보기 쉽게
    if not args.dry_run:
        outline = out_dir / "_prompts.txt"
        try:
            outline.parent.mkdir(parents=True, exist_ok=True)
            outline.write_text("\n\n".join(f"{sc['id']}\n{prompt}" for _, sc, prompt in scenes),
                               encoding="utf-8")
        except OSError:
            pass

    total_t = time.time() - started
    print("-" * 70)
    print(f"생성 {made}장 · 건너뜀 {skipped}장 · 실패 {failed}장 · {total_t / 60:.1f}분")
    if args.dry_run:
        print("dry-run — 네트워크 요청과 파일 쓰기를 하지 않았습니다")
        return 0
    if failed:
        for sid, msg in failures[:10]:
            print(f"  실패 {sid}: {msg}", file=sys.stderr)
        print("실패한 씬은 다시 실행하면 이어서 만듭니다(성공분은 캐시).", file=sys.stderr)
        return 1
    print(f"storyboard 갱신: {board_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
