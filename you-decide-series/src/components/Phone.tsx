import React from 'react';
import {C, ep, FONT_UI} from '../lib';

/**
 * The one phone used everywhere. Base size 400 × 830 px; scale it from outside.
 * mode: 'lock' (11:59 + voicemail notification), 'voicemail' (playback + transcript), 'incoming' (call from "Me"),
 * 'oncall' (connected to "Me": timer, live waveform while the caller talks).
 */
export type PhoneMode = 'lock' | 'voicemail' | 'incoming' | 'oncall' | 'dark';
export const PHONE_W = 400;
export const PHONE_H = 830;

type Props = {
  mode: PhoneMode;
  t: number; // seconds into the scene (drives small UI animations)
  playback?: number; // 0..1 voicemail progress
  transcriptChars?: number; // characters of transcript revealed
  screenOn?: number; // 0..1 screen brightness
  callT?: number; // oncall: seconds since the call connected
  talking?: number; // oncall: 0..1 how loudly the caller is speaking
  style?: React.CSSProperties;
};



const Wallpaper: React.FC<{t: number}> = ({t}) => (
  <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: `linear-gradient(165deg, #0b1030 0%, #161a4a 45%, #2a1f66 100%)`}}>
    <div style={{position: 'absolute', width: 520, height: 520, left: -160, top: 380 + Math.sin(t * 0.4) * 8, borderRadius: '50%', background: 'radial-gradient(circle, rgba(139,123,255,0.55), rgba(139,123,255,0) 65%)'}} />
    <div style={{position: 'absolute', width: 420, height: 420, right: -170, top: 60, borderRadius: '50%', background: 'radial-gradient(circle, rgba(70,90,200,0.45), rgba(70,90,200,0) 65%)'}} />
  </div>
);

const VoicemailGlyph: React.FC<{size?: number; color?: string}> = ({size = 34, color = C.ink}) => (
  <svg width={size} height={size * 0.6} viewBox="0 0 50 30">
    <circle cx="12" cy="15" r="9" fill="none" stroke={color} strokeWidth="4" />
    <circle cx="38" cy="15" r="9" fill="none" stroke={color} strokeWidth="4" />
    <line x1="12" y1="24" x2="38" y2="24" stroke={color} strokeWidth="4" />
  </svg>
);

const StatusBar: React.FC<{time?: string}> = ({time}) => (
  <div style={{position: 'absolute', top: 22, left: 34, right: 30, display: 'flex', justifyContent: 'space-between', fontFamily: FONT_UI, fontSize: 17, fontWeight: 600, color: C.ink}}>
    <span>{time ?? ''}</span>
    <span style={{display: 'flex', gap: 6, alignItems: 'center'}}>
      <span style={{display: 'inline-flex', gap: 2, alignItems: 'flex-end'}}>
        {[6, 9, 12, 15].map((h) => (
          <span key={h} style={{width: 3.5, height: h, background: C.ink, borderRadius: 1}} />
        ))}
      </span>
      <span style={{width: 26, height: 13, border: `1.6px solid ${C.ink}`, borderRadius: 4, padding: 1.5, display: 'inline-block'}}>
        <span style={{display: 'block', width: '38%', height: '100%', background: C.ink, borderRadius: 1.5}} />
      </span>
    </span>
  </div>
);

