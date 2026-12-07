import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {FONT_SERIF, theme} from '../theme';

/**
 * 좌상단 챕터 배지 — 챕터 시작 후 3.5초만 떠 있다가 사라진다.
 * v2처럼 큰 제목이 화면을 계속 가리지 않게 하려는 장치다.
 */
export const ChapterBadge: React.FC<{number: string; title: string; frames: number}> = ({
  number,
  title,
  frames,
}) => {
  const frame = useCurrentFrame();
  const inOpacity = interpolate(frame, [0, 18], [0, 1], {extrapolateRight: 'clamp'});
  const outOpacity = interpolate(frame, [frames - 26, frames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const opacity = Math.min(inOpacity, outOpacity);
  const shift = (1 - inOpacity) * 8;

  return (
    <div
      style={{
        position: 'absolute',
        left: 180,
        top: 92,
        display: 'flex',
        alignItems: 'baseline',
        gap: 20,
        opacity,
        transform: `translateY(${shift}px)`,
        textShadow: '0 4px 26px rgba(0,0,0,0.75)',
      }}
    >
      <span
        style={{
          fontFamily: FONT_SERIF,
          fontSize: 34,
          letterSpacing: '0.18em',
          color: theme.accent,
          opacity: 0.9,
        }}
      >
        {number}
      </span>
      <span
        style={{
          width: 46,
          height: 1,
          background: theme.accent,
          opacity: 0.55,
          alignSelf: 'center',
        }}
      />
      <span
        style={{
          fontFamily: FONT_SERIF,
          fontSize: 46,
          fontWeight: 600,
          color: theme.text,
          letterSpacing: '-0.01em',
        }}
      >
        {title}
      </span>
    </div>
  );
};
