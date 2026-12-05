import React from 'react';
import {C, clamp01, ep, FONT_DISPLAY, FONT_UI, ramp, rand, sfxTimes, shotDef, smooth, timing, TimedShot, vibration} from '../lib';
import {Phone} from '../components/Phone';
import {Character} from '../components/Atmosphere';
import {Cast, castWidth} from '../components/Cast';
import {HallwaySvg, lerp, LIFT, rw} from './Lift';
import {Stairwell} from './Choice';

/*
 * Part 2 scenes (2A: the call, the courier in the hallway, the parcel, the robot from the lift;
 * 2B: the stairwell door, the looping descent, the courier on the landing, the robot in the dark).
 * Every scene takes local seconds t and its timed shot; key moments come from sfx/caption times,
 * so the picture follows the narration if the read changes.
 */

type P = {t: number; shot: TimedShot; vibStarts?: number[]};

/** Local time of the first sfx `id` inside this shot (or the fallback). */
const sfxAt = (shot: TimedShot, id: string, fallback: number) => (sfxTimes(id, shot.start, shot.start + shot.duration)[0] ?? shot.start + fallback) - shot.start;
/** Local start time of the first caption in this shot whose text contains `text`. */
const capAt = (shot: TimedShot, text: string, fallback: number) => {
  const c = timing.captions.find((x) => x.shot === shot.id && x.text.toLowerCase().includes(text.toLowerCase()));
  return (c ? c.start : shot.start + fallback) - shot.start;
};
/** Floor y of the corridor at screen depth: object height scales with distance below the floor horizon (y 588). */
const HORIZON = 588;
const depthScale = (feetY: number) => (feetY - HORIZON) / (1920 - HORIZON);
const flick = (t: number, seed: number, on: number) => (on <= 0 ? 0 : on >= 1 ? 1 : rand(Math.floor(t * 30), seed) > 0.45 ? on : 0.12);

/* ───────────────────────── 2A ───────────────────────── */

/**
 * Over the shoulder in the hallway, lift open behind (12:01 in its mirror). phase 'answer': the phone rings, is
 * answered at the call_connect sfx. phase 'oncall': tighter on the phone; its waveform moves with the caller's lines.
 */
