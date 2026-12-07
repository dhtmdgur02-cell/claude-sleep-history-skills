import {interpolate} from 'remotion';

/**
 * 컷 안에서 정보를 2~3비트로 나눠 아주 느리게 드러낸다.
 * at = 컷 길이 대비 시작 비율(0~1). 6px만 움직인다.
 */
export const beat = (frame: number, total: number, at: number, dur = 28): number =>
  interpolate(frame, [Math.round(total * at), Math.round(total * at) + dur], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

export const rise = (v: number): string => `translateY(${(1 - v) * 6}px)`;
