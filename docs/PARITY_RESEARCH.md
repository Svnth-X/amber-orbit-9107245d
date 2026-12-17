# Imported FNF behavior research

Research date: 2026-12-17. Baseline commit: `ff46c7b` (`Preserve loader 1.6.0 map upgrade and FNF compatibility baseline`). Working candidate: loader 1.6.1 and converter 1.8.11, not deployed. This report retains the original 15 audits and first candidate's evidence. [The second implementation and research wave](PARITY_WAVE2.md) records subsequent corrections, new findings and their final verification separately.

The goal is to reproduce the supplied song behavior in PFN within the existing character and 3D-map decisions. A converted event, an existing handler and a passing playback observation establish different things. This report keeps those evidence levels separate.

## Baseline and evidence

The existing work was committed before this research as `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0`. That commit remains local and unpushed. The baseline is loader 1.6.0 with converter 1.8.10. The loader SHA-256 is `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`. The baseline test run passed all 174 tests with `python -B -m unittest discover -s tests -q`.

An inventory regenerated against that loader resolved all 113 source and built charts and verified their hashes. It also resolved and verified all 725 inventoried source scripts. The library has 14 packs, 97 songs and 113 difficulties. These counts establish the material available for review, not complete behavior coverage.

The completed note audit compared all 87,606 source/exported note heads, including lane ownership, type and sustain length: zero row mismatches after the documented format mapping. The data contains 13,700 positive hold lengths. Preserved rows do not establish native note construction, hold scoring or callback fidelity. The media audit verified the structure of all 24 converted clips and 991 referenced PNG pages; the Yerman audit separately matched all 65 song-audio entries to their originals.

The existing [fidelity inventory](FIDELITY_AUDIT.md) describes the earlier loader snapshot and remains separate from this research. [HANDOFF.md](../HANDOFF.md) identifies the exact versions and intervals of earlier live checks. No live result for a new fix is implied by a source review or an offline regression test.

| Classification | Required evidence |
| --- | --- |
| Confirmed gap | Source behavior and the failing or missing converter/runtime path, with file and line references |
| Partial port | The implemented behavior and the source behavior it approximates or omits |
| Intentional adaptation | A recorded project decision that explains the source difference |
| Source no-op | A reviewed source handler whose relevant path does nothing |
| Source defect | An inconsistency or invalid operation already present in the supplied material |
| Unknown | Missing source, ambiguous engine behavior or a playback case that has not been observed |
| Fixed offline | Changed source and a regression that exercises the previously failing behavior |
| Checked live | Named playback evidence tied to loader version, song, difficulty and observed interval |

All imported scripts remain inert data. Fixes belong in the converter or loader and use reviewed source behavior; they do not evaluate the supplied Lua, HScript, Haxe or Stahen code.

## Exported gameplay rules

The manifests contain gameplay rules on 39 difficulties. The following counts were read from all 14 current `build/rehearsal-packs/*/manifest.json` files.

| Rule | Difficulties | Baseline loader behavior |
| --- | ---: | --- |
| `hideOpponent` | 25 | No consumer for this key |
| `centered` | 3 | No consumer for this key |
| `laneWave` | 1 | No consumer for this key |
| `laneShake` | 3 | No consumer for this key |
| `lightPulse` | 5 | No consumer for this key |
| `drain` | 11 | Opponent-note callback exists; source semantics and native interaction require review |
| `resetHealth` | 3 | Song-clock reset consumer exists |
| `custard` | 1 | Player-hit collection and ending selection exist; exact hit and ending semantics require review |
| `spaceHeal` | 1 | Input handler exists |
| `gainLimit` | 1 | Per-note healing suppression exists; source threshold semantics require review |

The entry point attaches the callback pack through `pcall(attachGameplayCallbacks, ctx)` before native Start. An audit must follow that call as well as the function definition. It would be inaccurate to describe all exported gameplay rules as disconnected.

The five missing consumers affect Se Busca (`laneWave`), the three Shatan difficulties (`laneShake`), five Simpgirl charts (`lightPulse`), three Yen songs (`centered`), and Nocturnal Protocol plus 24 Yerman songs (`hideOpponent`). Source review must also check whether the exported values fully describe the original callbacks before implementing a consumer.

## Decisions preserved by this work

