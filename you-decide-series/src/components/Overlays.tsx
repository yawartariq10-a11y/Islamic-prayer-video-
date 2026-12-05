import React from 'react';
import {C, ep, FONT_DISPLAY, FONT_UI, ramp, timing} from '../lib';

// Dark outline built from layered shadows (crisp at any size, no box behind the text).
const OUTLINE = [
  ...Array.from({length: 16}, (_, i) => {
    const a = (i / 16) * Math.PI * 2;
    return `${(Math.cos(a) * 5).toFixed(1)}px ${(Math.sin(a) * 5).toFixed(1)}px 0 #05060f`;
  }),
  '0 6px 18px rgba(0,0,0,0.85)',
  '0 0 34px rgba(0,0,0,0.55)',
].join(', ');

/** Burned-in captions from src/generated/timing.json (real audio timing). No background box. */
export const Captions: React.FC<{t: number}> = ({t}) => {
  const cap = timing.captions.find((c) => t >= c.start && t < c.end);
  if (!cap) return null;
  const cfg = ep.captions;
  const shot = ep.shots.find((s) => s.id === cap.shot);
  const y = shot?.caption_y ?? cfg.y;
  const words = cap.text.split(' ');
  return (
    <div style={{position: 'absolute', left: cfg.center_x - cfg.max_width / 2, width: cfg.max_width, top: y, transform: 'translateY(-50%)', display: 'flex', justifyContent: 'center'}}>
      <div style={{fontFamily: FONT_UI, fontWeight: 900, fontSize: cfg.font_size, lineHeight: 1.08, color: '#fff', textAlign: 'center', letterSpacing: -1, textShadow: OUTLINE, textWrap: 'balance'} as React.CSSProperties}>
        {words.map((w, i) => {
          // quick staggered pop per word as the caption lands
          const k = ramp(t, cap.start + i * 0.03, cap.start + i * 0.03 + 0.1);
          const amber = /tomorrow/i.test(w);
          return (
            <span key={i} style={{display: 'inline-block', opacity: k, transform: `translateY(${(1 - k) * 14}px) scale(${0.85 + 0.15 * k})`, color: amber ? C.amber : '#fff', marginRight: i < words.length - 1 ? '0.26em' : 0}}>
              {w}
            </span>
          );
        })}
      </div>
    </div>
  );
};

/** Small series tag, top-left under TikTok's top bar (shown briefly in shot 2). */
export const Labels: React.FC<{t: number; showSeries?: number}> = ({showSeries = 0}) =>
  showSeries > 0 ? (
    <div style={{position: 'absolute', left: 56, top: 200, fontFamily: FONT_UI, opacity: showSeries, fontSize: 20, fontWeight: 700, letterSpacing: 2.2, color: C.violet}}>
      {ep.series} <span style={{color: 'rgba(238,240,255,0.7)'}}>· EP {String(ep.episode).padStart(2, '0')}</span>
    </div>
  ) : null;

/** One choice card: big key letter + label. */
export const ChoiceCard: React.FC<{k: string; label: string; accent: string; filled?: boolean; scale?: number; style?: React.CSSProperties}> = ({k, label, accent, filled, scale = 1, style}) => (
  <div style={{display: 'flex', alignItems: 'center', gap: 30 * scale, padding: `${22 * scale}px ${34 * scale}px ${22 * scale}px ${22 * scale}px`, borderRadius: 28 * scale, background: 'rgba(6,9,28,0.78)', border: `3px solid ${accent}`, boxShadow: `0 0 40px rgba(139,123,255,0.25)`, ...style}}>
    <div style={{width: 130 * scale, height: 130 * scale, borderRadius: 22 * scale, background: filled ? accent : 'transparent', border: `4px solid ${accent}`, color: filled ? '#070b1f' : accent, fontFamily: FONT_DISPLAY, fontSize: 120 * scale, lineHeight: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', paddingTop: 10 * scale}}>{k}</div>
    <div style={{fontFamily: FONT_DISPLAY, fontSize: 92 * scale, lineHeight: 0.95, color: C.ink, letterSpacing: 1.5}}>{label}</div>
  </div>
);

/** Split A/B end card with the call to action. p: 0..1 entrance progress; out: 0..1 exit. */
export const ABEndCard: React.FC<{t: number; p: number; out: number}> = ({p, out}) => {
  const [a, b] = ep.choices;
  const vis = p * (1 - out);
  return (
    <div style={{position: 'absolute', inset: 0, opacity: vis}}>
      <div style={{position: 'absolute', left: 64, top: 330, fontFamily: FONT_UI, fontWeight: 700, fontSize: 26, letterSpacing: 3, color: 'rgba(238,240,255,0.75)'}}>
        EP {String(ep.episode).padStart(2, '0')} · {ep.title}
      </div>
      <div style={{position: 'absolute', left: 64, top: 380, fontFamily: FONT_DISPLAY, fontSize: 120, lineHeight: 0.92, color: C.ink, letterSpacing: 1}}>
        WHAT DO
        <br />
        YOU DO?
      </div>
      <ChoiceCard k={a.key} label={a.label} accent={C.violet} filled style={{position: 'absolute', left: 64, top: 640, width: 800, transform: `translateX(${(1 - p) * -80}px)`}} />
      <ChoiceCard k={b.key} label={b.label} accent="#cfd6ff" style={{position: 'absolute', left: 64, top: 860, width: 800, transform: `translateX(${(1 - p) * 80}px)`}} />
      <div style={{position: 'absolute', left: 64, top: 1110, width: 820, fontFamily: FONT_UI, color: C.ink}}>
        <div style={{fontSize: 64, fontWeight: 800, letterSpacing: -0.5}}>{ep.end_card.cta}</div>
        <div style={{fontSize: 44, fontWeight: 600, opacity: 0.85, marginTop: 6}}>{ep.end_card.sub}</div>
      </div>
    </div>
  );
};
