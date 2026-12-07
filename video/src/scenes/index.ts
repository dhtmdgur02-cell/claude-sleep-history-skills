import type {SceneType} from '../types';
import type {SceneProps} from './props';
import {NarrationScene} from './Narration';
import {ChapterTitleScene} from './ChapterTitle';
import {HistoryTimelineScene} from './HistoryTimeline';
import {FigurePortraitScene} from './FigurePortrait';
import {ClassicQuoteScene} from './ClassicQuote';
import {MapSummaryScene} from './MapSummary';
import {KeyFactsScene} from './KeyFacts';
import {ClosingReflectionScene} from './ClosingReflection';
import {EvidenceCardScene} from './EvidenceCard';
import {TimelineInsetScene} from './TimelineInset';
import {MapInsetScene} from './MapInset';
import type React from 'react';

export const SCENES: Record<SceneType, React.FC<SceneProps>> = {
  narration: NarrationScene,
  chapter_title: ChapterTitleScene,
  history_timeline: HistoryTimelineScene,
  figure_portrait: FigurePortraitScene,
  classic_quote: ClassicQuoteScene,
  map_summary: MapSummaryScene,
  key_facts: KeyFactsScene,
  closing_reflection: ClosingReflectionScene,
  evidence_card: EvidenceCardScene,
  timeline_inset: TimelineInsetScene,
  map_inset: MapInsetScene,
};
