---
name: ffmpeg-master-youtube
description: 챕터별로 렌더한 chunk MP4를 병합하고, 말하는 구간에서 BGM을 아주 완만하게 낮추며(수면용 덕킹), -14 LUFS로 음량을 정규화하고, 유튜브용 SRT 자막·챕터 타임스탬프·v3 제목/설명/태그와 16:9 썸네일(인물 클로즈업 + 2줄 6~10자 문구)을 만든다. 렌더가 끝난 뒤 최종 MP4와 업로드 메타를 만들 때 사용한다.
---

# 병합 · BGM 덕킹 · 음량 정규화 · 유튜브 메타 (수면 장편)

## 언제 쓰나

- ③ 단계 chunk 렌더가 끝났을 때
- BGM이 목소리를 덮거나, 음량이 작다/크다, 밤에 들을 때 소리가 튄다는 피드백이 있을 때
- 자막·챕터·제목을 다시 뽑아야 할 때

## 입출력

| | 내용 |
|---|---|
| 입력 | `render/chunk_01.mp4` …, `storyboard.json`, `script.json`, BGM 파일 |
| 출력 | `out/final.mp4`, `out/final.srt`, `out/thumbnail.jpg`, `out/youtube.md` |

---

## 1. 병합

chunk는 같은 컴포지션에서 같은 설정으로 렌더됐으므로 재인코딩 없이 붙인다.

```bash
cd output/<슬러그>
ls "$PWD"/render/chunk_*.mp4 | sort | sed "s/^/file '/; s/$/'/" > render/concat.txt
ffmpeg -y -hide_banner -f concat -safe 0 -i render/concat.txt \
  -c copy -movflags +faststart render/voice.mp4
```

- 목록의 경로는 **절대경로**로 쓴다. ffmpeg는 목록 파일 위치를 기준으로 상대경로를 풀기 때문에 `render/chunk_01.mp4`를 그대로 넣으면 `render/render/...`를 찾다 실패한다.
- `chunk_01 … chunk_10`처럼 **0을 채운 두 자리** 번호를 쓴다(정렬 때문). 100개를 넘으면 세 자리로 통일한다.
- 붙인 뒤 반드시 길이를 확인한다. 합이 storyboard 총 길이와 **2초 이상** 차이 나면 chunk 누락이다.

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 render/voice.mp4
python3 -c "import json;d=json.load(open('storyboard.json'))['meta'];print(d['totalFrames']/d['fps'])"
```

`-c copy`가 실패하면(파라미터 불일치) 재인코딩으로 붙인다. 원인은 대개 chunk마다 `--crf`·`--pixel-format`이 달랐던 것이다.

```bash
ffmpeg -y -f concat -safe 0 -i render/concat.txt \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -ar 48000 -ac 2 render/voice.mp4
```

---

## 2. BGM 덕킹 + 음량 정규화

`scripts/merge.sh`가 아래를 한 번에 한다. 개별 명령을 이해해 두면 문제를 고칠 수 있다.

```bash
bash scripts/merge.sh output/<슬러그>                              # BGM 없이 정규화만
bash scripts/merge.sh output/<슬러그> assets/bgm/sleep-ambient.mp3 # BGM 포함
```

동작 순서:
1. chunk 병합 → `render/voice.mp4` (+ 길이 대조, 챕터 경계 미리듣기 wav 생성)
2. BGM이 있으면 **덕킹 믹스** → `render/mix.m4a` (아직 음량 정규화 전)
3. 1차 측정(`loudnorm print_format=json`)으로 실제 LUFS/True Peak를 읽음
4. 측정값을 넣어 2차 적용 → `out/final.mp4`

### 수면용 덕킹 필터 (핵심)

```bash
ffmpeg -y -i render/voice.mp4 -stream_loop -1 -i sleep-ambient.mp3 \
 -filter_complex "\
 [1:a]atrim=0:DUR,volume=-30dB,\
afade=t=in:st=0:d=6,afade=t=out:st=FADE_ST:d=12,\
aresample=48000,aformat=channel_layouts=stereo[bg];\
 [0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice][key];\
 [bg][key]sidechaincompress=threshold=0.03:ratio=3:attack=120:release=1500[bgduck];\
 [voice][bgduck]amix=inputs=2:duration=first:normalize=0[aout]" \
 -map 0:v -map "[aout]" -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 render/mix.m4a