export const CallScene: React.FC<P> = ({t, shot, vibStarts = []}) => {
  const phase = (shotDef(shot.id) as {phase?: string}).phase ?? 'answer';
  const abs = t + shot.start;
  const connectAbs = sfxTimes('call_connect')[0] ?? shot.start + 2;
  const connected = abs >= connectAbs;
  const vib = vibration(t, vibStarts);
  const jx = vib && !connected ? Math.sin(t * 157) * 4 : 0;
  // the caller (phone voice) is talking while a phone caption is up
  const talking = timing.captions.some((c) => c.voice === 'phone' && abs >= c.start && abs < c.end - 0.15) ? 1 : 0;
  const staticAbs = sfxTimes('static')[0] ?? -99;
  const glitch = abs > staticAbs && abs < staticAbs + 0.9 && rand(Math.floor(abs * 30), 4) > 0.55 ? 1 : 0;
  const push = ramp(t, 0, shot.duration);
  const zoom = phase === 'oncall' ? 1.16 + 0.08 * push : 1 + 0.06 * push;
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${zoom})`, transformOrigin: '640px 720px'}}>
        {/* the lift, open, soft behind the phone */}
        <div style={{position: 'absolute', inset: 0, transform: 'scale(2.1)', transformOrigin: '540px 900px', filter: 'blur(7px) brightness(0.75)'}}>
          <HallwaySvg t={t} open={1} />
        </div>
        <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, rgba(4,5,16,0.25), rgba(4,5,16,0.55))'}} />
        <div style={{position: 'absolute', left: 300, top: 160, width: 760, height: 1200, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(139,123,255,${0.26 + 0.1 * talking}) 0%, rgba(139,123,255,0) 62%)`}} />
        <div style={{position: 'absolute', left: 445 + jx, top: 300, transform: `rotate(${3 - push * 1.5}deg)`, transformOrigin: 'center'}}>
          <Phone mode={connected ? 'oncall' : 'incoming'} t={t} callT={abs - connectAbs} talking={talking} style={{position: 'relative'}} />
          {glitch ? <div style={{position: 'absolute', left: 12, right: 12, top: 300 + rand(Math.floor(abs * 30), 7) * 300, height: 26, background: 'rgba(238,240,255,0.35)', mixBlendMode: 'screen'}} /> : null}
        </div>
      </div>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${(phase === 'oncall' ? 1.1 : 1) + 0.1 * push}) translateX(${-push * 18}px)`, transformOrigin: '150px 1500px'}}>
        <Character height={1660} blur={1.2} variant="hand" light={0.22} style={{left: -235, top: 320}} />
      </div>
    </div>
  );
};

/** The lift doors close; footsteps; the stairwell door opens and the faceless courier walks up the corridor. */
export const CourierHall: React.FC<P> = ({t, shot}) => {
  const doorsT = sfxAt(shot, 'doors', 0.1);
  const stepsT = sfxAt(shot, 'footsteps', 2);
  const openT = sfxAt(shot, 'door_open', 3.8);
  const liftOpen = 1 - ramp(t, doorsT, doorsT + 1.3);
  const stairLight = ramp(t, stepsT, stepsT + 0.6);
  const door = ramp(t, openT, openT + 0.6);
  const walk = clamp01((t - openT - 0.2) / (shot.duration - openT));
  const push = ramp(t, 0, shot.duration);
  // courier: out of the stairwell door (right wall, depth 0.78) toward the middle of the corridor
  const u = lerp(0.8, 0.62, smooth(walk));
  const feetY = lerp(1920, 1180, u);
  const k = depthScale(feetY);
  const x = 540 + lerp(0.36, 0.06, smooth(walk)) * lerp(1080, 480, u);
  const h = 1150 * k;
  const bob = Math.abs(Math.sin(t * 7)) * 8 * k * (walk > 0 ? 1 : 0);
  const p0 = rw(0.7, 0.3), p1 = rw(0.86, 0.3), p2 = rw(0.86, 1), p3 = rw(0.7, 1);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1.3 + 0.12 * push})`, transformOrigin: '600px 950px'}}>
        <HallwaySvg t={t} open={liftOpen} stairLight={stairLight} />
        <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0}}>
          <defs>
            <linearGradient id="stairSpill" x1="1" x2="0">
              <stop offset="0" stopColor="rgba(225,228,255,0.95)" />
              <stop offset="1" stopColor="rgba(160,165,230,0.7)" />
            </linearGradient>
          </defs>
          {/* the open stairwell doorway, lit from inside */}
          <polygon points={[p0, p1, p2, p3].map((q) => q.join(',')).join(' ')} fill="url(#stairSpill)" opacity={door} />
          <polygon points={`${p3.join(',')} ${p2.join(',')} ${p2[0] - 220},1920 ${p3[0] - 420},1920`} fill="rgba(200,205,255,0.16)" opacity={door} />
        </svg>
        {walk > 0 || door > 0.5 ? (
          <div style={{position: 'absolute', left: x - castWidth('courier', h) / 2, top: feetY - h - bob, opacity: ramp(t, openT + 0.15, openT + 0.5)}}>
            <Cast who="courier" height={h} light={0.42 + 0.1 * door} />
          </div>
        ) : null}
      </div>
      <div style={{position: 'absolute', inset: 0, transform: `translateX(${-130 - push * 60}px) scale(1.15)`, transformOrigin: '150px 1920px'}}>
        <Character height={920} light={0.18} style={{left: -40, top: 1160}} />
      </div>
    </div>
  );
};