- Imported character sprites are used only for Aire Muerto. Yerman's Angela/Sofia overlays stay omitted under the recorded avatar policy; retained lettering and media require their own fidelity checks.
- The finished Studio map library supplies the 3D rooms. Source 2D stage art is a behavior and presentation reference, and does not replace that library.
- Bullshit's ordinary-play notes and HUD stay visible. Its removed Game Fade cues were false adaptations of character tint and backdrop changes. The source CPU/showcase-only receptor hiding does not apply to normal local play.
- Friedrice begins black at creation and reveals at step 1. The existing separation of those native fade times preserves the source lifecycle and avoids equal-time cancellation.
- Yerman's empty `Health Bar Transition` handler remains a source no-op. A name shared with a meaningful event does not establish missing behavior.
- Unsupported and partial routes remain explicit until the relevant source behavior is implemented and tested. An unavailable source handler is an unknown, not permission to invent its effect.

## Source review register

All 15 GPT-6.1 Sol audit sessions completed on the two dedicated agent routes. Each assignment compared the source with the converter and live-loader code and wrote its separate report under `research/2026-12-17/`. Worker citations refer to the baseline paths, lines and hashes recorded in their reports; later edits can shift current line numbers. A separate reviewer checked the first implementation and its ownership correction.

| Report | Scope |
| --- | --- |
| [01-notes-timing.md](research/2026-12-17/01-notes-timing.md) | Note types, side assignment, timing and sustain behavior |
| [02-gameplay-health.md](research/2026-12-17/02-gameplay-health.md) | Drain, healing, resets, caps and gameplay callbacks |
| [03-modcharts-lanes.md](research/2026-12-17/03-modcharts-lanes.md) | Lane visibility, layout, motion and pulses |
| [04-event-routing.md](research/2026-12-17/04-event-routing.md) | Event dispatch, statuses, parameters and ordering |
| [05-yerman.md](research/2026-12-17/05-yerman.md) | Yerman source scripts and events |
| [06-yen.md](research/2026-12-17/06-yen.md) | Yen source scripts and events |
| [07-frenemy-simpgirl.md](research/2026-12-17/07-frenemy-simpgirl.md) | Frenemy and Simpgirl source behavior |
| [08-codename-firebrand.md](research/2026-12-17/08-codename-firebrand.md) | Codename conversions and Firebrand callbacks |
| [09-aire-sprites.md](research/2026-12-17/09-aire-sprites.md) | Aire sprite animation, events and note callbacks |
| [10-nocturnal.md](research/2026-12-17/10-nocturnal.md) | Collection, conditional endings and guardian sequence |
| [11-media-countdowns.md](research/2026-12-17/11-media-countdowns.md) | Images, videos, audio, credits and countdowns |
| [12-stages-lighting.md](research/2026-12-17/12-stages-lighting.md) | Map changes, stage behavior and lighting |
| [13-runtime-lifecycle.md](research/2026-12-17/13-runtime-lifecycle.md) | Playback timing, replay, cancellation and teardown |
| [14-native-contracts.md](research/2026-12-17/14-native-contracts.md) | Decompiled PFN event, note and runtime contracts |
| [15-remaining-packs.md](research/2026-12-17/15-remaining-packs.md) | Remaining source packs and unreviewed behavior |

The consolidated findings below group overlapping claims, resolve material disagreements and retain missing evidence. Each worker report supplies the original source references, affected routes and proposed verification cases.

## Confirmed findings selected for the first fixes

The parent review checked these claims against the baseline loader, rehearsal tools and relevant source script. Detailed triggers and references remain in the linked worker reports.

| ID | Priority | Confirmed behavior and affected path | Local 1.6.1 correction, fixed offline |
| --- | --- | --- | --- |
| LIFE-01 | P0 | Removing pack B while pack A plays unconditionally removes the shared namecall guard. `M.uninstall` stops only the selected pack but restores the guard regardless of the active owner. | Retains the active run's guard when removing an unrelated category; regression covers partial and final removal. |
| LIFE-02 | P0 | Re-execution publishes a new loader even when the previous loader's uninstall fails, losing public access to the old active context. | Keeps and returns the previous owner until cleanup succeeds; regressions cover actual uninstall failure, older implementations clearing the slot, exceptions and successful replacement. |
| LIFE-03 | P0 | A second Stop can enter cleanup while the first yields. Its late continuation can clear a newer run's context. | Serializes Stop and startup-abort cleanup per context and checks ownership before releasing it or reopening the selector. |
| LIFE-08 | P0 | Teardown releases its guard even after an earlier required cleanup step fails. | Keeps the guard and context available for a cleanup retry; regression exercises failure and repair. |
| LIFE-04 | P1 | An abort before audio substitution restores an unsnapshotted `nil` over the installed preview audio. | Restores only the exact audio entry this run replaced; regressions cover early abort, original nil and a later owner's substitution. |
| CODE-02 | P1 | Both kiln preparers accept only raw `HScript Call`; the reviewed converter emits `PFN Stage Call`. All nine Firebrand switches are missed. | Both preparers consume the canonical callback name with exact arguments and source gating; converter-to-runtime regression covers all nine switches. |
| CODE-03 | P1 | Kiln mode 2 uses a one-based light ID where the source uses a zero-based head ID, reversing the four selected lights. | Both renderers convert the index correctly; regression checks exact light IDs over consecutive beats. |

