---
name: tts-and-timing
description: 밤에 듣는 역사책 대본을 차분한 저음 낭독으로 문단별 음성화하고, ffprobe 실측 초를 문단의 컷(cut) 비율로 나눠 15~25초짜리 씬들로 만든 storyboard.json(v3)을 생성한다. ElevenLabs·Gemini 프리셋, 0.90~0.95배속, 발음 확인, 오디오 품질 점검, 컷 타이밍·자막 구간(captionText) 계산을 담당한다.
---

# TTS 생성 + 실측 타이밍 (수면 낭독)

## 언제 쓰나

- `script.json`이 준비됐고 영상 화면을 만들기 전
- 대본을 고쳐 일부 문단만 다시 읽혀야 할 때 (`--only`)
- 40~80분 정규편의 총 길이를 실측으로 확인해야 할 때

## 원칙

**Audio-First.** 화면 길이는 절대 짐작하지 않는다. 음성을 먼저 만들고 `ffprobe`로 실제 초를 잰 뒤, 그 초를 **컷 비율**로 나누고 **호흡(`pause_sec`)** 을 더해 프레임을 계산한다.

v3의 1:1 규칙은 두 단계다.

```
문단(paragraph) 1개 = 오디오 파일 1개          ← 재생성·과금 단위
컷(cut)     1개 = 영상 씬 1개 = 배경 삽화 1장  ← 15~25초, 화면 전환 단위
```

문단 오디오를 컷 `share`(기본 균등) 비율로 나눠 씬 길이를 만들고, 호흡은 **문단의 마지막 컷**에만 붙인다.
그래서 20분 영상이면 50~70개의 씬이 생기고, 그림이 3분씩 멈춰 있는 v2의 문제가 사라진다.

수면 콘텐츠에서 오디오는 화면보다 중요하다. 시청자는 대부분 **화면을 보지 않고 귀만 열어 둔 채** 잠든다. 그래서 이 단계의 목표는 "정확한 타이밍" 이전에 **"30분을 들어도 피곤하지 않은 소리"** 다.

## 입출력

| | 내용 |
|---|---|
| 입력 | `script.json` (v3: 문단마다 `cuts[]`) |
| 출력 | `audio/chNN_pMM.mp3`(또는 `.wav`), `storyboard.json` (컷 단위 씬) |
| 게이트 | `python3 scripts/check_storyboard.py storyboard.json` 통과 (컷 15~25초, 컷 수, 오디오 오프셋) |
| 다음 단계 | ②-5 `scripts/gen_images.py`가 **컷마다** `bgImage`를 붙이고, ③이 그것을 그린다 |

---

## 1. 목소리 선택

| | ElevenLabs (권장) | Gemini TTS |
|---|---|---|
| 모델 | `eleven_multilingual_v2` (안정적) / `eleven_v3`(표현 풍부, 문단 짧게) | `gemini-2.5-flash-preview-tts` |
| 목소리 | 한국어 남성 저음 ID를 콘솔에서 복사 | `Kore`(단단함) `Charon`(정보형) `Puck`(밝음 — 수면엔 부적합) |
| 장점 | 문단 간 톤 이어짐(`previous_text`), 속도·안정성 조절 | 저렴, 설정 간단 |
| 단점 | 유료 크레딧(60분 ≈ 1.5만 음절 소모) | 출력이 **헤더 없는 PCM**이라 WAV로 감싸야 함, 속도 파라미터 없음 |
| 파일 | mp3 | wav(24kHz 모노) |

### 수면 낭독 프리셋 (그대로 쓰고, 다르면 `.env`에서 바꾼다)

| 항목 | 값 | 이유 |
|---|---|---|
| 속도 | `0.90~0.95` (기본 0.92) | 0.8 이하는 부자연스럽고, 1.0은 잠들기 전에 빠르게 느껴진다 |
| stability | `0.65~0.75` (기본 0.68) | 감정 기복을 줄여 30분을 들어도 톤이 흔들리지 않는다 |
| similarity_boost | `0.75` | 목소리 정체성 유지 |
| style | `0` | 연기 금지. 웃음·속삭임·감탄은 수면을 깬다 |
| use_speaker_boost | `false` | 부스트를 켜면 고음이 튀어 귀가 피로해진다 |
| Gemini style 문장 | "차분하고 낮은 목소리로, 아주 천천히, 감정을 누르고 낭독합니다." | Gemini는 속도 대신 지시문으로 조절 |

