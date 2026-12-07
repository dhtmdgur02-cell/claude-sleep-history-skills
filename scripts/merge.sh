#!/usr/bin/env bash
# 수면용 장편: chunk 병합 → BGM 아주 얕게 덕킹 → -14 LUFS 2-pass 정규화 → out/final.mp4
#
#   bash scripts/merge.sh output/<슬러그>                       # 정규화만
#   bash scripts/merge.sh output/<슬러그> assets/bgm/sleep-ambient.mp3
#
# 수면용 기본값: BGM -30dB, 덕킹은 완만하게(ratio 3, release 1.5초), BGM 앞뒤 페이드.
# 환경변수: BGM_DB(-30) LOUD_TARGET(-14) DUCK_* BGM_FADE_IN(6) BGM_FADE_OUT(12) MASTER_FADE_OUT(0)
set -euo pipefail

RUN_DIR="${1:-}"
BGM="${2:-}"
if [[ -z "$RUN_DIR" ]]; then
  echo "사용법: bash scripts/merge.sh <output/run-dir> [bgm.mp3]" >&2
  exit 2
fi
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg가 없습니다. 설치 후 다시 실행하세요." >&2
  exit 2
fi

BGM_DB="${BGM_DB:--30}"
LOUD_TARGET="${LOUD_TARGET:--14}"
DUCK_THRESHOLD="${DUCK_THRESHOLD:-0.03}"
DUCK_RATIO="${DUCK_RATIO:-3}"
DUCK_ATTACK="${DUCK_ATTACK:-120}"
DUCK_RELEASE="${DUCK_RELEASE:-1500}"
BGM_FADE_IN="${BGM_FADE_IN:-6}"
BGM_FADE_OUT="${BGM_FADE_OUT:-12}"
MASTER_FADE_OUT="${MASTER_FADE_OUT:-0}"

