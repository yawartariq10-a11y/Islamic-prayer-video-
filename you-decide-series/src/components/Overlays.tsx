import React from 'react';
import {C, ep, FONT_DISPLAY, FONT_UI, ramp, timing} from '../lib';

/** "PART 2A" if the episode has a part label, else "EP 01". */
export const partLabel = () => (ep.part_label as string | undefined) ?? `EP ${String(ep.episode).padStart(2, '0')}`;
import {CAPTION_SHADOW, CAPTION_STYLES} from './captionStyles';

/** Burned-in captions from src/generated/timing.json (real audio timing). No background box. */
export const Captions: React.FC<{t: number; styleKey?: string}> = ({t, styleKey}) => {
  const cap = timing.captions.find((c) => t >= c.start && t < c.end);
  if (!cap) return null;
  const shot = ep.shots.find((s) => s.id === cap.shot);
  return <CaptionText text={cap.text} start={cap.start} t={t} y={shot?.caption_y ?? ep.captions.y} styleKey={styleKey} />;
};

/** One caption line in the chosen style, with a quick staggered word pop. */
export const CaptionText: React.FC<{text: string; start: number; t: number; y: number; styleKey?: string}> = ({text, start, t, y, styleKey}) => {
  const cfg = ep.captions;
  const st = CAPTION_STYLES[styleKey ?? (cfg as {style?: string}).style ?? 'montserrat'];
  const words = (st.upper ? text.toUpperCase() : text).split(' ');
  const color = (cfg as {color?: string}).color ?? '#fff';
  const highlight = (cfg as {highlight_color?: string}).highlight_color ?? C.amber;
  return (
    <div style={{position: 'absolute', left: cfg.center_x - cfg.max_width / 2, width: cfg.max_width, top: y, transform: 'translateY(-50%)', display: 'flex', justifyContent: 'center'}}>
      <div style={{...st.css, fontSize: st.size, lineHeight: 1.1, color, textAlign: 'center', textShadow: CAPTION_SHADOW, textWrap: 'balance'} as React.CSSProperties}>
        {words.map((w, i) => {
          const k = ramp(t, start + i * 0.03, start + i * 0.03 + 0.1);
          return (
            <span key={i} style={{display: 'inline-block', opacity: k, transform: `translateY(${(1 - k) * 12}px)`, color: /tomorrow/i.test(w) ? highlight : color, marginRight: i < words.length - 1 ? '0.25em' : 0}}>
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
      {ep.series} <span style={{color: 'rgba(238,240,255,0.7)'}}>· {partLabel()}</span>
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
        {partLabel()} · {ep.title}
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