- 첫 실행에서 **문단 1개만 생성해 직접 들어본다.** 특히 연도·인명·한자어 발음.
- 목소리는 **한 채널에 하나로 고정**한다. 편마다 바뀌면 "낭독자" 브랜드가 서지 않는다(벤치마크 채널의 공통점).
- 성우의 이름·경력을 빌리지 않는다. 실존 인물 음성 복제는 정책·퍼블리시티권 위험이 있다.

---

## 2. 생성 전략

### 기본: 문단별 생성 (`mode: paragraph`)

- 문단(130~215음절, 30~50초)마다 별도 요청 → 정확한 타이밍, 부분 재생성 가능
- 40~80분이면 문단 70~110개, 컷 90~130개다. 한 번에 전체를 돌리기 전에 **스모크 테스트 2~3개**로 톤을 확정한다.
- 컷을 나눠도 **오디오는 문단 단위 그대로**다. 컷은 storyboard에서 오디오 구간만 나눠 갖는다(재과금 없음).
- 이음새 대책: ① 각 문단은 완결된 문장으로 끝낸다 ② ElevenLabs에는 `previous_text`/`next_text`로 앞뒤 문맥을 넘긴다 ③ 문단 사이 무음은 `pause_sec`로 통일한다(아래 5절)

### 대안: 챕터별 생성 (`mode: chapter`)

- 챕터(6~9분)를 한 번에 읽혀 문장 흐름이 가장 자연스럽다
- 대신 문단별 실측 초를 모르므로 씬 길이를 글자 수 비율로 나눈다 → 자막이 최대 3~5초 어긋날 수 있다
- **자막을 유튜브 자동 생성으로 대체할 때만** 쓴다. 수면 콘텐츠는 자막 의존도가 낮아 이 선택이 합리적일 때가 있다

### 요청 분할

- 한 요청이 2,500자를 넘으면 문단 경계에서 나눈다(모델별 입력 한도 차이 대비)
- 실패(429/5xx)는 2초 → 6초 → 15초 간격으로 3회까지 재시도. 401/402는 재시도하지 말고 키·크레딧을 확인해 사용자에게 알린다
- 긴 영상은 크레딧 소모가 크다. **시작 전에 예상 음절(≈ 크레딧)과 예상 시간을 사용자에게 알린다**

### 캐시

같은 `tts_text`+목소리+모델+속도면 기존 파일을 재사용한다(`audio/_cache.json`). 대본 일부만 고쳤을 때 전체를 다시 과금하지 않기 위함이다. 강제 재생성은 `--force`.

---

## 3. 실행

```bash
set -a; source .env; set +a

# 1) 발음 확인용 스모크 테스트 (문단 2개)
python3 scripts/tts.py --script output/2026-12-05-joseon/script.json \
  --out output/2026-12-05-joseon/audio --only ch00_p01 --only ch01_p02

# 2) 전체 생성 (기본: 문단별)
python3 scripts/tts.py --script output/2026-12-05-joseon/script.json \
  --out output/2026-12-05-joseon/audio

# 3) 대본 일부 수정 후 해당 문단만
python3 scripts/tts.py ... --only ch02_p03 --only ch02_p04

# 4) 네트워크 없이 계획만 확인 (음절·예상 분·파일 수)
python3 scripts/tts.py ... --dry-run
```

스크립트 동작:

- `.env`가 있으면 읽는다(이미 있는 환경변수는 덮지 않음)
- 문단 순서대로 `audio/<id>.mp3` 생성, Gemini는 `.wav`
- `previous_text`/`next_text`는 같은 챕터 앞뒤 문단에서 잘라 넣는다(ElevenLabs)
- `tts_text`에 숫자·영문 약어가 남아 있으면 경고한다(발음 사고 예방)
- 진행 상황을 `[07/86] ch02_p01 214자 — 완료 1,840KB` 처럼 출력한다

---

## 4. 실측

```bash
ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 audio/ch01_p01.mp3
```

- 초는 **소수점 3자리**까지 읽고 버리지 않는다(40~80분에서는 반올림 누적이 2초를 넘는다)
- 파일이 0바이트거나 `N/A`가 나오면 그 문단은 실패다. 다시 생성한다
- 스크립트가 대신 재고 정리한다:

