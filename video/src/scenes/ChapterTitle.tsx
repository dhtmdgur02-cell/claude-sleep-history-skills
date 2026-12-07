import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {FONT_SERIF, theme} from '../theme';
import {beat, rise} from '../lib/beat';
import {asStr} from '../types';
import type {SceneProps} from './props';

/** 챕터 표지 — 짧게(3~6초)만 쓰고, 보통은 ChapterBadge가 그 역할을 대신한다. */
export const ChapterTitleScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const t = scene.durationInFrames;
  const a = beat(frame, t, 0, 26);
  const b = beat(frame, t, 0.25, 26);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'center', height: '100%'}}>
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: 118,
            fontWeight: 600,
            color: theme.accent,
            opacity: 0.55 * a,
            letterSpacing: '0.06em',
            transform: rise(a),
          }}
        >
          {asStr(scene.data.number)}
        </div>
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: 96,
            fontWeight: 600,
            color: theme.text,
            lineHeight: 1.32,
            marginTop: 12,
            opacity: b,
            transform: rise(b),
            textShadow: '0 6px 30px rgba(0,0,0,0.6)',
          }}
        >
          {asStr(scene.data.title)}
        </div>
        <div
          style={{
            fontSize: 42,
            color: theme.textSoft,
            marginTop: 26,
            opacity: b * 0.9,
            letterSpacing: '0.02em',
          }}
        >
          {asStr(scene.data.sub)}
        </div>
      </div>
    </SceneShell>
  );
};
