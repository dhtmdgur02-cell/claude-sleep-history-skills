import React from 'react';
import {SceneShell} from '../components/SceneShell';
import type {SceneProps} from './props';

/**
 * 내레이션 컷 — 카드 없이 그림만 보여준다.
 *
 * v3의 컷 50~70개 중 6~7할은 이 타입이다. 그림·표정·빛이 주인공이고,
 * 연표·사료·지도 같은 정보가 나오는 컷에만 카드를 얹는다(카드가 계속 뜨면
 * 다시 슬라이드처럼 보인다).
 */
export const NarrationScene: React.FC<SceneProps> = ({scene, prevSrc, isLast}) => (
  <SceneShell scene={scene} prevSrc={prevSrc} isLast={isLast}>
    <div />
  </SceneShell>
);