```bash
python3 scripts/measure_timing.py \
  --script output/2026-12-05-joseon/script.json \
  --audio  output/2026-12-05-joseon/audio \
  --out    output/2026-12-05-joseon/storyboard.json
```

---

## 5. 프레임·호흡 계산 규칙

`fps = 30`, `1920×1080` 고정.

```
문단 오디오 프레임 = ceil(실측 초 × 30)
컷 오디오 프레임   = round(문단 오디오 프레임 × share)   (마지막 컷이 나머지를 받아 합이 정확히 맞는다)
컷 길이            = 컷 오디오 프레임 + (마지막 컷이면) 호흡 프레임
시작 프레임        = 앞 컷들의 길이 누적
```

호흡(`pause_sec`) 기본값:

| 위치 | pause_sec | 프레임 | 초 |
|---|---|---|---|
| 일반 문단 뒤 | 1.2 | 36 | 1.2 |
| 인트로 마지막 | 1.6~2.0 | 48~60 | 1.6~2.0 |
| 챕터 마지막 문단 뒤 | 2.0~2.5 (`--chapter-gap 60`이 최소값) | 60~75 | 2.0~2.5 |
| 아웃트로 마지막 문단 뒤 | 3.0~4.0 (`--outro-gap 120`이 최소값) | 90~120 | 3.0~4.0 |
| 맨 첫 씬 앞 | 0 | 0 | 목소리가 즉시 시작 |

- **첫 씬은 목소리가 바로 시작**해야 한다. 대신 첫 화면은 이미 완성된 상태여야 한다(등장 애니메이션은 20프레임 페이드).
- 컷이 **25초**를 넘으면 그림이 멈춘 것처럼 보인다. `measure_timing.py`가 경고하면 `cuts`를 하나 더 넣는다(오디오 재생성 불필요).
- 컷이 **15초 미만**이면 호흡이 급하다. 컷을 합치거나 문단을 조금 길게 쓴다.
- 컷이 **34초**를 넘으면 게이트 실패다.
- 챕터 모드로 생성했을 때는 글자 수 비율로 나누고, 문단 호흡은 각 씬에 따로 더한다.

계산 결과는 `storyboard.json`의 `scenes[].startFrame`·`durationInFrames`·`audioFrames`·`pauseSec`과 `chapters[].startFrame`에 모두 들어간다. Remotion은 이 값만 믿고 그린다.

### 길이 감각 (실측 전 예상)

| 목표 | 음절(호흡 제외) | 문단 수 | 챕터 수 | TTS 예상 시간* |
|---|---|---|---|---|
| 30분 | 약 7,700 | 40~55 | 4~6 | 10~20분 |
| 45분 | 약 11,600 | 60~80 | 6~8 | 15~30분 |
| 60분 | 약 15,500 | 80~110 | 8~10 | 20~40분 |
| 80분 | 약 20,600 | 100~140 | 10 | 30~50분 |

\* CPU 렌더가 아니라 TTS API 호출 시간. 크레딧은 음절 수에 비례한다.

---

## 6. 수면 오디오 품질 점검

전체를 만들기 전후로 아래를 확인한다.

```bash
# 파일별 길이 한눈에
for f in output/2026-12-05-joseon/audio/*.mp3; do
  printf "%s\t%s\n" "$(basename "$f")" "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")"
done

# 앞뒤 무음이 긴 문단 찾기 (1.2초 이상 — pause_sec와 겹치면 호흡이 두 배가 된다)
ffmpeg -hide_banner -i audio/ch01_p01.mp3 -af silencedetect=noise=-45dB:d=1.2 -f null - 2>&1 | grep silence

# 클리핑(찌그러짐) 확인 — max_volume이 -0.1dB보다 크면 위험
ffmpeg -hide_banner -i audio/ch01_p01.mp3 -af volumedetect -f null - 2>&1 | grep -E "max_volume|mean_volume"
```

체크리스트(수면 특화):

- [ ] 문단마다 **톤·속도가 같은가** (한 문단만 유난히 빠르거나 밝지 않은가)
- [ ] 연도·인명 발음이 틀리지 않았는가 (특히 "천삼백구십이", "이순신", "훈민정음")
- [ ] TTS가 문단 앞에 0.5초 이상 무음을 넣지 않았는가 (호흡이 두 번 들어간다)
- [ ] `max_volume` ≤ -0.1dB, `mean_volume` 편차가 문단 간 3dB 이내인가
- [ ] 30분 연속으로 들었을 때 **고음이 쌓여 귀가 아프지 않은가** (아프면 stability를 올리고 speaker_boost를 끈다)
- [ ] 문단 끝이 잘려 있지 않은가 (마지막 음절이 사라진 파일은 재생성)