/** The parcel: kraft box, violet tape, a label addressed to you and dated tomorrow. Drawn in a 520 × 420 box. */
export const ParcelBox: React.FC<{t: number; stamp?: number; scale?: number; style?: React.CSSProperties}> = ({t, stamp = 1, scale = 1, style}) => {
  const label = (ep.parcel?.label as string[]) ?? ['TO: YOU', 'FLAT 9C', 'DELIVER: TOMORROW · 12:01 AM'];
  return (
    <div style={{position: 'absolute', width: 520, height: 420, transform: `scale(${scale})`, transformOrigin: '0 0', ...style}}>
      {/* top face */}
      <div style={{position: 'absolute', left: 30, top: 0, width: 470, height: 110, background: 'linear-gradient(180deg,#c99a5c,#b7864a)', transform: 'skewX(-12deg)', transformOrigin: 'bottom left', borderRadius: 6}} />
      {/* front face */}
      <div style={{position: 'absolute', left: 0, top: 108, width: 480, height: 312, borderRadius: 8, background: 'linear-gradient(180deg,#b9874b 0%,#a07040 100%)', boxShadow: 'inset 0 0 40px rgba(60,30,0,0.35)'}} />
      {/* side face */}
      <div style={{position: 'absolute', left: 478, top: 50, width: 42, height: 330, background: 'linear-gradient(90deg,#8a5f35,#6e4a28)', transform: 'skewY(-40deg)', transformOrigin: 'top left'}} />
      {/* violet tape */}
      <div style={{position: 'absolute', left: 205, top: 108, width: 70, height: 312, background: 'linear-gradient(90deg,#7a3fe0,#9a5cff 50%,#7a3fe0)', opacity: 0.95}} />
      <div style={{position: 'absolute', left: 222, top: 0, width: 70, height: 110, background: 'linear-gradient(90deg,#7a3fe0,#9a5cff)', transform: 'skewX(-12deg)', transformOrigin: 'bottom left'}} />
      {/* label */}
      <div style={{position: 'absolute', left: 18, top: 128, width: 400, padding: '16px 18px', background: '#ece8dc', borderRadius: 6, boxShadow: '0 4px 10px rgba(0,0,0,0.35)', transform: 'rotate(-3deg)', fontFamily: FONT_UI, color: '#1a1a24'}}>
        {label.map((l, i) => {
          const last = i === label.length - 1;
          return (
            <div key={i} style={{whiteSpace: 'nowrap', fontSize: last ? 19 : 30, fontWeight: 800, letterSpacing: 1, lineHeight: 1.25, marginTop: last ? 10 : 0, color: last ? '#b26a00' : '#1a1a24', opacity: last ? stamp : 1, transform: last ? `scale(${1 + 0.25 * (1 - stamp)})` : undefined, transformOrigin: 'left center'}}>
              {l}
            </div>
          );
        })}
        <div style={{display: 'flex', gap: 3, marginTop: 12, height: 34}}>
          {Array.from({length: 38}).map((_, i) => (
            <span key={i} style={{width: rand(i, 3) > 0.6 ? 4 : 2, background: '#1a1a24'}} />
          ))}
        </div>
      </div>
    </div>
  );
};

