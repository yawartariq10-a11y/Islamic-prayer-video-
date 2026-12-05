import React from 'react';
import {C, rand, vibration} from '../lib';
import {Phone, PHONE_H, PHONE_W} from '../components/Phone';
import {RainGlass} from '../components/Atmosphere';

/**
 * Top-down bedroom desk at 11:59: phone face-up, cold window light with rain shadows crawling over the desk.
 * Shot 1, the end-card background, and the loop frame all use this scene.
 * t: scene clock (s). vibStarts: buzz start times on the same clock. push: 0..1 camera push-in.
 */
export const Desk: React.FC<{t: number; vibStarts: number[]; push?: number; phoneScale?: number; phoneTop?: number}> = ({t, vibStarts, push = 0, phoneScale = 1, phoneTop = 290}) => {
  const vib = vibration(t, vibStarts);
  const jx = vib ? Math.sin(t * 157) * 3.2 + (rand(Math.floor(t * 60), 4) - 0.5) * 2.5 : 0;
  const jy = vib ? Math.cos(t * 131) * 2.6 : 0;
  const jr = vib ? Math.sin(t * 97) * 0.35 : 0;
  const cx = 470;
  const cy = phoneTop + (PHONE_H * phoneScale) / 2;
  const scale = 1 + 0.1 * push;
  const glow = 0.85 + (vib ? 0.15 : 0);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#080a18'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${scale})`, transformOrigin: `${cx}px ${cy}px`}}>
        {/* desk: navy-stained walnut grain */}
        <svg width="1080" height="1920" style={{position: 'absolute', inset: 0}}>
          <defs>
            <filter id="wood" x="0" y="0" width="100%" height="100%">
              <feTurbulence type="fractalNoise" baseFrequency="0.0022 0.055" numOctaves="3" seed="4" />
              <feColorMatrix type="matrix" values="0.16 0 0 0 0.035   0.13 0 0 0 0.04   0.22 0 0 0 0.085   0 0 0 0 1" />
            </filter>
          </defs>
          <rect x="-200" y="-200" width="1480" height="2320" filter="url(#wood)" transform="rotate(-8 540 960)" />
        </svg>
        {/* window light pool with rain shadows */}
        <div style={{position: 'absolute', inset: 0, clipPath: 'polygon(0% 0%, 78% 0%, 100% 24%, 100% 72%, 0% 46%)'}}>
          <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(160deg, rgba(150,140,255,0.30) 0%, rgba(110,100,240,0.16) 60%, rgba(90,80,220,0.05) 100%)'}} />
          <div style={{position: 'absolute', inset: 0, opacity: 0.85}}>
            <RainGlass t={t * 0.8} w={1080} h={1920} seed={21} density={0.9} mode="shadow" blur={5} />
          </div>
          {/* window mullion shadows */}
          <div style={{position: 'absolute', left: -200, top: 520, width: 1600, height: 46, background: 'rgba(3,4,14,0.55)', transform: 'rotate(14deg)', filter: 'blur(6px)'}} />
          <div style={{position: 'absolute', left: 560, top: -300, width: 40, height: 1900, background: 'rgba(3,4,14,0.5)', transform: 'rotate(-28deg)', filter: 'blur(6px)'}} />
        </div>
        {/* props in shadow: notebook + pen */}
        <div style={{position: 'absolute', left: -120, top: 1300, width: 520, height: 680, borderRadius: 14, background: 'linear-gradient(140deg,#151a3a,#0b0e22)', transform: 'rotate(11deg)', boxShadow: '0 20px 50px rgba(0,0,0,0.6)'}}>
          <div style={{position: 'absolute', left: 40, top: 0, bottom: 0, width: 10, background: 'rgba(139,123,255,0.25)'}} />
        </div>
        <div style={{position: 'absolute', left: 760, top: 1250, width: 300, height: 16, borderRadius: 8, background: 'linear-gradient(90deg,#1d2140,#3a3f6b)', transform: 'rotate(-32deg)', boxShadow: '0 8px 16px rgba(0,0,0,0.6)'}} />
        {/* phone screen light spilling on the desk (the practical) */}
        <div style={{position: 'absolute', left: cx - 520, top: cy - 640, width: 1040, height: 1280, borderRadius: '50%', background: `radial-gradient(ellipse at center, rgba(150,140,255,${0.32 * glow}) 0%, rgba(110,100,240,${0.12 * glow}) 35%, rgba(0,0,0,0) 65%)`}} />
        {/* phone */}
        <div style={{position: 'absolute', left: cx - (PHONE_W * phoneScale) / 2 + jx, top: phoneTop + jy, width: PHONE_W * phoneScale, height: PHONE_H * phoneScale, transform: `rotate(${-6 + jr}deg)`}}>
          <div style={{position: 'absolute', left: 0, top: 0, transform: `scale(${phoneScale})`, transformOrigin: '0 0'}}>
            <Phone mode="lock" t={t} />
          </div>
        </div>
        {/* buzz ripples on the desk while vibrating */}
        {vib ? (
          <div style={{position: 'absolute', left: cx - 260, top: cy - 470, width: 520, height: 940, borderRadius: 80, border: `2px solid rgba(139,123,255,${0.18 + 0.12 * Math.sin(t * 40)})`, transform: 'rotate(-6deg)', filter: 'blur(2px)'}} />
        ) : null}
      </div>
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(ellipse 60% 45% at 45% 40%, rgba(0,0,0,0) 30%, rgba(4,5,16,0.65) 100%)`}} />
      <div style={{position: 'absolute', inset: 0, background: C.navy, opacity: 0.08, mixBlendMode: 'multiply'}} />
    </div>
  );
};
