import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Playback} from './scenes/Playback';
import {CaptionText} from './components/Overlays';
import {CAPTION_STYLES} from './components/captionStyles';
import {shotById} from './lib';

/** Side-by-side caption font picker on a real frame (not part of the episode). */
export const FontCompare: React.FC = () => {
  const keys = Object.keys(CAPTION_STYLES);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Playback t={5.5} shot={shotById('s2_playback')} />
      <AbsoluteFill style={{background: 'rgba(0,0,0,0.15)'}} />
      {keys.map((k, i) => (
        <React.Fragment key={k}>
          <div style={{position: 'absolute', left: 60, top: 360 + i * 360 - 105, fontFamily: '"Inter"', fontWeight: 800, fontSize: 30, color: '#ffd27a'}}>
            {i + 1}. {CAPTION_STYLES[k].label}
          </div>
          <CaptionText text="and whatever you do, take the stairs." start={-1} t={0} y={360 + i * 360} styleKey={k} />
        </React.Fragment>
      ))}
    </AbsoluteFill>
  );
};