/** Close on the parcel in the courier's gloved hands. The label's last line stamps in on "Dated tomorrow". */
export const ParcelScene: React.FC<P> = ({t, shot}) => {
  const datedT = capAt(shot, 'tomorrow', 2.2);
  const rustleT = sfxAt(shot, 'rustle', 0.1);
  const stamp = ramp(t, datedT - 0.05, datedT + 0.25);
  const push = ramp(t, 0, shot.duration);
  const jig = Math.max(0, 1 - (t - rustleT) / 0.6) * (t > rustleT ? Math.sin(t * 40) * 6 : 0);
  const glow = stamp * (0.6 + 0.4 * Math.sin(t * 6));
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: 'radial-gradient(ellipse at 50% 30%, #1a2050, #05060f 70%)'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.12 * push})`, transformOrigin: '470px 760px'}}>
        {/* the courier's coat behind the hands */}
        <div style={{position: 'absolute', left: -120, top: 120, width: 1320, height: 1900, borderRadius: '45% 45% 0 0', background: 'linear-gradient(180deg,#1b2470 0%,#141b56 50%,#0b0f34 100%)', filter: 'brightness(0.8)'}} />
        <div style={{position: 'absolute', left: 500, top: 120, width: 80, height: 1800, background: 'linear-gradient(90deg,#0c0f2a,#1a1d3a,#0c0f2a)'}} />
        {[300, 820, 1340].map((y) => (
          <div key={y} style={{position: 'absolute', left: 620, top: y, width: 26, height: 26, borderRadius: 13, background: '#8a90b8'}} />
        ))}
        {/* strap */}
        <div style={{position: 'absolute', left: 140, top: -200, width: 70, height: 1500, background: 'linear-gradient(90deg,#3a2414,#5a3a20)', transform: 'rotate(-32deg)', transformOrigin: 'top left'}} />
        {/* key light from above */}
        <div style={{position: 'absolute', left: 40, top: 300, width: 1000, height: 1100, borderRadius: '50%', background: 'radial-gradient(ellipse, rgba(200,205,255,0.22), rgba(0,0,0,0) 65%)'}} />
        <div style={{position: 'absolute', left: 120 + jig, top: 420, transform: 'rotate(-2deg)'}}>
          <ParcelBox t={t} stamp={stamp} scale={1.6} />
        </div>
        {/* amber glint as "tomorrow" stamps in */}
        <div style={{position: 'absolute', left: 120, top: 700, width: 640, height: 360, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(255,178,56,${0.25 * glow}), rgba(255,178,56,0) 65%)`, mixBlendMode: 'screen'}} />
        {/* gloved hands */}
        {[
          {l: 20, r: -14},
          {l: 880, r: 14},
        ].map((g, i) => (
          <div key={i} style={{position: 'absolute', left: g.l + jig, top: 930, width: 230, height: 300, borderRadius: '46% 46% 40% 40%', background: 'radial-gradient(ellipse at 40% 30%, #4a4658, #24212e 70%)', transform: `rotate(${g.r}deg)`, boxShadow: '0 10px 30px rgba(0,0,0,0.5)'}}>
            <div style={{position: 'absolute', left: i ? -30 : 150, top: 40, width: 110, height: 70, borderRadius: 35, background: '#34303f'}} />
          </div>
        ))}
        {/* cuffs */}
        <div style={{position: 'absolute', left: -80, top: 1160, width: 340, height: 120, borderRadius: 30, background: '#1d2780', transform: 'rotate(-14deg)'}} />
        <div style={{position: 'absolute', left: 840, top: 1160, width: 340, height: 120, borderRadius: 30, background: '#1d2780', transform: 'rotate(14deg)'}} />
      </div>
    </div>
  );
};

