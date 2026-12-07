import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {SafeImg} from '../components/SafeImg';
import {SceneShell} from '../components/SceneShell';
import {theme} from '../theme';
import {asStr} from '../types';
import type {SceneProps} from './props';

/** 공개영역 그림(어진·지도·사료 사진) 한 장 — 캡션·출처 필수. */
export const FigurePortraitScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const image = asStr(scene.data.image);
  const focusRaw = asStr(scene.data.focus, 'center');
  const focus = focusRaw === 'left' || focusRaw === 'right' ? focusRaw : 'center';
  const p = frame / Math.max(1, scene.durationInFrames - 1);
  const dir = focus === 'left' ? 1 : focus === 'right' ? -1 : 0;
  const scale = 1.02 + 0.05 * p;

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast} brightness={theme.imageDim}>
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '100%',
          overflow: 'hidden',
          borderRadius: 10,
          border: `1px solid ${theme.line}`,
          background: theme.bgDeep,
        }}
      >
        {image ? (
          <AbsoluteFill style={{opacity: 1}}>
            <SafeImg
              src={image}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
                transform: `scale(${scale}) translate(${dir * -1.2}%, 0)`,
                filter: `brightness(${theme.imageDim}) saturate(0.85) contrast(1.04) sepia(0.08)`,
              }}
            />
          </AbsoluteFill>
        ) : null}
        <AbsoluteFill
          style={{
            background:
              'linear-gradient(to top, rgba(4,6,11,0.92) 0%, rgba(4,6,11,0.28) 42%, rgba(4,6,11,0) 70%)',
          }}
        />
        <div style={{position: 'absolute', left: 52, right: 52, bottom: 40}}>
          <div style={{fontSize: 38, color: theme.textSoft}}>{asStr(scene.data.caption)}</div>
          <div style={{fontSize: 34, color: theme.accentSoft, marginTop: 8}}>
            자료: {asStr(scene.data.source)}
          </div>
        </div>
      </div>
    </SceneShell>
  );
};
