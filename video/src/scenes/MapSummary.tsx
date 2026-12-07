import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {SafeImg} from '../components/SafeImg';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {theme} from '../theme';
import {asList, asStr} from '../types';
import type {SceneProps} from './props';

/** 지도·세력 요약 — 지도 이미지가 있으면 dim 처리해 깔고, 없으면 카드 2~4개. */
export const MapSummaryScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const regions = asList(scene.data.regions);
  const image = asStr(scene.data.image);
  const title = asStr(scene.data.title);
  const cols = regions.length >= 4 ? 2 : regions.length;

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', height: '100%'}}>
        <div style={{fontSize: 50, color: theme.textSoft, marginBottom: 30}}>{title}</div>
        {image ? (
          <div style={{position: 'relative', height: 520, borderRadius: 10, overflow: 'hidden', border: `1px solid ${theme.line}`}}>
            <SafeImg
              src={image}
              style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(0.7) saturate(0.8)'}}
            />
          </div>
        ) : (
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: `repeat(${cols}, 1fr)`,
              gap: 24,
            }}
          >
            {regions.map((region, i) => {
              const local = Math.min(1, Math.max(0, (frame - 22 * i) / 26));
              return (
                <Panel
                  key={`${asStr(region.name)}-${i}`}
                  style={{padding: '34px 38px', opacity: local}}
                >
                  <div style={{fontSize: 54, color: theme.text, marginBottom: 10}}>
                    {asStr(region.name)}
                  </div>
                  <div style={{fontSize: 36, color: theme.textDim, lineHeight: 1.5}}>
                    {asStr(region.note)}
                  </div>
                </Panel>
              );
            })}
          </div>
        )}
        {asStr(scene.data.source) ? (
          <div style={{fontSize: 34, color: theme.textDim, marginTop: 16}}>
            자료: {asStr(scene.data.source)}
          </div>
        ) : null}
      </div>
      <AbsoluteFill style={{pointerEvents: 'none'}} />
    </SceneShell>
  );
};
