import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {theme} from '../theme';
import {asStrList} from '../types';
import type {SceneProps} from './props';

/** 핵심 3줄 — 3줄을 넘기면 읽지 않는다. 4번째 사실은 다음 컷으로 넘긴다. */
export const KeyFactsScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const facts = asStrList(scene.data.facts).slice(0, 3);
  const title = typeof scene.data.title === 'string' ? scene.data.title : '';

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', alignItems: 'center', height: '100%'}}>
        <Panel style={{padding: '48px 64px', minWidth: 900}}>
          <div style={{fontSize: 44, color: theme.textDim, marginBottom: 30, letterSpacing: '0.02em'}}>
            {title}
          </div>
          {facts.map((fact, i) => {
            const local = Math.min(1, Math.max(0, (frame - 20 - i * 20) / 26));
            return (
              <div
                key={i}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: 22,
                  padding: '18px 0',
                  opacity: local,
                  transform: `translateY(${(1 - local) * 6}px)`,
                }}
              >
                <span
                  style={{
                    width: 11,
                    height: 11,
                    borderRadius: 6,
                    background: theme.accent,
                    marginTop: 24,
                    flexShrink: 0,
                  }}
                />
                <span style={{fontSize: 52, color: theme.text, lineHeight: 1.62, wordBreak: 'keep-all'}}>
                  {fact}
                </span>
              </div>
            );
          })}
        </Panel>
      </div>
    </SceneShell>
  );
};
