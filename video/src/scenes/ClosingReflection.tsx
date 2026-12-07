import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {FONT_SERIF, theme} from '../theme';
import {beat, rise} from '../lib/beat';
import {asStr} from '../types';
import type {SceneProps} from './props';

/** 여운 — 화면 중앙, 큰 문장 하나. 마지막 컷이면 면책·AI 고지를 작게 아래에. */
export const ClosingReflectionScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const t = scene.durationInFrames;
  const a = beat(frame, t, 0, 30);
  const b = beat(frame, t, 0.22, 26);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100%',
          textAlign: 'center',
        }}
      >
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: 82,
            lineHeight: 1.55,
            color: theme.text,
            maxWidth: 1320,
            opacity: a,
            transform: rise(a),
            wordBreak: 'keep-all',
            textShadow: '0 6px 32px rgba(0,0,0,0.6)',
          }}
        >
          {asStr(scene.data.quote)}
        </div>
        <div style={{fontSize: 42, color: theme.textSoft, marginTop: 40, opacity: b}}>
          {asStr(scene.data.sub)}
        </div>
        {isLast && asStr(scene.data.disclaimer) ? (
          <div
            style={{
              position: 'absolute',
              left: 220,
              right: 220,
              bottom: 176,
              fontSize: 24,
              lineHeight: 1.5,
              color: theme.textDim,
              opacity: 0.85,
            }}
          >
            {asStr(scene.data.disclaimer)}
          </div>
        ) : null}
      </div>
    </SceneShell>
  );
};
