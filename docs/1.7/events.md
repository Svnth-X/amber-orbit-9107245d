# Visual events in 1.7.0

The chart exporter pairs every reviewed `HUD bye bye` cue with a widget action and a separate multiplier for both note banks. Both players consume the multiplier. Verbalase requests a return to full opacity at 66.8 seconds.

## Verbalase and the other Yerman charts

`yerman/mods/custom_events/HUD bye bye.lua` lines 1–5 use one `hudTween` on `camHUD` with `quadIn` easing. `verbbg.lua` lines 11–20 independently hide the opponent bank and selected widgets. Restoring the camera multiplier to 1 must preserve those choices.

| Verbalase time in ms | Target opacity | Duration in seconds | Native widget action |
| ---: | ---: | ---: | --- |
| 27600 | 0 | 0.1 | `Afternight HUD Fade`, false |
| 28400 | 1 | 0.4 | `Afternight HUD Fade`, true |
| 64000 | 0.3 | 0.3 | `Afternight HUD Alpha`, 0.3 |
| 66800 | 1 | 0.4 | `Afternight HUD Fade`, true |

The white `Camera Flash` at 64000 ms stays on the overlay. With an undimmed base, the expected note multiplier is 0.3 at 66800 ms, 0.475 at 67000 ms and 1 at 67200 ms. A base of 0.25 should finish at 0.25. A hidden bank should stay hidden.

The 12 playable Normal charts have 26 cues. Verbalase has four. 12am, Adspace, Chromokopia, Contrast, Crypwalk, Devilkid, Dogshi, KidNPlay, Mono, Nova and Yuno each have two. The [Yerman audit](../research/2026-12-17/05-yerman.md) explains the pack selection, including Pour's missing audio.

### Renderer handoff

Each top-level `pfnEvents` entry uses song milliseconds for `time`, the name `PFN HUD Alpha` and `params` of `[targetAlpha, durationSeconds, "quadIn", sourceSha256]`. The source hash is `yerman_effects.H_HUD_BYE`, `ef8b754186042adc26e4134d4dc8737af60cc1623ac57a196f7188c7d5e3b05b`. The converter counts one source delivery under `pfnEvents` and records both outputs in `delivery`. Direct chart input named `PFN HUD Alpha` cannot create this track.

