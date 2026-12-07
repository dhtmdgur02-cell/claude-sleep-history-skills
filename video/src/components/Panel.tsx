import React from 'react';
import {theme} from '../theme';

/**
 * 반투명 패널 — 카드·인용·수치를 그림 위에 얹을 때 쓴다.
 * 화면 전체를 어둡게 덮는 대신, 글자가 놓이는 면적만 살짝 눌러 준다.
 */
export const Panel: React.FC<{
  children: React.ReactNode;
  strong?: boolean;
  style?: React.CSSProperties;
}> = ({children, strong, style}) => (
  <div
    style={{
      background: strong ? theme.panelStrong : theme.panel,
      border: `1px solid ${theme.line}`,
      borderRadius: 10,
      boxShadow: '0 24px 70px rgba(0,0,0,0.35)',
      backdropFilter: 'blur(7px)',
      WebkitBackdropFilter: 'blur(7px)',
      ...style,
    }}
  >
    {children}
  </div>
);
