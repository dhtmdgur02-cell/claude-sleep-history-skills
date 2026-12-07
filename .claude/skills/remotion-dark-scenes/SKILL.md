---
name: remotion-dark-scenes
description: storyboard.json(v3, 컷 단위)을 1920×1080 다크 다큐멘터리 화면으로 그린다. AI 배경 삽화를 brightness 0.72~0.82로 살리고 화면 전체 오버레이 대신 하단 비네트만 깔며, 컷마다 zoomIn/zoomOut/panLeft/panRight/closeup 5가지 연출을 자동 순환하고, 사료 카드·타임라인·도식 지도 인셋·미세 파티클(촛불/눈/먼지)·크로스 디졸브를 지원하며, 챕터 제목은 3.5초만 띄운다. 씬을 새로 만들거나, 화면이 어둡거나 밋밋하거나 PPT 같다는 피드백이 있을 때 사용한다.
---

# 다크 다큐멘터리 씬 렌더 (v3)

## v3에서 바뀐 것

| | v2 | v3 |
|---|---|---|
| 그림 밝기 | `brightness 0.48` | **0.72~0.82** (기본 0.78) |
| 어둡게 덮기 | 화면 전체 먹색 55% | **하단 자막 영역만 bottom vignette** + 옅은 가장자리 비네트 |
| 카메라 | 전부 `1.00→1.06` 줌인 | **5가지 연출 자동 순환** (컷마다 다르게) |
| 전환 | 검은 화면에서 페이드인 | **이전 컷 배경 위로 크로스 디졸브** |
| 카드 | 씬 7종 | 7종 + **사료 카드·타임라인 인셋·도식 지도 인셋** + `narration`(카드 없음) |
| 챕터 제목 | 씬으로 3~5초 | **좌상단 배지로 3.5초** 후 사라짐 |
| 파일 | 문서만 | **`video/` Remotion 프로젝트가 함께 들어 있다** |

## 언제 쓰나

- `storyboard.json`이 있고 MP4를 만들어야 할 때
- "화면이 너무 어둡다 / 그림이 죽었다 / PPT 같다 / 밋밋하다"는 피드백
- 컷 하나만 다시 렌더해야 할 때

---

## 1. 프로젝트 구조 (이 세트에 포함)

```
video/
├── package.json            remotion 4.x, react 19, typescript
├── tsconfig.json           strict, `npm run typecheck`
├── remotion.config.ts      h264 / crf18 / yuv420p / jpeg
├── public/
│   ├── fonts/              Pretendard 세 굵기(+ 선택 Noto Serif KR)
│   ├── images/<슬러그>/     gen_images.py가 만든 컷 배경
│   └── runs/<슬러그>/audio/ 문단 오디오
└── src/
    ├── index.ts            registerRoot
    ├── Root.tsx            <SleepLongform> · <Thumbnail>
    ├── types.ts            Storyboard/Scene 타입 + EMPTY_BOARD
    ├── theme.ts            색·밝기·안전영역 상수
    ├── fonts.ts            delayRender 폰트 로딩(없으면 시스템 폰트로 계속)
    ├── SleepLongform.tsx   컷 배치 + 오디오 + 챕터 배지
    ├── Thumbnail.tsx       16:9 썸네일(문구 2줄)
    ├── lib/motion.ts       연출 5종 · 자동 순환 · 파티클 추론
    ├── lib/beat.ts         2~3비트 등장 헬퍼
    ├── components/         BackgroundImage · SceneShell · Particles · Panel · Caption · ChapterBadge
    └── scenes/             씬 11종 + index.ts(SCENES 맵)
```

- **컴포지션 id**: `SleepLongform` (1920×1080, 30fps, `meta.totalFrames`), `Thumbnail` (1280×720)
- props는 storyboard.json **전체**를 그대로 받는다. `--props=../output/<슬러그>/storyboard.json`
- `calculateMetadata`가 `meta.totalFrames`로 길이를 정한다.

