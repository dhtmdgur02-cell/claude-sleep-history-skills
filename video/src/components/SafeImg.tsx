import React, {useState} from 'react';
import {Img, staticFile} from 'remotion';

/**
 * 파일이 없어도 렌더를 죽이지 않는 이미지.
 *
 * Remotion의 <Img>는 로드 실패 시 render를 cancel한다. 컷 100~200장 중 한 장이
 * 빠졌다고 4시간짜리 렌더가 죽으면 안 되므로, 실패하면 조용히 숨기고 배경
 * 그라데이션이 보이게 둔다(스틸 검수에서 바로 눈에 띈다).
 */
export const SafeImg: React.FC<{
  src?: string;
  style?: React.CSSProperties;
  alt?: string;
}> = ({src, style, alt}) => {
  const [failed, setFailed] = useState(false);
  if (!src || failed) return null;
  return (
    <Img
      src={staticFile(src)}
      alt={alt}
      style={style}
      onError={() => setFailed(true)}
    />
  );
};
