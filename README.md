# 🌙 밤에 듣는 역사책 — 클로드 코드 스킬 세트 **v3**

**볼 맛 나는 차분한 역사 다큐 롱폼**(1920×1080, 파일럿 25~40분 / 정규 40~80분)을 클로드 코드에서 **대본부터 완성 MP4·썸네일까지** 만드는 스킬 세트입니다.

v3는 v2의 "수면 오디오북"을 **"눈을 떼지 못하는 다큐"** 로 바꾼 버전입니다. 목소리와 음악의 차분함은 그대로 두고, **대본 구조·화면 전환·썸네일/제목**을 바꿨습니다.

| | v2 | v3 |
|---|---|---|
| 도입 | "오늘 밤의 지도" 목차 1분 | **0~25초 콜드 오픈** — 가장 의외인 장면 → 질문 하나 → 1장 |
| 서사 | 시대→인물→사건→해석→여운 | **위기/질문 → 갈등·사료 → 반전 → 다음 떡밥** |
| 화면 | 문단=씬, 3분에 그림 1장 | **15~25초당 1컷, 20분에 50~70컷** |
| 그림 밝기 | `brightness 0.48` + 전체 먹색 55% | **`0.72~0.82` + 하단 비네트만** |
| 카메라 | 전부 줌인 1.00→1.06 | **5가지 연출 자동 순환** (줌인/줌아웃/좌우 팬/클로즈업) |
| 전환 | 검은 화면 페이드 | **이전 그림 위로 크로스 디졸브** |
| 카드 | 7종 | 7종 + **사료 카드·타임라인 인셋·도식 지도** + `narration`(카드 없음) |
| 챕터 제목 | 큰 제목이 계속 노출 | **좌상단 배지 3.5초** 후 사라짐 |
| 썸네일 | 어두운 풍경 + 제목 | **16:9 인물 클로즈업 + 2줄 6~10자 문구**(Remotion이 그림) |
| Remotion | 문서만 | **`video/` 프로젝트 포함** (타입체크·렌더 검증 완료) |

---

## 1. 폴더 구조

```
claude-sleep-history-skills-v3/
├── README.md                    ← 이 문서 (제작자용)
├── 밤에듣는역사책-클로드스킬-사용법-v3.md   ← 사용법(승혁 님용)
├── CLAUDE.md                    ← 클로드 코드가 매 세션 읽는 작업 규칙·게이트
├── .claude/skills/
│   ├── sleep-history-script/    ① 대본: 콜드 오픈·서사 4단계·컷 분할·image_prompt·썸네일/제목
│   ├── tts-and-timing/          ② TTS + ffprobe 실측 → 컷 단위 storyboard
│   ├── remotion-dark-scenes/    ③ 다크 다큐 씬 11종 + 크로스 디졸브 + 분할 렌더
│   └── ffmpeg-master-youtube/   ④ 병합·BGM 덕킹·-14 LUFS·SRT·챕터·썸네일·메타
├── scripts/
│   ├── check_script.py          대본 게이트(콜드 오픈·arc·컷·썸네일·TTS 표기·사료)
│   ├── tts.py                   ElevenLabs / Gemini 문단별 TTS + 캐시
│   ├── measure_timing.py        실측 오디오 → 컷 단위 storyboard
│   ├── check_storyboard.py      컷 15~25초·오디오 오프셋·프레임 합계 게이트
│   ├── gen_images.py            ②-5 컷 배경 삽화(+ 썸네일 배경, --attach)
│   ├── make_thumbnail.py        16:9 썸네일: AI 배경 + Remotion 문구 합성
│   ├── make_srt.py              컷 captionText → 유튜브 SRT
│   ├── merge.sh                 chunk 병합 + BGM 덕킹 + loudnorm 2-pass
│   ├── check_env.py             환경 점검(node·ffmpeg·폰트·node_modules)
│   ├── run_tests.py             게이트 자기검사 20개(나쁜 대본을 실제로 잡는지)
│   └── common.py                공용 함수(음절·컷 분배·자막 분할)
├── templates/
│   ├── script.example.json      v3 대본 예시(약 8분·29컷·사료카드/지도/타임라인 포함)
│   └── storyboard.example.json  위 대본의 storyboard(컷 단위)
├── assets/bgm/README.md         BGM 자리 + 라이선스 안내
└── video/                       Remotion 4.x 프로젝트 (실제 렌더 코드)
    ├── package.json · tsconfig.json · remotion.config.ts
    ├── public/fonts/            Pretendard(직접 넣기)
    └── src/                     Root · SleepLongform · Thumbnail · scenes/ · components/ · lib/
```

---

## 2. 설치

### 2-1. 클론

```bash
git clone https://github.com/dhtmdgur02-cell/claude-sleep-history-skills.git
cd claude-sleep-history-skills
```

### 2-2. 준비물

