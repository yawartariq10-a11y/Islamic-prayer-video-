import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {FPS, ramp, sfxTimes, shotDef, timing} from './lib';
import {Desk} from './scenes/Desk';
import {Playback} from './scenes/Playback';
import {Lift} from './scenes/Lift';
import {Leaving} from './scenes/Leaving';
import {Choice} from './scenes/Choice';
import {ABEndCard, Captions, Labels} from './components/Overlays';
import {Finish} from './components/Atmosphere';

const f = (s: number) => Math.round(s * FPS);

/** Renders one shot by its scene type. t is local seconds. */
const ShotView: React.FC<{index: number}> = ({index}) => {
  const frame = useCurrentFrame();
  const shot = timing.shots[index];
  const t = frame / FPS;
  const vib = sfxTimes('vibrate', shot.start, shot.start + shot.duration).map((s) => s - shot.start);
  switch (shot.scene) {
    case 'voicemail':
      return <Desk t={t} vibStarts={vib} push={ramp(t, 0, shot.duration)} />;
    case 'playback':
      return <Playback t={t} shot={shot} />;
    case 'leaving':
      return <Leaving t={t} shot={shot} />;
    case 'lift':
      return <Lift t={t} shot={shot} />;
    case 'choice':
      return <Choice t={t} shot={shot} vibStarts={vib} />;
    case 'endcard': {
      // background is shot 1's desk on a clock that reaches 0 on the last frame, so the loop is seamless
      const def = shotDef(shot.id);
      const loopOut = def.loop_out ?? 0.7;
      const td = t - shot.duration;
      const p = ramp(t, 0, 0.45);
      const out = ramp(t, shot.duration - loopOut, shot.duration - 0.1);
      return (
        <AbsoluteFill>
          <Desk t={td} vibStarts={vib.map((s) => s - shot.duration)} push={0} />
          <AbsoluteFill style={{background: 'rgba(4,6,20,0.9)', opacity: p * (1 - out)}} />
          <ABEndCard t={t} p={p} out={out} />
        </AbsoluteFill>
      );
    }
    default:
      return null;
  }
};

export const Episode: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const s2 = timing.shots.find((s) => s.scene === 'playback');
  const s3 = timing.shots.find((s) => s.scene === 'lift')!;
  const s4 = timing.shots.find((s) => s.scene === 'choice')!;
  const series = s2 ? ramp(t, s2.start + 0.3, s2.start + 0.8) * (1 - ramp(t, s2.start + 3.6, s2.start + 4.2)) : 0;

  // ambience: rain/room bed except in the hallway; a near-silence just before the lift reveal
  const silence = (time: number) => 1 - 0.85 * (ramp(time, s3.start, s3.start + 0.1) - ramp(time, s3.start + 0.75, s3.start + 1.0));
  // hallway bed from the moment the front door opens (bridge shot) until the A/B split
  const hallStart = sfxTimes('door_open')[0] ?? s3.start;
  const inHall = (time: number) => time >= hallStart && time < s4.start;
  const roomVol = (fr: number) => {
    const time = fr / FPS;
    return (inHall(time) ? 0.02 : time >= s4.start && time < s4.start + s4.duration ? 0.14 : 0.2) * silence(time);
  };
  const hallVol = (fr: number) => {
    const time = fr / FPS;
    return (inHall(time) ? 0.26 : time >= s4.start && time < s4.start + s4.duration ? 0.1 : 0) * silence(time);
  };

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
      <Audio src={staticFile('audio/amb_room.wav')} volume={roomVol} />
      <Audio src={staticFile('audio/amb_hall.wav')} volume={hallVol} />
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
