"""Synthesise every sound effect and ambience bed procedurally (original audio, no samples).

Writes 48 kHz WAVs to public/audio/sfx/ (shared by every episode):
  vibrate.wav   phone buzzing on a wooden desk (two pulses)
  tap.wav       soft screen tap
  chime.wav     soft two-tone lift chime
  doors.wav     lift doors sliding open
  light_on.wav  relay click + fluorescent tube warming up
  amb_room.wav  rain on the window + low room tone (bedroom)
  amb_hall.wav  ventilation hum + muffled rain (hallway)
"""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
OUT = Path(__file__).resolve().parent.parent / "public/audio/sfx"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(d * SR)) / SR


def bandpass(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lowpass(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, fs=SR, output="sos"), x)


def highpass(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=SR, output="sos"), x)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def fade(x, fin=0.01, fout=0.05):
    n_in, n_out = int(fin * SR), int(fout * SR)
    env = np.ones_like(x)
    if n_in:
        env[:n_in] = np.linspace(0, 1, n_in)
    if n_out:
        env[-n_out:] = np.linspace(1, 0, n_out)
    return x * env


def write(name, x):
    sf.write(OUT / name, x.astype(np.float32), SR, subtype="PCM_16")
    print(f"{name:14s} {len(x) / SR:5.2f}s")


def pink(n):
    w = rng.standard_normal(n)
    b, a = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


# --- vibrate: motor buzz (~165 Hz, slight wobble) rattling on wood -----------------
def buzz(d):
    tt = t(d)
    f = 165 + 4 * np.sin(2 * np.pi * 6 * tt)
    ph = 2 * np.pi * np.cumsum(f) / SR
    motor = np.sign(np.sin(ph)) * 0.6 + np.sin(2 * ph) * 0.3
    rattle = bandpass(rng.standard_normal(len(tt)), 900, 3500) * (0.5 + 0.5 * np.sign(np.sin(ph)))
    x = lowpass(motor, 1400) + 0.18 * rattle
    body = bandpass(x, 90, 260) * 1.2  # desk resonance
    return fade(x * 0.6 + body, 0.012, 0.03)


gap = np.zeros(int(0.17 * SR))
vib = np.concatenate([buzz(0.42), gap, buzz(0.42)])
write("vibrate.wav", norm(vib, 0.85))

# --- tap ------------------------------------------------------------------------------
tap = bandpass(rng.standard_normal(int(0.04 * SR)), 1500, 6000) * np.exp(-t(0.04) * 160)
write("tap.wav", norm(tap, 0.5))

# --- chime: two soft bell tones (E5 then C5) with inharmonic partials --------------------
def bell(f0, d=2.2):
    tt = t(d)
    x = np.zeros_like(tt)
    for mult, amp, dec in [(1, 1, 2.2), (2.01, 0.35, 3.5), (2.76, 0.18, 5), (4.07, 0.08, 7)]:
        x += amp * np.sin(2 * np.pi * f0 * mult * tt) * np.exp(-tt * dec)
    return fade(x, 0.004, 0.2)


ch = np.zeros(int(2.8 * SR))
b1, b2 = bell(659.25), bell(523.25)
ch[: len(b1)] += b1
o = int(0.42 * SR)
ch[o : o + len(b2)] += b2 * 0.9
write("chime.wav", norm(ch, 0.6))

# --- doors: rolling slide, rising then settling --------------------------------------------
dd = 1.6
tt = t(dd)
env = np.clip(np.sin(np.pi * np.clip(tt / 1.3, 0, 1)), 0, 1) ** 1.5
roll = bandpass(pink(len(tt)), 120, 900) * env
whir = np.sin(2 * np.pi * (70 + 30 * tt) * tt) * env * 0.3
thunk = np.zeros_like(tt)
k = int(1.3 * SR)
thunk[k:] = lowpass(rng.standard_normal(len(tt) - k), 180) * np.exp(-(tt[k:] - 1.3) * 30) * 2
write("doors.wav", norm(fade(roll + whir + thunk, 0.02, 0.1), 0.6))

