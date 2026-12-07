import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {SafeImg} from './SafeImg';
import {theme} from '../theme';
import {motionTransform, pickMotion} from '../lib/motion';
import type {Scene} from '../types';

/**
 * AI 배경 삽화 — v3의 핵심.
 *
 * v2는 brightness 0.48 + 화면 전체 먹색 55%로 그림이 죽었다.
 * v3는 brightness 0.72~0.82로 올리고, 화면 전체 오버레이를 없앤 뒤
 * 하단 자막 영역에만 부드러운 그라데이션(bottom vignette)을 깔아
 * 그림의 표정·질감·빛이 그대로 살아 있게 한다.
 */
export const BackgroundImage: React.FC<{
  src?: string;
  total: number;
  scene: Scene;
  /** 이전 컷 배경 — 크로스 디졸브용 */
  prevSrc?: string;
  brightness?: number;
}> = ({src, total, scene, prevSrc, brightness}) => {
  const frame = useCurrentFrame();
  const p = frame / Math.max(1, total - 1);
  const kind = pickMotion(scene);
  const focusRaw = typeof scene.data.focus === 'string' ? scene.data.focus : 'center';
  const focus = focusRaw === 'left' || focusRaw === 'right' ? focusRaw : 'center';
  const move = motionTransform(kind, p, focus);
  const dim = Math.min(
    theme.bgDimMax,
    Math.max(theme.bgDimMin, brightness ?? theme.bgDim),
  );

  // 첫 18프레임은 이전 그림 위로 녹아들어 '컷'이 아니라 '디졸브'가 된다.
  const dissolve = prevSrc ? Math.min(1, frame / 18) : 1;

  const plate = (imageSrc: string, key: string, opacity: number) => (
    <AbsoluteFill key={key} style={{overflow: 'hidden', opacity}}>
      <SafeImg
        src={imageSrc}
        style={{
          position: 'absolute',
          inset: '-2%',
          width: '104%',
          height: '104%',
          objectFit: 'cover',
          transform: `scale(${move.scale}) translate(${move.tx}%, ${move.ty}%)`,
          filter: `brightness(${dim}) saturate(1.02) contrast(1.08)`,
        }}
      />
    </AbsoluteFill>
  );

  return (
    <AbsoluteFill style={{backgroundColor: theme.bgDeep, overflow: 'hidden'}}>
      {prevSrc && dissolve < 1
        ? plate(prevSrc, 'prev', 1)
        : null}
      {src ? (
        <AbsoluteFill style={{opacity: dissolve}}>
          <SafeImg
            src={src}
            style={{
              position: 'absolute',
              inset: '-2%',
              width: '104%',
              height: '104%',
              objectFit: 'cover',
              transform: `scale(${move.scale}) translate(${move.tx}%, ${move.ty}%)`,
              filter: `brightness(${dim}) saturate(1.02) contrast(1.08)`,
            }}
          />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            background: `radial-gradient(80% 60% at 50% 42%, ${theme.glow} 0%, ${theme.bg} 72%)`,
          }}
        />
      )}

      {/* 화면 전체를 덮지 않는다 — 위쪽은 아주 옅게만(챕터 배지 가독성) */}
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(180deg, rgba(4,6,11,0.34) 0%, rgba(4,6,11,0.04) 22%, rgba(4,6,11,0) 58%, rgba(4,6,11,0.72) 100%)',
        }}
      />
      {/* 하단 자막 영역만 부드러운 bottom vignette */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: 340,
          background:
            'linear-gradient(to top, rgba(4,6,11,0.9) 0%, rgba(4,6,11,0.55) 42%, rgba(4,6,11,0) 100%)',
        }}
      />
      {/* 아주 옅은 가장자리 비네트 */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(135% 105% at 50% 46%, rgba(4,6,11,0) 58%, rgba(4,6,11,0.5) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
