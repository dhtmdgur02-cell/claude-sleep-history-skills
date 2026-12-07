import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {FONT_SERIF, theme} from '../theme';
import {beat, rise} from '../lib/beat';
import {asStr} from '../types';
import type {SceneProps} from './props';

/** 사료·고전 인용 — 번역이 주인공, 원문은 작게. 한 화면에 하나. */
export const ClassicQuoteScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const t = scene.durationInFrames;
  const a = beat(frame, t, 0, 26);
  const b = beat(frame, t, 0.18, 26);
  const c = beat(frame, t, 0.34, 24);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', alignItems: 'center', height: '100%'}}>
        <Panel style={{padding: '56px 72px 52px', maxWidth: 1400}}>
          <div
            style={{
              width: 92,
              height: 3,
              background: theme.accent,
              opacity: 0.75 * a,
              marginBottom: 38,
            }}
          />
          <div
            style={{
              fontFamily: FONT_SERIF,
              fontSize: 76,
              lineHeight: 1.58,
              color: theme.text,
              opacity: b,
              transform: rise(b),
              wordBreak: 'keep-all',
            }}
          >
            “{asStr(scene.data.quote)}”
          </div>
          {asStr(scene.data.original) ? (
            <div
              style={{
                fontSize: 40,
                color: theme.textDim,
                marginTop: 34,
                opacity: c,
                letterSpacing: '0.04em',
              }}
            >
              {asStr(scene.data.original)}
            </div>
          ) : null}
          <div style={{fontSize: 36, color: theme.accentSoft, marginTop: 30, opacity: c}}>
            {asStr(scene.data.attribution)}
          </div>
        </Panel>
      </div>
    </SceneShell>
  );
};