```

수면 콘텐츠의 기본값과 이유:

| 값 | 기본 | 이유 |
|---|---|---|
| BGM 음량 | **-30dB** (일반 롱폼 -24dB보다 6dB 낮게) | BGM을 "인지"하면 잠이 깬다. 목소리 아래에서 겨우 들려야 한다 |
| threshold | 0.03 (-30dB) | 목소리가 이보다 크면 BGM을 누른다 |
| ratio | **3** (일반 8) | 8은 덕킹이 "출렁"여 들린다. 완만하게 눌러야 자연스럽다 |
| attack | 120ms | 너무 빠르면 말소리 첫 음절에 BGM이 툭 꺼진다 |
| release | **1500ms** | 문장이 끝난 뒤 1.5초에 걸쳐 서서히 돌아온다 |
| BGM 페이드 | 시작 6초 / 끝 12초 | 영상이 뚝 끊기지 않고 사라진다 |
| `normalize=0` | 필수 | 빼면 amix가 두 트랙을 절반으로 줄여 목소리가 작아진다 |

- `aresample`·`aformat`을 먼저 거는 이유: BGM과 목소리의 샘플레이트·채널이 다르면 `sidechaincompress`가 오류를 낸다.
- **BGM 반복 이음새**: `-stream_loop`은 파일 끝에서 다시 시작하므로 앰비언트 곡은 이음새가 들릴 수 있다. 40~80분 편은 ① 영상보다 긴 곡을 쓰거나 ② 아래처럼 미리 크로스페이드로 이어 붙인 루프 파일을 만든다.

```bash
# 10분 곡을 80분 루프로 (이음새 8초 크로스페이드, 8회 반복)
ffmpeg -y -stream_loop 7 -i loop10m.mp3 -af "acrossfade=d=8:c1=tri:c2=tri" loop80m.mp3
```

- **효과음은 넣지 않는다.** 전환음·페이지 넘김·바람·심장박동·새소리 모두 금지(수면 방해 + 정책상 자극 요소).

### 음량 정규화 (2-pass, -14 LUFS)

유튜브는 -14 LUFS 기준으로 재생 음량을 맞춘다. 여기에 맞춰 두면 다른 채널과 음량이 튀지 않는다.

```bash
# 1차: 측정만 (출력은 버림)
ffmpeg -hide_banner -i render/mix.m4a \
  -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2> render/loudnorm.log

# 2차: 측정값 적용 (로그 끝의 JSON 블록에서 input_i 등 5개 값을 꺼내 넣는다)
ffmpeg -y -i render/mix.m4a \
  -af loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=<I>:measured_TP=<TP>:measured_LRA=<LRA>:measured_thresh=<thresh>:offset=<offset>:linear=true \
  -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart out/final.mp4