```bash
cd video
npm install          # 최초 1회
npm run typecheck    # TypeScript 검사
npx remotion versions
```

씬 코드를 고칠 때는 Remotion 공식 API를 확인한다. (선택) `npx remotion skills add` → `video/.agents/skills/`

---

## 2. 화면 규격

### 밝기 — v3의 핵심

```ts
// src/theme.ts
bgDim: 0.78,        // AI 배경 삽화 (0.72~0.82만 허용)
imageDim: 0.68,     // 공개영역 사료 그림
```

- 0.72 미만이면 v2처럼 그림이 죽는다. 0.82를 넘으면 카드 글자가 뜬다.
- **화면 전체 오버레이를 깔지 않는다.** 대신:
  - 위쪽 34% → 투명 그라데이션(챕터 배지 가독성)
  - 아래 340px → `rgba(4,6,11,0.9) → 0.55 → 0` bottom vignette
  - 가장자리 radial 비네트(0.5, 아주 옅게)
- 카드·글자는 **반투명 패널**(`Panel`: `rgba(5,7,12,0.55)` + blur 7px) 위에 얹어 그림을 가리지 않는다.

### 타이포 (1920×1080 고정)

| 역할 | 크기 | 비고 |
|---|---|---|
| 챕터 배지 제목 | 46px | 명조, 좌상단 92px |
| 챕터 표지 제목 | 96px | 3~6초 컷에만 |
| 인용·여운 | 76~82px | 3줄 이내, `wordBreak: keep-all` |
| 본문·카드 | 52~56px | |
| 라벨·출처 | 34~38px | **34px 미만 금지** |
| 화면 자막 | 46px | 하단 196px, 선택 |

- 본문 블록 최대 1,400px, 줄 간격 1.55~1.7, 자간 `-0.01em`.
- 안전영역: 상단 120 / 좌우 180 / 하단 160. 유튜브 컨트롤이 하단 160px을 덮는다.

### 움직임 (`src/lib/motion.ts`)

컷마다 아래 5가지가 **자동 순환**한다(`scene.cutIndex % 5`). storyboard에서 `motion`으로 고정할 수 있다.

| motion | 값 | 쓰는 곳 |
|---|---|---|
| `zoomIn` | 1.02 → 1.09 | 기본 |
| `zoomOut` | 1.10 → 1.02 | 컷 전환 후 숨 고르기 |
| `panLeft` / `panRight` | 1.07, ±1.6% 이동 | 풍경·행렬 |
| `closeup` | 1.17 → 1.22, `focus` 쪽으로 −4% | 인물·손·표정 |

- 1.25 이상 확대, 왕복, 회전, 흔들림 금지. 12% 이상은 눈이 따라간다.
- 컷 안의 정보는 `beat(frame, total, 0.0 / 0.35 / 0.65)`로 2~3비트만. 비트 사이에는 아무것도 움직이지 않는다.

### 전환 — 크로스 디졸브

`SceneShell`이 첫 18프레임 동안 **이전 컷의 배경 그림**을 아래에 깔고 현재 그림을 올린다. 카드가 통째로 깜빡이지 않고 그림이 녹아 바뀐다. 마지막 컷만 24프레임 페이드아웃.

### 파티클

| variant | 언제 | 모양 |
|---|---|---|
| `ember` | 촛불·등불·화로 | 따뜻한 불티가 천천히 떠오름 |
| `snow` | 겨울·눈 | 옅은 점이 천천히 내림 |
| `dust` | 기본 | 먼지가 아주 느리게 흐름 |

- 24개, 반지름 1.2~3.1px, 불투명도 0.05~0.10, `sin(frame/240)`(8초 주기).
- 1초 안에 깜빡이는 효과는 **광과민 위험**이라 금지.
- `scene.particle`이 없으면 `inferParticle()`이 `imagePrompt`·본문에서 추론한다(snow → 겨울, ember → 촛불/등불).

