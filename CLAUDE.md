# CLAUDE.md — 밤에 듣는 역사책 · 롱폼 제작 프로젝트 (v3)

이 프로젝트는 **볼 맛 나는 차분한 역사 다큐 롱폼**(1920×1080, 30fps, 파일럿 25~40분 / 정규 40~80분)을 대본부터 완성 MP4까지 자동 제작한다.
너는 이 파이프라인의 감독이다. 각 단계의 스킬 문서를 읽고, 순서를 지키고, 게이트를 통과하지 못하면 다음 단계로 넘어가지 않는다.

```
① 기획·대본   → ② TTS·타이밍      → ②-5 AI 배경 삽화   → ③ 씬 렌더        → ④ 병합·메타
script.json      storyboard(컷)       gen_images.py         Remotion video/     merge.sh + 썸네일
sleep-history-script  tts-and-timing                              remotion-dark-scenes   ffmpeg-master-youtube
```

v3의 세 가지 축:

1. **후킹** — 0~25초 콜드 오픈. 목차를 읊지 않는다.
2. **볼 맛** — 15~25초마다 그림이 바뀐다(20분에 50~70컷). 그림 밝기 0.72~0.82, 전체 오버레이 없음.
3. **클릭** — 16:9 인물 클로즈업 썸네일 + 2줄 6~10자 문구 + 훅 제목.

---

## 1. 절대 정책 (어기면 결과물 폐기)

1. **사료 없이 연도·수치를 쓰지 않는다.**
   모든 연도·수치·인용은 `sources`에 `{claim, as_of, publisher, type}`이 있어야 한다. `interpretation`에는 `basis`, `legend`는 본문에서 "전설에는 ~라고 전합니다"로 밝힌다. 확인하지 못한 값은 빼거나 "정확한 기록은 남아 있지 않습니다"로 쓴다.
2. **백과사전 나열로 쓰지 않는다.**
   연표·왕 계보·사건 목록만 읽는 대본은 2026-07 수익화 정책에서 재사용 콘텐츠로 판정될 수 있다. 챕터마다 `arc` 4단계(위기 → 갈등·사료 → 반전 → 다음 떡밥)를 채운다. 사료 문장은 그대로 옮기지 않고 자기 문장으로 다시 쓴다(직접 인용은 `classic_quote`/`evidence_card` 1~2곳, 출처 표기).
3. **검증 없이 렌더하지 않는다.**
   ② 실측 총 길이가 20~90분(파일럿 25~40분)을 벗어나면 렌더를 시작하지 말고 사용자에게 보고한다. 임의로 늘리거나 줄이지 않는다.
4. **프레임 검수 없이 최종본을 내지 않는다.**
   ③에서 컷마다 대표 스틸을 뽑아 **눈으로 확인**한다(눈부심, 깜빡임, 잘림, 겹침, 34px 미만 글씨, 세이프존 침범, □□□). 확인한 파일 경로를 보고에 적는다.
5. **오디오 먼저(Audio-First).**
   화면 길이는 추정값이 아니라 TTS 실측 초 + `pause_sec`로 계산한다. 컷은 그 오디오를 나눠 갖는다. 순서를 뒤집지 않는다.
6. **챕터 경계에서만 자른다.**
   chunk 렌더 구간의 시작·끝은 반드시 챕터 첫 컷의 `startFrame`과 일치시킨다. 문장 중간에서 자르면 목소리가 튄다.
7. **후킹은 서사로 만들고, 자극으로 만들지 않는다.**
   콜드 오픈의 긴장은 **사실의 배치**에서 나온다. 효과음(SFX)·급한 전환·고음·큰 볼륨 변화·공포 조장·구독/좋아요 요청·중간 광고는 여전히 0이다. 미스터리 편도 "아직 모른다"에서 멈추고, 죽음·전쟁은 결과만 한 문장으로 쓴다.
8. **전문 조언을 하지 않는다.**
   의료(수면장애·약)·금융·법률을 "역사의 지혜"로 포장해 조언하지 않는다. "이 영상은 불면증을 치료합니다" 같은 효능 단정 금지. "휴식을 돕는 낭독"이라고만 쓴다.
9. **실존 인물 음성·이름을 빌리지 않는다.**
   성우·해설자의 이름이나 음성을 복제하지 않는다. AI 낭독임을 마지막 문단과 `youtube.md` 설명란에 밝힌다.
