# Plot Switch Ep. 01: sources and fact-check

**Episode:** What If Earth Stopped Spinning in One Second?
**Status:** Facts checked on 2026-12-09, before the render.

The visuals are an **illustrated thought experiment**, not a numerical simulation. On screen, the only numbers are the ground speeds and circle lengths below. No wind speed is stated or implied.

## Claims in the script and on screen

| # | Claim (script / graphic) | Check | Result |
|---|---|---|---|
| 1 | "At the equator, you're already moving east at about one thousand and forty miles an hour" / **Ground speed at equator: ~1,040 mph** | Equatorial radius 6,378.137 km (NASA Earth Fact Sheet). Sidereal rotation 23.9345 h (NASA comparison fact sheets, Britannica). v = 2πR / T = 1,674.4 km/h = **1,040.4 mph** | ✅ "~1,040 mph" is correct. Popular sources round it to "about 1,000 mph". Astronomy.com gives ≈1,036 × cos(latitude) mph. |
| 2 | Earth spins **east** | Earth rotates west → east (prograde), which is why the Sun rises in the east. | ✅ |
| 3 | "You don't feel it because the ground and the air around you are moving too" | Constant velocity can't be felt; only changes in velocity can. The ground, the atmosphere and you share the same rotation. | ✅ (simplified) |
| 4 | "Only the solid Earth is forced to stop … the air and loose objects don't stop with it. They keep moving east at first. That's inertia." | Newton's first law: objects keep their velocity unless a net force acts. Sources on this thought experiment agree that the atmosphere and anything not fixed to bedrock would keep moving east relative to a halted surface. | ✅ Shown only as arrows and sliding objects, **with no speed values**. No people appear. |
| 5 | Ground-speed counter drops from 1,040 to 0 mph "in one second" | This is the premise of the thought experiment, not a physical prediction. The counter is labelled **GROUND SPEED** ("solid Earth at the equator"). It does not show wind speed. | ✅ It is clearly the hypothetical. |
| 6 | Toy car brakes and the block slides forward until the bumper stops it | Textbook inertia example (the seat-belt analogy). The motion is keyframed as an illustration, not physically simulated. | ✅ |
| 7 | "The closer you are to the poles, the slower the surface was moving" / **60°N ≈ 520 mph** | v(φ) = v_eq · cos φ = 1,040.4 × cos 60° = **520.2 mph** | ✅ |
| 8 | "A point near the equator travels a much bigger circle in the same time" / **Equator: 24,901 mi around**, **60°N: ~12,450 mi around**, **one turn ≈ 23 h 56 min** | 2πR = 40,075 km = **24,901 mi**. At 60°N: 24,901 × cos 60° = **12,451 mi**. The sidereal day is 23 h 56 min 4 s. | ✅ The on-screen "23 h 56 min" is the sidereal day (one turn relative to the stars), which is the period used for the speeds. |
| 9 | "Gravity wouldn't switch off. What changed was the ground's motion, not Earth's pull." | Gravitational attraction depends on Earth's mass and distance, not on its spin. | ✅ Nuance kept out of the script: with no spin, the small centrifugal effect (0.034 m/s² at the equator, about 0.3% of g) would vanish, so apparent weight at the equator would rise very slightly. Earth's pull itself would not change. |

## References

- NASA NSSDC, *Earth Fact Sheet*: https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html (equatorial radius 6,378.137 km). The sidereal rotation period of 23.9345 h appears in NASA's comparison fact sheets, for example https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html.
- Britannica, *Earth: Basic planetary data*: https://www.britannica.com/place/Earth/Basic-planetary-data (sidereal day 23.9345 h)
- Astronomy.com, *What would happen if Earth stopped spinning?*: https://www.astronomy.com/science/what-would-happen-if-earth-stopped-spinning/ (speed ≈ 1,036 × cos latitude mph; unanchored objects and air keep moving)
- BBC Sky at Night, *Why can't we feel Earth spinning?*: https://www.skyatnightmagazine.com/space-science/why-cant-we-feel-earth-spinning (constant motion isn't felt)
- Space.com, *What would happen if Earth stopped spinning?*: https://www.space.com/what-would-happen-if-earth-stopped-spinning
- OpenStax, *University Physics Vol. 1*, §5.2 Newton's First Law: https://openstax.org/books/university-physics-volume-1/pages/5-2-newtons-first-law

Note: the build container could not open nasa.gov or openstax.org directly. Its network policy blocks those hosts. The values were confirmed through search-index snapshots of the pages listed above and recomputed from first principles. The calculation is shown in the next section so it can be re-checked.

## Calculations

```
R_eq = 6378.137 km, T_sid = 23.9345 h
v_eq = 2π·6378.137 / 23.9345 = 1674.36 km/h = 1040.40 mph
v(60°) = 1040.40 · cos 60° = 520.20 mph
C_eq = 2π·6378.137 km = 40,075 km = 24,901 mi;  C(60°) = 12,451 mi
a_c(eq) = ω²R = (2π / 86,164 s)² · 6,378,137 m = 0.0339 m/s²  (≈0.35% of 9.78 m/s²)
```

## Assets and licences

| Asset | Source | Licence |
|---|---|---|
| Dr. Glitch | Creator-supplied reference PNG (`presenter/dr_glitch_reference.png`) | Creator's own |
| Voice | Kokoro-82M v1.0 preset voice `am_michael` (kokoro-onnx) | Apache-2.0. This is a stock preset voice, not a clone. |
| City, street and toy-car 3D | Built procedurally in Blender 4.2 (`scenes_blender.py`) | Original |
| Globe land shapes | Natural Earth 1:50m land (`assets/geo/ne_50m_land.geojson`) | Public domain |
| Music and sound effects | Synthesised in `plot_switch/audio.py` | Original |
| Fonts | Montserrat (`assets/fonts/OFL-Montserrat.txt`) | SIL OFL 1.1 |
| Transcription QA | openai-whisper `small.en`, used locally | MIT |

No footage, audio, logo or UI from the reference clip or from any platform was used.