### 챕터 배지

- `SleepLongform`이 `role: "chapter"` 챕터의 `startFrame`에 105프레임(3.5초) 배지를 띄운다.
- 좌상단 180/92, 번호(금빛 34px) + 금빛 선 + 제목(46px 명조). 26프레임에 걸쳐 사라진다.
- `chapter.showTitleBadge: false`로 끌 수 있다.
- **본편 그림을 계속 가리지 않는 것이 목적**이다. 챕터 표지 씬은 3~6초짜리 짧은 컷에만 쓴다.

### 자막

- 화면 자막은 컷에 `caption`을 적었을 때만, 46px 한 줄(최대 2줄)로 하단에 띄운다. `closing_reflection`·`chapter_title`에서는 그리지 않는다(이미 인용·부제가 있다).
- **전체 낭독 자막은 유튜브용 `out/final.srt`로만** 나간다. 40분 내내 글자가 흐르면 눈이 피로하다.

---

## 3. 씬 11종

`storyboard.json`의 `scene.type`과 `scenes/index.ts`의 `SCENES` 맵이 1:1이다. 새 타입을 만들지 않는다.

| type | 컴포넌트 | 데이터 |
|---|---|---|
| `narration` | Narration | 없음 — 그림만 (컷의 6~7할) |
| `chapter_title` | ChapterTitle | `number`, `title`, `sub` |
| `history_timeline` | HistoryTimeline | `title`, `nodes:[{when,label,note?}]` 3~5, `source` |
| `figure_portrait` | FigurePortrait | `image`, `alt`, `caption`, `focus`, `source` |
| `classic_quote` | ClassicQuote | `quote`, `original?`, `attribution`, `source` |
| `map_summary` | MapSummary | `title`, `image?`, `regions:[{name,note}]` 2~4, `source` |
| `key_facts` | KeyFacts | `title`, `facts` 3줄 이하 |
| `closing_reflection` | ClosingReflection | `quote`, `sub` (+ 마지막 컷엔 `disclaimer`) |
| `evidence_card` | EvidenceCard | `label`(연도), `original`(한자), `translation`, `attribution` |
| `timeline_inset` | TimelineInset | `title`, `nodes` 3~5 |
| `map_inset` | MapInset | `title`, `regions:[{name,note,x,y}]` 2~5, `caption` |

### `evidence_card` — 사료 카드

- 종이 질감(radial 그라데이션 + 섬유 반복선 + inset 그림자), 폭 940px.
- "사료" 태그 + 연도, 원문 62px 명조, 번역 38px, 출처 26px.
- 화면에서 **유일하게 밝은 면**이므로 면적을 940×560 안쪽으로 좁게 유지한다(램프 불빛에 비친 종이).

### `timeline_inset` · `map_inset`

- 둘 다 **오른쪽 패널**(640~760px)에 놓아 왼쪽 배경 삽화를 가리지 않는다.
- `map_inset`은 실제 지도 이미지가 아니라 **도식**이다(격자 + 해안선 곡선 + 경로 점선 + 지점). 지도 파일이 없어도 되고, 시대 지도를 오해할 여지도 없다. `regions[].x/y`는 0~100(왼쪽 위 기준).

---

## 4. 렌더

### 스틸 검수 (먼저)

```bash
cd video
SLUG=joseon-500-nights
BOARD=../output/$SLUG/storyboard.json

# 대표 컷 6~8개: 컷 시작 + 중간
npx remotion still src/index.ts SleepLongform ../output/$SLUG/stills/ch02_p03c1.jpg \
  --props=$BOARD --frame=5990
```

만든 PNG/JPG는 **직접 열어** 본다.