/** The lift opens again; in its light something small and heavy rolls out. Visor lights at robot_wake. */
export const RobotLift: React.FC<P> = ({t, shot}) => {
  const doorsT = sfxAt(shot, 'doors', 0.35);
  const wakeT = sfxAt(shot, 'robot_wake', 2.7);
  const open = ramp(t, doorsT, doorsT + 1.35);
  const glow = flick(t, 13, ramp(t, wakeT, wakeT + 0.5));
  const roll = smooth(clamp01((t - wakeT - 0.15) / (shot.duration - wakeT + 0.3)));
  const push = ramp(t, 0, shot.duration);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1.55 + 0.25 * push})`, transformOrigin: '540px 1000px'}}>
        <HallwaySvg t={t} open={open} />
        <RobotInLift roll={roll} open={open} glow={glow} t={t} />
      </div>
      <div style={{position: 'absolute', inset: 0, transform: `translateX(${-170 - push * 40}px) scale(1.2)`, transformOrigin: '150px 1920px'}}>
        <Character height={920} light={0.16 + 0.06 * glow} style={{left: -40, top: 1160}} />
      </div>
    </div>
  );
};

/** The robot in the hallway SVG's coordinates: inside the car (clipped to the doorway) until it rolls past the doors. */
const RobotInLift: React.FC<{roll: number; open: number; glow: number; t: number}> = ({roll, open, glow, t}) => {
  const feetY = lerp(1150, 1470, roll);
  const h = 640 * depthScale(feetY);
  const w = castWidth('robot', h);
  const half = ((LIFT.x1 - LIFT.x0) / 2) * open;
  const inside = feetY < LIFT.y1 + 4;
  const wob = roll > 0 && roll < 1 ? Math.sin(t * 24) * 1.5 : 0;
  return (
    <div style={{position: 'absolute', inset: 0, clipPath: inside ? `polygon(${540 - half}px ${LIFT.y0}px, ${540 + half}px ${LIFT.y0}px, ${540 + half}px ${LIFT.y1}px, ${540 - half}px ${LIFT.y1}px)` : undefined}}>
      <div style={{position: 'absolute', left: 540 - w / 2, top: feetY - h + wob}}>
        <Cast who="robot" height={h} light={0.3 + 0.2 * open + 0.1 * glow} glow={glow} rim="rgba(220,215,255,0.9)" />
      </div>
      {/* amber light from the visor on the floor in front */}
      <div style={{position: 'absolute', left: 540 - w, top: feetY - h * 0.1, width: w * 2, height: h * 0.4, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(255,178,56,${0.22 * glow}), rgba(255,178,56,0) 70%)`, mixBlendMode: 'screen'}} />
    </div>
  );
};

/* ───────────────────────── 2B ───────────────────────── */

/** The stairwell door; its light catches, then the door swings open and the figure walks to it. */
export const StairDoor: React.FC<P> = ({t, shot}) => {
  const lightT = sfxAt(shot, 'light_on', 0);
  const openT = sfxAt(shot, 'door_open', 2.2);
  const lightOn = t < lightT + 0.05 ? 0 : t < lightT + 0.7 ? 0.6 : 1;
  const door = ramp(t, openT, openT + 0.8);
  const walk = smooth(clamp01((t + 1) / (shot.duration + 1)));
  const charH = 1150 - 420 * walk;
  const bob = Math.sin(t * 8.5) * 7;
  const push = ramp(t, -1, shot.duration);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', left: -60, top: 150, width: 1080, height: 950, transform: `scale(${2 + 0.1 * push})`, transformOrigin: '300px 0px'}}>
        <Stairwell t={t} lightOn={lightOn} doorOpen={door} />
      </div>
      <div style={{position: 'absolute', left: 640 - (charH * 443) / 978 / 2, top: 2150 - 420 * walk - charH + bob}}>
        <Character height={charH} light={0.14 + 0.08 * flick(t, 9, lightOn)} />
      </div>
    </div>
  );
};