# BGM 경로는 현재 위치 기준으로 먼저 절대경로로 바꿔 둔다(아래에서 cd 하므로)
if [[ -n "$BGM" && "$BGM" != /* ]]; then
  BGM="$PWD/$BGM"
fi
mkdir -p "$RUN_DIR/out" "$RUN_DIR/render"

cd "$RUN_DIR"
VOICE="render/voice.mp4"
MIX="render/mix.m4a"
FINAL="out/final.mp4"

# 1) chunk 목록 (0을 채운 두 자리 번호, 100개 이상이면 세 자리도 정렬됨)
shopt -s nullglob
CHUNKS=(render/chunk_*.mp4)
if [[ ${#CHUNKS[@]} -eq 0 ]]; then
  echo "render/chunk_*.mp4 가 없습니다. ③ 렌더를 먼저 끝내세요." >&2
  exit 2
fi
: > render/concat.txt
for f in "${CHUNKS[@]}"; do
  printf "file '%s'\n" "$PWD/$f" >> render/concat.txt
done
echo "chunk ${#CHUNKS[@]}개 병합 → $VOICE"

# 2) 무재인코딩 병합
if ! ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i render/concat.txt \
      -c copy -movflags +faststart "$VOICE"; then
  echo "무재인코딩 병합 실패 — 재인코딩으로 다시 붙입니다(파라미터 불일치)." >&2
  ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i render/concat.txt \
    -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
    -c:a aac -b:a 192k -ar 48000 -ac 2 "$VOICE"
fi

DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$VOICE")
echo "병합 길이: ${DUR}s"
if [[ -f storyboard.json ]]; then
  EXPECT=$(python3 -c "import json;d=json.load(open('storyboard.json'))['meta'];print(round(d['totalFrames']/d['fps'],2))")
  echo "storyboard 기대 길이: ${EXPECT}s"
  python3 - "$DUR" "$EXPECT" <<'PY'
import sys
a, b = float(sys.argv[1]), float(sys.argv[2])
diff = abs(a - b)
if diff > 2.0:
    print(f"  ⚠️  차이 {diff:.2f}초 — chunk 누락이나 프레임 계산 오류를 확인하세요")
else:
    print(f"  차이 {diff:.2f}초 — 정상 범위")
PY
  # 챕터 경계에서 소리가 잘리지 않는지 1초 미리듣기 파일을 남긴다
  mkdir -p render/seams
  python3 - <<'PY'
import json, subprocess
d = json.load(open("storyboard.json"))
fps = d["meta"]["fps"]
for ch in d["chapters"][1:]:
    t = ch["startFrame"] / fps
    out = f"render/seams/{ch['id']}.wav"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-ss", f"{max(0, t - 1.5):.2f}", "-t", "3", "-i", "render/voice.mp4",
                    "-ar", "48000", "-ac", "1", out], check=False)
print("  챕터 경계 미리듣기 → render/seams/")
PY
fi

# 3) BGM 덕킹 믹스 (아주 얕게, 완만하게)
SOURCE="$VOICE"
if [[ -n "$BGM" ]]; then
  if [[ ! -f "$BGM" ]]; then
    echo "BGM 파일을 찾을 수 없습니다: $BGM" >&2
    exit 2
  fi
  echo "BGM 덕킹 믹스 (${BGM_DB}dB, ratio ${DUCK_RATIO}, release ${DUCK_RELEASE}ms)"
  ffmpeg -y -hide_banner -loglevel error -i "$VOICE" -stream_loop -1 -i "$BGM" \
    -filter_complex "\
[1:a]atrim=0:${DUR},volume=${BGM_DB}dB,\
afade=t=in:st=0:d=${BGM_FADE_IN},\
afade=t=out:st=$(python3 -c "print(max(0, float('${DUR}') - ${BGM_FADE_OUT}))"):d=${BGM_FADE_OUT},\
aresample=48000,aformat=channel_layouts=stereo[bg];\
[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice][key];\
[bg][key]sidechaincompress=threshold=${DUCK_THRESHOLD}:ratio=${DUCK_RATIO}:attack=${DUCK_ATTACK}:release=${DUCK_RELEASE}[bgduck];\
[voice][bgduck]amix=inputs=2:duration=first:normalize=0[aout]" \
    -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 "$MIX"
  SOURCE="$MIX"
  echo "  BGM 없이 들을 때와 음량이 비슷한지 30초 미리듣기로 확인하세요: $MIX"
fi

# 4) 1차 측정 (loudnorm JSON) — 여기서부터 cwd는 RUN_DIR이다
echo "음량 1차 측정"
ffmpeg -hide_banner -nostats -i "$SOURCE" \
  -af "loudnorm=I=${LOUD_TARGET}:TP=-1.5:LRA=11:print_format=json" \
  -f null - 2> render/loudnorm.log || true

python3 - "$PWD" <<'PY'
import json, re, sys
from pathlib import Path
run = Path(sys.argv[1])
log = (run / "render/loudnorm.log").read_text(errors="ignore")
m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", log, re.S)
if not m:
    sys.exit("loudnorm 측정값을 찾지 못했습니다. render/loudnorm.log를 확인하세요.")
data = json.loads(m.group(0))
(run / "render/loudnorm.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
print(f"측정: I={data['input_i']} LUFS, TP={data['input_tp']} dBTP, LRA={data['input_lra']}")
PY

read -r M_I M_TP M_LRA M_TH M_OFF < <(python3 - <<'PY'
import json
d = json.load(open("render/loudnorm.json"))
print(d["input_i"], d["input_tp"], d["input_lra"], d["input_thresh"], d["target_offset"])
PY
)

# 5) 2차 적용 (+ 선택적 마스터 페이드아웃 — 수면용은 기본 0)
if [[ "$M_I" == "-inf" || "$M_I" == "inf" ]]; then
  echo "  ⚠️  측정 음량이 ${M_I}입니다(무음에 가까움) — 정규화를 건너뜁니다." >&2
  echo "     오디오 파일이 비어 있지 않은지 확인하세요: render/voice.mp4" >&2
  ffmpeg -y -hide_banner -loglevel error -i "$SOURCE" \
    -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart "$FINAL"
  echo "완료(정규화 생략): $RUN_DIR/$FINAL"
  exit 0
fi
echo "음량 2차 적용 → $FINAL"
FADE_FILTER=""
if python3 -c "import sys;sys.exit(0 if float('${MASTER_FADE_OUT}')>0 else 1)"; then
  ST=$(python3 -c "print(max(0, float('${DUR}') - ${MASTER_FADE_OUT}))")
  FADE_FILTER=",afade=t=out:st=${ST}:d=${MASTER_FADE_OUT}"
  echo "  마스터 페이드아웃 ${MASTER_FADE_OUT}s (아웃트로 마지막 호흡이 잘리지 않는지 확인)"
fi
ffmpeg -y -hide_banner -loglevel error -i "$SOURCE" \
  -af "loudnorm=I=${LOUD_TARGET}:TP=-1.5:LRA=11:measured_I=${M_I}:measured_TP=${M_TP}:measured_LRA=${M_LRA}:measured_thresh=${M_TH}:offset=${M_OFF}:linear=true${FADE_FILTER}" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart "$FINAL"

# 6) 검증
echo "--- 최종 검증 ---"
ffprobe -v error -show_entries \
  format=duration,size:stream=codec_name,width,height,r_frame_rate,sample_rate,channels \
  -of default=noprint_wrappers=1 "$FINAL"
echo ""
ffmpeg -hide_banner -nostats -i "$FINAL" -af ebur128=framelog=quiet -f null - 2>&1 \
  | grep -E "I:|Peak:|LRA:" | tail -3 || true
echo ""
echo "긴 무음(2초 이상) 구간 — 수면용은 문단 호흡만 있어야 정상"
ffmpeg -hide_banner -nostats -i "$FINAL" -af silencedetect=noise=-50dB:d=2.0 -f null - 2>&1 \
  | grep -c "silence_duration" || true
echo "완료: $RUN_DIR/$FINAL"