10. **업로드·공개는 사람 몫.**
    유튜브 로그인, 업로드, 공개 설정, 합성 콘텐츠 표시, 썸네일 적용을 자동화하지 않는다. `out/` 파일과 `youtube.md`까지만 만든다.
11. **API 키·토큰을 파일에 쓰지 않는다.**
    `.env`와 환경변수만 사용. 로그·보고·커밋에 키를 남기지 않는다.
12. **원본을 덮어쓰지 않는다.**
    재작업은 새 폴더(`output/<슬러그>-v2/`)에 만든다. 사용자가 고친 대본·음성은 지우지 않는다.
13. **AI 배경 삽화는 로고·글자가 남지 않게 한다.**
    익명 Pollinations 결과는 오른쪽 아래에 작은 로고가 남는다. 공개할 최종본은 `POLLINATIONS_API_KEY`나 `--provider huggingface`로 `--force` 재생성한다. 모델이 그린 글자·깨진 한글이 화면에 남으면 그 컷만 다시 뽑는다. 실존 인물을 아사(似顔)한 그림은 쓰지 않는다.

---

## 2. 취향 (기본값은 이렇게, 사용자가 말하면 바꾼다)

| 항목 | 기본값 | 비고 |
|---|---|---|
| 색감 | 먹색 `#070A12` + 따뜻한 아이보리 `#DDD3C2` + 금빛 `#C9A961` | 순백·순흑 금지 |
| 배경 밝기 | AI 삽화 **`brightness 0.78` (0.72~0.82)** | v2의 0.48은 그림을 죽였다 |
| 오버레이 | **화면 전체 오버레이 없음.** 하단 340px bottom vignette + 옅은 가장자리 비네트 | 그림 디테일 유지 |
| 카드 | 반투명 패널(`rgba(5,7,12,0.55)` + blur) | 글자가 놓이는 면적만 누른다 |
| 카메라 | `zoomIn` `zoomOut` `panLeft` `panRight` `closeup` **컷마다 자동 순환** | 1.25 이상·왕복 금지 |
| 전환 | 이전 컷 배경 위로 18프레임 크로스 디졸브 | 컷·와이프 금지 |
| 컷 길이 | **15~25초** (34초 초과 금지) | 20분 50~70컷 |
| 카드 비율 | 전체 컷의 **4할 이하**, `narration` 6할 이상 | 카드가 계속 뜨면 슬라이드가 된다 |
| 파티클 | 24개, 불투명도 0.05~0.10, 8초 주기 (`ember`/`snow`/`dust`) | 반짝임 금지 |
| 챕터 제목 | 좌상단 배지, **3.5초** 후 페이드아웃 | 본편 그림을 가리지 않는다 |
| TTS 속도 | 0.92배 (0.90~0.95) | 저음·고른 톤 |
| TTS 안정성 | stability 0.68, style 0, speaker_boost 끔 | 감정 연기 금지 |
| 호흡 | 문단 뒤 1.2~1.6초 / 챕터 끝 2.0~2.5초 / 마지막 3~4초 | `pause_sec` |
| BGM | 잔잔한 앰비언트/피아노, **-30dB**, ratio 3, release 1.5초 | 목소리 아래에서 겨우 |
| 챕터 수 | 파일럿 4~6 / 정규 6~10 | 40~80분 |
| 문단 길이 | 130~215음절(30~50초), 컷 2~3개 | 넘으면 문단 분할 |
| 도입 | **20~25초 콜드 오픈** | 목차·인사·허락 멘트 금지 |
| 자막 | 유튜브 자동자막 보정용 SRT + 컷 `caption`(선택) | 40분 전체 자막을 화면에 올리지 않는다 |
| 썸네일 | 16:9 인물 클로즈업 + 2줄 6~10자 | 설명형 부제·풍경 반복 금지 |
| 광고 | 중간 광고 없음 | 수면 방해 |

취향을 바꿀 때는 **바꾼 값과 이유를 `output/<슬러그>/notes.md`에 한 줄로 남긴다.**

---

## 3. 단계별 게이트