- Prepare the curve before the first frame. Start at 1 and sample the prior curve at each new cue. For normalized progress `u` clamped to 0–1, use `from + (target - from) * u²`. A zero duration applies the target immediately. Evaluate against song time on seeks and rate changes.
- Apply the factor once to each receptor, head, sustain and tail on both sides, including new notes and `shareAlpha=false`. Compose it with independent side visibility, base opacity and Yuh's `PFN Player Alpha`. Remove the run's own factor on Stop, failed start and replay.
- In rehearsal, read the local curve for lane opacity. Keep standalone `Afternight HUD Fade` and `Afternight HUD Alpha` on widgets. Reading both the widget action and the local factor into lane opacity would double the effect. Keep overlay `Afternight Fade` separate from stage `Afternight Fade Underlay`.
- The native widget actions approximate camera opacity. The [HUD supplement](../fixes/2026-12-17-alpha-events.md#final-assessment-after-the-hud-supplement) describes the remaining issues with overlapping widget fades, skin replacement and world-space ratings. Avoid applying a second widget multiplier over an active native fade.

`convert_psych_chart` selects `split_hud=True` for the Yerman adapter. The standalone adapter defaults to the earlier native-only output required by `tests/test_event_adapters.py`. That legacy output still has the fractional restore limitation. `Afternight Game Alpha`, `Afternight Strums Alpha` and `Afternight Strums Side Alpha` write absolute receptor values. They cannot preserve the independent bases described in the [alpha investigation](../fixes/2026-12-17-alpha-events.md).

## Reusable native effects

The first Studio check of Mens Finale showed black behind the notes at 145 seconds even though a fire frame was active. `yen/assets/shared/data/mens-finale/script.hx` lines 320–349 hide the game camera at 109776.536 ms and put the interlude on the HUD. Lines 350–363 start the one-second player lane reveals at 131396.648 ms with a 100 ms delay per lane. Lines 389–415 set the fire rate to 5, set its opacity to 0.25 and restore the game camera. Both exported difficulties now clear the blackout at 134413.408 ms before the flash. The loader and rehearsal use a linear per-lane multiplier for that script. The source's character movement and opponent repositioning remain separate.

The [event inventory](../research/2026-12-17/04-event-routing.md) lists the source names and routes. The [native ordering review](../research/2026-12-17/14-native-contracts.md) explains why two actions at one timestamp can arrive in either order. These mappings use the supplied scripts as data. Paths below start at the named pack.

| Source and evidence | Exported action and limits |
| --- | --- |
| Sweet Business Buck, `assets/shared/data/sweet-business/scripts/script.hx` lines 22–27 | One `Afternight Flash Underlay` in black at 0 ms for 10 seconds replaces the competing blackout and reveal. The converter checks both script and chart hashes. The native flash preference applies. Blur and `viewZoom` remain separate. |
| Nocturnal Protocol Hard, `custom_events/BlackScreen.lua` lines 12–31 and the chart's two `off` entries at 156631.578947368 ms | The final `blackFadeOut` request wins at 0.2 seconds. All 30 inputs remain in the report with 29 native underlay actions and one superseded cue. Opposite directions and instant assignments have distinct semantics. Native easing and placement below the health bar remain approximations. |
| Game Guardians Normal, `data/game-guardians/effects.lua` lines 1–5 and 14–22 | `Afternight Fade` covers the screen for the 9-second opening reveal and the 0.1-second blackout at step 2256 (199542.857 ms). This requires the reviewed Normal chart and script. The script-only fixture keeps the earlier underlay fallback. Native easing approximates `sineInOut`. |
| `custom_events/Flash Camera.lua` in Miku lines 4–16, Game Guardians lines 1–12 and Yen lines 4–14 | The ten white stage sprites use `Afternight Flash Underlay`. Miku has eight selector-1 cues, Game Guardians and Sweet Business have one each. The scripts add a foreground stage sprite without selecting a different camera. Stage placement is an inference from those calls. |
| Miku `Custom Flash.lua` lines 4–17, Yerman `Camera Flash.lua` lines 1–12 and Pibby `flash.lua` lines 1–16 | Their explicit `other` camera keeps the screen `Afternight Flash` route. Miku has three white `Custom Flash` cues. Pibby's additive blend remains approximate. |
| Codename `Camera Flash` | `Afternight Flash` and `Afternight Flash Underlay` each have a `Reverse` alias. The existing conversion retains camera, direction and RGB, including 88 Kora reverse cues. |

The remaining same-time fade pairs are identical immediate 0.5 underlays at 0 ms in Bullshit, IWANNAHANGMYSLF, Painless and Shrimpfatuated. Simpgirl's `stahenrule.stahen` lines 165–175 change stage darkness. Bullshit's character tint and bloom still need separate effects. Friedrice Buck keeps the 0 ms blackout and step-1 reveal at 115.385 ms. Yuh keeps its player-only `sineOut` reveal and its `zoomIn` completion reset.

Slitherman's `stages/slitherbg.hx` lines 72–77 and 116–128 hide receptors and reveal them over 1.2 seconds with `quadOut` at step 66. That target needs a receptor-only factor. Reusing the entire HUD or player-only track would change other elements. The supplied `Health Bar Transition.lua` is empty. Aura's `zoom out` has no supplied handler.

## Yerman camera transitions

The camera changes require the matching stage script and chart hashes, tempo and stage zoom. The three reviewed charts use constant tempo. The [native zoom contract](../research/2026-12-17/14-native-contracts.md) takes a duration in steps, so a timed transition uses `seconds × BPM / 15` without rounding to a whole step.

| Chart | Active chart export | Source evidence under `yerman/mods` |
| --- | --- | --- |
| 12am Normal | Both `cubeInOut` legs now last 10 seconds each at 98 BPM. The first starts at 0 ms and the second at 10000 ms. `Codename Camera Bop` keeps the song's very large `beatsPerZoom` interval across all three `camZooming` toggles when the song script hash matches. The later relative changes still target 1.333333 at 78367.347 ms and 1 at 97959.184 ms. | `stages/12am.hx` lines 30–46, `data/12am/12am.lua` lines 7–9 and `custom_events/CamZoom Change.lua` lines 1–9 |
| Bl3h Normal | `circInOut` now lasts 0.5 and 0.2 seconds at 103 BPM. The white half-second flash at the existing 9300 ms intro boundary uses the game underlay. | `stages/josee.hx` lines 28–38, 77–83 and 101–150 |
| Yuh Normal | The 28000 ms `zoomIn` retains the ninth parameter `1.041667`, the stage-relative default after completion. The later transient zooms and cancellation use `renderedZoom`. | `stages/fuegobg.lua` lines 76–121 |

Bl3h starts the return when `crouch` finishes. `characters/joseeSpr.json` lines 14–24 specify 15 fps, and `images/characters/joseeyeah.xml` lines 6–21 contain 16 frames. Those files do not establish the exact completion callback time on the selected 3D rig. The existing +500 ms return and +850 ms camera release remain approximations. The character displacement, stun and animation suffix need a separate actor implementation.

### Current zoom and cancellation

`convert_psych_chart` passes a fresh list to `compile_track(..., rendered_zoom=plan)` for Yerman charts with an existing player or HUD alpha update path. When the list contains cues, the exporter writes it to `chart["renderedZoom"]`. Yuh replaces 68 default-changing actions with 34 `testZoom` records and a `killTest` record. Its 37 blank-name inputs account for 35 `renderedZoom` deliveries, one player reveal and one camera turn. For 12am one `intro` record replaces the competing initial zoom assignments and scheduled return.

The loader validates the chart and stage hashes, cue order, operations and parameters before playback. It samples the curve in the existing alpha update and releases it on finish and teardown. Rehearsal receives the same array in source order. It samples the curve by song time and uses the same 160 ms decay as its other pulses. Each record carries `time` in song milliseconds, `op` and `sourceSha256` for the reviewed stage script.

- For `testZoom`, sample both rendered zooms and cancel the previous owned pair. Suspend automatic bops. Tween the game ratio to `target` (1.0875) and the HUD to its current value plus `hudDelta` (0.01305) over `seconds` (1/9 second at 135 BPM) with `cubeOut`. Keep both defaults intact. Release the owned bop override on completion or cancellation. A replacement invalidates the previous completion. If present, `cancelAt` cuts off the original curve at that song millisecond without rescaling its duration.
- `killTest` cancels only the owned rendered pair. At 69333.333 ms the supplied chart also issues `Add Camera Zoom`. Preserve that separate pulse. The final `testZoom` starts at 68777.778 ms and finishes before cancellation. The real chart has no overlaps.
- For `intro`, prepare `start` (0.5) before playback, tween to `target` (1.333333) and chain a return to the then-current default. Use `secondsPerLeg` (10) and `cubeInOut` for each leg. The ten-second black reveal remains independent. The source's forced vertical camera motion needs separate positioning support.
- Use the song clock for pauses and speed changes. Invalidate playback ownership on Stop and replay, including any outstanding bop override. The [tween review](../research/2026-12-17-wave2/01-pfn-runtime.md) explains why replacing a tween can still invoke an earlier completion.

The existing `YermanCameraEasingTests` fixture supplies only the stage hash. The standalone 12am fixture in `tests/test_camera_170.py` omits the HUD handler. Both exercise the native fallback. `tests/test_rendered_zoom_170.py` supplies the full bindings and runs the loader's own camera logic against local camera tables. These checks cover chart export, interpolation and ownership. Actual frame ordering and the visible result still need playback verification.

## Offline verification

An in-memory pass through `convert_psych_chart` and `convert_chart` covered the 101 Psych and 12 Codename routes listed in [the audit](../fidelity-audit.json). All 84 source names and 8,856 merged occurrences matched the per-chart inventory. Every delivery count summed to its input count. The only direct Game Fade, Game Alpha or Strums Alpha action was Miku's four-second Game Fade at 102000 ms. These checks cover conversion before scene promotion. They do not measure rendered frames.

The following command passed 95 tests in 0.848 seconds, including all 11 new tests, with no skips.

```powershell
python -B -m unittest tests.test_visual_events_170 tests.test_event_adapters tests.test_event_coverage tests.test_event_runtime_ports.EventPropertyTests tests.test_codename_import.ChartConversionTests tests.test_codename_import.PsychPackTests -q
```

The follow-up camera pass ran 51 tests in 0.506 seconds. All passed, including five new camera tests, with no skips.

```powershell
python -B -m unittest tests.test_camera_170 tests.test_visual_events_170 tests.test_event_adapters tests.test_event_runtime_ports.EventPropertyTests -q
```

The integrated camera run passed 27 tests in 2.038 seconds with no skips. The four new tests cover both converted tracks, a paused clock, interruption, Stop, replay, camera replacement, reduced motion, invalid source rejection and cleanup.

```powershell
python -B -m unittest tests.test_rendered_zoom_170 tests.test_camera_170 tests.test_lane_effects_170 tests.test_startup_integration tests.test_loader_lifecycle tests.test_event_runtime_ports.EventRuntimeTests.test_complete_loader_compiles tests.test_event_runtime_ports.EventRuntimeTests.test_source_zoom_completion_follows_the_final_write_and_respects_cleanup -q
```
