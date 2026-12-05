import React from 'react';
import {C, ep, FONT_LED, ramp, sfxTimes, TimedShot} from '../lib';
import {Character} from '../components/Atmosphere';

/* One-point-perspective corridor in a 1080×1920 viewBox. Back wall: x 300–780, y 560–1180. */
export const BW = {x0: 300, x1: 780, y0: 560, y1: 1180};
export const LIFT = {x0: 400, x1: 680, y0: 760, y1: 1180};
export const lerp = (a: number, b: number, u: number) => a + (b - a) * u;
// point on the right wall at depth u (0 = frame edge, 1 = back wall) and height v (0 = ceiling, 1 = floor)
export const rw = (u: number, v: number): [number, number] => [lerp(1080, BW.x1, u), lerp(lerp(0, BW.y0, u), lerp(1920, BW.y1, u), v)];
export const lw = (u: number, v: number): [number, number] => [lerp(0, BW.x0, u), lerp(lerp(0, BW.y0, u), lerp(1920, BW.y1, u), v)];
const poly = (pts: [number, number][]) => pts.map((p) => p.join(',')).join(' ');

/** LED wall clock. */
const Clock: React.FC<{x: number; y: number; w: number; text: string; color: string; glow: number}> = ({x, y, w, text, color, glow}) => (
  <g>
    <rect x={x} y={y} width={w} height={w * 0.42} rx={6} fill="#05060c" stroke="#2a2e4a" strokeWidth={2} />
    <text x={x + w / 2} y={y + w * 0.33} textAnchor="middle" fontFamily={FONT_LED} fontSize={w * 0.34} fill={color} style={{filter: `drop-shadow(0 0 ${6 * glow}px ${color})`}}>
      {text}
    </text>
  </g>
);

