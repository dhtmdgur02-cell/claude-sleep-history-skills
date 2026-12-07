# BGM 자리

여기에 수면용 BGM 파일을 넣습니다. 기본 파일명은 **`sleep-ambient.mp3`** 입니다.
(`storyboard.json`의 `bgm.file`, `merge.sh`의 두 번째 인자와 같아야 합니다.)

```bash
bash scripts/merge.sh output/2026-12-05-joseon-500-nights assets/bgm/sleep-ambient.mp3
```

## 어떤 음악인가

| 조건 | 이유 |
|---|---|
| **멜로디가 강하지 않은 앰비언트·느린 피아노** | 멜로디가 기억에 남으면 뇌가 따라 부른다 |
| **타악기·드럼 없음** | 맥박을 올린다 |
| **고음역 신스 패드 없음** | 40분을 들으면 귀가 아프다 |
| **볼륨 변화(크레셴도) 없음** | 덕킹과 겹치면 출렁인다 |
| **영상보다 긴 곡** (또는 크로스페이드 루프) | 이음새가 들리면 잠이 깬다 |
| 48kHz 이상, 320kbps 또는 WAV | 60분 반복 재생 시 압축 노이즈가 누적된다 |

목표는 **-30dB에서 "있는지 없는지 모를 정도"**. 시청자가 BGM을 인지하면 이미 너무 크다.

## 라이선스

출처를 반드시 남기고 `storyboard.json`의 `bgm.license`에 적습니다.

| 출처 | 조건 |
|---|---|
| 유튜브 오디오 보관함 (스튜디오 → 오디오 보관함) | 대부분 출처 표기 불필요. 다운로드 시 표시 확인 |
| Pixabay Music | 무료, 상업적 사용 가능, 재배포 금지 |
| Free Music Archive (CC0 / CC BY) | CC BY는 설명란에 저작자·라이선스 표기 |
| Kevin MacLeod (incompetech.com) | CC BY 4.0 — 설명란에 "Music by Kevin MacLeod (incompetech.com), CC BY 4.0" |
| 유료 스톡(Epidemic Sound, Artlist) | 구독 채널에 귀속. 해지 후 기존 영상 유지 여부 확인 |

**금지**: 유튜브에 올라온 다른 영상의 음원을 추출하는 것, "저작권 없음"이라고 표시된 불법 재배포 사이트, 그리고 **효과음(빗소리·바람·모닥불)** 을 BGM 대신 까는 것 — 수면용으로 들리지만 ASMR로 분류되어 기대가 어긋나고, 루프 이음새가 들린다.

## 루프 만들기 (60~80분용)

```bash
# 10분 곡을 80분 루프로 (이음새 8초 크로스페이드, 8회 반복)
ffmpeg -y -stream_loop 7 -i loop10m.mp3 -af "acrossfade=d=8:c1=tri:c2=tri" sleep-ambient.mp3

# 결과 길이 확인
ffprobe -v error -show_entries format=duration -of csv=p=0 sleep-ambient.mp3
```