# --- light_on: relay click + fluorescent hum with two flickers ----------------------------------
ld = 2.0
tt = t(ld)
click = np.zeros_like(tt)
cl = bandpass(rng.standard_normal(int(0.02 * SR)), 800, 7000) * np.exp(-t(0.02) * 300)
click[: len(cl)] += cl * 1.5
click[int(0.32 * SR) : int(0.32 * SR) + len(cl)] += cl
hum = sum(np.sin(2 * np.pi * 100 * h * tt) / h for h in (1, 2, 3, 5)) * 0.25
gate = np.ones_like(tt) * 0.0
for a, b in [(0.0, 0.08), (0.32, 0.4), (0.5, 2.0)]:
    gate[int(a * SR) : int(b * SR)] = 1
gate = lowpass(gate, 60, 2) * np.exp(-tt * 0.6)
buzzing = bandpass(rng.standard_normal(len(tt)), 2000, 6000) * 0.05 * gate
write("light_on.wav", norm(fade(click + hum * gate + buzzing, 0.001, 0.4), 0.55))

# --- ambience beds (40 s, longer than the episode) -------------------------------------------------
AD = 40.0
n = int(AD * SR)
tt = t(AD)

# rain on glass: soft hiss + individual droplet ticks + slow gusts
hiss = bandpass(pink(n), 700, 7000) * 0.35
gust = 0.75 + 0.25 * np.sin(2 * np.pi * tt / 9.0 + 1.0) * np.sin(2 * np.pi * tt / 3.7)
drops = np.zeros(n)
for _ in range(int(AD * 38)):
    p = rng.integers(0, n - 2000)
    L = int(rng.uniform(0.004, 0.012) * SR)
    f = rng.uniform(2500, 6500)
    tl = np.arange(L) / SR
    tick = np.sin(2 * np.pi * f * tl) * np.exp(-tl * rng.uniform(300, 700))
    drops[p : p + L] += tick * rng.uniform(0.05, 0.3)
rain = (hiss + drops) * gust
room = lowpass(np.cumsum(rng.standard_normal(n)) * 0.002, 220)
room = highpass(room, 25)
amb_room = norm(rain, 0.5) + norm(room, 0.25)
write("amb_room.wav", norm(fade(amb_room, 0.5, 0.5), 0.5))

# hallway: ventilation + 50/100 Hz hum + rain heard through the walls
vent = bandpass(pink(n), 80, 600) * 0.6
mains = sum(np.sin(2 * np.pi * 50 * h * tt) / (h * h) for h in (1, 2, 3, 4)) * 0.12
muffled = lowpass(rain, 700) * 0.8
amb_hall = norm(vent, 0.35) + mains + norm(muffled, 0.25)
write("amb_hall.wav", norm(fade(amb_hall, 0.5, 0.5), 0.5))

# --- keys: a few metallic clinks (inharmonic partials, fast decay) -------------------------------
kd = 0.9
keys = np.zeros(int(kd * SR))
for j in range(7):
    at = int(rng.uniform(0.0, 0.55) * SR)
    L = int(0.25 * SR)
    tl = np.arange(L) / SR
    f0 = rng.uniform(2200, 4200)
    clink = sum(np.sin(2 * np.pi * f0 * m * tl) * a for m, a in [(1, 1), (1.47, 0.6), (2.09, 0.4), (2.71, 0.25)])
    clink *= np.exp(-tl * rng.uniform(25, 45)) * rng.uniform(0.4, 1)
    keys[at: at + L] += clink[: len(keys) - at]
write("keys.wav", norm(highpass(keys, 1200), 0.45))

# --- door_open: latch clack, then a soft air swell as the door swings ------------------------------
dd = 1.3
tt = t(dd)
latch = np.zeros_like(tt)
cl = bandpass(rng.standard_normal(int(0.03 * SR)), 600, 4000) * np.exp(-t(0.03) * 180)
latch[: len(cl)] += cl * 1.6
latch[int(0.09 * SR): int(0.09 * SR) + len(cl)] += cl * 0.9
swell = bandpass(pink(len(tt)), 150, 1500) * np.clip(np.sin(np.pi * np.clip((tt - 0.1) / 1.1, 0, 1)), 0, 1) * 0.5
creak = np.sin(2 * np.pi * (180 + 60 * np.sin(tt * 3)) * tt) * np.exp(-((tt - 0.45) / 0.18) ** 2) * 0.08
write("door_open.wav", norm(fade(latch + swell + creak, 0.001, 0.2), 0.55))