```

- `TP=-1.5`(True Peak): AAC 변환 뒤에도 클리핑이 안 생기게 여유를 둔다.
- `linear=true`: 다이내믹 프로세싱 없이 게인만 조정한다. 목소리 톤과 숨소리가 변하지 않는다(수면 콘텐츠에서 특히 중요).
- **LRA를 인위적으로 줄이지 않는다.** 컴프레서로 낮을 조이면 속삭임이 커져 잠든 사람이 깬다.
- 40~80분 한 편 안에서 음량이 일정해야 한다. 중간에 광고가 들어가면 그 자리에서 음량이 튄다 → **중간 광고는 넣지 않는다.**

### 검증 (필수)

```bash
ffmpeg -hide_banner -i out/final.mp4 -af ebur128=framelog=quiet -f null - 2>&1 | tail -12
```

- `I:`가 **-14 ± 0.5 LUFS**, `Peak`이 **-1.5dBTP 이하**
- 30초만 들어보고 판단: 목소리가 BGM에 묻히는가 / BGM이 갑자기 커지는가 → 묻히면 `BGM_DB`를 -3dB 더 낮춘다
- 밤에 실제로 들어본다: 스피커 볼륨을 평소보다 낮추고 10분. **고음이 쌓여 귀가 아프면** BGM을 더 낮추고 `--crf`와 무관하게 원본 TTS의 speaker_boost를 확인한다

---

## 3. SRT 자막

```bash
python3 scripts/make_srt.py --storyboard storyboard.json --out out/final.srt
```

규칙:
- **컷의 `captionText`**(그 컷이 읽는 문장 구간)를 우선 쓴다. 없으면 `displayText` 전체. 컷마다 오디오 구간이 실측돼 있으므로 자막이 옆 컷으로 새지 않는다
- 컷의 **오디오 구간**(`audioFrames`)을 문장·글자 수 비율로 나눠 큐를 만든다(실측 오차 1초 이내)
- 한 큐 **2줄 × 22자** 이내, 최소 1.4초(수면 시청자는 자막을 빨리 읽지 않는다)
- 문장이 끝나는 지점(마침표·물음표)에서 자른다. 조사 중간에서 자르지 않는다
- 문단 호흡(`pauseSec`) 구간에는 자막을 넣지 않는다(화면에 글자가 남아 있으면 눈이 깨어난다)
- 숫자는 `display_text` 그대로(1392년). TTS 읽기 표기를 자막에 쓰지 않는다
- 자동 생성 자막을 올린 뒤 **이 SRT로 교체**하면 오탈자가 줄어든다

정확한 단어 단위 싱크가 필요하면 Whisper 정렬을 추가한다(선택, 40분이면 5~10분 소요):

```bash
whisper audio/ch01_p01.mp3 --language ko --model small --output_format json
```

---

## 4. 챕터 타임스탬프

`storyboard.json`의 `chapters[].startFrame`에서 계산한다. 반올림은 **내림(floor)**.

```bash
python3 - <<'PY'
import json
b = json.load(open('storyboard.json'))
fps = b['meta']['fps']
for ch in b['chapters']:
    s = ch['startFrame'] // fps
    print(f"{s//60:02d}:{s%60:02d} {ch['title']}")
PY
```

유튜브 규칙:
- 첫 챕터는 반드시 `00:00`
- 3개 이상, 각 10초 이상 (우리 구조는 자동 충족)
- 설명란에 타임스탬프를 넣으면 진행바에 챕터가 생긴다 → 잠들기 전 사람이 원하는 장면으로 바로 건너뛴다
- 챕터 제목은 **낮은 어조**로. ("01 새 나라의 첫아침" O / "01 충격! 조선의 비밀" X)

---

## 5. 제목·설명·태그·썸네일

`out/youtube.md`에 아래를 만든다.

### 제목 (v3)

v3의 제목은 **클릭률**이 목적이다. 수면 키워드를 앞세우던 v2 공식은 클릭이 약했다.
구조: **`[호기심/갈등 훅]｜[사건 키워드] (밤에 듣는 역사)`**

| 안 | 예 |
|---|---|
| 훅형(기본) | `눈이 멀어가던 세종이 신하들을 가두면서까지 지킨 28자｜훈민정음 창제 비사 (밤에 듣는 역사)` |
| 미스터리형 | `500년 동안 아무도 못 연 상자｜조선 왕실의 숨은 기록 (밤에 듣는 역사)` |
| 인물형 | `성을 쌓고도 웃지 못한 왕｜정조의 마지막 3년 (밤에 듣는 역사)` |

- **50자 안팎**(60자 초과는 경고), 소재 키워드를 앞 20자 안에.
- 훅과 사건 키워드를 `｜`로 나눈다. 채널 태그 `(밤에 듣는 역사)`로 수면 채널임을 알린다.
- **썸네일 문구를 제목에 그대로 반복하지 않는다.** 썸네일은 장면의 한 조각(`신하들을 가둔 왕`), 제목은 사건 전체.
- 낚시·공포·자극 표현 금지(`충격`, `소름`, `경악`, `최초 공개`, `지금 안 보면`).
- 러닝타임은 제목에 넣지 않는다(썸네일 오른쪽 아래 배지가 보여 준다).

### 설명 (앞 2줄이 승부)

```
[1~2줄: 오늘 밤 지나갈 장면을 한 문장으로 — 검색 스니펫에 그대로 노출]
예) 1392년의 건국부터 1776년 정조의 즉위까지, 조선 오백 년의 네 장면을 천천히 듣는 수면 낭독입니다.
    불을 낮추고 들으세요. 광고 없이 이어집니다.

