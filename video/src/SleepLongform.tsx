import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {SCENES} from './scenes';
import {Caption} from './components/Caption';
import {ChapterBadge} from './components/ChapterBadge';
import {loadFonts} from './fonts';
import {theme, FONT_SANS} from './theme';
import type {Chapter, Scene, Storyboard} from './types';

type Item = {chapter: Chapter; scene: Scene; index: number; prev?: Scene};

const flatten = (board: Storyboard): Item[] => {
  const items: Item[] = [];
  board.chapters.forEach((chapter) => {
    chapter.scenes.forEach((scene) => {
      items.push({chapter, scene, index: items.length, prev: items[items.length - 1]?.scene});
    });
  });
  return items;
};

export const SleepLongform: React.FC<Storyboard> = (board) => {
  loadFonts();
  const items = flatten(board);
  const lastIndex = items.length - 1;

  return (
    <AbsoluteFill style={{backgroundColor: theme.bg, fontFamily: FONT_SANS}}>
      {items.map(({scene, index, prev}) => {
        const Comp = SCENES[scene.type] ?? SCENES.closing_reflection;
        const isLast = index === lastIndex;
        const data =
          isLast && scene.type === 'closing_reflection' && !scene.data.disclaimer
            ? {...scene.data, disclaimer: board.disclaimer ?? ''}
            : scene.data;

        return (
          <Sequence
            key={scene.id}
            from={scene.startFrame}
            durationInFrames={scene.durationInFrames}
            name={scene.id}
          >
            {scene.audio ? (
              <Audio
                src={staticFile(board.meta.audioBase + scene.audio)}
                startFrom={scene.audioStartFrame}
              />
            ) : null}
            <Comp
              scene={{...scene, data}}
              prevSrc={prev?.bgImage}
              isLast={isLast}
            />
            {scene.caption && scene.type !== 'closing_reflection' && scene.type !== 'chapter_title' ? (
              <Caption text={scene.caption} total={scene.durationInFrames} />
            ) : null}
          </Sequence>
        );
      })}

      {/* 챕터 배지 — 3.5초만 떠 있다가 사라진다(본편 그림을 계속 가리지 않는다) */}
      {board.chapters.map((chapter, i) => {
        if (chapter.showTitleBadge === false) return null;
        if (chapter.role !== 'chapter') return null;
        const number = String(
          board.chapters
            .slice(0, i)
            .filter((c) => c.role === 'chapter').length + 1,
        ).padStart(2, '0');
        return (
          <Sequence
            key={`badge-${chapter.id}`}
            from={chapter.startFrame}
            durationInFrames={Math.min(105, chapter.durationInFrames)}
            name={`badge-${chapter.id}`}
          >
            <ChapterBadge number={number} title={chapter.title} frames={Math.min(105, chapter.durationInFrames)} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
