import React from 'react';
import {C, ep, FONT_DISPLAY, ramp, rand, TimedShot, vibration} from '../lib';
import {Phone} from '../components/Phone';
import {CityBokeh, RainGlass} from '../components/Atmosphere';
import {PanelArt} from './Part2';

/** Stairwell door with a caged bulkhead light that flickers on. Drawn in its own 1080×950 panel. */
export const Stairwell: React.FC<{t: number; lightOn: number; doorOpen?: number}> = ({t, lightOn, doorOpen = 0}) => {
  // flicker pattern while the tube catches, then steady
  const f = lightOn <= 0 ? 0 : lightOn >= 1 ? 1 : rand(Math.floor(t * 30), 9) > 0.45 ? lightOn : 0.1;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: 'linear-gradient(180deg,#0d1130,#080a1c)'}}>
      {/* breeze-block wall texture */}
      {Array.from({length: 14}).map((_, r) => (
        <div key={r} style={{position: 'absolute', left: 0, right: 0, top: r * 70, height: 2, background: 'rgba(139,123,255,0.07)'}} />
      ))}
      {/* light cone */}
      <div style={{position: 'absolute', left: 30, top: 60, width: 560, height: 900, background: `radial-gradient(ellipse 50% 60% at 50% 0%, rgba(215,220,255,${0.42 * f}) 0%, rgba(160,150,255,${0.16 * f}) 45%, rgba(0,0,0,0) 80%)`}} />
      {/* behind the door: the dark stairwell going down */}
      {doorOpen > 0 ? (
        <div style={{position: 'absolute', left: 130, top: 230, width: 340, height: 720, overflow: 'hidden', background: 'linear-gradient(180deg,#141a3e,#05060f 70%)'}}>
          {Array.from({length: 9}).map((_, i) => (
            <div key={i} style={{position: 'absolute', left: 40 + i * 22, right: -20, top: 330 + i * 46, height: 4, background: `rgba(190,195,255,${0.22 - i * 0.02})`}} />
          ))}
          <div style={{position: 'absolute', left: 30, top: 120, width: 260, height: 300, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(200,205,255,0.22), rgba(0,0,0,0) 70%)'}} />
        </div>
      ) : null}
      {/* door */}
      <div style={{position: 'absolute', left: 130, top: 230, width: 340, height: 720, transformOrigin: 'left center', transform: doorOpen ? `perspective(1400px) rotateY(${-72 * doorOpen}deg)` : undefined, background: `linear-gradient(90deg, #2a3058, #3a4170 50%, #262b50)`, border: '6px solid #4c5482', borderBottom: 'none', boxShadow: `inset 0 0 60px rgba(0,0,0,0.5)`, filter: `brightness(${0.55 + 0.6 * f})`}}>
        {/* wired-glass vision panel */}
        <div style={{position: 'absolute', left: 120, top: 70, width: 90, height: 170, background: `rgba(200,205,255,${0.12 + 0.25 * f})`, border: '5px solid #20254a', backgroundImage: 'repeating-linear-gradient(45deg, rgba(20,24,50,0.6) 0 2px, transparent 2px 18px), repeating-linear-gradient(-45deg, rgba(20,24,50,0.6) 0 2px, transparent 2px 18px)'}} />
        {/* push bar */}
        <div style={{position: 'absolute', left: 30, right: 30, top: 380, height: 26, borderRadius: 13, background: 'linear-gradient(180deg,#9aa0c4,#5b6188)'}} />
      </div>
      {/* sign: STAIRS + stairs pictogram */}
      <div style={{position: 'absolute', left: 160, top: 130, width: 280, height: 70, borderRadius: 8, background: '#06081a', border: `2px solid rgba(230,234,255,${0.5 + 0.5 * f})`, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, color: '#eef0ff', fontFamily: '"Inter"', fontWeight: 800, fontSize: 32, letterSpacing: 5, opacity: 0.6 + 0.4 * f}}>
        <svg width="42" height="34" viewBox="0 0 42 34">
          <path d="M2 32 H12 V24 H20 V16 H28 V8 H40" fill="none" stroke="#eef0ff" strokeWidth="4" />
        </svg>
        STAIRS
      </div>
      {/* caged bulkhead light */}
      <div style={{position: 'absolute', left: 255, top: 40, width: 90, height: 60, borderRadius: '45px 45px 12px 12px', background: f > 0.5 ? '#f1f3ff' : '#2a2f52', boxShadow: f > 0.5 ? `0 0 60px 20px rgba(210,215,255,${0.6 * f})` : 'none', border: '4px solid #4c5482'}}>
        {[18, 40, 62].map((x) => (
          <div key={x} style={{position: 'absolute', left: x, top: 0, bottom: 0, width: 4, background: '#4c5482'}} />
        ))}
      </div>
      {/* floor */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 950, height: 200, background: '#05060f'}} />
    </div>
  );
};

