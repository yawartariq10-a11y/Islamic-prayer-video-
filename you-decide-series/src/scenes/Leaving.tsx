import React from 'react';
import {clamp01, FONT_LED, ramp, sfxTimes, smooth, TimedShot} from '../lib';
import {Character} from '../components/Atmosphere';

/**
 * Bridge between the voicemail and the lift.
 * Part 1: behind the figure as they walk to the front door; it opens onto cold corridor light ("…and head out").
 * Part 2: close-up of the lift call panel; the button is pressed and lights, the floor counter ticks down.
 * Door and press moments come from the door_open / button sfx times, which are anchored to the narration.
 */
export const Leaving: React.FC<{t: number; shot: TimedShot}> = ({t, shot}) => {
  const lines = shot.lines ?? [];
  const local = (abs: number) => abs - shot.start;
  const doorT = local(sfxTimes('door_open', shot.start, shot.start + shot.duration)[0] ?? shot.start + 3);
  const pressT = local(sfxTimes('button', shot.start, shot.start + shot.duration)[0] ?? shot.start + 5.5);
  const cutT = lines[2] ? local(lines[2].start) - 0.12 : pressT - 1;
  return t < cutT ? <FrontDoor t={t} doorT={doorT} cutT={cutT} /> : <CallPanel t={t - cutT} pressT={pressT - cutT} dur={shot.duration - cutT} />;
};

const FrontDoor: React.FC<{t: number; doorT: number; cutT: number}> = ({t, doorT, cutT}) => {
  const walk = smooth(clamp01(t / (doorT + 0.2)));
  const open = ramp(t, doorT, doorT + 0.9);
  const bob = Math.sin(t * 8.5) * 7 * (1 - open * 0.7);
  const sway = Math.sin(t * 4.25) * 0.8;
  const charH = 1500 - 560 * walk;
  const charBottom = 2240 - 690 * walk;
  const push = t / cutT;
  const light = 0.15 + 0.85 * open;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#04050c'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.05 * push})`, transformOrigin: '540px 980px'}}>
        {/* room walls */}
        <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg,#080b1e 0%,#0b0f28 60%,#05060f 100%)'}} />
        {/* floorboards */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 1480, bottom: 0, background: 'linear-gradient(180deg,#0e1230,#05060f)'}}>
          {Array.from({length: 9}).map((_, i) => (
            <div key={i} style={{position: 'absolute', left: 540 + (i - 4) * 60, top: 0, width: 2, height: 600, background: 'rgba(139,123,255,0.07)', transform: `skewX(${(i - 4) * -14}deg)`, transformOrigin: 'top'}} />
          ))}
        </div>
        {/* corridor light behind the door (revealed as it opens) */}
        <div style={{position: 'absolute', left: 330, top: 470, width: 420, height: 1010, background: 'linear-gradient(180deg,#e9ebff 0%,#c9cdf5 55%,#8f95c8 100%)', overflow: 'hidden'}}>
          <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 380, background: 'linear-gradient(180deg,#7c82b8,#3e4478)'}} />
          <div style={{position: 'absolute', left: 150, top: 40, width: 120, height: 18, background: '#ffffff', boxShadow: '0 0 30px 10px rgba(255,255,255,0.8)'}} />
        </div>
        {/* light spilling into the room */}
        <div style={{position: 'absolute', left: 0, top: 1480, width: 1080, height: 440, clipPath: 'polygon(30% 0%, 70% 0%, 100% 100%, 0% 100%)', background: 'linear-gradient(180deg, rgba(210,215,255,0.45), rgba(210,215,255,0))', opacity: open}} />
        <div style={{position: 'absolute', left: 230, top: 400, width: 620, height: 1200, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(200,205,255,0.35), rgba(200,205,255,0) 65%)', opacity: open}} />
        {/* the door: swings open on its left hinge */}
        <div style={{position: 'absolute', left: 330, top: 470, width: 420, height: 1010, transformOrigin: 'left center', transform: `perspective(1600px) rotateY(${-78 * open}deg)`, background: 'linear-gradient(90deg,#141a3e,#1b2250 60%,#121738)', boxShadow: 'inset 0 0 0 3px rgba(139,123,255,0.18)'}}>
          {[60, 560].map((y) => (
            <div key={y} style={{position: 'absolute', left: 50, right: 50, top: y, height: y === 60 ? 400 : 380, border: '3px solid rgba(139,123,255,0.14)', borderRadius: 6}} />
          ))}
          <div style={{position: 'absolute', right: 40, top: 520, width: 60, height: 14, borderRadius: 7, background: '#8a90b8'}} />
          <div style={{position: 'absolute', left: 200, top: 300, width: 12, height: 12, borderRadius: 6, background: '#dfe3ff', boxShadow: '0 0 10px #dfe3ff', opacity: 1 - open}} />
        </div>
        {/* light leaking round the closed door */}
        <div style={{position: 'absolute', left: 330, top: 1474, width: 420, height: 8, background: '#e9ebff', boxShadow: '0 0 24px 6px rgba(220,224,255,0.7)', opacity: 1 - open}} />
        <div style={{position: 'absolute', left: 318, top: 462, width: 444, height: 1026, border: '6px solid #0a0d22', boxShadow: `0 0 ${20 + 40 * open}px rgba(200,205,255,${0.25 + 0.4 * open})`}} />
      </div>
      {/* the figure walks away from camera toward the door */}
      <div style={{position: 'absolute', left: 540 - (charH * 443) / 978 / 2, top: charBottom - charH + bob, transform: `rotate(${sway}deg)`, transformOrigin: 'bottom center'}}>
        <Character height={charH} light={0.14 + 0.08 * light} rim={`rgba(${190 + 40 * open},${190 + 40 * open},255,0.95)`} />
      </div>
    </div>
  );
};