/** One flight of the stairwell: block wall, a painted floor number, the stairs and rail going down to the left. */
const Flight: React.FC<{t: number; n: string; amber?: boolean; light: number}> = ({t, n, amber, light}) => (
  <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg,#10153a,#080a1c)'}}>
    {Array.from({length: 28}).map((_, r) => (
      <div key={r} style={{position: 'absolute', left: 0, right: 0, top: r * 70, height: 2, background: 'rgba(139,123,255,0.07)'}} />
    ))}
    {Array.from({length: 28}).map((_, r) =>
      Array.from({length: 5}).map((__, c) => <div key={r + '-' + c} style={{position: 'absolute', left: c * 240 + (r % 2) * 120, top: r * 70, width: 2, height: 70, background: 'rgba(139,123,255,0.05)'}} />),
    )}
    {/* light pool from the bulkhead */}
    <div style={{position: 'absolute', left: -100, top: -200, width: 1300, height: 1500, background: `radial-gradient(ellipse 50% 50% at 45% 30%, rgba(215,220,255,${0.32 * light}), rgba(0,0,0,0) 75%)`}} />
    {/* painted floor number */}
    <div style={{position: 'absolute', left: 110, top: 250, fontFamily: FONT_UI, fontWeight: 800, fontSize: 40, letterSpacing: 12, color: amber ? C.amber : 'rgba(225,228,255,0.6)', opacity: 0.35 + 0.65 * light}}>FLOOR</div>
    <div
      style={{
        position: 'absolute',
        left: 80,
        top: 260,
        fontFamily: FONT_DISPLAY,
        fontSize: 640,
        lineHeight: 1,
        color: amber ? C.amber : '#d9dcf5',
        opacity: (amber ? 0.95 : 0.55) * (0.3 + 0.7 * light),
        textShadow: amber ? `0 0 40px rgba(255,178,56,${0.6 * light}), 0 0 120px rgba(255,178,56,${0.35 * light})` : 'none',
      }}
    >
      {n}
    </div>
    {/* stairs: going down to the left */}
    <svg width={1080} height={1920} viewBox="0 0 1080 1920" style={{position: 'absolute', inset: 0}}>
      {Array.from({length: 12}).map((_, i) => {
        const x = 1080 - i * 90;
        const y = 1060 + i * 70;
        return (
          <g key={i}>
            <rect x={x - 420} y={y} width={520} height={18} fill={`rgba(170,175,230,${0.28 * (0.4 + 0.6 * light)})`} />
            <rect x={x - 420} y={y + 18} width={520} height={52} fill="#0a0d24" />
          </g>
        );
      })}
      <line x1={1180} y1={900} x2={-60} y2={1860} stroke="#8a90b8" strokeWidth={10} opacity={0.6} />
      {Array.from({length: 9}).map((_, i) => (
        <line key={i} x1={1080 - i * 140} y1={1000 + i * 108 - 100} x2={1080 - i * 140} y2={1100 + i * 108} stroke="#5b6188" strokeWidth={6} opacity={0.5} />
      ))}
    </svg>
    <div style={{position: 'absolute', left: 820 + Math.sin(t) * 2, top: 40, width: 90, height: 60, borderRadius: '45px 45px 12px 12px', background: light > 0.5 ? '#f1f3ff' : '#2a2f52', boxShadow: light > 0.5 ? `0 0 60px 20px rgba(210,215,255,${0.6 * light})` : 'none', border: '4px solid #4c5482'}} />
  </div>
);

/**
 * Down the stairs: each "Floor …" caption whips the camera down one flight and the painted number changes.
 * The last one is nine again, in amber, after the light flickers (light_on sfx).
 */
export const Descent: React.FC<P> = ({t, shot}) => {
  const floors = ((shotDef(shot.id) as {floors?: {caption: string; n: string; amber?: boolean}[]}).floors ?? []).map((f) => ({...f, at: capAt(shot, f.caption, 0)}));
  let idx = 0;
  floors.forEach((f, i) => {
    if (t >= f.at - 0.12) idx = i;
  });
  const cur = floors[idx] ?? {n: '9', at: 0, caption: ''};
  // whip transition centred on each change (not the first)
  const whips = floors.slice(1).map((f) => f.at - 0.12);
  const wd = whips.map((w) => t - w).find((d) => d > -0.18 && d < 0.18);
  const whip = wd === undefined ? 0 : wd;
  const lightT = sfxAt(shot, 'light_on', 99);
  const light = t >= lightT && t < lightT + 0.5 ? flick(t, 21, 0.5) : 1;
  // the figure goes down each flight between whips
  const segStart = idx === 0 ? -0.5 : cur.at - 0.12;
  const segEnd = floors[idx + 1] ? floors[idx + 1].at - 0.12 : shot.duration + 0.5;
  const seg = clamp01((t - segStart) / (segEnd - segStart));
  const charX = lerp(900, 260, seg);
  const charY = lerp(1090, 1590, seg);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `translateY(${whip * -2200}px)`, filter: whip ? `blur(${18 * (1 - Math.abs(whip) / 0.18)}px)` : undefined}}>
        <Flight t={t} n={cur.n} amber={cur.amber} light={light} />
        <div style={{position: 'absolute', left: charX - 158, top: charY - 700 + Math.abs(Math.sin(t * 8)) * 10}}>
          <Character height={700} light={0.16 + 0.06 * light} />
        </div>
      </div>
      {cur.amber ? <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 30% 30%, rgba(255,178,56,0.08), rgba(0,0,0,0) 60%)'}} /> : null}
    </div>
  );
};

