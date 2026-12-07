import React from 'react';
import {useCurrentFrame} from 'remotion';
import {SceneShell} from '../components/SceneShell';
import {FONT_SERIF, theme} from '../theme';
import {beat} from '../lib/beat';
import {asStr} from '../types';
import type {SceneProps} from './props';

/**
 * 사료 카드 — 실록 원문·한자·연도·수치가 나올 때 화면 한쪽에 뜨는 종이 질감 카드.
 *
 * 어두운 밤 화면에서 유일하게 밝은 면이므로 **면적을 좁게**(최대 980×560) 잡고
 * 가장자리를 부드럽게 눌러 램프 불빛에 비친 한 장의 종이처럼 보이게 한다.
 */
export const EvidenceCardScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => {
  const frame = useCurrentFrame();
  const t = scene.durationInFrames;
  const a = beat(frame, t, 0, 26);
  const b = beat(frame, t, 0.2, 26);
  const c = beat(frame, t, 0.38, 24);

  const label = asStr(scene.data.label);
  const original = asStr(scene.data.original);
  const translation = asStr(scene.data.translation);
  const attribution = asStr(scene.data.attribution);

  return (
    <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
      <div style={{display: 'flex', alignItems: 'center', height: '100%'}}>
        <div
          style={{
            position: 'relative',
            width: 940,
            padding: '46px 56px 44px',
            borderRadius: 6,
            background:
              'radial-gradient(120% 90% at 20% 0%, rgba(242,233,212,0.98) 0%, rgba(226,214,190,0.95) 55%, rgba(206,192,166,0.94) 100%)',
            boxShadow: '0 34px 90px rgba(0,0,0,0.55), inset 0 0 70px rgba(120,96,58,0.18)',
            transform: `translateY(${(1 - a) * 10}px)`,
            opacity: a,
          }}
        >
          {/* 종이 섬유결 — 아주 옅은 반복선 */}
          <div
            style={{
              position: 'absolute',
              inset: 0,
              borderRadius: 6,
              background:
                'repeating-linear-gradient(0deg, rgba(120,96,58,0.035) 0px, rgba(120,96,58,0.035) 1px, transparent 1px, transparent 4px)',
              pointerEvents: 'none',
            }}
          />
          <div style={{display: 'flex', alignItems: 'center', gap: 18, marginBottom: 26}}>
            <span
              style={{
                fontSize: 26,
                letterSpacing: '0.22em',
                color: '#6B5A3C',
                border: '1px solid rgba(107,90,60,0.45)',
                padding: '6px 14px',
                borderRadius: 3,
              }}
            >
              사료
            </span>
            {label ? (
              <span style={{fontFamily: FONT_SERIF, fontSize: 40, color: '#3B2E1C', fontWeight: 600}}>
                {label}
              </span>
            ) : null}
          </div>

          {original ? (
            <div
              style={{
                fontFamily: FONT_SERIF,
                fontSize: 62,
                lineHeight: 1.5,
                color: theme.paperInk,
                letterSpacing: '0.06em',
                opacity: b,
                wordBreak: 'keep-all',
              }}
            >
              {original}
            </div>
          ) : null}

          {translation ? (
            <div
              style={{
                fontFamily: FONT_SERIF,
                fontSize: 38,
                lineHeight: 1.7,
                color: '#4A3B26',
                marginTop: 22,
                opacity: b,
                wordBreak: 'keep-all',
              }}
            >
              {translation}
            </div>
          ) : null}

          {attribution ? (
            <div style={{fontSize: 26, color: '#6B5A3C', marginTop: 26, opacity: c}}>
              {attribution}
            </div>
          ) : null}
        </div>
      </div>
    </SceneShell>
  );
};