/** Corridor walls, floor, ceiling panels, apartment doors, stairwell door. Used for the hallway and its reflection. */
const Corridor: React.FC<{t: number; flicker: number; stairLight: number; clock: {text: string; color: string}}> = ({t, flicker, stairLight, clock}) => {
  const panels = [0.12, 0.38, 0.6, 0.78];
  return (
    <g>
      <defs>
        <linearGradient id="wallL" x1="0" x2="1">
          <stop offset="0" stopColor="#0a0e26" />
          <stop offset="1" stopColor="#1a2150" />
        </linearGradient>
        <linearGradient id="wallR" x1="1" x2="0">
          <stop offset="0" stopColor="#0a0e26" />
          <stop offset="1" stopColor="#1a2150" />
        </linearGradient>
        <linearGradient id="floor" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0" stopColor="#06081a" />
          <stop offset="1" stopColor="#1b2050" />
        </linearGradient>
        <linearGradient id="ceil" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#05071a" />
          <stop offset="1" stopColor="#141a42" />
        </linearGradient>
        <radialGradient id="pool">
          <stop offset="0" stopColor="rgba(190,195,255,0.45)" />
          <stop offset="1" stopColor="rgba(190,195,255,0)" />
        </radialGradient>
      </defs>
      <polygon points={poly([[0, 0], [1080, 0], [BW.x1, BW.y0], [BW.x0, BW.y0]])} fill="url(#ceil)" />
      <polygon points={poly([[0, 1920], [1080, 1920], [BW.x1, BW.y1], [BW.x0, BW.y1]])} fill="url(#floor)" />
      <polygon points={poly([[0, 0], [BW.x0, BW.y0], [BW.x0, BW.y1], [0, 1920]])} fill="url(#wallL)" />
      <polygon points={poly([[1080, 0], [BW.x1, BW.y0], [BW.x1, BW.y1], [1080, 1920]])} fill="url(#wallR)" />
      <rect x={BW.x0} y={BW.y0} width={BW.x1 - BW.x0} height={BW.y1 - BW.y0} fill="#1c2352" />
      {/* floor seams converging on the vanishing point */}
      {[-3, -2, -1, 0, 1, 2, 3].map((k) => (
        <line key={k} x1={540 + k * 70} y1={BW.y1} x2={540 + k * 420} y2={1920} stroke="rgba(139,123,255,0.10)" strokeWidth={2} />
      ))}
      {/* skirting lines */}
      <polygon points={poly([lw(0, 0.94), lw(1, 0.94), lw(1, 1), lw(0, 1)])} fill="rgba(0,0,0,0.35)" />
      <polygon points={poly([rw(0, 0.94), rw(1, 0.94), rw(1, 1), rw(0, 1)])} fill="rgba(0,0,0,0.35)" />
      {/* apartment doors on the left wall */}
      {[
        [0.18, 0.36],
        [0.55, 0.66],
      ].map(([a, b], i) => (
        <g key={i}>
          <polygon points={poly([lw(a, 0.3), lw(b, 0.3), lw(b, 1), lw(a, 1)])} fill="#0d1130" stroke="rgba(139,123,255,0.18)" strokeWidth={3} />
          <circle cx={lw(b - 0.025, 0.65)[0]} cy={lw(b - 0.025, 0.65)[1]} r={i ? 4 : 7} fill="#7c82b8" />
        </g>
      ))}
      {/* stairwell door on the right wall, beside the lift */}
      <polygon points={poly([rw(0.7, 0.3), rw(0.86, 0.3), rw(0.86, 1), rw(0.7, 1)])} fill="#262c50" stroke="#555c8a" strokeWidth={3} />
      <polygon points={poly([rw(0.73, 0.4), rw(0.79, 0.4), rw(0.79, 0.55), rw(0.73, 0.55)])} fill={`rgba(200,205,255,${0.08 + stairLight * 0.4})`} />
      <polygon points={poly([rw(0.72, 0.2), rw(0.84, 0.2), rw(0.84, 0.26), rw(0.72, 0.26)])} fill="#0b0d1e" stroke="rgba(220,225,255,0.5)" strokeWidth={1.5} />
      <text x={rw(0.78, 0.235)[0]} y={rw(0.78, 0.235)[1] + 2} fontSize={15} textAnchor="middle" fill="rgba(230,234,255,0.9)" fontFamily="Inter" fontWeight={800} letterSpacing={2}>
        STAIRS
      </text>
      <circle cx={rw(0.78, 0.14)[0]} cy={rw(0.78, 0.14)[1]} r={9} fill={stairLight > 0.5 ? '#e8ebff' : '#3a3f63'} style={{filter: stairLight > 0.5 ? 'drop-shadow(0 0 12px #c8ceff)' : undefined}} />
      {/* ceiling light panels + their pools on the floor */}
      {panels.map((u, i) => {
        const on = i === 1 ? flicker : 1;
        const y = lerp(0, BW.y0, u) + 8;
        const half = lerp(240, 90, u);
        const yf = lerp(1920, BW.y1, u) - 30;
        return (
          <g key={i} opacity={0.35 + 0.65 * on}>
            <ellipse cx={540} cy={yf} rx={half * 2.2} ry={lerp(120, 26, u)} fill="url(#pool)" />
            <polygon points={poly([[540 - half, y], [540 + half, y], [540 + half * 0.82, y + lerp(60, 14, u)], [540 - half * 0.82, y + lerp(60, 14, u)]])} fill="#dfe3ff" style={{filter: 'drop-shadow(0 0 18px rgba(200,205,255,0.9))'}} />
          </g>
        );
      })}
      {/* hallway clock above the lift */}
      <Clock x={480} y={688} w={120} text={clock.text} color={clock.color} glow={1 + 0.1 * Math.sin(t * 3)} />
    </g>
  );
};

/**
 * The hallway and lift as one SVG (1080×1920 viewBox). open: lift doors 0..1. Used by the Part 1 lift
 * shot and the Part 2 hallway shots, so the corridor never changes between episodes.
 */