/** Looking down a flight to the next landing: the courier is standing there, faceless, holding the parcel. */
export const LandingCourier: React.FC<P> = ({t, shot}) => {
  const revealT = capAt(shot, 'courier', 2.5);
  const light = t < revealT - 0.4 ? 0.25 : t < revealT ? flick(t, 31, 0.6) : 1;
  const push = ramp(t, 0, shot.duration);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#05060f'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.1 * push})`, transformOrigin: '540px 800px'}}>
        {/* landing wall */}
        <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 1000, background: 'linear-gradient(180deg,#0e1334,#151b44)'}} />
        {Array.from({length: 14}).map((_, r) => (
          <div key={r} style={{position: 'absolute', left: 0, right: 0, top: r * 70, height: 2, background: 'rgba(139,123,255,0.07)'}} />
        ))}
        <div style={{position: 'absolute', left: 140, top: 140, fontFamily: FONT_DISPLAY, fontSize: 300, color: '#d9dcf5', opacity: 0.25 * light}}>8</div>
        <div style={{position: 'absolute', left: 0, right: 0, top: 960, height: 70, background: '#20264e'}} />
        {/* bulkhead light pool on the landing */}
        <div style={{position: 'absolute', left: 140, top: 200, width: 800, height: 1000, background: `radial-gradient(ellipse 50% 50% at 50% 60%, rgba(215,220,255,${0.3 * light}), rgba(0,0,0,0) 75%)`}} />
        <div style={{position: 'absolute', left: 495, top: 60, width: 90, height: 60, borderRadius: '45px 45px 12px 12px', background: light > 0.5 ? '#f1f3ff' : '#2a2f52', boxShadow: light > 0.5 ? '0 0 60px 20px rgba(210,215,255,0.6)' : 'none', border: '4px solid #4c5482'}} />
        {/* the courier, waiting */}
        <div style={{position: 'absolute', left: 540 - castWidth('courier', 640) / 2, top: 1000 - 640, transform: `rotate(${Math.sin(t * 0.8) * 0.6}deg)`, transformOrigin: 'bottom center'}}>
          <Cast who="courier" height={640} light={0.2 + 0.32 * light} />
        </div>
        {/* the flight down toward them (steps get wider toward camera) */}
        {Array.from({length: 9}).map((_, i) => {
          const y = 1030 + i * (60 + i * 12);
          const half = 300 + i * 70;
          return (
            <div key={i} style={{position: 'absolute', left: 540 - half, top: y, width: half * 2, height: 60 + i * 12, background: `linear-gradient(180deg, rgba(150,155,215,${0.22 * light}) 0 14%, #0a0d24 14%)`}} />
          );
        })}
        {/* rails */}
        <div style={{position: 'absolute', left: 180, top: 980, width: 12, height: 1100, background: '#5b6188', transform: 'rotate(18deg)', transformOrigin: 'top'}} />
        <div style={{position: 'absolute', left: 888, top: 980, width: 12, height: 1100, background: '#5b6188', transform: 'rotate(-18deg)', transformOrigin: 'top'}} />
      </div>
    </div>
  );
};

