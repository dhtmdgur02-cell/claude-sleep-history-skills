import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {FONT_SERIF, theme} from '../theme';
import {asList, asStr} from '../types';
import type {SceneProps} from './props';

/** 연표 — 노드는 균등 배치(실제 시간 축이면 글자가 뭉친다). 20프레임 간격으로 하나씩. */
export const HistoryTimelineScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const nodes = asList(scene.data.nodes);
  const title = asStr(scene.data.title);
  const source = asStr(scene.data.source);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', height: '100%'}}>
        <div style={{fontSize: 50, color: theme.textSoft, marginBottom: 34, letterSpacing: '0.01em'}}>
          {title}
        </div>
        <Panel style={{padding: '54px 64px 44px'}}>
          <div style={{position: 'relative', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start'}}>
            <div
              style={{
                position: 'absolute',
                left: 12,
                right: 12,
                top: 66,
                height: 2,
                background: theme.line,
              }}
            />
            {nodes.map((node, i) => {
              const local = interpolate(frame, [26 + i * 22, 52 + i * 22], [0, 1], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
              });
              const last = i === nodes.length - 1;
              return (
                <div
                  key={`${asStr(node.when)}-${i}`}
                  style={{
                    width: `${100 / Math.max(1, nodes.length)}%`,
                    opacity: local,
                    transform: `translateY(${(1 - local) * 8}px)`,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    textAlign: 'center',
                  }}
                >
                  <div
                    style={{
                      fontFamily: FONT_SERIF,
                      fontSize: 64,
                      fontWeight: 600,
                      color: last ? theme.accent : theme.text,
                      fontVariantNumeric: 'tabular-nums',
                    }}
                  >
                    {asStr(node.when)}
                  </div>
                  <div
                    style={{
                      width: 14,
                      height: 14,
                      borderRadius: 7,
                      margin: '10px 0 16px',
                      background: last ? theme.accent : 'rgba(221,211,194,0.5)',
                      boxShadow: last ? `0 0 18px ${theme.accentSoft}` : undefined,
                    }}
                  />
                  <div style={{fontSize: 42, color: theme.textSoft}}>{asStr(node.label)}</div>
                  {asStr(node.note) ? (
                    <div style={{fontSize: 34, color: theme.textDim, marginTop: 6}}>
                      {asStr(node.note)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </Panel>
        {source ? (
          <div style={{fontSize: 34, color: theme.textDim, marginTop: 18}}>자료: {source}</div>
        ) : null}
      </div>
    </SceneShell>
  );
};
