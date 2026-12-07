/**
 * storyboard.json / script.json 의 타입.
 *
 * 규칙: 렌더러는 storyboard.json 만 믿고 그린다(대본을 다시 읽지 않는다).
 * 모든 씬 = 컷(cut) 하나 = AI 배경 삽화 한 장. 15~25초마다 그림이 바뀐다.
 */

export type SceneType =
  | 'narration'
  | 'chapter_title'
  | 'history_timeline'
  | 'figure_portrait'
  | 'classic_quote'
  | 'map_summary'
  | 'key_facts'
  | 'closing_reflection'
  // v3 추가 — 배경 삽화 위에 얹는 다큐멘터리 오버레이
  | 'evidence_card'
  | 'timeline_inset'
  | 'map_inset';

export type MotionKind = 'zoomIn' | 'zoomOut' | 'panLeft' | 'panRight' | 'closeup';

export type ParticleKind = 'ember' | 'snow' | 'dust';

export type Scene = {
  /** 컷 id — 문단 id + cN (예: ch01_p02c1) */
  id: string;
  /** 전 영상 기준 컷 순번(0부터). 자동 연출 순환·디졸브 판단에 쓴다. */
  cutIndex: number;
  type: SceneType;
  startFrame: number;
  durationInFrames: number;
  /** meta.audioBase 기준 파일명. 같은 문단의 컷들은 같은 파일을 나눠 쓴다. */
  audio: string | null;
  /** 그 파일 안에서 이 컷의 소리가 시작하는 프레임 */
  audioStartFrame: number;
  /** 이 컷의 실제 소리 길이(자막·호흡 계산용) */
  audioFrames: number;
  /** 이 컷 뒤의 무음(초). 문단의 마지막 컷에만 들어간다. */
  pauseSec?: number;
  /** 화면 하단에 띄울 짧은 자막(선택). 비우면 아무것도 그리지 않는다. */
  caption?: string;
  /** 유튜브 SRT용 이 컷의 낭독 구간(화면에는 그리지 않는다) */
  captionText?: string;
  /** AI 배경 삽화 — video/public 기준 상대경로 */
  bgImage?: string;
  /** 배경 생성용 영문 프롬프트(기록용) */
  imagePrompt?: string;
  /** 지정하지 않으면 컷 순번으로 자동 순환 */
  motion?: MotionKind;
  /** 지정하지 않으면 프롬프트·연출에서 추론 */
  particle?: ParticleKind;
  displayText: string;
  data: Record<string, unknown>;
};

export type Chapter = {
  id: string;
  role: 'intro' | 'chapter' | 'outro';
  title: string;
  startFrame: number;
  durationInFrames: number;
  /** 좌상단 챕터 배지 표시 여부(기본 true). 3~4초 뒤 사라진다. */
  showTitleBadge?: boolean;
  scenes: Scene[];
};

export type Storyboard = {
  version: number;
  meta: {
    title: string;
    slug: string;
    frame?: string;
    fps: number;
    width: number;
    height: number;
    totalFrames: number;
    totalSec: number;
    /** 예: "runs/joseon-500-nights/audio/" */
    audioBase: string;
    theme: 'ink-ivory' | 'ink-gold';
    targetRuntimeSec?: number;
    generatedAt?: string;
    estimated?: boolean;
    template?: boolean;
    /** 썸네일 문구(16:9 썸네일 컴포지션이 읽는다) */
    thumbnail?: {line1: string; line2?: string; bgImage?: string};
  };
  chapters: Chapter[];
  bgm?: {
    file: string;
    startDb: number;
    license: string;
    duck?: {threshold: number; ratio: number; attackMs: number; releaseMs: number};
  };
  disclaimer?: string;
};

export type ThumbnailProps = {
  bgImage?: string;
  line1: string;
  line2?: string;
  accent?: string;
};

/** data.* 는 unknown 이므로 렌더러에서 안전하게 꺼내 쓴다. */
export const asStr = (v: unknown, fallback = ''): string =>
  typeof v === 'string' ? v : fallback;

export const asNum = (v: unknown, fallback = 0): number =>
  typeof v === 'number' && Number.isFinite(v) ? v : fallback;

export type Dict = Record<string, unknown>;

export const asDict = (v: unknown): Dict =>
  v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Dict) : {};

export const asList = (v: unknown): Dict[] =>
  Array.isArray(v) ? v.map(asDict) : [];

export const asStrList = (v: unknown): string[] =>
  Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];

export const EMPTY_BOARD: Storyboard = {
  version: 3,
  meta: {
    title: '',
    slug: '',
    fps: 30,
    width: 1920,
    height: 1080,
    totalFrames: 900,
    totalSec: 30,
    audioBase: '',
    theme: 'ink-ivory',
  },
  chapters: [],
};

export const EMPTY_THUMB: ThumbnailProps = {
  line1: '눈이 멀어가면서도',
  line2: '신하들을 가둔 왕',
};
