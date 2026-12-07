import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {theme} from '../theme';

type Variant = 'ember' | 'snow' | 'dust';

const rnd = (i: number, salt: number): number => {
  const x = Math.sin((i + 1) * 12.9898 + salt * 78.233) * 43758.5453;
  return x - Math.floor(x);
};

const COUNT = 24;

/**
 * 미세 파티클 — 촛불 불티(ember) · 눈(snow) · 먼지(dust).
 * 불투명도 0.04~0.10, 8초 주기. 1초 안에 깜빡이면 광과민 위험이라 금지.
 */
export const Particles: React.FC<{variant: Variant; total: number}> = ({variant, total}) => {
  const frame = useCurrentFrame();
  const p = frame / Math.max(1, total);

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {Array.from({length: COUNT}, (_, i) => {
        const x = rnd(i, 1) * 100;
        const y0 = rnd(i, 2) * 100;
        const r = 1.2 + rnd(i, 3) * 1.9;
        const speed = 0.5 + rnd(i, 4);
        const phase = rnd(i, 5) * Math.PI * 2;
        const travel = variant === 'snow' ? 26 : 16;
        const y =
          variant === 'snow'
            ? (y0 + p * travel * speed) % 100
            : (y0 - p * travel * speed + 100) % 100;
        const drift =
          variant === 'snow'
            ? Math.sin(frame / 190 + phase) * 26
            : Math.sin(frame / 260 + phase) * 10;
        const base = variant === 'ember' ? 0.07 : variant === 'snow' ? 0.085 : 0.05;
        const alpha = base + 0.02 * Math.sin(frame / 240 + phase);
        const color =
          variant === 'ember' ? 'rgba(224,166,92,' : variant === 'snow' ? 'rgba(214,224,236,' : theme.particle;

        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: `${x}%`,
              top: `${y}%`,
              width: r,
              height: r,
              borderRadius: '50%',
              background: `${color}${Math.max(0.03, alpha).toFixed(3)})`,
              transform: `translateX(${drift}px)`,
              filter: variant === 'ember' ? 'blur(0.4px)' : undefined,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};