[타임스탬프]
00:00 오늘 밤의 지도
01:12 새 나라의 첫아침
…

[본문 3~5문장: 다룬 시대·인물과 해석의 범위]
[자료 출처 — 영상에 쓴 sources를 그대로. 사료명·기관명·링크]
[고지]
이 영상의 낭독은 인공지능 음성으로 제작했습니다. 사료를 바탕으로 정리했으며, 해석은 해설자의 관점입니다.
수면과 휴식을 돕기 위한 콘텐츠이며, 의학적 효능을 주장하지 않습니다.
```

### 태그 (10~15개)

- 1순위: 소재 (`조선`, `한국사`, `조선왕조실록`, `정조`, `세종`)
- 2순위: 수면·청취 상황 (`자면서듣는역사`, `잠들기전`, `수면낭독`, `잠오는이야기`, `오디오북`)
- 3순위: 포맷 (`역사다큐`, `역사이야기`, `긴영상`, `asmr`은 쓰지 않는다 — 기대 불일치)
- 띄어쓰기 없는 형태를 하나씩 섞는다(`자면서듣는역사`)

### 썸네일 (1280×720, 2MB 이하) — `make_thumbnail.py`

v3 썸네일은 **영상 프레임 캡처가 아니라 별도 생성**이다. 어두운 건물 풍경 위에 제목을 반복하면 클릭이 안 나온다.
목표는 **인물의 표정/결정적 순간 + 강한 명암 대비 + 2줄 문구**다.

```bash
python3 scripts/make_thumbnail.py \
  --script output/<슬러그>/script.json \
  --storyboard output/<슬러그>/storyboard.json \
  --out output/<슬러그>/out/thumbnail.jpg