**오디오를 잘라 맞추지 않는다.** 발음·길이가 어긋나면 `tts_text`를 고쳐 다시 생성한다.

---

## 7. `storyboard.json`

스키마와 완전한 예시는 `templates/storyboard.example.json`에 있다. 클로드가 구조를 기억해야 할 때는 그 파일을 직접 읽는다.

| 필드 | 의미 |
|---|---|
| `meta.fps/width/height/totalFrames/totalSec` | Remotion 컴포지션 설정값 |
| `meta.theme` | `ink-ivory` (다크 앰비언트) |
| `meta.audioBase` | Remotion `public/` 기준 오디오 폴더 (예: `runs/<슬러그>/audio/`) |
| `meta.estimated` | `true`면 dry-run 추정치(렌더 전 확인용) |
| `chapters[].startFrame` | 챕터 시작 프레임(챕터 표지 오버레이 기준) |
| `scenes[].id` | 컷 id (`ch01_p02c1`) |
| `scenes[].cutIndex` | 전 영상 기준 컷 순번 (연출 자동 순환에 쓴다) |
| `scenes[].audio` | `audioBase` 뒤에 붙는 파일명 (같은 문단의 컷들은 같은 파일) |
| `scenes[].audioStartFrame` | 그 파일에서 이 컷 소리가 시작하는 프레임 (문단 첫 컷=0, 다음 컷=앞 컷 누적) |
| `scenes[].audioFrames` | 이 컷의 소리 길이 |
| `scenes[].pauseSec` | 문단 마지막 컷만 값이 있고 나머지는 0 |
| `scenes[].durationInFrames` | 컷 오디오 + 호흡 (화면이 떠 있는 길이, 15~25초) |
| `scenes[].captionText` | 이 컷이 읽는 문장 구간 — **SRT가 이걸 쓴다** |
| `scenes[].imagePrompt` | 이 컷의 배경 프롬프트(gen_images.py가 사용) |
| `scenes[].bgImage` | ②-5가 채우는 배경 경로. **measure_timing을 다시 돌려도 id가 같으면 보존된다** |
| `scenes[].motion` / `particle` | 선택. 없으면 자동 순환·프롬프트 추론 |
| `scenes[].data` | 컷 화면 데이터(`evidence_card`의 original/translation 등) |
| `bgm` | BGM 파일·시작 음량·덕킹 파라미터·라이선스 |

---

## 8. 실패 대응

| 증상 | 조치 |
|---|---|
| 20분 미만 | 챕터 1개 추가 또는 문단 보강 → 재생성. **영상만 늘리지 않는다** |
| 90분 초과 | 가장 약한 챕터를 덜어낸다. 결말과 면책은 줄이지 않는다 |
| 특정 문단만 무음/깨짐 | `--only <id> --force`로 재생성 |
| 목소리가 기계적으로 들림 | stability를 0.60으로 낮추고, 문단을 조금 길게(6문장) 합친다 |
| 귀가 아프다 / 고음이 튄다 | speaker_boost를 끄고, style 0 확인, 속도를 0.90으로 |
| 문단 이음새가 어색하다 | 앞 문단 마지막 문장과 뒤 문단 첫 문장이 이어지는지 확인. 끊기면 `pause_sec`를 0.2 늘린다 |
| 대본을 고쳤는데 영상이 밀림 | `measure_timing.py`를 다시 돌려 storyboard를 재생성한 뒤 ②-5·③부터 (bgImage는 id로 보존됨) |
| 컷 길이 경고가 쏟아진다 | 문단이 짧거나 `cuts` 수가 안 맞음 | 30~50초 문단에 컷 2개가 기본. `check_script.py`의 컷 수 오류를 먼저 고친다 |
| 컷이 늘었는데 그림이 그대로 | `--attach`로 기존 파일만 연결됨 | `gen_images.py`를 그냥 실행하면 없는 컷만 새로 만든다 |
| 크레딧이 부족하다 | 문단별 캐시를 유지한 채 `--only`로 실패분만 재생성. 남은 문단 수를 사용자에게 보고 |