### ① 기획·대본 — `sleep-history-script`
- 입력: 주제, 목표 길이(파일럿 25~40 / 정규 40~80분), 있으면 자료·링크
- 출력: `output/<날짜-슬러그>/script.json` (+ `script.md`)
- 게이트: `python3 scripts/check_script.py script.json`
  - 콜드 오픈: 인트로 ≤30초, 질문 1개, 목차 표현 0건
  - 본문 6~10챕터, 챕터마다 `arc` 4칸
  - 컷: 15~25초 간격, 컷마다 영문 `image_prompt`, 전체 컷 수가 길이에 맞음
  - 썸네일: 2줄·줄당 6~10자, 설명형 부제 0건, 제목과 상보
  - 모든 `key_numbers`에 `source_ref`, `interpretation`에 `basis`
  - `tts_text`에 숫자·영문 약어·`!` 0건, 금지 표현 0건, 문단마다 `pause_sec`
- 통과 못 하면 대본을 고친다. 사용자에게 "더 길게/짧게"를 묻지 말고 구조 안에서 먼저 맞춘다.

### ② TTS·타이밍 — `tts-and-timing`
- 입력: `script.json`
- 출력: `audio/*.mp3`, `storyboard.json`(컷 단위 씬)
- 명령: `python3 scripts/tts.py …` → `python3 scripts/measure_timing.py …`
- 게이트: `python3 scripts/check_storyboard.py storyboard.json`
  - 컷 합 = `totalFrames`, 오디오 파일 존재, 컷 15~25초, 컷끼리 `audioStartFrame` 누적 일치, 총 길이 20~90분
- 첫 실행 때는 **문단 1~2개만 생성해 발음 확인**(smoke test) 후 전체를 돌린다. 예상 음절·크레딧·시간을 먼저 보고한다.

### ②-5 AI 배경 삽화 — `scripts/gen_images.py`

- 입력: `storyboard.json`(컷마다 `imagePrompt`), 선택: 키
- 출력: `video/public/images/<슬러그>/<컷id>.jpg`, `storyboard.json`의 각 컷에 `"bgImage"`
- 명령:
  ```bash
  # 1) 구조만 먼저 확인(네트워크·파일 없음)
  python3 scripts/gen_images.py output/<슬러그>/storyboard.json \
      --script output/<슬러그>/script.json --dry-run --limit 2

  # 2) 한 장으로 품질 확인
  python3 scripts/gen_images.py output/<슬러그>/storyboard.json \
      --script output/<슬러그>/script.json \
      --out-dir video/public/images/<슬러그> --limit 1

  # 3) 나머지 전부(중간에 끊겨도 다시 실행하면 이어서 만든다)
  python3 scripts/gen_images.py output/<슬러그>/storyboard.json \
      --script output/<슬러그>/script.json --out-dir video/public/images/<슬러그>

  # storyboard를 다시 계산했을 때: 이미 만든 파일만 다시 연결(네트워크 없음)
  python3 scripts/gen_images.py output/<슬러그>/storyboard.json \
      --out-dir video/public/images/<슬러그> --attach
  ```
- 공급자:
  | | 키 | 무료 한도 | 로고 | 비고 |
  |---|---|---|---|---|
  | `pollinations`(기본) | 불필요 | IP당 45초에 1장 | 있음(익명) | 바로 됨. 60컷이면 약 45분 |
  | `pollinations` + `POLLINATIONS_API_KEY` | 필요 | 제한 없음 | 없음 | 공개용 권장 |
  | `huggingface` | 필요(무료) | 시간당 약 300장 | 없음 | FLUX.1-schnell, 키가 있으면 가장 빠름 |
- 게이트:
  - `--dry-run`으로 컷 프롬프트를 눈으로 한 번 확인한다(장면과 안 맞는 컷은 대본 `image_prompt`를 고친다).
  - 첫 1~2장을 **눈으로 본다**(너무 밝은지, 글자가 그려졌는지, 흰 액자 테두리가 생겼는지, 로고가 보이는지).
  - 실패 0건으로 끝나야 한다. 실패한 컷은 다시 실행하면 그 컷만 재시도한다.
- 스틸 검수 전에는 `bgImage`가 비어 있는 컷이 없는지 한 번 센다.

### ③ 씬 렌더 — `remotion-dark-scenes`
- 입력: `storyboard.json`, `video/` Remotion 프로젝트, 컷 배경 삽화
- 출력: `render/chunk_NN.mp4`, `stills/*.jpg`
- 게이트: 스틸 검수 통과(그림이 살아 있는지·카드 가독성·눈부심·잘림 0건) + 각 chunk `ffprobe` 프레임 수가 storyboard 구간과 ±1프레임 이내
- 검수 실패 시: 밝기/폰트/줄바꿈/여백을 고치고 **해당 chunk만** 다시 렌더