Lifecycle evidence: [worker 13](research/2026-12-17/13-runtime-lifecycle.md), especially LIFE-01 through LIFE-04 and LIFE-08. Firebrand evidence: [worker 08](research/2026-12-17/08-codename-firebrand.md), source `FNFModTest (Uses Codename Engine)/data/stages/tank.hx:35` and `:61`, loader `StageScenery.prepare` / `StageScenery.draw`, and rehearsal `stage_rules` / `draw`.

The saved 1.6.0 Firebrand playback record reports kiln mode 0 even after the 12.7 s and 19.1 s switch times. Its passing status establishes the checks that record performed, including map loading and Stop cleanup; it does not establish adoption of those two kiln modes. The earlier crowd, burst, sound and opponent-return checks remain valid for their named observations.

Worker 08 also reconfirmed a supplied-data defect: both Memory Card recordings end at 114.857 s while 180 later note heads remain in the supplied chart. The audio copies match their source hashes. This requires a matching recording or an explicit availability decision; changing chart timing or adding silence would conceal the mismatch.

## Remaining parity work by behavior

The rows group overlapping findings into implementation work. IDs identify the detailed evidence and test plan in the worker reports. Priority orders the work; it does not convert a static risk or an unknown into an observed failure.

| Priority | Source difference or runtime risk | Affected scope and evidence | Required correction or unresolved evidence |
| --- | --- | --- | --- |
| P1 | Generic 0.03 drain escapes its original source collection; native preference drain can add to it | 101 generic difficulty routes, including 94 outside the original eight-song collection; HEALTH-01/02 | Replace the unconditional fallback with explicit source-scoped drain/no-drain programs. Suppress and restore native drain for the owned imported run. Keep independent global and song handlers additive and ordered. |
| P1 | Health callbacks differ in threshold, sustain eligibility and missing operations | Asylum, Nocturnal, Game Guardians, all Frenemy difficulties, Sebone Buck and J-crisis; HEALTH-03 through HEALTH-10, YEN-02/03, NOCT-01, PACK-02/09 | Separate a pre-hit threshold from a result clamp. Add head-only selectors where the source has them, Frenemy global drain, Shatan update/random-beat rules, Sebone's gated interval and J-crisis's extra miss penalty. Do not apply Hard-only Game Guardians rules to Normal. |
| P1 | Native derived step positions lose cumulative tempo history | 26 BPM-map entries on 11 charts; NOTE-01, NATIVE-01 | Correct loaded `stepTime` by integrating preceding tempos while retaining absolute note/event milliseconds and signatures. Verify against the current native map and beat callbacks. |
| P1 | Floating-point hold lengths can become taps | 496 Codename one-step holds in seven difficulties fall just below the native floor boundary; NOTE-02, NATIVE-02 | Reproduce actual native construction and compare the source threshold before applying a bounded tolerance. Preserve original rows; a blanket round-up would change deliberately short notes. |
| P1 | Native sustain construction changes source hold eligibility and endpoints | 1,182 positive holds below the initial native step across 40 charts; 626 holds start after a tempo change; NOTE-03, NATIVE-02 | Capture Note/Strumline/TimeFunctions and matching original-engine sustain semantics before adapting partial tails and scoring. Preserved JSON length does not prove preserved playable holds. |
| P1 | Native parsing coalesces serialized same-lane stacks | 22 exact-time duplicate adjacencies on eight charts, plus four near adjacencies; NOTE-04, NATIVE-03 | Report instantiated-note loss and differing-type survivors separately from preserved source rows. Determine original duplicate semantics before changing construction. Timestamp jitter changes timing. |
| P1 | Active lane visibility and centering are missing | 25 exported hides and three centers, plus Shh/Shhr, Asylum, Furdevil, Aire and eight sourced Yerman hides without exports; MOD-01/02/06/08, YEN-01, YERMAN-11 | Apply source-specific temporary native settings or owned receptor transforms. Keep note callbacks, actor visibility and input direction separate. Restore user preferences on failure, Stop and song changes. Untitled has no demonstrated opponent-hide requirement. |
| P1 | HUD alpha restoration uses a different target set from its fractional fade | Verbalase 64.0 s alpha 0.3 followed by 66.8 s HUD-only restore; 26 Yerman camera-alpha cues; MOD-10/11, EVENT-04, YERMAN-01/02 | Give one source alpha channel one consistent target set and easing. Keep Yuh's player-only initial hide/reveal separate. The earlier 64.7-66.5 s check did not prove the later restore. |
| P1 | Reverse Camera Flash changes target or fade direction; equal-time fades can cancel | 88 reverse Kora cues; Sweet Business opening and other same-time candidates; EVENT-01/07, NATIVE-04, NOCT-05 | Use reviewed native reverse aliases or an owned ordered fade track. Preserve camera/color and source-final same-target operations. Avoid arbitrary epsilon offsets and global note-opacity surrogates. |
| P1 | Nocturnal's collection does not reproduce its complete ending sequence | One chart, ten unique player custards; NOCT-02/03/06/07/08 | Add source no-animation/skin behavior, branch icon state and a 3D guardian idle/walk/removal sequence. Require callback attachment before Start. Separate late healing/count state from the latched image decision. |
| P1 | Yerman source video mute flags are lost | Bl3h and Chromokopia have audible streams; Crypwalk is silent and Nova has no source stream; YERMAN-07 | Carry mute on all four cues and retain Yuh's existing mute. Earlier positive Bl3h loudness confirms playback but contradicts its source-muted handler. Preserve the song audio and media files. |
| P1 | Morado's source playback rate is absent from its video cue | One 9,213 ms cue for an 8,291.534 ms clip played at source rate 0.9; MEDIA-01, YERMAN-08 | Export `rate=0.9` and verify frames/audio at multiple song rates. The longer cue alone currently produces an early final-frame hold. |
| P1 | Mens Finale fire loses loop origin and opacity; the later video is cut short | Fire on Buck, `mens` on both difficulties; MEDIA-02/03, EVENT-05 | Represent playback origin separately from visibility, preserve looping and fade to half opacity, and keep `mens` playing behind revealed notes through its real end. A loop flag alone does not restore source phase. |
| P1 | Nova's source room sequence is absent | Six boundaries at steps 260/292/324/388/450/516; YERMAN-09 | Add reviewed 3D room states, weather and video/return phases, plus source static-animation cues. Preserve the finished map library; its current Nova track has no changes. |
| P1 | Chromokopia's background video becomes an opaque screen overlay | One song-time clip beginning at 13,241.379 ms; YERMAN-10 | Implement converted-video placement, alpha 0 to 0.4 over five seconds and a composition behind retained characters/notes. Review combined Izzy-stage ownership before changing the existing map route. |
| P1 | Memory Card's supplied audio and chart have incompatible lengths | Both recordings end at 114.857 s; 180 later heads; CODE-01 | Measure recording duration independently from chart duration, expose the mismatch and obtain a matching recording before claiming playable full-song parity. Preserve original notes and audio. |
| P2 | Used custom note labels lack behavior adapters | Mesmerized's 185 motion rows, Blueballed's 276 `alt2` rows, Asylum's singer roles, Custards and other native-dependent types; NOTE-06/07, MOD-09, PACK-01/05, YEN-08, YERMAN-17, NATIVE-05 | Inventory actual native registrations, then port reviewed construction/hit/miss/motion semantics. Known built-in flags and retained type strings are distinct from available avatar clips. Report unavailable roles and source-broken branches explicitly. |
| P2 | Funk101's opponent speed override is intentionally approximated | 388 opponent heads use source line speed 2 while chart speed is 2.6; NOTE-05 | Implement a proven per-side multiplier while preserving user settings, or retain the existing warning and shared-speed policy. This is already disclosed and does not alter hit timestamps. |
| P2 | Shatan's exported shake is already an inaccurate source model | Three difficulties; MOD-04/07, FREN-01/02 | Preserve asymmetric random bounds/probabilities, the continuing final phase and bank swap. Add continuous drain, beat randomization, step-window health assignments and distinct intro visibility phases. Document the frame-frequency policy. |
| P2 | Se Busca and Detrás receptor motion uses camera surrogates | Aire wave on one chart; entrance and shared layout on four; MOD-03/08, AIRE-04 | Drive individual receptor transforms with correct phases/downscroll targets and per-lane entrance durations. Remove shared camera surrogates only after the receptor path is verified. |
| P2 | AM2:00's source-specific note dimming is absent | 60 `GF Sing` and 57 `No Animation` rows on Buck; worker 03's additional-candidate section | Review an owned per-note alpha adapter and its native shareAlpha/multAlpha composition. Keep dimming separate from singer art, camera-wide alpha and timing judgment. |
| P2 | Psych beat interval is converted twice | 13 generated Bop actions; EVENT-02 | Send beats to native `Codename Camera Bop`, which itself multiplies by four. Test actual pulse cadence, disable/re-enable and sentinel intervals rather than output arrays alone. |
| P2 | Camera tween cancellation and current/default zoom semantics diverge | Ten interrupted Yen angle transitions, six ineffective multiplier cues, Yuh's 34 testZoom cues and nine Yerman recurring zoom profiles; YEN-04/05, EVENT-03, YERMAN-03/06 | Truncate superseded angle samples at their evaluated current value; separate current/default zoom, relative HUD delta, pulse gating and owned cancellation/completion. Preserve the existing zoomIn completion fix and Contrast's unsupported transient/invalid cue diagnostics. |
| P2 | Chained second-based camera/actor actions are reduced to independent step-based events | 12am intro and Bl3h jump; YERMAN-04/05 | Preserve seconds, rendered/default ownership and completion dependencies. Port compatible 3D jump/stun/offset behavior or explicitly record omitted clips. Existing endpoint observations do not establish the full source motion. |
| P2 | Portable Codename camera initialization is omitted | Funk101 +100 source-pixel player bias; Ena/Funk101 zero bop; CODE-05/06 | Apply reviewed profiles at setup through verified native contracts. Keep the accepted pixel-to-3D conversion and source-specific target ownership. |
| P2 | Hit-dependent camera behavior is compiled from chart heads | Scream, Otherfloor, and missing Frenemy directional routes; PACK-06, FREN-03 | Bind reviewed movement to successful callbacks or explicitly retain a chart-driven approximation. Resolve competing source camera scripts before combining them. |
| P2 | Aire actor/title presentation is partial | Reflejo ending fade; three title choreographies; all four actor transforms/filtering; AIRE-01/02/03/05/06/07 | Add actor opacity independently of notes/HUD, per-card motion/easing and effective source transforms. Resolve original player flip, animation lifetime, intro start and composition before choosing uncertain behavior. |
| P2 | Stage/character callbacks are replaced by broader surrogates or omitted | Bullshit silhouettes/ending, Simpgirl pulses/bloom/mirror, Friedrice later effects, Asylum intro/HUD, Shatan visibility; SIMP-01 through SIMP-04, YEN-06/07/09, FREN-01 | Port stage alpha/grade, 3D actor tint/visibility and source-timed callbacks to their actual targets. Preserve Bullshit's corrected visible notes. Keep source-only window manipulation omitted. |
| P2 | Correct map IDs omit source progression within rooms | Nocturnal pursuit/custard phases, Blueballed outgoing fades/rail/attic/finale; STAGE-01/02, NOCT-04 | Add semantic tracks to the finished 3D maps: source-timed opacity, threat/prop response, light and finale motion. Map-boundary success does not cover these actions. |
| P2 | Yerman image envelopes, HUD selection and callback subeffects are partial | Izzy blast/moments on three songs, selective HUD and Slitherman receptor reveal, six Dame bounces and other stage callbacks; YERMAN-12/14/15/16 | Preserve separate element/layer ownership, Izzy's full 20-second blast exit and held moments, and available 3D motion. Establish script activation before adding default Cam Boom pulses or pack-wide hit-camera behavior. |
| P2 | Authored viewport look and workspace adapter are different contracts | Same-map transition seek, fog cap/distance, void black state, OpenField tint; STAGE-03 through STAGE-06 | Reconstruct lighting when seeking into a completed transition, define fog/void semantics at actual scale, and compose grade/glow deliberately. Rendered comparisons are needed beyond matching attributes. |
| P2 | Native section callbacks use global modulo rather than cumulative section starts | 31 non-four-beat charts form a candidate surface, including 19 Psych charts; NATIVE-08 | Observe callback indices and additional character zoom at variable boundaries. Keep the already explicit millisecond camera-turn track separate; 31 candidates do not establish 31 visual failures. |
| P2 | Countdown and media readiness can report success for partial decode | 74 custom countdown routes; shared converted media/preload paths; MEDIA-05/06, LIFE-06 | Bound the entire preload operation, count expected/resolved/decoded assets separately, fall back or report a defined degradation, and make preparation cancellable without late revival. |
| P2 | End-of-song and seek lifecycles are incomplete | Early finish can begin 250 ms before audio end; one-shot local/native events cannot reconstruct backward seek; LIFE-05/07, MEDIA-08/09 | Finish from owned completion or a non-early fallback and flush due events. Define a complete seek transaction or restart requirement, credit pause/replacement ownership and pre-roll audio-tail behavior. |
| P2 | Text and overlay boundaries lose source detail | Four Mens subtitle clears, four meaningful ignored Mens commands, Image Flash placement, Miku foto tail, Scream countdown overlap, Game Guardians blackout layer and credit/countdown choreography; MEDIA-04/07/08, EVENT-05/06, PACK-03/04, FREN-06 | Preserve explicit clears, camera/layer/placement and separate countdown release from image fade. Keep source font/locale substitutions and corrected flipped-credit placement explicit. |
| P2 | Three Yerman pre-roll routes omit the source's post-video wait | Faith, Hope and Salesday; worker 05's coverage ledger and original timer callbacks | Export the one-second post-roll separately from video duration and countdown handoff. Preserve note/audio timestamps. |
| P2 | Four Yerman selector/play icons fail source resolution | Verbalase's malformed character JSON loses `cryp`; Aura/Neeb/Yuno lack the shared `face` fallback; YERMAN-13 | Preserve strict JSON validation. Add a reviewed/hash-gated scalar extraction with a diagnostic and stage the real shared fallback asset. Verify icon readiness and display. |
| P2 | Reduced motion only covers the scenery renderer | Firebrand crowd/shots and note/HUD motion routes; CODE-04, MOD-13 | Share an owned preference policy across optional movement and settle active effects while retaining functional lanes, sounds and timed room changes. |
| P2 | Source score and special hit/miss choreography remain native approximations | Eight Codename score profiles; Miku chord afterimages; Frenemy extra singer roles; HEALTH-11, PACK-07, FREN-05 | Keep scores local, define source head/hold scoring and ordinary native interaction, and use compatible 3D roles/afterimages where available. Preserve unavailable-art diagnostics. |
| Superseded | Centered rehearsal receptors and touch input targets were reported as disagreeing | MOD-12, rechecked by [wave 2 Studio research](research/2026-12-17-wave2/02-studio-rehearsal.md) | Both inspected saved and disk sources already move touch pads using `track.single`. Do not repeat this as a current defect. The separate narrow-screen playback-button sizing issue remains REH-08. |
| P3 | Character/icon and callback diagnostics overstate or understate support | Five unresolved visible Frenemy icon cues; Miku's source-transparent icon; Firebrand pack policy; FREN-04, PACK-08, CODE-07 | Separate visible icon art, intentional invisibility, GF skips, compatible avatar clips and rig identity. Derive pack policy from actual routes and assets. Do not invent visible Miku icons. |
| P3 | Audit route totals omit per-input losses and infer the wrong output path | Mixed ignored rows, coalesced/superseded samples and timestamp-based attribution; EVENT-08 through EVENT-11 | Retain per-input output references and callback coverage status. Count route preservation, implemented semantics and live observations independently. |
| P3 | Legacy generation can overwrite the promoted map library | Future runs of `stage_rooms.export_map`; STAGE-07 | Protect authoritative map output and require explicit export/promotion verification. The current 93 models match the saved place and export report. |

