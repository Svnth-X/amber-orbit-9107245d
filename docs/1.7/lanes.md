# Local lane effects in 1.7.0

The [local player](../../runtime/fnfmodtest_loader.luau) reads the selected difficulty's `gameplay` rules. The counts below come from the 113 charts in `build/parity-wave2-1.6.1/packs`. The [lane audit](../research/2026-12-17/03-modcharts-lanes.md) identifies the original scripts and the gaps in that export.

| Rule | Charts | Local presentation |
| --- | ---: | --- |
| `hideOpponent` | 25 | Hide opponent receptors, heads and sustains with an independent alpha multiplier. Keep the notes available to singing and health callbacks. |
| `centered` | 3 | Use middle scroll for the song's layout. Preserve the user's choice to show opponents on middle scroll. Furdevil adds 4 px to the player bank. |
| `laneWave` | 1 | Se Busca moves both banks vertically from 35,034.483 ms up to, but excluding, 44,830.401 ms. The wave starts with the change to 196 BPM. |
| `laneShake` | 3 | Shatan and Shatanr move the player bank in short impulses. Stationary frames return each lane to its current base position. |
| `lightPulse` | 5 | Simpgirl's `Stahen0` cues restart a white underlay behind the notes and HUD. Each pulse fades linearly to zero over 200 ms of song time. |

## How the effects compose

`LaneEffects.plan` runs after `StageScenery.prepare`. The converter gates `hideOpponent` and `centered` on the selected scripts. The loader also checks the source chart hash for Furdevil's shift, Se Busca's wave, Shatan's shake and each pulse profile. It restores the user's `Middlescroll` setting as soon as the song has copied the settings, including on load failure.

The existing `prepareSourcePlayerAlpha` callback samples `nowMs` once per update. A pause holds the current sample. A seek recomputes the effect at the destination, including earlier tempo segments. Reduced motion settles wave and shake and hides the pulse. The camera flash preference also suppresses the pulse. Centering, opponent hiding and Furdevil's fixed shift remain active.

The renderer computes note travel from the receptor's raw `x` and `y`. It then adds each sprite's offsets. Giving the receptor and its heads and tails the same offset keeps them aligned through holds. Se Busca uses `10 * cos((ms / 900 * (bpm / 50) + lane * 0.25) * pi)` with lanes 0 through 3 for the opponent and 4 through 7 for the player.

The player releases its offsets when a sprite leaves the active set or changes lanes. It checks the installed value before removal so a later owner keeps its changes. The results path clears the effects before the delayed Stop. The existing `source-player-alpha` teardown step retries incomplete removal and handles interrupted startup.

## Yerman HUD opacity

The loader accepts `PFN HUD Alpha` from the [paired event export](events.md#renderer-handoff) with `quadIn` easing and the `H_HUD_BYE` source hash `ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b`. The timeline counts each local cue once. The paired `Afternight HUD Fade` and `Afternight HUD Alpha` actions control the widgets independently.

Each active receptor, head, sustain and tail gets one rendered multiplier. Both banks use the HUD curve. Player sprites also use Yuh's `sineOut` curve. This keeps independent dimming, `shareAlpha=false` notes and opponent hiding intact. A new cue starts at the previous curve's value at that instant. Zero-duration cues apply immediately in timeline order. Seeking before song time zero returns the HUD multiplier to 1 and preserves Yuh's initial player hide.

In the Verbalase fixture, an undimmed receptor reached 0.3 at 66.8 s, 0.475 at 67.0 s and 1 at 67.2 s. A receptor starting at 0.25 returned to 0.25. With `hideOpponent` enabled, the opponent bank stayed hidden throughout the recovery.

## Recovering missing source parameters

Shatan's converted rows supply the four transition times. `shatanScript.lua` supplies the bounds and the shared chance of an impulse. Each player lane gets separate integer offsets on both axes when the roll succeeds.

| First step | Offset on each axis | Chance |
| ---: | ---: | ---: |
| 1 | −1 to 2 px | 1 in 5 |
| 1024 | −2 to 3 px | 1 in 4 |
| 1296 | −3 to 5 px | 1 in 2 |
| 1536 | −1 to 5 px | 1 in 6 |

The last exported zero marks the switch to the fourth phase. The local player uses a deterministic roll every 1/60 second of song time so a replay or seek restores the same positions. The original rolls once per rendered update, so individual random frames will differ.

Simpgirl's export retains `Add Camera Zoom` with arguments `0.02, 0` at the pulse times. It omits the first `gaz` argument, which selects 5% or 10% white. `LaneEffects.brightPulses` records the inclusive ranges of 10% pulses after combining equal-time duplicates. It uses the original event order when `gaz` and `Stahen0` share a timestamp. A count mismatch disables that profile and sets `lightPulseError`. If the converter changes these cues, compare the profiles against the source again.

## Verification

Run `python -B -m unittest discover -s tests -p test_lane_effects_170.py -v`. The eight headless tests exercise settings restoration, Yuh's reveal, sprite reuse, wave boundaries and rate changes, all four shake phases, pause, seek, reduced motion, results, replay and failed setup or cleanup. The source comparison reads the local Simpgirl files and checks the times and intensities of all 1,495 distinct pulses across the five converted charts. It skips when the source or converted pack is absent.

`python -B -m unittest tests.test_hud_170 -v` passed seven offline tests. They cover all 26 converted HUD cues on 12 Yerman charts, interrupted fades, equal timestamps, negative seeks, replacement sprites, invalid cues and cleanup. The fixture samples the loader's rendered alpha with local sprite doubles. Widget transitions across skin changes and world-space ratings still need visual checks.

These checks use local renderer fixtures. Actual screen composition, touch alignment, opponent splashes and lane backgrounds still need visual verification. The five rules do not describe Shatan's bank swap, Detrás's lane entrance or additional hide and center requests missing from the export.
