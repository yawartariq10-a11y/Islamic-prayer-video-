import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, ep, FONT_DISPLAY, FONT_UI} from './lib';
import {Desk} from './scenes/Desk';
import {Finish} from './components/Atmosphere';

/** PNG cover: the phone on the desk + "A VOICEMAIL FROM TOMORROW". Text sits inside the centre 3:4 crop TikTok uses in grids. */
export const Cover: React.FC = () => {
  const words = ep.cover_text.split(' ');
  const last = words.pop()!;
  return (
    <AbsoluteFill style={{background: '#04050d'}}>
      <Desk t={1.3} vibStarts={[]} push={0.4} phoneScale={1.08} phoneTop={990} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(4,6,20,0.92) 0%, rgba(4,6,20,0.75) 30%, rgba(4,6,20,0) 52%)'}} />
      <div style={{position: 'absolute', left: 70, top: 300, width: 940}}>
        <div style={{fontFamily: FONT_UI, fontWeight: 700, fontSize: 30, letterSpacing: 4, color: C.violet}}>
          {ep.series} · EP {String(ep.episode).padStart(2, '0')}
        </div>
        <div style={{fontFamily: FONT_DISPLAY, fontSize: 196, lineHeight: 0.88, color: C.ink, marginTop: 22, textShadow: '0 8px 40px rgba(0,0,0,0.8)'}}>
          {words.join(' ')}
          <br />
          <span style={{color: C.amber, textShadow: `0 0 40px rgba(255,178,56,0.35)`}}>{last}</span>
        </div>
      </div>
      <Finish t={0} vignette={0.6} />
    </AbsoluteFill>
  );
};
