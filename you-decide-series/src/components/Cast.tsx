import React from 'react';
import {Img, staticFile} from 'remotion';
import {C} from '../lib';

/** The courier and the robot, cut from the character sheets in reference/ by scripts/cutout_cast.py. */
const CAST = {
  courier: {src: 'img/courier_front.png', w: 448, h: 973},
  courier3q: {src: 'img/courier_3q.png', w: 454, h: 972},
  robot: {src: 'img/robot_3q.png', w: 471, h: 729},
} as const;
export type CastId = keyof typeof CAST;
export const castWidth = (who: CastId, height: number) => (height * CAST[who].w) / CAST[who].h;

/**
 * One cast member, graded into the night palette (darker, cooler, rim-lit). Height in px.
 * glow (robot only): 0..1 amber visor light. Bottom 3% is clipped (sheet ground shadow).
 */
export const Cast: React.FC<{who: CastId; height: number; light?: number; rim?: string; blur?: number; glow?: number; flip?: boolean; style?: React.CSSProperties}> = ({
  who,
  height,
  light = 0.5,
  rim = 'rgba(170,160,255,0.9)',
  blur = 0,
  glow = 0,
  flip,
  style,
}) => {
  const width = castWidth(who, height);
  // visor rectangle in robot_3q.png (measured): x 81–216, y 189–223 of 471 × 729
  const v = {l: 0.172 * width, t: 0.259 * height, w: 0.287 * width, h: 0.047 * height};
  return (
    <div style={{position: 'absolute', width, height, transform: flip ? 'scaleX(-1)' : undefined, ...style}}>
      {/* contact shadow */}
      <div style={{position: 'absolute', left: -width * 0.1, right: -width * 0.1, bottom: -height * 0.03, height: height * 0.08, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(0,0,0,0.75), rgba(0,0,0,0) 70%)'}} />
      <Img
        src={staticFile(CAST[who].src)}
        style={{position: 'absolute', inset: 0, width: '100%', height: '100%', clipPath: 'inset(0 0 3% 0)', filter: `brightness(${light}) saturate(0.7) contrast(1.12) hue-rotate(6deg) drop-shadow(0 0 1.5px ${rim}) drop-shadow(0 0 12px rgba(110,95,255,0.35))${blur ? ` blur(${blur}px)` : ''}`}}
      />
      {who === 'robot' && glow > 0 ? (
        <>
          <div style={{position: 'absolute', left: v.l - v.w * 0.6, top: v.t - v.h * 4, width: v.w * 2.2, height: v.h * 9, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(255,178,56,${0.45 * glow}), rgba(255,178,56,0) 65%)`, mixBlendMode: 'screen'}} />
          <div style={{position: 'absolute', left: v.l, top: v.t, width: v.w, height: v.h, borderRadius: v.h / 2, background: '#ffd27a', opacity: glow, boxShadow: `0 0 ${v.h}px ${v.h * 0.4}px ${C.amber}`}} />
        </>
      ) : null}
    </div>
  );
};