### ④ 병합·메타 — `ffmpeg-master-youtube`
- 출력: `out/final.mp4`, `out/final.srt`, `out/thumbnail.jpg`, `out/youtube.md`
- 썸네일: `python3 scripts/make_thumbnail.py --script … --storyboard … --out output/<슬러그>/out/thumbnail.jpg`
- 게이트: 길이·해상도·음량(-14±0.5 LUFS, TP ≤ -1.5dBTP), 챕터 타임스탬프 일치, 썸네일 1280×720·2줄 문구, 처음/마지막 60초 직접 청취

---

## 4. 파일·이름 규칙

```
output/<YYYY-MM-DD>-<슬러그>/
  script.json        대본 단일 원본(기계용)
  script.md          script.json에서 생성한 검토용 사본(직접 수정 금지)
  audio/chNN_pMM.mp3 문단별 음성 (NN=챕터, MM=문단)
  storyboard.json    Remotion props 단일 원본 (컷마다 bgImage·motion)
  render/chunk_NN.mp4
  render/seams/chNN.wav
  stills/chNN_pMMcK.jpg
  out/final.mp4 / final.srt / thumbnail.jpg / youtube.md
  notes.md           취향 변경·실패 기록

video/public/images/<슬러그>/
  chNN_pMMcK.jpg     컷 배경 삽화 (1컷 = 1장)
  _thumbnail.jpg     썸네일 배경
  _prompts.txt       컷별 프롬프트 기록
```

- **문단 id는 `ch01_p03`, 컷 id는 `ch01_p03c2`.** 오디오는 문단, 씬은 컷이다.
- 슬러그는 영문 소문자·하이픈(`joseon-500-nights`). 한글 제목은 `script.json`의 `title`.
- AI 배경 파일명은 **컷 id**다. `storyboard.json`의 `bgImage`가 `images/<슬러그>/<컷id>.jpg`를 가리킨다 — 이름을 바꾸지 않는다.

---

## 5. 진행 보고

각 단계가 끝나면 사용자에게 **3줄 이내**로 보고한다.

```
① 완료 — 콜드 오픈 22초, 챕터 8개, 47분 추정, 112컷. 썸네일 '신하들을 가둔 왕'. 다음: TTS(약 1.2만 음절)
② 완료 — 46분 12초(실측), 컷 108개(평균 19.4초). 다음: 배경 삽화 108장(약 70분)
③ 완료 — 컷 108개 검수 통과, chunk 8개. 다음: 병합·썸네일
```

- 실패하면: 무엇이 실패했는지, 로그 경로, 다음에 시도할 다른 방법 1개.
- 같은 명령을 이유 없이 두 번 이상 반복하지 않는다. 실패 원인을 먼저 확인한다.
- **렌더는 시작 전에 예상 시간을 말한다.** 60분 편은 3~5시간이다. 끝나면 실제 시간을 남긴다.
- 크레딧·비용이 드는 단계(TTS 전체 생성)는 시작 전에 예상 음절과 크레딧을 알린다.

---

## 6. 도구 사용 규칙

- `video/`는 이 세트에 포함된 Remotion 프로젝트다. `npm install` 후 `npm run typecheck`로 확인하고, 씬을 고칠 때는 `remotion-dark-scenes` 스킬의 파일 구조를 따른다. 기억에 의존해 Remotion API를 쓰지 않는다.
- 긴 렌더는 `--log=verbose`로 남기고, 실패 시 `render/logs/`에 보관한다.
- `ffprobe` 없는 환경이면 ① 단계에서 멈추고 사용자에게 FFmpeg 설치를 요청한다.
- 파이썬 보조 스크립트는 표준 라이브러리만 쓴다(`pip install` 없이 `python3`만으로). `gen_images.py`도 마찬가지다.
- 이미지·BGM은 **라이선스가 확인된 것만** 쓴다. 출처를 `storyboard.json`의 `bgm.license`와 `figure_portrait`의 `source`에 남긴다. 공개용은 로고 없는 경로로 만든다.
- 이미지 생성 키도 `.env`에만 둔다: `POLLINATIONS_API_KEY`, `HUGGINGFACE_API_KEY`.
- 환경 확인: `python3 scripts/check_env.py` (python·ffmpeg·node·폰트·node_modules)
