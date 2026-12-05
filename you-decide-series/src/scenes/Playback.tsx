import React from 'react';
import {clamp01, ep, ramp, TimedShot} from '../lib';
import {Phone} from '../components/Phone';
import {Character, CityBokeh, RainGlass} from '../components/Atmosphere';

/**
 * Over-the-shoulder voicemail playback. Layers (back→front): city bokeh, rainy glass + window frame,
 * phone (transcript types itself in sync with the narration lines), the figure from behind.
 * t is local to the shot; shot carries the absolute line timings.
 */
export const Playback: React.FC<{t: number; shot: TimedShot}> = ({t, shot}) => {
  const abs = t + shot.start;
  const lines = shot.lines ?? [];
  const push = ramp(t, 0, shot.duration);
  const scale = 1 + 0.07 * push;
  // voicemail progress runs from the first line to the end of the last one
  const p0 = lines[0]?.start ?? shot.start;
  const p1 = lines[lines.length - 1]?.end ?? shot.start + shot.duration;
  const playback = clamp01((abs - p0) / (p1 - p0));
  // transcript line k types during narration line k+1 (line 0 is "It only says two things")
  const [tr1, tr2] = ep.phone.voicemail_transcript;
  let chars = 0;
  if (lines[1]) chars += Math.round(tr1.length * clamp01((abs - lines[1].start) / (lines[1].end - lines[1].start)));
  if (lines[2]) chars += Math.round((tr2.length + 1) * clamp01((abs - lines[2].start) / (lines[2].end - lines[2].start)));

  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale})`, transformOrigin: '620px 760px'}}>
        {/* window: far layer drifts more slowly than the near ones (parallax) */}
        <div style={{position: 'absolute', left: -60, top: -40, width: 1200, height: 1500, transform: `translateX(${-t * 5}px)`}}>
          <CityBokeh t={t} w={1200} h={1500} blur={18} />
        </div>
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1460, overflow: 'hidden'}}>
          <RainGlass t={t} w={1080} h={1460} seed={5} density={1.1} blur={0.6} />
        </div>
        {/* window frame */}
        <div style={{position: 'absolute', left: 0, top: 690, width: 1080, height: 34, background: 'linear-gradient(180deg,#0c0e1e,#04050c)', boxShadow: '0 -1px 0 rgba(139,123,255,0.35)'}} />
        <div style={{position: 'absolute', left: 300, top: 0, width: 30, height: 1460, background: 'linear-gradient(90deg,#04050c,#0c0e1e)', boxShadow: '1px 0 0 rgba(139,123,255,0.3)'}} />
        {/* sill + desk edge */}
        <div style={{position: 'absolute', left: 0, top: 1440, width: 1080, height: 480, background: 'linear-gradient(180deg,#151935 0%,#070915 40%)'}} />
        <div style={{position: 'absolute', left: 0, top: 1440, width: 1080, height: 4, background: 'rgba(139,123,255,0.35)'}} />
        {/* phone glow + phone */}
        <div style={{position: 'absolute', left: 300, top: 160, width: 760, height: 1200, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(139,123,255,0.28) 0%, rgba(139,123,255,0) 62%)'}} />
        <div style={{position: 'absolute', left: 445, top: 300, transform: `rotate(${3 - push * 1.5}deg) translateY(${-push * 10}px)`, transformOrigin: 'center'}}>
          <Phone mode="voicemail" t={t} playback={playback} transcriptChars={chars} style={{position: 'relative'}} />
        </div>
      </div>
      {/* foreground figure: closer to camera, so it moves more (parallax) and sits slightly soft */}
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.12 * push}) translateX(${-push * 18}px)`, transformOrigin: '150px 1500px'}}>
        <Character height={1660} blur={1.2} variant="hand" style={{left: -235, top: 320}} />
      </div>
      {/* screen light on the figure's hood edge */}
      <div style={{position: 'absolute', left: 240, top: 420, width: 420, height: 700, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(139,123,255,0.16), rgba(139,123,255,0) 65%)', mixBlendMode: 'screen'}} />
    </div>
  );
};