| 항목 | 요구 | 확인 |
|---|---|---|
| Python | 3.10+ (외부 패키지 불필요) | `python3 -V` |
| FFmpeg | 6.0+ (`ffmpeg`, `ffprobe`) | `ffmpeg -version` |
| Node.js | 18+ (Remotion 4.x) | `node -v` |
| TTS 키 | ElevenLabs 또는 Gemini | `.env` |
| 이미지 키 | 선택(Pollinations 익명 무료) | `.env` |
| 폰트 | Pretendard 3굵기 | `video/public/fonts/` |

```bash
python3 scripts/check_env.py      # 무엇이 빠졌는지 한 번에
cd video && npm install && cd ..  # Remotion 설치(최초 1회)
```

### 2-3. 폰트

<https://github.com/orioncactus/pretendard/releases> → 압축 해제 → `public/static/` 안의 파일 3개를 복사.

```bash
cp ~/Downloads/Pretendard-*/public/static/Pretendard-{Bold,SemiBold,Medium}.otf video/public/fonts/
```

> 없어도 렌더는 되지만(시스템 한글 폰트), 리눅스 서버에서는 □□□가 나올 수 있습니다.
> 역사·철학 편은 `NotoSerifKR-SemiBold.otf`를 함께 넣으면 제목·인용이 명조로 나옵니다.

### 2-4. `.env`

```dotenv
# ElevenLabs (권장)
TTS_PROVIDER=elevenlabs
ELEVENLABS_API_KEY=sk_...
ELEVENLABS_VOICE_ID=...
ELEVENLABS_MODEL=eleven_multilingual_v2
ELEVEN_SPEED=0.92
ELEVEN_STABILITY=0.68
ELEVEN_STYLE=0
ELEVEN_SPEAKER_BOOST=false

# 또는 Gemini
# TTS_PROVIDER=gemini
# GEMINI_API_KEY=AIza...
# GEMINI_TTS_MODEL=gemini-2.5-flash-preview-tts
# GEMINI_VOICE=Kore

# 이미지(선택)
# POLLINATIONS_API_KEY=...
# HUGGINGFACE_API_KEY=hf_...
```

`.env`는 `.gitignore`에 들어 있습니다. **절대 커밋하지 마세요.**

---

## 3. 30초 검사 (키·네트워크 없이)

```bash
python3 scripts/run_tests.py       # 게이트 20개: 통과 20 · 실패 0
python3 scripts/check_script.py templates/script.example.json
python3 scripts/measure_timing.py --script templates/script.example.json \
  --out .build/storyboard.json --dry-run
python3 scripts/check_storyboard.py .build/storyboard.json
python3 scripts/make_srt.py --storyboard .build/storyboard.json --out .build/final.srt
python3 scripts/gen_images.py .build/storyboard.json --script templates/script.example.json --dry-run
python3 scripts/make_thumbnail.py --script templates/script.example.json --out .build/thumbnail.jpg --text-only
cd video && npm run typecheck
```

정상이면 마지막에 `통과 20 · 실패 0`, `통과 (템플릿 파일 …)`, TypeScript 오류 0.

---

## 4. 한 편 만드는 순서

```bash
claude
```
```
자면서 듣는 조선 역사 롱폼 하나 만들어줘.
주제: 훈민정음 창제 비사
목표 길이: 40분
```

클로드는 이 순서로 움직인다.

| 단계 | 명령 | 남는 것 | 게이트 |
|---|---|---|---|
| ① 대본 | — | `script.json`, `script.md` | 콜드 오픈·arc·컷·썸네일·사료·TTS 표기 |
| ② TTS | `tts.py` → `measure_timing.py` | `audio/*.mp3`, `storyboard.json` | 컷 15~25초·오디오 존재·프레임 합계 |
| ②-5 삽화 | `gen_images.py` | `video/public/images/<슬러그>/*.jpg` | 실패 0, 눈 검수 |
| ③ 렌더 | `remotion render`(챕터 chunk) | `render/chunk_NN.mp4`, `stills/` | 스틸 검수·프레임 ±1 |
| ④ 병합·메타 | `merge.sh`, `make_srt.py`, `make_thumbnail.py` | `out/final.mp4`, `final.srt`, `thumbnail.jpg`, `youtube.md` | 음량 -14 LUFS·썸네일 1280×720 |

### ②-5 · ③ 명령 예시

```bash
SLUG=2026-12-07-hunminjeongeum
python3 scripts/gen_images.py output/$SLUG/storyboard.json --script output/$SLUG/script.json \
  --out-dir video/public/images/$SLUG
cp -r output/$SLUG/audio video/public/runs/$SLUG/

cd video
npx remotion still src/index.ts SleepLongform ../output/$SLUG/stills/a.jpg \
  --props=../output/$SLUG/storyboard.json --frame=1200     # 눈 검수
npx remotion render src/index.ts SleepLongform ../output/$SLUG/render/chunk_01.mp4 \
  --props=../output/$SLUG/storyboard.json --frames=0-2759 \
  --codec=h264 --crf=18 --pixel-format=yuv420p --audio-codec=aac --audio-bitrate=192k
cd ..

bash scripts/merge.sh output/$SLUG assets/bgm/sleep-ambient.mp3
python3 scripts/make_srt.py --storyboard output/$SLUG/storyboard.json --out output/$SLUG/out/final.srt
python3 scripts/make_thumbnail.py --script output/$SLUG/script.json \
  --storyboard output/$SLUG/storyboard.json --out output/$SLUG/out/thumbnail.jpg
```

