import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, ep, FONT_DISPLAY, FONT_UI, shotById} from './lib';
import {Lift} from './scenes/Lift';
import {Phone} from './components/Phone';
import {Finish} from './components/Atmosphere';

/**
 * Eye-catching 9:16 thumbnail: series banner, PART badge, big hook, the 12:01 lift reveal behind,
 * and the phone with the voicemail from tomorrow in front. Key text stays inside the centre 3:4 crop.
 */
export const Thumbnail: React.FC = () => {
  const lift = shotById('s3_lift');
  const words = ep.cover_text.split(' ');
  const last = words.pop()!;
  return (
    <AbsoluteFill style={{background: '#04050d', overflow: 'hidden'}}>
      {/* the lift reveal, shifted right and down so the headline has room */}
      <div style={{position: 'absolute', inset: 0, transform: 'translate(190px, 560px) scale(1.0)', transformOrigin: '540px 960px'}}>
        <Lift t={lift.duration - 0.6} shot={lift} />
      </div>
      {/* amber halo around the 12:01 clock */}
      <div style={{position: 'absolute', left: 450, top: 1000, width: 560, height: 560, borderRadius: '50%', background: 'radial-gradient(circle, rgba(255,178,56,0.3), rgba(255,178,56,0) 65%)', mixBlendMode: 'screen'}} />
      {/* dark top for the text */}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(4,5,13,0.97) 0%, rgba(4,5,13,0.92) 48%, rgba(4,5,13,0.6) 55%, rgba(4,5,13,0.05) 62%, rgba(4,5,13,0) 70%, rgba(4,5,13,0.55) 100%)'}} />
      {/* phone in the foreground */}
      <div style={{position: 'absolute', left: 300, top: 1580, width: 900, height: 900, borderRadius: '50%', background: 'radial-gradient(circle, rgba(139,123,255,0.45), rgba(139,123,255,0) 62%)', transform: 'translate(-450px,-450px)'}} />
      <div style={{position: 'absolute', left: 30, top: 1150, transform: 'rotate(-11deg) scale(1.02)', transformOrigin: 'center'}}>
        <Phone mode="lock" t={1.2} style={{position: 'relative', boxShadow: '0 40px 90px rgba(0,0,0,0.75), 0 0 60px rgba(139,123,255,0.45), inset 0 0 0 2px rgba(255,255,255,0.1)'}} />
      </div>

      {/* text block */}
      <div style={{position: 'absolute', left: 64, top: 250, width: 960}}>
        <div style={{display: 'inline-block', fontFamily: FONT_UI, fontWeight: 900, fontSize: 34, letterSpacing: 3, color: '#0a0b1e', background: C.violet, padding: '12px 22px 11px', borderRadius: 12, boxShadow: '0 0 40px rgba(139,123,255,0.55)'}}>
          {ep.series}
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 26}}>
          <div style={{fontFamily: FONT_DISPLAY, fontSize: 104, lineHeight: 1, color: '#120a00', background: C.amber, padding: '14px 28px 4px', borderRadius: 16, boxShadow: '0 0 50px rgba(255,178,56,0.55)', letterSpacing: 2}}>
            PART {ep.episode}
          </div>
          <div style={{fontFamily: FONT_DISPLAY, fontSize: 84, lineHeight: 1, color: C.ink, border: `5px solid ${C.violet}`, padding: '12px 22px 4px', borderRadius: 16, letterSpacing: 2}}>
            A <span style={{color: C.violet}}>OR</span> B?
          </div>
        </div>
        <div style={{fontFamily: FONT_DISPLAY, fontSize: 222, lineHeight: 0.86, color: '#ffffff', marginTop: 34, letterSpacing: 1, textShadow: '0 10px 40px rgba(0,0,0,0.9)'}}>
          {words.join(' ')}
          <br />
          <span style={{color: C.amber, textShadow: '0 0 30px rgba(255,178,56,0.6), 0 0 80px rgba(255,178,56,0.35), 0 10px 40px rgba(0,0,0,0.9)'}}>{last}</span>
        </div>
      </div>
      <Finish t={0} vignette={0.55} />
    </AbsoluteFill>
  );
};