/** Further down, nearly black: something sits on the stairs, then its amber visor switches on. */
export const RobotDark: React.FC<P> = ({t, shot}) => {
  const wakeT = sfxAt(shot, 'robot_wake', 2.9);
  const glow = flick(t, 41, ramp(t, wakeT, wakeT + 0.5));
  const push = ramp(t, 0, shot.duration);
  return (
    <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#020309'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${1 + 0.14 * push}) translateY(${-push * 40}px)`, transformOrigin: '540px 1000px'}}>
        <RobotDarkArt t={t} glow={glow} cx={540} feetY={1150} h={620} />
      </div>
    </div>
  );
};

/** Dark stairs with the robot on a landing; reused by the A/B panel. */
const RobotDarkArt: React.FC<{t: number; glow: number; cx: number; feetY: number; h: number}> = ({t, glow, cx, feetY, h}) => (
  <>
    {Array.from({length: 10}).map((_, i) => {
      const y = feetY + i * (50 + i * 10);
      const half = 260 + i * 80;
      return <div key={i} style={{position: 'absolute', left: cx - half, top: y, width: half * 2, height: 50 + i * 10, background: `linear-gradient(180deg, rgba(120,125,190,${0.1 + 0.12 * glow * Math.max(0, 1 - i / 6)}) 0 12%, #05060f 12%)`}} />;
    })}
    {/* faint cold light from far above */}
    <div style={{position: 'absolute', left: cx - 500, top: feetY - 1200, width: 1000, height: 1000, background: 'radial-gradient(ellipse 40% 50% at 50% 0%, rgba(160,165,230,0.12), rgba(0,0,0,0) 80%)'}} />
    <div style={{position: 'absolute', left: cx - castWidth('robot', h) / 2, top: feetY - h}}>
      <Cast who="robot" height={h} light={0.1 + 0.25 * glow} glow={glow} rim={`rgba(255,200,120,${0.3 + 0.6 * glow})`} />
    </div>
    <div style={{position: 'absolute', left: cx - h, top: feetY - h * 0.2, width: h * 2, height: h * 0.6, borderRadius: '50%', background: `radial-gradient(ellipse, rgba(255,178,56,${0.18 * glow}), rgba(255,178,56,0) 70%)`, mixBlendMode: 'screen'}} />
    {/* dust in the visor light */}
    {Array.from({length: 26}).map((_, i) => {
      const x = cx - 300 + rand(i, 2) * 600 + Math.sin(t * 0.6 + i) * 12;
      const y = feetY - h * 1.1 + rand(i, 5) * h * 1.1 + ((t * 14 * (0.5 + rand(i, 8))) % 80);
      return <div key={i} style={{position: 'absolute', left: x, top: y, width: 4, height: 4, borderRadius: 2, background: `rgba(255,214,150,${0.5 * glow * rand(i, 11)})`}} />;
    })}
  </>
);

/* ───────────────────────── A/B panels ───────────────────────── */

/** Art for an A/B panel (1080 × 950); subject kept in the left half, labels go on the right. */
export const PanelArt: React.FC<{name: string; t: number}> = ({name, t}) => {
  if (name === 'parcel')
    return (
      <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse at 25% 50%, #1d2456, #05060f 70%)'}}>
        <div style={{position: 'absolute', left: 60, top: 330, transform: `rotate(-4deg) translateY(${Math.sin(t * 2) * 4}px)`}}>
          <ParcelBox t={t} scale={0.86} />
        </div>
      </div>
    );
  if (name === 'robot')
    return (
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: -280, top: -520, width: 1080, height: 1920, transform: 'scale(1.25)', transformOrigin: '540px 1000px'}}>
          <HallwaySvg t={t} open={1} />
          <RobotInLift roll={0.55} open={1} glow={0.95 + 0.05 * Math.sin(t * 4)} t={0} />
        </div>
      </div>
    );
  if (name === 'robot_dark')
    return (
      <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#020309'}}>
        <RobotDarkArt t={t} glow={0.9 + 0.1 * Math.sin(t * 3)} cx={270} feetY={720} h={520} />
      </div>
    );
  return null;
};