**유튜브 업로드는 사람이 한다.** 이 세트는 `out/` 파일과 `youtube.md`까지만 만든다.

---

## 5. 시간·비용 감각

| 목표 | 음절(TTS 크레딧) | 컷(그림) | 그림 시간(익명/키) | 렌더(8코어) | 디스크 |
|---|---|---|---|---|---|
| 25분 | 약 6,500 | 60~80 | 익명 50분 / 키 4분 | 1~2시간 | 6~9GB |
| 40분 | 약 10,400 | 90~130 | 익명 80분 / 키 7분 | 2~3시간 | 10~15GB |
| 60분 | 약 15,500 | 130~180 | 익명 2시간 / 키 10분 | **3~5시간** | 15~25GB |

- 컷이 v2(그림 40~85장)보다 2~2.5배 많아졌다. 익명 Pollinations(45초에 1장)는 60분 편에 2시간이 걸린다 → **Hugging Face 무료 토큰**이나 `POLLINATIONS_API_KEY`를 권한다.
- 렌더는 밤사이. 챕터 chunk 2개 병렬이면 30~40% 줄어든다.

---

## 6. 자주 막히는 곳

| 증상 | 원인 | 해결 |
|---|---|---|
| `cuts 없음` 오류 | v2 대본 | 컷 2~3개로 나누고 컷마다 `image_prompt`. v2 그대로면 `--compat-v2`(권장 안 함) |
| 인트로 `목차식 표현` 오류 | "오늘 밤은 ~ 지나갑니다" | 콜드 오픈 3문장으로 교체 |
| 컷이 25초 초과 경고 | 문단이 길다 | `cuts` 하나 추가(오디오 재생성 불필요) |
| 그림이 어둡다 | `bgDim`·오버레이 | `theme.bgDim 0.78`, 전체 오버레이 제거 |
| 그림에 글자/로고 | AI 결과 | 그 컷만 `gen_images.py --force`, 프롬프트에 `no text` 유지 |
| 썸네일 문구 안 나옴 | props 누락 | `make_thumbnail.py`가 만든 `*.props.json` 사용 |
| `Maximum for --concurrency` | config 고정 | `remotion.config.ts`에 넣지 말고 CLI로 |
| `libnspr4.so` 오류 | 서버에 Chrome 의존성 없음 | `libnss3`·`libnspr4` 설치 또는 `npx remotion browser ensure` |
| 한글 □□□ | Pretendard 없음 | 2-3절 |
| 자막이 밀림 | 챕터 모드 TTS | 문단별 모드(`--mode paragraph`) |

---

## 7. 정책·라이선스

- **2026-07 YPP 개정** — 기계적 대량 생산, 조회수용 감정 자극, 실존 인물 아바타의 전문 조언은 수익화 제한. 이 세트는 ① 독창적 서사(arc) ② 자극 금지 ③ 사료 출처 ④ AI 낭독 고지로 대응한다.
- **합성 콘텐츠 표시** — 업로드 시 "변경되거나 합성된 콘텐츠"(AI 음성·이미지)를 사람이 표시한다.
- **AI 이미지** — Pollinations·Hugging Face 약관을 따른다. 익명 결과의 로고는 공개 영상에 남기지 않는다.
- **폰트** — Pretendard: SIL OFL 1.1(상업 이용 가능). 압축본에 폰트 파일은 포함하지 않는다.
- **Remotion** — 개인·3인 이하 팀 무료, 4인 이상 회사는 유료.
- **BGM** — 유튜브 오디오 보관함 / Pixabay / CC0. `assets/bgm/README.md`.
- **효과음·음성 복제 금지.** 성우 이름을 브랜드로 쓰지 않는다.

---

## 8. 변경 기록

- **v3** — 콜드 오픈, 컷 15~25초(문단=오디오/컷=씬), 5가지 연출·크로스 디졸브, 밝기 0.72~0.82·하단 비네트, 사료 카드·타임라인/지도 인셋, 챕터 배지, 16:9 썸네일 생성(`make_thumbnail.py` + `Thumbnail` 컴포지션), `video/` Remotion 프로젝트 포함, 게이트 자기검사(`run_tests.py`).
- **v2** — AI 배경 삽화(`gen_images.py`), 켄번즈 배경, 7종 카드.
- **v1** — 수면 오디오북 기본 파이프라인.