const LockScreen: React.FC<{t: number}> = ({t}) => {
  const p = ep.phone;
  return (
    <>
      <Wallpaper t={t} />
      <StatusBar />
      <div style={{position: 'absolute', top: 70, width: '100%', textAlign: 'center', fontFamily: FONT_UI, color: C.ink}}>
        <div style={{fontSize: 20, fontWeight: 500, opacity: 0.85}}>{p.date_now}</div>
        <div style={{fontSize: 112, fontWeight: 600, letterSpacing: -3, lineHeight: 1.05}}>{p.time_now}</div>
      </div>
      {/* notification */}
      <div style={{position: 'absolute', left: 16, right: 16, top: 290, borderRadius: 26, padding: '16px 18px', background: 'rgba(22,24,58,0.72)', border: '1px solid rgba(255,255,255,0.10)', backdropFilter: 'blur(10px)', fontFamily: FONT_UI, color: C.ink, boxShadow: '0 8px 30px rgba(0,0,0,0.35)'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 10, fontSize: 15, opacity: 0.8, fontWeight: 600, letterSpacing: 0.3}}>
          <span style={{width: 30, height: 30, borderRadius: 8, background: C.violet_deep, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <VoicemailGlyph size={22} />
          </span>
          VOICEMAIL
          <span style={{marginLeft: 'auto', fontWeight: 500}}>now</span>
        </div>
        <div style={{fontSize: 21, fontWeight: 700, marginTop: 10}}>
          {p.caller_name} <span style={{fontWeight: 500, opacity: 0.7}}>({p.caller_label})</span>
        </div>
        <div style={{fontSize: 17, opacity: 0.85, marginTop: 3}}>New voicemail · {p.voicemail_length}</div>
        <div style={{display: 'inline-flex', alignItems: 'center', gap: 7, marginTop: 10, fontSize: 16, fontWeight: 700, color: C.amber, background: 'rgba(255,178,56,0.12)', border: `1px solid rgba(255,178,56,0.45)`, padding: '4px 10px', borderRadius: 9}}>
          <span style={{width: 7, height: 7, borderRadius: 4, background: C.amber, boxShadow: `0 0 8px ${C.amber}`}} />
          {p.voicemail_stamp}
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 14, left: '50%', width: 140, height: 5, marginLeft: -70, borderRadius: 3, background: 'rgba(255,255,255,0.75)'}} />
    </>
  );
};

const VoicemailScreen: React.FC<{t: number; playback: number; chars: number}> = ({t, playback, chars}) => {
  const p = ep.phone;
  const full = p.voicemail_transcript.join('\n');
  const shown = full.slice(0, Math.floor(chars));
  const bars = 46;
  const secs = Math.round(playback * 7);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg, #0a0e26 0%, #0f1434 100%)'}} />
      <StatusBar time={p.time_now} />
      <div style={{position: 'absolute', top: 64, left: 26, right: 26, fontFamily: FONT_UI, color: C.ink}}>
        <div style={{fontSize: 34, fontWeight: 800, letterSpacing: -0.5}}>Voicemail</div>
        <div style={{marginTop: 18, padding: '18px 18px 20px', borderRadius: 24, background: 'rgba(139,123,255,0.10)', border: '1px solid rgba(139,123,255,0.28)'}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
            <div style={{width: 52, height: 52, borderRadius: 26, background: 'linear-gradient(135deg,#3a3f6b,#23264a)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: 22}}>
              M
            </div>
            <div>
              <div style={{fontSize: 22, fontWeight: 700}}>{p.caller_name}</div>
              <div style={{fontSize: 15, opacity: 0.65}}>{p.number}</div>
            </div>
          </div>
          <div style={{display: 'inline-flex', alignItems: 'center', gap: 7, marginTop: 14, fontSize: 15, fontWeight: 700, color: C.amber}}>
            <span style={{width: 7, height: 7, borderRadius: 4, background: C.amber, boxShadow: `0 0 8px ${C.amber}`}} />
            {p.voicemail_stamp}
          </div>
          {/* waveform */}
          <div style={{display: 'flex', alignItems: 'center', gap: 3, height: 64, marginTop: 16}}>
            {Array.from({length: bars}).map((_, i) => {
              const h = 10 + Math.abs(Math.sin(i * 1.7) * 30 + Math.sin(i * 0.45) * 16);
              const played = i / bars < playback;
              const live = played && i / bars > playback - 0.06;
              return (
                <span key={i} style={{flex: 1, height: live ? h * (0.8 + 0.4 * Math.abs(Math.sin(t * 18 + i))) : h, borderRadius: 2, background: played ? C.violet : 'rgba(238,240,255,0.22)'}} />
              );
            })}
          </div>
          <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 10, fontSize: 15, opacity: 0.8, fontVariantNumeric: 'tabular-nums'}}>
            <span>0:0{secs}</span>
            <div style={{width: 46, height: 46, borderRadius: 23, background: C.violet, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 5}}>
              <span style={{width: 5, height: 18, background: '#0b0e26', borderRadius: 1}} />
              <span style={{width: 5, height: 18, background: '#0b0e26', borderRadius: 1}} />
            </div>
            <span>{p.voicemail_length}</span>
          </div>
        </div>
        <div style={{marginTop: 26, fontSize: 14, letterSpacing: 1.6, fontWeight: 700, opacity: 0.55}}>TRANSCRIPTION</div>
        <div style={{marginTop: 10, fontSize: 27, lineHeight: 1.3, fontWeight: 600, whiteSpace: 'pre-wrap', minHeight: 150}}>
          {shown}
          {chars > 0 && chars < full.length + 2 ? <span style={{opacity: Math.sin(t * 12) > 0 ? 1 : 0, color: C.violet}}>▍</span> : null}
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 14, left: '50%', width: 140, height: 5, marginLeft: -70, borderRadius: 3, background: 'rgba(255,255,255,0.75)'}} />
    </>
  );
};

