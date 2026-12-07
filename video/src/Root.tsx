import React from 'react';
import {Composition} from 'remotion';
import {SleepLongform} from './SleepLongform';
import {Thumbnail} from './Thumbnail';
import {EMPTY_BOARD, EMPTY_THUMB} from './types';

/**
 * 컴포지션.
 *
 * props는 storyboard.json **전체**를 그대로 받는다(`--props=storyboard.json`).
 * `{board: {...}}`로 감싸면 최상위가 합쳐져 board가 비어 버리니 감싸지 않는다.
 */
export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="SleepLongform"
      component={SleepLongform}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={900}
      defaultProps={EMPTY_BOARD}
      calculateMetadata={({props}) => ({
        durationInFrames: props.meta?.totalFrames || 900,
        fps: props.meta?.fps || 30,
        width: props.meta?.width || 1920,
        height: props.meta?.height || 1080,
      })}
    />
    <Composition
      id="Thumbnail"
      component={Thumbnail}
      width={1280}
      height={720}
      fps={30}
      durationInFrames={1}
      defaultProps={EMPTY_THUMB}
    />
  </>
);
