import {EPISODES, EpisodeId} from './episodes';

export type Line = {display: string; tts: string; pause_after: number; voice?: 'narrator' | 'phone'};
export type Shot = {
  id: string;
  scene: string;
  beat: string;
  camera: string;
  lead_in?: number;
  tail?: number;
  duration?: number;
  loop_out?: number;
  caption_y?: number;
  lines: Line[];
};
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Episode = typeof EPISODES.ep01.ep & {shots: Shot[]; code?: string; part_label?: string; thumbnail?: {shot: string; t: number}; [k: string]: any};
export type TimedShot = {
  id: string;
  scene: string;
  start: number;
  duration: number;
  vo_file?: string;
  vo_start?: number;
  vo_duration?: number;
  lines?: {start: number; end: number}[];
};
export type Caption = {start: number; end: number; text: string; shot: string; voice?: string};
export type Sfx = {id: string; file: string; start: number; volume: number};
export type Timing = {
  fps: number;
  total: number;
  total_frames: number;
  shots: TimedShot[];
  captions: Caption[];
  sfx: Sfx[];
};

/*
 * The episode being rendered. These are live bindings: each composition calls setEpisode(id)
 * before its children render, and every module that imports ep / timing / C sees that episode.
 */
export let epId: EpisodeId = 'ep01';
export let ep = EPISODES.ep01.ep as unknown as Episode;
export let timing = EPISODES.ep01.timing as unknown as Timing;
export let C = ep.palette;
export const setEpisode = (id: EpisodeId) => {
  epId = id;
  ep = EPISODES[id].ep as unknown as Episode;
  timing = EPISODES[id].timing as unknown as Timing;
  C = ep.palette;
};
export const FPS = 30;
export const W = 1080;
export const H = 1920;

export const shotById = (id: string) => timing.shots.find((s) => s.id === id)!;
export const shotDef = (id: string) => ep.shots.find((s) => s.id === id)!;

/** Deterministic pseudo-random in [0,1) for index i and seed. */
export const rand = (i: number, seed = 1) => {
  const x = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => {
  const t = clamp01(x);
  return t * t * (3 - 2 * t);
};
/** 0→1 ramp between a and b (seconds), eased. */
export const ramp = (t: number, a: number, b: number) => smooth((t - a) / (b - a));

/** Vibration amplitude (0..1) for the two-pulse buzz in vibrate.wav, given sfx start times. */
export const vibration = (t: number, starts: number[]) => {
  for (const s of starts) {
    const d = t - s;
    if ((d >= 0 && d < 0.42) || (d >= 0.59 && d < 1.01)) return 1;
  }
  return 0;
};

/** Absolute start times (seconds) of a given sfx inside [from, to). */
export const sfxTimes = (id: string, from = 0, to = Infinity) =>
  timing.sfx.filter((s) => s.id === id && s.start >= from - 1e-6 && s.start < to).map((s) => s.start);

export const FONT_UI = '"Inter", system-ui, sans-serif';
export const FONT_DISPLAY = '"Bebas Neue", "Inter", sans-serif';
export const FONT_LED = '"Share Tech Mono", monospace';
