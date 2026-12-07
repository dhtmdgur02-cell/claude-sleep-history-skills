import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {BackgroundImage} from './BackgroundImage';
import {Particles} from './Particles';
import {inferParticle} from '../lib/motion';
import type {Scene} from '../types';

/**
 * 씬 공통 셸: 배경 삽화 + 파티클 + 디졸브 + 안전영역.
 *
 * 크로스 디졸브: 첫 18프레임 동안 **이전 컷의 배경**을 아래에 깔고 현재 그림을
 * 서서히 올린다. 카드가 통째로 깜빡이지 않고 그림이 녹아 바뀐다.
 */
export const SceneShell: React.FC<{
  children: React.ReactNode;
  scene: Scene;
  prevSrc?: string;
  isLast?: boolean;
  brightness?: number;
  padding?: string;
}> = ({children, scene, prevSrc, isLast, brightness, padding}) => {
  const frame = useCurrentFrame();
  const total = scene.durationInFrames;
  const fadeOut = interpolate(frame, [total - 24, total], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const opacity = isLast ? fadeOut : 1;

  return (
    <AbsoluteFill style={{backgroundColor: theme.bgDeep, opacity}}>
      <BackgroundImage
        src={scene.bgImage}
        prevSrc={prevSrc}
        total={total}
        scene={scene}
        brightness={brightness}
      />
      <Particles variant={inferParticle(scene)} total={total} />
      <AbsoluteFill style={{padding: padding ?? '120px 180px 160px'}}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
};
