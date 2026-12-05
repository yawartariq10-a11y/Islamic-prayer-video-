import React from 'react';
import {Composition, Still} from 'remotion';
import {Episode} from './Episode';
import {Cover} from './Cover';
import {FontCompare} from './FontCompare';
import {Thumbnail} from './Thumbnail';
import {FontGate} from './Fonts';
import {ep, timing} from './lib';

const EpisodeWithFonts: React.FC = () => (
  <FontGate>
    <Episode />
  </FontGate>
);
const CoverWithFonts: React.FC = () => (
  <FontGate>
    <Cover />
  </FontGate>
);

export const Root: React.FC = () => (
  <>
    <Composition id="Episode" component={EpisodeWithFonts} durationInFrames={timing.total_frames} fps={ep.format.fps} width={ep.format.width} height={ep.format.height} />
    <Still id="Cover" component={CoverWithFonts} width={ep.format.width} height={ep.format.height} />
    <Still id="Thumbnail" component={() => (<FontGate><Thumbnail /></FontGate>)} width={ep.format.width} height={ep.format.height} />
    <Still id="FontCompare" component={() => (<FontGate><FontCompare /></FontGate>)} width={ep.format.width} height={ep.format.height} />
  </>
);
