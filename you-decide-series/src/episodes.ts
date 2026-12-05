import ep01 from '../episodes/ep01/episode.json';
import t01 from './generated/ep01/timing.json';
import ep02a from '../episodes/ep02a/episode.json';
import t02a from './generated/ep02a/timing.json';
import ep02b from '../episodes/ep02b/episode.json';
import t02b from './generated/ep02b/timing.json';

/** Every episode: its episode.json and the timing build_voice.py generated for it. */
export const EPISODES = {
  ep01: {ep: ep01, timing: t01},
  ep02a: {ep: ep02a, timing: t02a},
  ep02b: {ep: ep02b, timing: t02b},
} as const;
export type EpisodeId = keyof typeof EPISODES;
