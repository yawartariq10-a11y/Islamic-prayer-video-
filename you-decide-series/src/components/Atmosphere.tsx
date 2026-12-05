import React from 'react';
import {Img, staticFile} from 'remotion';
import {C, rand} from '../lib';

/** Out-of-focus city at night behind the window: violet / navy / cold white bokeh. */
export const CityBokeh: React.FC<{t: number; w: number; h: number; offsetX?: number; seed?: number; blur?: number}> = ({t, w, h, offsetX = 0, seed = 3, blur = 16}) => {
  const n = 70;
  const colors = ['rgba(139,123,255,0.85)', 'rgba(90,110,230,0.8)', 'rgba(220,226,255,0.75)', 'rgba(70,60,170,0.8)', 'rgba(120,170,255,0.6)'];
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: `linear-gradient(180deg, #050816 0%, #0b1033 55%, #1a1450 100%)`}}>
      {/* building masses */}
      {Array.from({length: 9}).map((_, i) => {
        const bw = 120 + rand(i, seed + 9) * 220;
        const bh = h * (0.25 + rand(i, seed + 4) * 0.4);
        return <div key={'b' + i} style={{position: 'absolute', left: (i / 9) * w - 60 + offsetX * 0.5, bottom: 0, width: bw, height: bh, background: 'rgba(5,6,20,0.8)', filter: `blur(${blur * 0.6}px)`}} />;
      })}
      {Array.from({length: n}).map((_, i) => {
        const size = 18 + rand(i, seed) * 70;
        const x = rand(i, seed + 1) * (w + 200) - 100 + offsetX;
        const y = h * 0.35 + rand(i, seed + 2) * h * 0.65;
        const flick = 0.75 + 0.25 * Math.sin(t * (0.6 + rand(i, seed + 5) * 2) + i);
        return (
          <div key={i} style={{position: 'absolute', left: x, top: y, width: size, height: size, borderRadius: '50%', background: colors[i % colors.length], opacity: (0.25 + rand(i, seed + 3) * 0.6) * flick, filter: `blur(${blur * (0.5 + rand(i, seed + 6))}px)`}} />
        );
      })}
    </div>
  );
};

/**
 * Rain on glass: static beads plus drops that slide and leave short trails.
 * mode 'glass' draws lit beads; 'shadow' draws the soft dark/bright caustic pattern the glass throws onto a surface.
 */
export const RainGlass: React.FC<{t: number; w: number; h: number; seed?: number; density?: number; mode?: 'glass' | 'shadow'; blur?: number}> = ({t, w, h, seed = 11, density = 1, mode = 'glass', blur = 0}) => {
  const beads = Math.round(170 * density);
  const sliders = Math.round(22 * density);
  const items: React.ReactNode[] = [];
  for (let i = 0; i < beads; i++) {
    const r = 2 + rand(i, seed) ** 2 * 9;
    const x = rand(i, seed + 1) * w;
    const y = rand(i, seed + 2) * h;
    items.push(<Bead key={'s' + i} x={x} y={y} r={r} mode={mode} />);
  }
  for (let i = 0; i < sliders; i++) {
    const r = 5 + rand(i, seed + 20) * 7;
    const speed = 60 + rand(i, seed + 21) * 220; // px/s
    const x0 = rand(i, seed + 22) * w;
    const period = (h + 300) / speed;
    // drops hold still, then slide: stepped motion feels like real glass
    const local = (t + rand(i, seed + 23) * period) % period;
    const y = -150 + local * speed;
    const wob = Math.sin(y * 0.03 + i) * 4;
    const trail = Math.min(260, 40 + local * speed * 0.6);
    items.push(
      <React.Fragment key={'d' + i}>
        <div style={{position: 'absolute', left: x0 + wob - r * 0.25, top: y - trail, width: r * 0.5, height: trail, borderRadius: r, background: mode === 'glass' ? 'linear-gradient(180deg, rgba(200,205,255,0) 0%, rgba(200,205,255,0.18) 100%)' : 'linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.35) 100%)'}} />
        <Bead x={x0 + wob} y={y} r={r} mode={mode} />
      </React.Fragment>
    );
  }
  return <div style={{position: 'absolute', inset: 0, overflow: 'hidden', filter: blur ? `blur(${blur}px)` : undefined}}>{items}</div>;
};

const Bead: React.FC<{x: number; y: number; r: number; mode: 'glass' | 'shadow'}> = ({x, y, r, mode}) =>
  mode === 'glass' ? (
    <div style={{position: 'absolute', left: x - r, top: y - r, width: r * 2, height: r * 2.2, borderRadius: '50% 50% 50% 50% / 45% 45% 55% 55%', background: `radial-gradient(circle at 60% 70%, rgba(235,238,255,0.55) 0%, rgba(139,123,255,0.18) 35%, rgba(10,12,40,0.35) 70%, rgba(10,12,40,0) 100%)`, boxShadow: 'inset 0 -1px 1px rgba(255,255,255,0.35)'}} />
  ) : (
    <div style={{position: 'absolute', left: x - r * 1.4, top: y - r * 1.4, width: r * 2.8, height: r * 3, borderRadius: '50%', background: 'radial-gradient(circle at 50% 60%, rgba(255,255,255,0.35) 0%, rgba(0,0,0,0.45) 45%, rgba(0,0,0,0) 72%)'}} />
  );

/** The protagonist, from behind, graded to a rim-lit silhouette. Height in px; image is 443 × 978. */
export const Character: React.FC<{height: number; style?: React.CSSProperties; blur?: number; rim?: string; light?: number; variant?: 'phone' | 'hand'}> = ({height, style, blur = 0, rim = 'rgba(150,135,255,0.95)', light = 0.26, variant = 'phone'}) => {
  const width = (height * 443) / 978;
  return (
    <div style={{position: 'absolute', width, height, ...style}}>
      <Img
        src={staticFile(variant === 'hand' ? 'img/character_back_hand.png' : 'img/character_back.png')}
        style={{width: '100%', height: '100%', filter: `brightness(${light}) saturate(0.45) contrast(1.15) drop-shadow(0 0 1.5px ${rim}) drop-shadow(0 0 10px rgba(110,95,255,0.45))${blur ? ` blur(${blur}px)` : ''}`}}
      />
    </div>
  );
};

/** Film finish: vignette + fine animated grain. */
export const Finish: React.FC<{t: number; vignette?: number}> = ({t, vignette = 0.75}) => (
  <>
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none', background: `radial-gradient(ellipse 75% 60% at 50% 45%, rgba(0,0,0,0) 40%, rgba(2,3,12,${vignette}) 100%)`}} />
    <svg style={{position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0.09, mixBlendMode: 'overlay', pointerEvents: 'none'}}>
      <filter id="grain">
        <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={Math.floor(t * 24) % 50} />
        <feColorMatrix type="saturate" values="0" />
      </filter>
      <rect width="100%" height="100%" filter="url(#grain)" />
    </svg>
  </>
);

export const palette = C;
