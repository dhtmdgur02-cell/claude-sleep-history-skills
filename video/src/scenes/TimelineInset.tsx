import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {FONT_SERIF, theme} from '../theme';
import {asList, asStr} from '../types';
import type {SceneProps} from './props';

/**
 * 타임라인 인셋 — 세력 이동·행차 경로·연대 비교 구간에서 오른쪽에 세로 연표를 띄운다.
 * 왼쪽은 배경 삽화가 그대로 보여 그림을 가리지 않는다.
 */
export const TimelineInsetScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const nodes = asList(scene.data.nodes);
  const title = asStr(scene.data.title);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', justifyContent: 'flex-end', alignItems: 'center', height: '100%'}}>
        <Panel style={{width: 640, padding: '44px 52px 40px'}}>
          <div style={{fontSize: 38, color: theme.textDim, letterSpacing: '0.04em', marginBottom: 26}}>
            {title}
          </div>
          <div style={{position: 'relative', paddingLeft: 34}}>
            <div
              style={{
                position: 'absolute',
                left: 7,
                top: 12,
                bottom: 12,
                width: 1,
                background: theme.line,
              }}
            />
            {nodes.map((node, i) => {
              const local = Math.min(1, Math.max(0, (frame - 20 - i * 20) / 24));
              const last = i === nodes.length - 1;
              return (
                <div key={i} style={{position: 'relative', paddingBottom: 30, opacity: local}}>
                  <div
                    style={{
                      position: 'absolute',
                      left: -34,
                      top: 14,
                      width: 15,
                      height: 15,
                      borderRadius: 8,
                      background: last ? theme.accent : 'rgba(221,211,194,0.45)',
                    }}
                  />
                  <div
                    style={{
                      fontFamily: FONT_SERIF,
                      fontSize: 44,
                      color: last ? theme.accent : theme.text,
                      fontVariantNumeric: 'tabular-nums',
                    }}
                  >
                    {asStr(node.when)}
                  </div>
                  <div style={{fontSize: 40, color: theme.textSoft, marginTop: 4}}>
                    {asStr(node.label)}
                  </div>
                  {asStr(node.note) ? (
                    <div style={{fontSize: 32, color: theme.textDim, marginTop: 4}}>
                      {asStr(node.note)}
                    </div>
                  ) : null}
                </div>
              );
            })}
          </div>
        </Panel>
      </div>
    </SceneShell>
  );
};
