import React from 'react';
import {Composition, Still} from 'remotion';
import {Episode} from './Episode';
import {Cover} from './Cover';
import {FontCompare} from './FontCompare';
import {Thumbnail} from './Thumbnail';
import {FontGate} from './Fonts';
import {FPS, H, setEpisode, W} from './lib';
import {EPISODES, EpisodeId} from './episodes';

type P = {id: EpisodeId};
// setEpisode runs in the body, before any child renders, so the whole tree reads this episode.
const EpisodeComp: React.FC<P> = ({id}) => {
  setEpisode(id);
  return (
    <FontGate>
      <Episode />
    </FontGate>
  );
};
const ThumbComp: React.FC<P> = ({id}) => {
  setEpisode(id);
  return (
    <FontGate>
      <Thumbnail />
    </FontGate>
  );
};
const CoverComp: React.FC<P> = ({id}) => {
  setEpisode(id);
  return (
    <FontGate>
      <Cover />
    </FontGate>
  );
};
const FontCompareComp: React.FC<P> = ({id}) => {
  setEpisode(id);
  return (
    <FontGate>
      <FontCompare />
    </FontGate>
  );
};

/** Compositions per episode: <id> (the video), <id>-thumbnail, <id>-cover. */
export const Root: React.FC = () => (
  <>
    {(Object.keys(EPISODES) as EpisodeId[]).map((id) => (
      <React.Fragment key={id}>
        <Composition id={id} component={EpisodeComp} defaultProps={{id}} durationInFrames={EPISODES[id].timing.total_frames} fps={FPS} width={W} height={H} />
        <Still id={`${id}-thumbnail`} component={ThumbComp} defaultProps={{id}} width={W} height={H} />
        <Still id={`${id}-cover`} component={CoverComp} defaultProps={{id}} width={W} height={H} />
      </React.Fragment>
    ))}
    <Still id="FontCompare" component={FontCompareComp} defaultProps={{id: 'ep01' as EpisodeId}} width={W} height={H} />
  </>
);