# --- button: lift call button press + soft confirmation beep ---------------------------------------
bd = 0.5
tt = t(bd)
press = np.zeros_like(tt)
cl = bandpass(rng.standard_normal(int(0.012 * SR)), 1500, 8000) * np.exp(-t(0.012) * 400)
press[: len(cl)] += cl
beep = np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt * 9) * (tt > 0.05) * 0.35
write("button.wav", norm(fade(press + beep, 0.001, 0.1), 0.5))

# ===== Episode 2 =====================================================================================
# --- call_connect: two-tone "call connected" chirp -------------------------------------------------
tt = t(0.45)
cc = np.where(tt < 0.12, np.sin(2 * np.pi * 880 * tt), 0) + np.where((tt > 0.16) & (tt < 0.3), np.sin(2 * np.pi * 1320 * tt), 0)
write("call_connect.wav", norm(lowpass(fade(cc, 0.003, 0.1), 3400), 0.4))

# --- static: phone-line crackle swelling then settling ---------------------------------------------
sd = 1.6
tt = t(sd)
st = bandpass(rng.standard_normal(len(tt)), 400, 3200) * 0.4
crack = (rng.random(len(tt)) > 0.9985) * rng.uniform(-1, 1, len(tt))
st += bandpass(crack, 800, 4000) * 3
st *= np.clip(np.sin(np.pi * tt / sd), 0, 1) ** 0.5
write("static.wav", norm(fade(st, 0.05, 0.3), 0.45))

# --- footsteps: eight steps on concrete with stairwell slap-back ------------------------------------
fd = 4.0
steps = np.zeros(int(fd * SR))
for k in range(8):
    at = int((0.15 + k * 0.46 + rng.uniform(-0.03, 0.03)) * SR)
    L = int(0.12 * SR)
    tl = np.arange(L) / SR
    heel = lowpass(rng.standard_normal(L), 900) * np.exp(-tl * 55) * 1.4
    scuff = bandpass(rng.standard_normal(L), 1500, 5000) * np.exp(-tl * 30) * 0.25
    s = (heel + scuff) * rng.uniform(0.75, 1.0)
    steps[at: at + L] += s[: len(steps) - at]
echo = np.zeros_like(steps)
d1 = int(0.085 * SR)
echo[d1:] = steps[:-d1] * 0.35
write("footsteps.wav", norm(fade(steps + lowpass(echo, 1800), 0.01, 0.3), 0.55))

# --- rustle: kraft paper / parcel handling ----------------------------------------------------------
rd = 1.0
tt = t(rd)
rs = bandpass(rng.standard_normal(len(tt)), 1200, 7000)
env = np.abs(np.convolve(rng.standard_normal(len(tt)) > 1.8, np.ones(int(0.03 * SR)) / (0.03 * SR), mode="same"))
write("rustle.wav", norm(fade(rs * (0.15 + env * 3) * np.exp(-tt * 1.2), 0.02, 0.2), 0.45))

# --- robot_wake: servo whirr rising, a soft power-on tone and two beeps -----------------------------
wd = 1.6
tt = t(wd)
f = 180 + 520 * np.clip(tt / 0.7, 0, 1) ** 1.5
servo = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 * np.exp(-((tt - 0.4) / 0.35) ** 2)
servo = lowpass(servo, 2500)
power = np.sin(2 * np.pi * (220 + 440 * np.clip(tt - 0.6, 0, 0.4) / 0.4) * tt) * ((tt > 0.6) & (tt < 1.05)) * 0.25
b = np.zeros_like(tt)
for at in (1.12, 1.3):
    m = (tt > at) & (tt < at + 0.08)
    b += np.sin(2 * np.pi * 1760 * tt) * m * 0.35
write("robot_wake.wav", norm(fade(servo + power + b, 0.01, 0.15), 0.5))

# --- robot_beep: two quick chirps --------------------------------------------------------------------
tt = t(0.35)
bb = np.sin(2 * np.pi * 1568 * tt) * (tt < 0.07) + np.sin(2 * np.pi * 2093 * tt) * ((tt > 0.12) & (tt < 0.19))
write("robot_beep.wav", norm(fade(bb, 0.002, 0.05), 0.35))