const CallPanel: React.FC<{t: number; pressT: number; dur: number}> = ({t, pressT, dur}) => {
  const pressed = t >= pressT;
  const glow = ramp(t, pressT, pressT + 0.15);
  // the button dips as it is pressed
  const fk = ramp(t, pressT - 0.08, pressT) * (1 - ramp(t, pressT + 0.12, pressT + 0.3));
  const floor = Math.max(1, 9 - (t > pressT + 0.5 ? Math.floor((t - pressT - 0.5) / 0.45) + 1 : 0));
  const push = t / dur;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#070a1c'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1.02 + 0.08 * push})`, transformOrigin: '540px 1000px'}}>
        {/* corridor wall */}
        <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg,#121838 0%,#0b0f28 100%)'}} />
        <div style={{position: 'absolute', left: 0, top: -200, width: 1080, height: 900, background: 'radial-gradient(ellipse at 50% 0%, rgba(200,205,255,0.18), rgba(0,0,0,0) 70%)'}} />
        {/* lift door edge on the left */}
        <div style={{position: 'absolute', left: -40, top: 0, width: 220, height: 1920, background: 'linear-gradient(90deg,#4b5170,#8a90b0 70%,#59607f)'}} />
        <div style={{position: 'absolute', left: 180, top: 0, width: 36, height: 1920, background: '#2b3150'}} />
        {/* steel call panel */}
        <div style={{position: 'absolute', left: 360, top: 360, width: 380, height: 700, borderRadius: 18, background: 'linear-gradient(100deg,#596080 0%,#9298b8 40%,#6a7092 70%,#4f5576 100%)', boxShadow: '0 20px 60px rgba(0,0,0,0.55), inset 0 0 0 3px rgba(255,255,255,0.12)'}}>
          {/* floor indicator */}
          <div style={{position: 'absolute', left: 70, top: 70, width: 240, height: 150, borderRadius: 12, background: '#05060c', border: '3px solid #2a2e4a', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 24, fontFamily: FONT_LED, color: '#e9ecff', textShadow: '0 0 12px #c9ceff'}}>
            <span style={{fontSize: 56, opacity: pressed ? 1 : 0.25}}>▼</span>
            <span style={{fontSize: 104}}>{floor}</span>
          </div>
          {/* call button */}
          <div style={{position: 'absolute', left: 100, top: 340, width: 180, height: 180, borderRadius: 90, background: 'radial-gradient(circle at 40% 35%, #b9bed8, #6a7092)', boxShadow: 'inset 0 -6px 12px rgba(0,0,0,0.35), 0 6px 14px rgba(0,0,0,0.4)', transform: `scale(${1 - 0.04 * fk})`}}>
            <div style={{position: 'absolute', inset: 22, borderRadius: '50%', border: `6px solid rgba(225,228,255,${0.25 + 0.75 * glow})`, boxShadow: `0 0 ${50 * glow}px ${16 * glow}px rgba(190,180,255,${0.7 * glow}), inset 0 0 ${30 * glow}px rgba(200,190,255,${0.8 * glow})`}} />
            <svg width="180" height="180" viewBox="0 0 180 180" style={{position: 'absolute', inset: 0}}>
              <path d="M60 72 L120 72 L90 116 Z" fill={pressed ? '#f3f1ff' : '#2a2f52'} style={{filter: pressed ? 'drop-shadow(0 0 8px #d8d2ff)' : undefined}} />
            </svg>
          </div>
        </div>
        {/* button light on the wall */}
        <div style={{position: 'absolute', left: 250, top: 490, width: 600, height: 600, borderRadius: '50%', background: 'radial-gradient(circle, rgba(170,160,255,0.35), rgba(0,0,0,0) 65%)', opacity: glow}} />
      </div>
    </div>
  );
};
