import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {ep, FPS, ramp, sfxTimes, shotDef, timing, TimedShot} from './lib';
import {Desk} from './scenes/Desk';
import {Playback} from './scenes/Playback';
import {Lift} from './scenes/Lift';
import {Leaving} from './scenes/Leaving';
import {Choice} from './scenes/Choice';
import {CallScene, CourierHall, Descent, LandingCourier, ParcelScene, RobotDark, RobotLift, StairDoor} from './scenes/Part2';
import {ABEndCard, Captions, Labels} from './components/Overlays';
import {Finish} from './components/Atmosphere';

const f = (s: number) => Math.round(s * FPS);

/** Draws a shot's scene at local time t (t may be negative: the end card plays shot 1 just before it starts). */
export const Scene: React.FC<{shot: TimedShot; t: number; vib: number[]}> = ({shot, t, vib}) => {
  switch (shot.scene) {
    case 'voicemail':
      return <Desk t={t} vibStarts={vib} push={t >= 0 ? ramp(t, 0, shot.duration) : 0} />;
    case 'playback':
      return <Playback t={t} shot={shot} />;
    case 'leaving':
      return <Leaving t={t} shot={shot} />;
    case 'lift':
      return <Lift t={t} shot={shot} />;
    case 'choice':
      return <Choice t={t} shot={shot} vibStarts={vib} />;
    case 'call':
      return <CallScene t={t} shot={shot} vibStarts={vib} />;
    case 'courier_hall':
      return <CourierHall t={t} shot={shot} />;
    case 'parcel':
      return <ParcelScene t={t} shot={shot} />;
    case 'robot_lift':
      return <RobotLift t={t} shot={shot} />;
    case 'stairdoor':
      return <StairDoor t={t} shot={shot} />;
    case 'descent':
      return <Descent t={t} shot={shot} />;
    case 'landing_courier':
      return <LandingCourier t={t} shot={shot} />;
    case 'robot_dark':
      return <RobotDark t={t} shot={shot} />;
    default:
      return null;
  }
};

/** Renders one shot. The end card's background is shot 1 on a clock that reaches 0 on the last frame, so the loop is seamless. */
const ShotView: React.FC<{index: number}> = ({index}) => {
  const frame = useCurrentFrame();
  const shot = timing.shots[index];
  const t = frame / FPS;
  const vib = sfxTimes('vibrate', shot.start, shot.start + shot.duration).map((s) => s - shot.start);
  if (shot.scene !== 'endcard') return <Scene shot={shot} t={t} vib={vib} />;
  const def = shotDef(shot.id);
  const loopOut = def.loop_out ?? 0.7;
  const td = t - shot.duration;
  const p = ramp(t, 0, 0.45);
  const out = ramp(t, shot.duration - loopOut, shot.duration - 0.1);
  return (
    <AbsoluteFill>
      <Scene shot={timing.shots[0]} t={td} vib={vib.map((s) => s - shot.duration)} />
      <AbsoluteFill style={{background: 'rgba(4,6,20,0.9)', opacity: p * (1 - out)}} />
      <ABEndCard t={t} p={p} out={out} />
    </AbsoluteFill>
  );
};

export const Episode: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  // series tag: episode.json series_tag {shot, from, to}, else during the playback shot (Part 1)
  const tag = ep.series_tag as {shot: string; from: number; to: number} | undefined;
  const tagShot = tag ? timing.shots.find((s) => s.id === tag.shot) : timing.shots.find((s) => s.scene === 'playback');
  const [tf, tt] = tag ? [tag.from, tag.to] : [0.3, 3.6];
  const series = tagShot ? ramp(t, tagShot.start + tf, tagShot.start + tf + 0.5) * (1 - ramp(t, tagShot.start + tt, tagShot.start + tt + 0.6)) : 0;

  const amb = ep.ambience as {room: number; hall: number} | undefined;
  let roomVol: (fr: number) => number;
  let hallVol: (fr: number) => number;
  if (amb) {
    // Part 2: the corridor/stairwell bed throughout, a little room tone under it
    roomVol = () => amb.room;
    hallVol = () => amb.hall;
  } else {
    // Part 1: rain/room bed except in the hallway; a near-silence just before the lift reveal
    const s3 = timing.shots.find((s) => s.scene === 'lift')!;
    const s4 = timing.shots.find((s) => s.scene === 'choice')!;
    const silence = (time: number) => 1 - 0.85 * (ramp(time, s3.start, s3.start + 0.1) - ramp(time, s3.start + 0.75, s3.start + 1.0));
    // hallway bed from the moment the front door opens (bridge shot) until the A/B split
    const hallStart = sfxTimes('door_open')[0] ?? s3.start;
    const inHall = (time: number) => time >= hallStart && time < s4.start;
    const inChoice = (time: number) => time >= s4.start && time < s4.start + s4.duration;
    roomVol = (fr) => (inHall(fr / FPS) ? 0.02 : inChoice(fr / FPS) ? 0.14 : 0.2) * silence(fr / FPS);
    hallVol = (fr) => (inHall(fr / FPS) ? 0.26 : inChoice(fr / FPS) ? 0.1 : 0) * silence(fr / FPS);
  }

  return (
    <AbsoluteFill style={{background: '#04050d'}}>
      {timing.shots.map((s, i) => (
        <Sequence key={s.id} from={f(s.start)} durationInFrames={f(s.start + s.duration) - f(s.start)} name={s.id}>
          <ShotView index={i} />
        </Sequence>
      ))}
      <Captions t={t} />
      <Labels t={t} showSeries={series} />
      <Finish t={t} />

      {/* audio: beds, narration (voice upfront), effects */}
      <Audio src={staticFile('audio/sfx/amb_room.wav')} volume={roomVol} />
      <Audio src={staticFile('audio/sfx/amb_hall.wav')} volume={hallVol} />
      {timing.shots
        .filter((s) => s.vo_file)
        .map((s) => (
          <Sequence key={'vo' + s.id} from={f(s.vo_start!)} name={'vo ' + s.id}>
            <Audio src={staticFile(s.vo_file!)} volume={1} />
          </Sequence>
        ))}
      {timing.sfx.map((x, i) => (
        <Sequence key={'fx' + i} from={f(x.start)} name={'sfx ' + x.id}>
          <Audio src={staticFile(x.file)} volume={x.volume} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
