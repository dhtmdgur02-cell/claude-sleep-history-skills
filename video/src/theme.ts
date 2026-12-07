/**
 * v3 테마 — "볼 맛 나는 차분한 역사 다큐".
 *
 * v2와 다른 점:
 *  · 배경 삽화 밝기 0.48 → 0.72~0.82 (그림이 살아 있게)
 *  · 화면 전체를 덮는 먹색 55% 오버레이 제거 → 하단 자막 영역만 bottom vignette
 *  · 카드·텍스트는 반투명 패널 위에 얹어 그림을 가리지 않는다
 */
export const theme = {
  bg: '#070A12',
  bgDeep: '#04060B',
  glow: '#101828',
  text: '#DDD3C2',
  textSoft: '#C3B8A4',
  textDim: '#8B8271',
  accent: '#C9A961',
  accentSoft: '#7E6A3E',
  line: 'rgba(221,211,194,0.16)',
  /** 그림(공개영역 사료 이미지) 밝기 */
  imageDim: 0.68,
  /** AI 배경 삽화 밝기 기본값 — 0.72~0.82 범위만 허용 */
  bgDim: 0.78,
  bgDimMin: 0.72,
  bgDimMax: 0.82,
  particle: 'rgba(221,211,194,',
  panel: 'rgba(5,7,12,0.55)',
  panelStrong: 'rgba(5,7,12,0.72)',
  paper: 'rgba(232,222,200,0.94)',
  paperInk: '#2A241B',
} as const;

export const FONT_SANS =
  '"Pretendard", "Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
export const FONT_SERIF =
  '"Noto Serif KR", "Nanum Myeongjo", "Apple SD Gothic Neo", serif';

/** 안전영역(1920×1080 고정값) */
export const SAFE = {
  top: 120,
  side: 180,
  bottom: 160,
  width: 1560,
  height: 800,
} as const;