## Reconciled evidence and open questions

The event inventory counted 84 case-sensitive source names, including the empty name, and 8,856 merged source occurrences. It reconciled converter delivery counters to those inputs, but EVENT-11 shows that the camera/event subdivision can misattribute an adapter's route by timestamp coincidence. These counts describe inventory accounting, not 8,856 behavior tests.

Several reports cover the same defect. HEALTH-07 and NOCT-01 are one Nocturnal drain issue; HEALTH-08 and YEN-02 are one Asylum sustain/health issue; MOD-09 and PACK-01 describe the same Mesmerized motion types. Repeated report IDs must not be summed into a distinct-defect total. Informational findings, conditional risks and missing evidence are also retained separately from confirmed implementation gaps.

The following clarifications resolve the material differences between reports:

- Game Guardians is not currently free of drain. Its source-specific 0.01 program is missing, so it receives the generic 0.03 path instead. PACK-02's missing export and HEALTH-01's stronger fallback describe the same wrong behavior from different sides.
- Worker 12's observation that kiln equations resemble the saved player does not establish converted-cue delivery or correct source index identity. CODE-02/03 verifies the missed canonical name and opposite group, including saved playback samples. Those two defects are included in the first fixes.
- Custard source code adds 0.23 and does not zero ordinary note healing. NATIVE-07 identifies an unknown combined native gain; it does not justify removing ordinary gain. HEALTH-16 and NOCT-06 require source/native order and cap evidence before changing the net heal.
- NOTE-02's 496 Codename boundary holds are a subset of the 1,182 below-step lengths, not an additional affected-note count. NOTE-03's 9,543 floor-endpoint differences and NATIVE-02's 5,471 distances from the nearest step use different arithmetic questions and tolerances. Neither is a count of independently proven scoring failures. Matching bundled-engine semantics and actual native objects remain necessary.
- The supplied Codename main source is an algorithm reference, not proof of the revision bundled with every mod. Original Psych engine hold construction, native custom-note registration and easing/cancellation bodies remain incomplete.
- SIMP-05 identifies Space input inside a source message callback; HEALTH-15 explains why its actual trigger cadence remains unknown. The local per-press heal exists. Do not invent message timing, a cooldown or a source-equivalent opportunity count.
- HEALTH-12/13 concern source update-phase ordering as well as arithmetic: Shatan resets health repeatedly during particular steps, while Furdevil updates its gain factor between hits. Current catch-up resets and per-hit gating are adaptations. Stable isolated-hit fixtures cannot establish those stacked-hit/update semantics.
- The final shipped Custard precedes the decision by about 315.79 ms. The post-decision rejection differs from source rules, but no valid tenth hit after the boundary has been demonstrated. An incorrect normal-play ending from that case remains unknown.
- Shatan's source shake continues after step 1535, and its update damage is frame-dependent. A smooth wave ending at step 1536 or an undocumented 60-Hz damage conversion would introduce another adaptation.
- Detrás exports 77 intro frames. Earlier evidence observed 74 distinct frame indices before a note interrupted the intro. The old wording does not establish that three frames were dropped by conversion. Likewise, observed Reflejo special names do not prove every jumpscare frame appeared.
- The 725 script inventory entries resolve to 650 distinct source files in the health review. Hash identity and a literal callback marker do not establish activation or semantic review. Unused event definitions, commented callbacks and unused note types are not active-song defects.
- The empty Yerman Health Bar Transition handler, Mesmerized's case-mismatched cinematics calls, intentional Angela/Sofia omissions and genuinely empty placeholder events remain distinct from meaningful missing callbacks.
- Silent source audio, no source stream, intentional source mute and runtime decode failure are separate cases. All 24 converted clips exist; neither file presence nor earlier silent-track observations excuse a missing audible runtime track.
- YERMAN-07 supersedes the earlier implication that audible Bl3h cutscene playback was a source-fidelity success: the supplied stage explicitly mutes that video. Its readiness, position, loudness and cleanup observations remain valid measurements. The song's instrumental/vocals are a separate audio path.
- Source/export ownership mapping passed for all 113 charts. No shipped Codename chart has a populated third line or nonzero note type, and no selected source chart has a nonzero declared offset. Those unsupported future-format cases are not current note-data-loss findings.
- New reports do not supersede earlier passing observations beyond their measured scope. Loader 1.6.0's map import remains a verified data transfer; the new findings limit claims about source behavior and intermediate lighting.
- Wave 2 recovered Note, Strum/Strumline, TimeFunctions, ScriptPack, Sprite, BaseHUD and tween/easing bodies with versioned hashes. Their arithmetic/ownership contracts supersede the corresponding missing-body statements in the original reports. Default NoteGroup bodies and the complete active HUD composition contract remain separate gaps. See [the native capture report](research/2026-12-17-wave2/01-pfn-runtime.md).
- Wave 2's Studio inspection supersedes MOD-12: centered touch-pad placement is present in both inspected players. It also corrects the proposed video-audio test scope: Shelixir is the confirmed source-unmuted route lost to blanket mute; Bl3h, Chromokopia and Yuh must remain muted according to their original handlers.