```

동작:

1. `youtube.thumb.prompt`로 **1280×720** 배경 생성(`video/public/images/<슬러그>/_thumbnail.jpg`, 재실행 시 재사용)
2. 문구 props(`out/thumbnail.jpg.props.json`) 작성
3. `video/`에서 `npx remotion still src/index.ts Thumbnail`로 **문구를 렌더러가 그린다** (AI에게 글자를 그리게 하지 않는다)

| 항목 | 규칙 |
|---|---|
| 문구 | **최대 2줄, 줄당 6~10자**. 예: `신하들을 가둔 왕` / `눈이 멀어가면서도` |
| 금지 | `수면 낭독`, `잠들기 전`, `자면서 듣는` 같은 설명형 부제 |
| 배경 | 인물 표정·결정적 순간, 16:9, 강한 키아로스쿠로. 건물 풍경만 있는 그림 금지 |
| 여백 | 우하단(길이 배지)·우상단(나중에 볼 목록) 비우기 — `Thumbnail.tsx`가 왼쪽 아래에 문구를 둔다 |
| 글자 | 96~112px 명조, 아이보리 + 금빛. 순백 금지 |
| 용량 | 2MB 이하 |

- node가 없는 환경이면 배경만 `out/thumbnail-bg.jpg`로 남기고 실행할 명령을 알려 준다(`--no-render`).
- 익명 Pollinations 배경에는 오른쪽 아래 로고가 남는다. **공개용은 키 또는 Hugging Face로 `--force` 재생성**한다.
- 배경에 AI가 글자·간판을 그려 넣었으면 그 컷만 `--force`로 다시 뽑는다.
- 영상 프레임을 그대로 쓰고 싶으면(인물 없는 풍경 편): `ffmpeg -ss 00:06:30 -i out/final.mp4 -frames:v 1 -vf "scale=1280:-2" -q:v 2 out/thumbnail.jpg` — 다만 v3 기본은 위 합성 방식이다.

## 6. 최종 점검

```bash
ffprobe -v error -show_entries \
format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate,sample_rate,channels \
-of default=noprint_wrappers=1 out/final.mp4
```

| 항목 | 기준 |
|---|---|
| 길이 | 20~90분(파일럿 25~40, 정규 40~80), storyboard와 ±1초 |
| 영상 | h264, 1920×1080, 30fps |
| 오디오 | aac, 48000Hz, 2ch, 192kbps |
| 음량 | -14 ± 0.5 LUFS, TP ≤ -1.5dBTP |
| 파일 | `-movflags +faststart` 적용(업로드 후 즉시 재생) |
| 썸네일 | 1280×720, 2줄 문구, 설명형 부제 없음 |
| 자막 | 첫 큐가 00:00:00, 마지막 큐가 영상 끝보다 0.5초 이상 앞 |
| 무음 | 2초 이상 무음 구간이 문단 호흡 자리에만 있는가 |

마지막으로 **처음 60초와 마지막 60초를 직접 재생**한다. 도입에 큰 소리·효과음이 없는지, 결말 인사와 고지가 잘리지 않았는지 확인한다.

---

## 7. 업로드 (사람이 한다)

자동화하지 않는다. 사용자에게 넘길 것:

1. `out/final.mp4`
2. `out/final.srt`
3. `out/thumbnail.jpg`
4. `out/youtube.md` (제목 3안·설명·태그·챕터)

유튜브 스튜디오 체크리스트(사람이 직접):

- [ ] **합성 콘텐츠 표시** — "변경되거나 합성된 콘텐츠" 항목에서 AI 음성 사용을 표시한다(실존 인물 사칭·허위 정보 위험이 없어도, 낭독형은 표시가 안전하다)
- [ ] 자동 자막을 올린 뒤 `final.srt`로 교체
- [ ] 설명란 타임스탬프로 챕터 생성 확인(첫 챕터 00:00)
- [ ] **중간 광고 끔** — 수면 콘텐츠에서 광고는 이탈·악몽 민원의 원인이다
- [ ] 재생목록에 넣기("자면서 듣는 역사" 시리즈)
- [ ] 고정 댓글: 오늘 밤의 장면 한 줄 + 다음 편 예고(가벼운 한 줄, 구독 요구 없음)
- [ ] 아동용 아님 / 연령 제한 없음 확인
- [ ] 수익화 정책 자가 점검: 사료 출처 표기, 자극적 표현 없음, 실존 인물 음성 복제 없음, 의료·금융 조언 없음

---

## 8. 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| 병합 길이가 2초 이상 짧다 | chunk 누락 | `render/chunk_*.mp4` 개수와 챕터 수 비교, `--frames` 재계산 |
| 이음새에서 "툭" 소리 | chunk 경계가 문장 중간 | 경계를 챕터 `startFrame`에 맞춰 재렌더 |
| BGM이 출렁인다 | ratio·release가 급하다 | `DUCK_RATIO=2`, `DUCK_RELEASE=2000` |
| BGM 이음새가 들린다 | 짧은 곡을 루프 | 크로스페이드 루프 파일 사용(2절) |
| 음량이 -14보다 낮게 나온다 | 1차 측정 실패(로그 JSON 없음) | `render/loudnorm.log` 확인 후 재실행 |
| 목소리가 작아졌다 | `normalize=0` 누락 | 필터 확인 |
| 자막이 3초씩 밀린다 | 챕터 모드 TTS(비율 배분) | 문단별 모드로 재생성하거나 `final.srt`를 자동 자막으로 대체 |
| 썸네일 문구가 안 보인다 | props 경로·`line1` 누락 | `make_thumbnail.py`가 만든 `*.props.json`을 `--props`로 넘겼는지 확인 |
| 썸네일에 AI 글자가 섞였다 | 모델이 간판·글자를 그림 | 그 배경만 `--force` 재생성, 프롬프트에 `no text` 유지 |
| 40분인데 파일이 2~3GB | 정상(crf 18, 어두운 화면은 압축이 잘 된다) | 업로드 제한은 256GB·12시간이므로 문제 없음 |