export const HallwaySvg: React.FC<{t: number; open: number; flicker?: number; stairLight?: number}> = ({t, open, flicker = 1, stairLight = 0}) => {
  const w2 = (LIFT.x1 - LIFT.x0) / 2;
  const car = {x0: 432, x1: 648, y0: 790, y1: 1150}; // lift car's mirrored back wall
  const ahead = ep.lift.clock_inside;
  return (
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0}}>
      <defs>
        <clipPath id="liftClip">
          <rect x={LIFT.x0} y={LIFT.y0} width={LIFT.x1 - LIFT.x0} height={LIFT.y1 - LIFT.y0} />
        </clipPath>
        <clipPath id="mirrorClip">
          <rect x={car.x0} y={car.y0} width={car.x1 - car.x0} height={car.y1 - car.y0} />
        </clipPath>
        <linearGradient id="steel" x1="0" x2="1">
          <stop offset="0" stopColor="#59607f" />
          <stop offset="0.5" stopColor="#8a90b0" />
          <stop offset="1" stopColor="#4b5170" />
        </linearGradient>
        <linearGradient id="spill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="rgba(205,210,255,0.55)" />
          <stop offset="1" stopColor="rgba(205,210,255,0)" />
        </linearGradient>
      </defs>
      <Corridor t={t} flicker={flicker} stairLight={stairLight} clock={{text: ep.lift.clock_outside, color: '#e9ecff'}} />
      {/* lift frame */}
      <rect x={LIFT.x0 - 18} y={LIFT.y0 - 18} width={LIFT.x1 - LIFT.x0 + 36} height={LIFT.y1 - LIFT.y0 + 18} fill="#2b3150" stroke="#6b7298" strokeWidth={3} />
      {/* lift interior + mirror reflection (same corridor, empty, clock at 12:01) */}
      <g clipPath="url(#liftClip)">
        <rect x={LIFT.x0} y={LIFT.y0} width={LIFT.x1 - LIFT.x0} height={LIFT.y1 - LIFT.y0} fill="#2a2f52" />
        <polygon points={poly([[LIFT.x0, LIFT.y1], [LIFT.x1, LIFT.y1], [car.x1, car.y1], [car.x0, car.y1]])} fill="#3b4170" />
        <polygon points={poly([[LIFT.x0, LIFT.y0], [LIFT.x1, LIFT.y0], [car.x1, car.y0], [car.x0, car.y0]])} fill="#e4e7ff" opacity={0.9} />
        <g clipPath="url(#mirrorClip)">
          <g transform={`translate(${car.x0 + (car.x1 - car.x0) / 2 - 540 * 0.2},${car.y0 - 4}) scale(0.2)`}>
            <Corridor t={t} flicker={1} stairLight={0} clock={{text: ahead, color: C.amber}} />
          </g>
          <rect x={car.x0} y={car.y0} width={car.x1 - car.x0} height={car.y1 - car.y0} fill="rgba(160,170,255,0.10)" />
          {/* the reflected clock reads 12:01: shown large enough to read once the camera is close */}
          <Clock x={480} y={812} w={120} text={ahead} color={C.amber} glow={1.6} />
          <line x1={car.x0 + 30} y1={car.y0} x2={car.x0 + 90} y2={car.y1} stroke="rgba(255,255,255,0.08)" strokeWidth={10} />
        </g>
        {/* sliding doors */}
        <rect x={LIFT.x0 - open * w2} y={LIFT.y0} width={w2} height={LIFT.y1 - LIFT.y0} fill="url(#steel)" stroke="#3a4060" strokeWidth={2} />
        <rect x={LIFT.x0 + w2 + open * w2} y={LIFT.y0} width={w2} height={LIFT.y1 - LIFT.y0} fill="url(#steel)" stroke="#3a4060" strokeWidth={2} />
      </g>
      {/* call button + floor indicator */}
      <rect x={LIFT.x1 + 30} y={960} width={22} height={44} rx={6} fill="#1a1e38" stroke="#6b7298" />
      <circle cx={LIFT.x1 + 41} cy={982} r={6} fill={open > 0 ? '#e9ecff' : '#4a5078'} />
      {/* light spilling out of the lift onto the corridor floor */}
      <polygon points={poly([[LIFT.x0, LIFT.y1], [LIFT.x1, LIFT.y1], [LIFT.x1 + 260, 1920], [LIFT.x0 - 260, 1920]])} fill="url(#spill)" opacity={open * 0.55} />
    </svg>
  );
};

/**
 * Hallway → lift. The doors part during the first line; inside, the mirror shows the same hallway, empty,
 * with its clock at 12:01 (amber). The figure, seen from behind, is not in the reflection.
 */
export const Lift: React.FC<{t: number; shot: TimedShot}> = ({t, shot}) => {
  const doorsAt = (sfxTimes('doors', shot.start, shot.start + shot.duration)[0] ?? shot.start + 1) - shot.start;
  const open = ramp(t, doorsAt, doorsAt + 1.35);
  const push = ramp(t, 0, shot.duration);
  const cam = 1 + 1.25 * push; // camera push toward the lift
  const flicker = Math.sin(t * 23) > 0.6 && Math.sin(t * 3.1) > 0.2 ? 0.25 : 1;
  const charScale = 1 + (cam - 1) * 0.6;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${cam})`, transformOrigin: '540px 950px'}}>
        <HallwaySvg t={t} open={open} flicker={flicker} />
      </div>
      {/* figure from behind, foreground: parallax faster than the corridor */}
      <div style={{position: 'absolute', inset: 0, transform: `translateX(${-push * 430}px) scale(${charScale})`, transformOrigin: '150px 1920px'}}>
        <Character height={920} light={0.2} style={{left: -40, top: 1160}} />
      </div>
    </div>
  );
};
