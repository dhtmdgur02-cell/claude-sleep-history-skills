import type {MotionKind, Scene} from '../types';

/** 움직임은 "알아채지 못할 정도"만. 6~12%면 40초에 걸쳐 숨 쉬는 정도로 보인다. */
const CYCLE: MotionKind[] = ['zoomIn', 'zoomOut', 'panLeft', 'panRight', 'closeup'];

export const pickMotion = (scene: Scene): MotionKind => {
  if (scene.motion) return scene.motion;
  const i = ((scene.cutIndex % CYCLE.length) + CYCLE.length) % CYCLE.length;
  return CYCLE[i];
};

export type Move = {scale: number; tx: number; ty: number};

/**
 * @param kind 연출
 * @param p    0~1 진행률
 * @param focus 'left' | 'center' | 'right' — 클로즈업에서 어디로 밀지
 */
export const motionTransform = (
  kind: MotionKind,
  p: number,
  focus: 'left' | 'center' | 'right' = 'center',
): Move => {
  const t = Math.min(1, Math.max(0, p));
  const dir = focus === 'left' ? 1 : focus === 'right' ? -1 : 0;
  switch (kind) {
    case 'zoomOut':
      return {scale: 1.1 - 0.08 * t, tx: 0, ty: 0.5 - 1.0 * t};
    case 'panLeft':
      return {scale: 1.07, tx: 1.6 - 3.2 * t, ty: 0};
    case 'panRight':
      return {scale: 1.07, tx: -1.6 + 3.2 * t, ty: 0};
    case 'closeup':
      return {scale: 1.17 + 0.05 * t, tx: dir * -4.2, ty: 0.6 - 1.2 * t};
    case 'zoomIn':
    default:
      return {scale: 1.02 + 0.07 * t, tx: 0, ty: 0.4 - 0.8 * t};
  }
};

export const inferParticle = (scene: Scene): 'ember' | 'snow' | 'dust' => {
  if (scene.particle) return scene.particle;
  const text = `${scene.imagePrompt ?? ''} ${scene.displayText}`.toLowerCase();
  if (/snow|winter|겨울|눈이|눈발/.test(text)) return 'snow';
  if (/candle|lantern|lamp|fire|brazier|촛불|등불|화로|횃불/.test(text)) return 'ember';
  return 'dust';
};
