import React from 'react';
import {AbsoluteFill} from 'remotion';
import {SafeImg} from './components/SafeImg';
import {FONT_SERIF, theme} from './theme';
import type {ThumbnailProps} from './types';

/**
 * 16:9 썸네일 (1280×720).
 *
 * 규칙(v3): 인물 표정/결정적 순간 + 강한 명암 대비. 문구는 최대 2줄·줄당 6~10자.
 * "수면 낭독" 같은 설명형 부제는 넣지 않는다. 제목과 같은 문장을 쓰지 않는다.
 *
 *   npx remotion still src/index.ts Thumbnail out/thumbnail.jpg \
 *     --props=out/thumbnail-props.json
 */
export const Thumbnail: React.FC<ThumbnailProps> = ({bgImage, line1, line2}) => (
  <AbsoluteFill style={{backgroundColor: theme.bgDeep, overflow: 'hidden'}}>
    {bgImage ? (
      <SafeImg
        src={bgImage}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          filter: 'brightness(0.9) contrast(1.18) saturate(0.92)',
        }}
      />
    ) : null}

    {/* 왼쪽 아래에서 올라오는 강한 명암 — 문구가 설 자리만 어둡게 */}
    <AbsoluteFill
      style={{
        background:
          'linear-gradient(105deg, rgba(3,4,8,0.94) 0%, rgba(3,4,8,0.82) 38%, rgba(3,4,8,0.18) 68%, rgba(3,4,8,0.42) 100%)',
      }}
    />
    <AbsoluteFill
      style={{
        background: 'linear-gradient(0deg, rgba(3,4,8,0.9) 0%, rgba(3,4,8,0) 55%)',
      }}
    />

    <div style={{position: 'absolute', left: 64, bottom: 96, right: 420}}>
      <div style={{width: 96, height: 5, background: theme.accent, marginBottom: 26}} />
      <div
        style={{
          fontFamily: FONT_SERIF,
          fontSize: line1.length > 8 ? 96 : 112,
          fontWeight: 600,
          lineHeight: 1.22,
          color: '#F0E7D4',
          letterSpacing: '-0.015em',
          textShadow: '0 6px 30px rgba(0,0,0,0.9)',
          wordBreak: 'keep-all',
        }}
      >
        {line1}
      </div>
      {line2 ? (
        <div
          style={{
            fontFamily: FONT_SERIF,
            fontSize: line2.length > 8 ? 84 : 96,
            fontWeight: 600,
            lineHeight: 1.24,
            color: theme.accent,
            letterSpacing: '-0.01em',
            marginTop: 8,
            textShadow: '0 6px 30px rgba(0,0,0,0.9)',
            wordBreak: 'keep-all',
          }}
        >
          {line2}
        </div>
      ) : null}
    </div>
  </AbsoluteFill>
);