Additional source-loading/timeline candidates remain explicit in worker 03: Otherfloor's global NoteBump option, Pibby's timer-driven receptor entrance, Nocturnal's player X offset and the interaction of stage visibility callbacks with camera alpha. Frenemy's Pure/Philly scenery and optional ambient/shader behavior remain adaptations documented in worker 07. No dormant event definition or unknown activation path has been promoted into a confirmed active-song defect.

The original investigation lacked native Note, Strum, Strumline, TimeFunctions, ScriptPack and tween/easing bodies. Wave 2 retains those bodies for place version 1028, plus the active idle HUD skin and its idle GUI topology. Extracted-code tests establish specific native contracts; they do not establish matching original-engine sustain behavior, every registered default note hook, dynamic HUD membership or live playback. Imported scripts remain inert during conversion.

## Verification for the first candidate

The new regressions execute the actual extracted loader functions with controlled dependencies. They cover unrelated-category removal during play, overlapping coroutine Stops, cleanup failure and retry, failed/throwing reload cleanup, early abort preview preservation, original-nil audio and a later audio owner. Startup abort cleanup also uses the same single-owner rule.

Independent review found one additional interaction in the first implementation: a failed real uninstall could itself clear the public slot before returning failure. The candidate now defers that removal while any uninstall step has failed and restores the previous public owner if an older uninstall cleared it. A regression exercises the actual uninstall implementation through failure, reload refusal, repair and successful replacement; a separate fixture covers a throwing older implementation that clears the slot.

