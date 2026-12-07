import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {Panel} from '../components/Panel';
import {theme} from '../theme';
import {asList, asNum, asStr} from '../types';
import type {SceneProps} from './props';

/**
 * 지도 인셋 — 다크 다큐멘터리풍의 **도식 지도**.
 *
 * 실제 지도 이미지를 쓰지 않고 격자·해안선·경로선·지점만 그린다(공개영역 지도 파일이
 * 없어도 되고, 어느 시대 지도인지 오해할 여지도 없다).
 * regions[].x / y 는 0~100 (왼쪽 위 기준). 없으면 순서대로 자동 배치한다.
 */
export const MapInsetScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const regions = asList(scene.data.regions);
  const title = asStr(scene.data.title);
  const caption = asStr(scene.data.caption);

  const points = regions.map((region, i) => {
    const fallbackX = regions.length === 1 ? 50 : 16 + (68 / Math.max(1, regions.length - 1)) * i;
    const yRaw = asNum(region.y, NaN);
    const xRaw = asNum(region.x, NaN);
    return {
      name: asStr(region.name),
      note: asStr(region.note),
      x: Number.isFinite(xRaw) ? xRaw : fallbackX,
      y: Number.isFinite(yRaw) ? yRaw : 34 + (i % 2 === 0 ? 0 : 26),
    };
  });

  const path = points.map((p) => `${p.x},${p.y}`).join(' ');
  const appear = Math.min(1, Math.max(0, frame / 30));

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', justifyContent: 'flex-end', alignItems: 'center', height: '100%'}}>
        <Panel style={{width: 760, padding: '34px 40px 36px'}}>
          <div style={{fontSize: 38, color: theme.textDim, marginBottom: 18}}>{title}</div>
          <svg viewBox="0 0 100 56" style={{width: '100%', height: 400, opacity: appear}}>
            <defs>
              <pattern id="grid" width="6.25" height="6.25" patternUnits="userSpaceOnUse">
                <path d="M 6.25 0 L 0 0 0 6.25" fill="none" stroke="rgba(221,211,194,0.08)" strokeWidth="0.22" />
              </pattern>
            </defs>
            <rect x="0" y="0" width="100" height="56" fill="url(#grid)" />
            {/* 해안선 느낌의 곡선 — 장식이며 실제 지형이 아니다 */}
            <path
              d="M0,40 C14,34 22,46 34,42 C46,38 52,48 64,44 C76,40 86,48 100,44"
              fill="none"
              stroke="rgba(221,211,194,0.16)"
              strokeWidth="0.4"
            />
            <polyline
              points={path}
              fill="none"
              stroke={theme.accent}
              strokeWidth="0.45"
              strokeDasharray="1.6 1.4"
              opacity="0.75"
            />
            {points.map((p, i) => (
              <g key={`${p.name}-${i}`}>
                <circle cx={p.x} cy={p.y} r="1.8" fill={theme.accent} opacity="0.95" />
                <circle cx={p.x} cy={p.y} r="3.6" fill="none" stroke={theme.accent} strokeWidth="0.2" opacity="0.4" />
                <text
                  x={p.x}
                  y={p.y - 5}
                  fill={theme.text}
                  fontSize="4.3"
                  textAnchor="middle"
                  style={{fontFamily: 'inherit'}}
                >
                  {p.name}
                </text>
                {p.note ? (
                  <text x={p.x} y={p.y + 7.5} fill={theme.textDim} fontSize="3.0" textAnchor="middle">
                    {p.note}
                  </text>
                ) : null}
              </g>
            ))}
          </svg>
          <div style={{fontSize: 30, color: theme.textDim, marginTop: 10}}>
            {caption || '위치 관계를 단순화한 도식입니다'}
          </div>
        </Panel>
      </div>
    </SceneShell>
  );
};