- [ ] 그림이 살아 있는가 (v2처럼 먹색으로 죽지 않았는가)
- [ ] 하단 자막 영역만 어둡고, 화면 가운데는 밝기가 유지되는가
- [ ] 카드 글자가 그림에 묻히지 않는가
- [ ] 배경 그림에 읽히는 글자·로고가 없는가 (있으면 그 컷만 `--force` 재생성)
- [ ] 컷마다 그림이 바뀌는가, 같은 그림이 20초 넘게 머물지 않는가
- [ ] 챕터 배지가 3.5초 뒤 사라지는가 (4초 프레임과 6초 프레임을 비교)
- [ ] □□□ 없음, 34px 미만 글씨 없음, 안전영역 침범 없음
- [ ] 사료 카드의 한자·번역이 잘리지 않았는가
- [ ] 도식 지도 라벨이 겹치지 않는가

### chunk 렌더 (챕터 단위)

```bash
cd video
python3 - "$BOARD" <<'PY'
import json, sys
b = json.load(open(sys.argv[1]))
n = len(b['chapters'])
for i, ch in enumerate(b['chapters']):
    start = ch['startFrame']
    end = (b['chapters'][i+1]['startFrame'] - 1) if i+1 < n else b['meta']['totalFrames'] - 1
    print(f"npx remotion render src/index.ts SleepLongform ../output/<슬러그>/render/chunk_{i+1:02d}.mp4 "
          f"--props={sys.argv[1]} --frames={start}-{end} --concurrency=4 "
          f"--codec=h264 --crf=18 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=192k")
PY
```

- chunk 경계는 **챕터 `startFrame`** 에만 맞춘다(문장 중간에서 자르면 목소리가 튄다).
- 모든 chunk가 같은 설정이어야 `merge.sh`의 `-c copy`가 된다.
- 예상: 1080p 30fps 다크 씬 **1분당 3~5분**(8코어). 40분 ≈ 2~3시간, 60분 ≈ 3~5시간.
- OOM이면 `--concurrency=2 --disallow-parallel-encoding`, GPU 없는 리눅스에서 GL 오류면 `--gl=swangle`.
- 끝나면 `ffprobe`로 chunk 프레임 수가 storyboard 구간과 ±1프레임인지 확인한다.

---

## 5. 자주 나는 문제

| 증상 | 원인 | 조치 |
|---|---|---|
| 그림이 안 보이고 까맣다 | `bgImage`가 public 밖 / 파일 없음 | 파일은 `video/public/images/<슬러그>/`, storyboard는 `images/<슬러그>/<컷id>.jpg` |
| 그림이 다시 죽었다 | `bgDim` 하락·전체 오버레이 추가 | `bgDim 0.78`, 전체 오버레이 제거, bottom vignette만 |
| 카드 글자가 안 읽힌다 | 그림이 밝음 | `bgDim 0.72`, `Panel`의 `strong` 사용(0.72) |
| 화면이 산만하다 | 카드가 연속 | 카드 컷 4할 이하, `narration` 6할 이상 |
| 같은 그림이 오래 머문다 | 컷이 25초 초과 | 컷 분할(`measure_timing.py` 경고 확인) |
| 컷 전환에서 튄다 | 디졸브 없이 opacity 0 | `SceneShell`이 `prevSrc`를 받는지 확인 |
| 첫 2초만 폰트가 다름 | `delayRender` 누락 | `loadFonts()`가 컴포넌트 최상단에 있는지 |
| 한글이 □□□ | Pretendard 미설치 | `video/public/fonts/`에 3개 굵기 복사 |
| 썸네일 문구가 안 나온다 | props의 `line1` 누락 | `make_thumbnail.py`가 만든 `.props.json` 사용 |
| `Maximum for --concurrency is N` | remotion.config에 concurrency 고정 | config에서 빼고 CLI로 넘긴다 |
| `error while loading shared libraries: libnspr4.so` | 서버에 Chrome 의존 라이브러리 없음 | `npx remotion browser ensure` + OS 패키지(libnss3, libnspr4) 설치 |