/** Panel label: key letter + two-line choice. */
const PanelLabel: React.FC<{k: string; label: string; accent: string; filled?: boolean; on: number; top: number}> = ({k, label, accent, filled, on, top}) => {
  const words = label.split(' ');
  const first = words[0];
  const rest = words.slice(1).join(' ');
  return (
    <div style={{position: 'absolute', left: 530, top, width: 380, opacity: 0.55 + 0.45 * on, transform: `scale(${0.96 + 0.04 * on})`, transformOrigin: 'left center'}}>
      <div style={{width: 128, height: 128, borderRadius: 22, background: filled ? accent : 'rgba(6,9,28,0.6)', border: `5px solid ${accent}`, color: filled ? '#070b1f' : accent, fontFamily: FONT_DISPLAY, fontSize: 118, lineHeight: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', paddingTop: 10}}>{k}</div>
      <div style={{marginTop: 16, fontFamily: FONT_DISPLAY, fontSize: 104, lineHeight: 0.9, color: C.ink, textShadow: '0 4px 20px rgba(0,0,0,0.7)'}}>
        {first}
        <br />
        {rest}
      </div>
    </div>
  );
};

/**
 * Equal split: A (top) incoming call from "Me"; B (bottom) the stairwell light comes on.
 * Each panel brightens while the narrator names it; both are fully lit for "You decide…".
 */
export const Choice: React.FC<{t: number; shot: TimedShot; vibStarts: number[]}> = ({t, shot, vibStarts}) => {
  const abs = t + shot.start;
  const lines = shot.lines ?? [];
  const inLine = (i: number) => (lines[i] ? abs >= lines[i].start - 0.1 && abs < (lines[i + 1]?.start ?? Infinity) - 0.1 : false);
  const both = lines[2] ? abs >= lines[2].start - 0.1 : false;
  const aOn = both || inLine(0) || abs < (lines[0]?.start ?? 0) ? 1 : 0.35;
  const bOn = both || inLine(1) || abs < (lines[0]?.start ?? 0) ? 1 : 0.35;
  const vib = vibration(t, vibStarts);
  const jx = vib ? Math.sin(t * 157) * 3 : 0;
  const lightOn = ramp(t, 0.25, 0.9) >= 1 ? 1 : t > 0.25 ? 0.6 : 0;
  const push = ramp(t, 0, shot.duration);
  const [a, b] = ep.choices;
  return (
    <div style={{position: 'absolute', inset: 0, background: '#04050d'}}>
      {/* A: incoming call */}
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 950, overflow: 'hidden', filter: `brightness(${0.45 + 0.55 * aOn})`}}>
        {(a as {panel?: string}).panel && (a as {panel?: string}).panel !== 'incoming' ? (
          <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.05 * push})`}}>
            <PanelArt name={(a as {panel?: string}).panel!} t={t} />
          </div>
        ) : (
        <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.05 * push})`}}>
          <CityBokeh t={t} w={1080} h={950} blur={22} seed={8} />
          <RainGlass t={t} w={1080} h={950} seed={9} density={0.6} blur={1} />
          <div style={{position: 'absolute', inset: 0, background: 'rgba(4,5,16,0.45)'}} />
          <div style={{position: 'absolute', left: -60, top: 60, width: 640, height: 900, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(139,123,255,${0.35 + 0.15 * Math.sin(t * 5)}) 0%, rgba(139,123,255,0) 65%)`}} />
          <div style={{position: 'absolute', left: 80 + jx, top: 205, transform: 'scale(0.88) rotate(-4deg)', transformOrigin: '0 0'}}>
            <Phone mode="incoming" t={t} style={{position: 'relative'}} />
          </div>
        </div>
        )}
        <PanelLabel k={a.key} label={a.label} accent={C.violet} filled on={aOn} top={330} />
      </div>
      {/* seam */}
      <div style={{position: 'absolute', left: 0, right: 0, top: 950, height: 20, background: '#04050d', boxShadow: '0 0 30px rgba(139,123,255,0.35)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 959, height: 2, background: 'rgba(139,123,255,0.6)'}} />
      {/* B: stairwell */}
      <div style={{position: 'absolute', left: 0, top: 970, width: 1080, height: 950, overflow: 'hidden', filter: `brightness(${0.45 + 0.55 * bOn})`}}>
        {(b as {panel?: string}).panel && (b as {panel?: string}).panel !== 'stairwell' ? (
          <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.05 * push})`, transformOrigin: '300px 300px'}}>
            <PanelArt name={(b as {panel?: string}).panel!} t={t} />
          </div>
        ) : (
        <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.05 * push})`, transformOrigin: '300px 300px'}}>
          <Stairwell t={t} lightOn={lightOn} />
        </div>
        )}
        <PanelLabel k={b.key} label={b.label} accent="#cfd6ff" on={bOn} top={190} />
      </div>
    </div>
  );
};
