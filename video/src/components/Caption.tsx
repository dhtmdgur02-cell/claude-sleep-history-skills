import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {FONT_SANS, theme} from '../theme';

/**
 * 화면 하단 짧은 자막(선택).
 *
 * 낭독 전체를 자막으로 올리지 않는다 — 40분 내내 글자가 흐르면 눈이 피로하다.
 * 대본에서 컷에 `caption`을 적은 경우에만, 하단 비네트 안쪽에 46px 두 줄로 띄운다.
 * 전체 자막은 유튜브용 `out/final.srt`로만 나간다.
 */
export const Caption: React.FC<{text: string; total: number}> = ({text, total}) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(
    frame,
    [0, 24, total - 24, total],
    [0, 1, 1, 0],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );

  return (
    <div
      style={{
        position: 'absolute',
        left: 180,
        right: 180,
        bottom: 196,
        opacity,
        display: 'flex',
        justifyContent: 'center',
      }}
    >
      <div
        style={{
          fontFamily: FONT_SANS,
          fontSize: 46,
          fontWeight: 600,
          lineHeight: 1.5,
          color: theme.text,
          textAlign: 'center',
          maxWidth: 1360,
          textShadow: '0 3px 22px rgba(0,0,0,0.85)',
          wordBreak: 'keep-all',
        }}
      >
        {text}
      </div>
    </div>
  );
};