const IncomingScreen: React.FC<{t: number}> = ({t}) => {
  const p = ep.phone;
  const pulse = 0.5 + 0.5 * Math.sin(t * 5);
  return (
    <>
      <Wallpaper t={t} />
      <div style={{position: 'absolute', inset: 0, background: 'rgba(5,7,20,0.35)'}} />
      <StatusBar time={p.time_now} />
      <div style={{position: 'absolute', top: 120, width: '100%', textAlign: 'center', fontFamily: FONT_UI, color: C.ink}}>
        <div style={{fontSize: 19, opacity: 0.75, fontWeight: 500}}>incoming call…</div>
        <div style={{fontSize: 62, fontWeight: 700, marginTop: 8, letterSpacing: -1}}>{p.caller_name}</div>
        <div style={{fontSize: 19, opacity: 0.7, marginTop: 4}}>
          {p.caller_label} · {p.number}
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 110, left: 0, right: 0, display: 'flex', justifyContent: 'space-around', fontFamily: FONT_UI, color: C.ink, fontSize: 16}}>
        <div style={{textAlign: 'center'}}>
          <div style={{width: 84, height: 84, borderRadius: 42, background: '#3b2636', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto'}}>
            <PhoneIcon rotate={135} color="#ff8a9a" />
          </div>
          <div style={{marginTop: 10, opacity: 0.8}}>Decline</div>
        </div>
        <div style={{textAlign: 'center'}}>
          <div style={{width: 84, height: 84, borderRadius: 42, background: C.violet, display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto', boxShadow: `0 0 ${20 + pulse * 30}px rgba(139,123,255,${0.5 + pulse * 0.4})`}}>
            <PhoneIcon color="#0b0e26" />
          </div>
          <div style={{marginTop: 10, opacity: 0.9, fontWeight: 600}}>Answer</div>
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 14, left: '50%', width: 140, height: 5, marginLeft: -70, borderRadius: 3, background: 'rgba(255,255,255,0.75)'}} />
    </>
  );
};