The Firebrand regression converts all nine actual source switch times into canonical `PFN Stage Call` events, feeds them into both preparers, and compares time/mode/cumulative beat. It checks before/at/after each cue in reverse traversal, the 150-to-123 BPM transition, exact source arguments and hash gating. A second regression checks light IDs, not just counts, in both renderers over three consecutive alternating beats. Existing complete-loader/rehearsal compilation and scenery/reduced-motion tests remain required.

Final offline run: `python -B -m unittest discover -s tests -q`, **182 tests passed** in 25.037 s. This is eight additional regressions over the committed 174-test baseline. Independent review found no remaining actionable issue in the changed scope after the failed-uninstall ownership correction. Review inspected source/fixtures; the full suite supplied execution evidence.

Candidate loader SHA-256: `526551652b50a27cb74fd089cbcbf040a88b1ce4b72780f07e866cd46bc75c54`. Reviewable regressions: [loader lifecycle](../tests/test_loader_lifecycle.py) and [stage upgrade](../tests/test_stage_upgrade.py). An independent parent recount confirmed 87,606 heads, 13,700 positive lengths, 1,182 below-step lengths on 40 charts and the seven-chart 496-hold Codename subset using the archived initial-step expression.

All first-candidate changes are local source and tests. The live workspace, installed loader 1.6.0, saved Studio place, finished map geometry, pack charts/audio and earlier evidence receipts are unchanged by this batch. Deployment and fresh playback observations have not been performed. Focused playback should record all nine kiln switches and the owning run/guard/selector state through Stop and replay before any new live-parity claim.

The next implementation order is source-scoped health ownership, consistent alpha/layout targets, Yerman mute/rate metadata and media composition, then native BPM/hold corrections once the missing contracts are captured. Each correction needs its own source-semantic regression and an explicit live-observation boundary.

Scoped delivery checks: PASS. R-02/R-15/R-16 and copy checklist: direct source/version wording, no em dashes or generic calls to action in the 15 reports or consolidated text. R-17/R-36/R-38: counts cite the all-chart scans and named test result; conditional native behavior and source defects remain qualified. R-23/R-33: no visual assets or source-rewriting helpers were created. R-31/comment checklist: the changed guard comment explains the retry constraint. R-35: all 182 offline tests pass, document links resolve and `git diff --check` passes; live verification remains pending. Untouched blocks: product layout, typography, controls, themes and imported charts/media/maps.