const OnCallScreen: React.FC<{t: number; callT: number; talking: number}> = ({t, callT, talking}) => {
  const p = ep.phone;
  const secs = Math.max(0, Math.floor(callT));
  const bars = 28;
  return (
    <>
      <Wallpaper t={t} />
      <div style={{position: 'absolute', inset: 0, background: 'rgba(5,7,20,0.55)'}} />
      <StatusBar time={p.time_now} />
      <div style={{position: 'absolute', top: 110, width: '100%', textAlign: 'center', fontFamily: FONT_UI, color: C.ink}}>
        <div style={{width: 120, height: 120, borderRadius: 60, margin: '0 auto', background: 'linear-gradient(135deg,#3a3f6b,#23264a)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 52, fontWeight: 700, boxShadow: `0 0 ${20 + 40 * talking}px rgba(139,123,255,${0.3 + 0.5 * talking})`}}>M</div>
        <div style={{fontSize: 56, fontWeight: 700, marginTop: 18, letterSpacing: -1}}>{p.caller_name}</div>
        <div style={{fontSize: 24, opacity: 0.8, marginTop: 6, fontVariantNumeric: 'tabular-nums'}}>
          {Math.floor(secs / 60)}:{String(secs % 60).padStart(2, '0')}
        </div>
      </div>
      {/* the caller's voice */}
      <div style={{position: 'absolute', left: 40, right: 40, top: 420, height: 90, display: 'flex', alignItems: 'center', gap: 4}}>
        {Array.from({length: bars}).map((_, i) => {
          const env = Math.sin((i / (bars - 1)) * Math.PI);
          const h = 6 + talking * env * (20 + 50 * Math.abs(Math.sin(t * 14 + i * 1.3) * Math.sin(t * 5.3 + i * 0.7)));
          return <span key={i} style={{flex: 1, height: h, borderRadius: 3, background: talking > 0.05 ? C.violet : 'rgba(238,240,255,0.3)'}} />;
        })}
      </div>
      <div style={{position: 'absolute', left: 40, right: 40, top: 560, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', rowGap: 26, fontFamily: FONT_UI, color: C.ink, fontSize: 15, textAlign: 'center'}}>
        {['mute', 'keypad', 'speaker'].map((k) => (
          <div key={k}>
            <div style={{width: 72, height: 72, borderRadius: 36, margin: '0 auto', background: k === 'speaker' ? 'rgba(238,240,255,0.85)' : 'rgba(238,240,255,0.14)'}} />
            <div style={{marginTop: 8, opacity: 0.8}}>{k}</div>
          </div>
        ))}
      </div>
      <div style={{position: 'absolute', bottom: 60, left: '50%', marginLeft: -42, width: 84, height: 84, borderRadius: 42, background: '#e5485d', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <PhoneIcon rotate={135} color="#fff" />
      </div>
      <div style={{position: 'absolute', bottom: 14, left: '50%', width: 140, height: 5, marginLeft: -70, borderRadius: 3, background: 'rgba(255,255,255,0.75)'}} />
    </>
  );
};

export const PhoneIcon: React.FC<{rotate?: number; color?: string; size?: number}> = ({rotate = 0, color = C.ink, size = 38}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" style={{transform: `rotate(${rotate}deg)`}}>
    <path fill={color} d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z" />
  </svg>
);

export const Phone: React.FC<Props> = ({mode, t, playback = 0, transcriptChars = 0, screenOn = 1, callT = 0, talking = 0, style}) => (
  <div style={{position: 'absolute', width: PHONE_W, height: PHONE_H, borderRadius: 62, background: 'linear-gradient(145deg,#2a2b33,#0d0d12 40%,#1b1c22)', boxShadow: '0 30px 60px rgba(0,0,0,0.55), inset 0 0 0 2px rgba(255,255,255,0.08)', ...style}}>
    <div style={{position: 'absolute', inset: 12, borderRadius: 50, overflow: 'hidden', background: '#000'}}>
      <div style={{position: 'absolute', inset: 0, opacity: screenOn}}>
        {mode === 'lock' && <LockScreen t={t} />}
        {mode === 'voicemail' && <VoicemailScreen t={t} playback={playback} chars={transcriptChars} />}
        {mode === 'incoming' && <IncomingScreen t={t} />}
        {mode === 'oncall' && <OnCallScreen t={t} callT={callT} talking={talking} />}
      </div>
      {/* dynamic island + glass sheen */}
      <div style={{position: 'absolute', top: 14, left: '50%', width: 110, height: 32, marginLeft: -55, borderRadius: 16, background: '#000'}} />
      <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(125deg, rgba(255,255,255,0.10) 0%, rgba(255,255,255,0) 35%, rgba(255,255,255,0) 70%, rgba(255,255,255,0.04) 100%)', pointerEvents: 'none'}} />
    </div>
  </div>
);
