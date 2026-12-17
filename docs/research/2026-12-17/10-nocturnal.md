# Worker 10: Nocturnal Protocol source audit

Audit date: 2026-12-17. Requested baseline: ff46c7b, loader 1.6.0, converter 1.8.10. This is a static audit, not an ending-parity sign-off. The working loader and archived deployed 1.6.0 loader have identical SHA-256 values below. No original script or binary was executed; no live client, Frost, Studio, git command, build or test suite was run. Only this report was written. JSON/XML parsing and file hashing supplied the counts.

Paths below are relative to the workspace unless prefixed `SRC/`. `SRC/` means `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/`. `PACK/` means `build/rehearsal-packs/NocturnalImport/`. Source line references name the exact supplied recreation, not the original author's separate game or engine implementation.

The active pack for this baseline is `PACK/`. There is also an older `build/NocturnalImport/manifest.json` (SHA-256 `3ed69cb2f0ff2d1778a121e03b92a54f06e8f22afb3c04e7f733462aa0508b1a`) with neither gameplay nor scene data. Do not use that older build to infer the deployed adapter's behavior.

## Evidence identity

| File | SHA-256 |
| --- | --- |
| `SRC/custom_notetypes/CustardNote.lua` | `f1908b5994ad38c5b3ff522ac29a0cbc6395d45a34a5946e30de8236e91bb240` |
| `SRC/stages/Forest.lua` | `0df560baab849f9678978ae7818aa4957f0eb6daf5942f5c33dcfbedd199e56f` |
| `SRC/scripts/icons.lua` | `d729a616cdb00143d2f44e417ad214d702238f66226ee2f829425ec8ce802bea` |
| `SRC/custom_events/BlackScreen.lua` | `1f5c058403f3018eaaad08aa054b4bc3364194b1ae89698029ec48543a774348` |
| `SRC/data/nocturnal-protocol/nocturnal-protocol-hard.json` | `505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a` |
| `SRC/images/characters/guardianfinal.xml` | `921105b8f34a3816301b9adf62a555572fdbec15934472a1b0247e2abff136a3` |
| `converters/stage_scenes.py` | `40016647e314de7be43cbfba61b19fdf71137bbbc21fbf68e8c65c1ad3271878` |
| `converters/codename_to_afn.py` | `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8` |
| `runtime/fnfmodtest_loader.luau` and `build/deployed-fnfmodtest_loader-1.6.0.luau` | `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` |
| `PACK/manifest.json` | `11e5871e3350639f028a1fc7970a35b09bf085745182fcc49e07ff4f2ac687cd` |
| `PACK/Charts/nocturnal-protocol.hard.json` | `8c6e19486f85a7e2a3bc90fe41ebc610b22b2dd209debba7011cd13a6ed07b09` |
| `evidence/decompiled/Client.lua` | `66cd47dd0ec8eb20e3df9a507820995af1aceeed1bd995ac7d749516e9baa1ff` |
| `evidence/decompiled/Events.lua` | `a961b3881bdc34c75722ff6fae743629bc4cbbdb25bc6ad982e4000f21d49f4b` |
| `build/StageMaps/index.json` | `f1b1c32df8f0423803acd3ca3610a13be6e5866350710001bf75f03f60167ba1` |

## Established data and implemented behavior

The sole difficulty has 81 sections at 95 BPM with no tempo changes, 978 note heads, 445 player heads, 533 opponent heads and 166 nonzero sustain rows. All source `sectionNotes` arrays equal the built arrays, including their order, timestamps, lanes, sustain lengths and type strings. All source sections have `mustHitSection=true`. The `psych_v1` lane handling at `converters/codename_to_afn.py:2265` therefore leaves the rows unchanged. The five `No Animation` rows also survive. Built JSON is a single line; cite `PACK/Charts/nocturnal-protocol.hard.json:1` plus the section/row identity below.

| Custard | Source chart line | Zero-based section | Time ms | Lane |
| --- | --- | --- | --- | --- |
| 1 | 3205 | 19 | 48000 | 0 |
| 2 | 3402 | 28 | 72000 | 3 |
| 3 | 3586 | 37 | 93473.6842105263 | 3 |
| 4 | 3814 | 43 | 110842.105263158 | 2 |
| 5 | 3901 | 45 | 115421.052631579 | 2 |
| 6 | 4046 | 52 | 132473.684210526 | 3 |
| 7 | 4151 | 57 | 146368.421052631 | 1 |
| 8 | 4362 | 69 | 174315.789473684 | 0 |
| 9 | 4574 | 75 | 191684.210526316 | 3 |
| 10 | 4669 | 77 | 196736.842105263 | 0 |

All ten are player head notes with zero sustain length. There are no same-side, same-lane neighbors within 5 ms of any custard. There are simultaneous notes on other lanes, including the final custard's group (`SRC/...hard.json:4667`). Thus same-lane duplicate collisions are a regression-test requirement, not an observed defect in these ten rows.

The reviewed source hash enables `{goal=10, heal=0.23, ending=197052.632}` at `converters/stage_scenes.py:42`; inclusion of the notetype script is explicit at `converters/codename_to_afn.py:2566`. `PACK/manifest.json:1896` contains that rule. The loader attaches to `onPlayerNoteHit`, not a timer that assumes a note was collected. It checks successful-hit flags, the raw type, a head-note guard and a chart whitelist, then deduplicates by timestamp/lane (`runtime/fnfmodtest_loader.luau:4450`, `:4471`, `:6992`). An ordinary note stacked at the same position cannot itself collect. Native `goodHit` calls this hook before native health gain (`evidence/decompiled/Client.lua:6390`, `:6539`).

The loader latches exactly `collected == goal`, not `>=`, at the first scheduler sample at or after the exported decision time. It assigns bad health to 0.01 and filters the two ending images against the selected branch (`runtime/fnfmodtest_loader.luau:4390`, `:2998`). The scheduler decides before syncing the scene in that iteration (`:5633`, `:5646`). This supports a single implemented image decision, but does not establish source callback order, guardian presentation, hit-window equivalence or actual playback.

## Findings

### NOCT-01: P1, confirmed, source opponent drain is replaced by the generic stronger drain

Source: `SRC/scripts/icons.lua:9` subtracts 0.019 on each non-sustain opponent callback only while health is greater than 0.25. It checks before subtraction; it does not clamp the result to 0.25. At health 0.251 the source produces 0.232, and at 0.25 it does nothing.

Actual adapter: `converters/stage_scenes.py:36` has no rule for the icons script hash. `PACK/manifest.json:1896` exports only `hideOpponent` and `custard`. Therefore `runtime/fnfmodtest_loader.luau:5294` takes the generic timeline drain path, with 0.03 and a 0.2 threshold declared at `:20`. The timeline includes all 533 opponent heads (`:2197`), spanning 0 to 196894.736842105 ms. At 0.251 the generic path produces 0.221; at 0.25 it still subtracts to 0.22. Its floor is also a precondition, not a clamp. The potential all-head decrement totals are 10.127 source versus 15.99 generic before threshold/healing effects; these are arithmetic bounds, not measured song health losses.

Additional native drain is settings-dependent: `evidence/decompiled/Client.lua:6608` applies native drain when enabled. The loader disables it only for an explicit exported drain table (`runtime/fnfmodtest_loader.luau:4423`), which Nocturnal lacks. Exact combined live loss is unknown, but the source-specific 0.019/0.25 behavior is already absent.

Fix method: gate a Nocturnal head-only drain contract on the exact icons hash, bypass the generic timeline drain, and suppress/restore native drain for that run. Do not simply reuse the current generic imported-drain helper: `runtime/fnfmodtest_loader.luau:4495` checks `playAnim` and clamps to its floor, neither of which is in this source callback. Preserve the pre-subtraction threshold and exclude sustains explicitly. Validate health 0.25, 0.251, 0.269 and 1.0, native drain enabled/disabled, simultaneous heads, Stop, error and replay. Live proof must trace each actual native head callback and before/after health, not only inspect the exported rule.

### NOCT-02: P1, confirmed, ending art selection omits the guardian and branch icon actions

Source: `SRC/custom_notetypes/CustardNote.lua:8` creates `guardianfinal` at (-200,225), scale 2.95, with looping idle and non-looping walk, both 24 fps. At step 1248 the good branch adds the image and guardian, makes it visible/idle and hides iconP2 (`:65`). The bad branch hides iconP1 and sets health 0.01 (`:84`). At step 1272, 200842.105263 ms, `custardCount == 10` starts walk (`:96`); completion removes the guardian (`:106`). The supplied atlas contains two idle and 42 walk frames, a nominal 1.75-second walk sequence. Exact source frame-completion scheduling remains engine-dependent.

Actual adapter: `converters/stage_scenes.py:423` exports only two conditional still images. `PACK/manifest.json:1781` has neither a guardian clip nor branch icon cues. `runtime/fnfmodtest_loader.luau:4391` selects the image and bad health only. `:2998` conditionally hides the other image, but supplies none of the missing source actions. The guardian atlas is not among this pack's staged scene assets. The good ending is therefore incomplete even when all ten hits are counted correctly; bad-ending icon hiding is also absent. This is separate from the policy to retain 3D avatars: that policy does not implement an equivalent guardian exit.

Fix method: add an explicit reviewed ending sequence with branch-owned icon changes and a guardian representation consistent with the chosen 3D/avatar policy. Drive idle, walk at step 1272 and removal on completion from the song clock; restore icon state and dispose the guardian on Stop/error/replay. Keep the source's second count check visible in the contract, or document a deliberate immutable-branch policy after resolving NOCT-06. Test nine versus ten, walk completion, interrupted walk, missing asset and good-to-bad replay. Live proof needs both branch captures, icon alpha/visibility and guardian animation/removal timestamps.

### NOCT-03: P2, confirmed missing port, custard note identity and no-animation rules are not adapted

Source: `SRC/custom_notetypes/CustardNote.lua:33` sets the custard texture, scale 0.7, `isSustainNote=false` and `noAnimation=true` for every CustardNote. The shipped ten rows already have zero sustain lengths, so no hold-shape conversion is needed for this chart.

Actual adapter: `converters/codename_to_afn.py:2271` preserves the type string, but does not turn it into a native note definition. The loader only consumes that type for collection (`runtime/fnfmodtest_loader.luau:4471`); it does not stage/apply `SRC/images/custard.png` and `.xml`, or set the native note's `playAnim=false`. Native construction sets `playAnim` to true for every type except the literal `No Animation` (`evidence/decompiled/Client.lua:5422`), and native goodHit uses that flag at `:6555`. Thus the owned port leaves all ten custards eligible for ordinary singing. The exact rendered note skin is unknown without the running native note registry; a preserved string alone proves neither custom texture nor suppression.

Fix method: supply a hash-gated native on-note adapter for these ten eligible head objects, retaining raw type/identity for collection while applying the source texture, size and no-animation flags before rendering/hit handling. Do not change all normal notes or rewrite timestamps. Tests must assert actual created native note properties, ten recognizable custards, no sing animation from a custard, five preserved `No Animation` rows, unrelated note types, and replay cleanup. Live proof must show the note art and record native `playAnim`, not only the hit counter.

### NOCT-04: P2, confirmed partial presentation, room timing is retained but source chase/progression is missing

Source room boundaries are reproduced in `converters/stage_scenes.py:361`, `PACK/manifest.json:1798` and `build/StageMaps/index.json:1344`:

| Step | Time ms, rounded export | Source action | Built map |
| --- | --- | --- | --- |
| 0 | 0 | Forest background | Forest |
| 318 | 50210.526 | Remove Forest | DeadLight |
| 335 | 52894.737 | Add Forest2, reveal dad/iconP2 | Forest2 |
| 608 | 96000.000 | Remove Forest2, show first chase and screen effect, hide dad | DeadLight |
| 736 | 116210.526 | Forest3 alpha 0.2, hide chase, reveal dad | Forest3 |
| 864 | 136421.053 | Forest4 alpha 0.1, hide boyfriend | Forest4 |
| 992 | 156631.579 | Forest5 alpha 0.2, show/grow custard, hide boyfriend/iconP2 | Forest5 |
| 1120 | 176842.105 | Remove Forest5, second chase/screen effect, reveal boyfriend/iconP2 | DeadLight |
| 1248 | 197052.632 | Hide second chase/boyfriend, remove screen effect | Remains DeadLight behind selected image |

Source details: `SRC/stages/Forest.lua:87`, `:105`, `:237`, `:338`. Between these boundaries the boyfriend fades in from 10 seconds over four seconds and grows until step 318; visibility alternates at steps 896/928/960 (141473.684/146526.316/151578.947 ms). Both chase actors scale according to health with smoothing, sing on opponent hits and return to idle on beats. At step 992 the world custard grows from 0.3 toward 2.3, then falls over 1.3 seconds and is removed on tween completion. None of those actors or their health/beat rules is exported by `converters/stage_scenes.py:419`; that block provides the opening text and two static screen-effect intervals only.

The map replacement is intentional, so this is a source-fidelity gap, not a claim that the chosen 3D library is broken. `runtime/fnfmodtest_loader.luau:2593` additionally interpolates eligible Forest transitions for 420 ms, while source add/remove callbacks are discrete. Nocturnal's seven map boundaries have saved before/at/after/backward samples in `build/stage-upgrade-1.6.0-transition-verification.json:1` (SHA-256 `661b93d9884ba3f3d6cc2de38bfc919983bebfbd8c14a17158d928ca09ee5ac0`). These establish adapter routing, not the missing actors, opacity, lighting or source appearance. HANDOFF.md:13 explicitly limits that evidence.

Fix method: encode the reviewed progression as timed 3D actor/visibility/opacity state plus health-responsive chase and custard animation; define which source 2D actions have equivalent 3D actions. For source timing parity, use discrete swaps or explicitly retain the 420-ms presentation deviation. Verify every listed boundary, health extremes 0/1/2 during both chase intervals, the growth/fall completion and replay. Live proof needs source-referenced room captures and actor-state traces across the full song; map-name checks alone cannot close this finding.

### NOCT-05: P2, confirmed ordering risk, two same-time reveals can select different durations

Source: `SRC/data/nocturnal-protocol/nocturnal-protocol-hard.json:2222` and `:2229` contain two BlackScreen off cues at 156631.578947368 ms, first 0.1 seconds then 0.2 seconds. `SRC/custom_events/BlackScreen.lua:25` uses the same `blackFadeOut` tween tag for both. The source's requested chart order ends with the 0.2-second reveal; exact engine dispatch/replacement behavior was not executed here.

Actual adapter: `converters/codename_to_afn.py:710` exports both into the same built event group (`PACK/Charts/nocturnal-protocol.hard.json:1`, timestamp 156631.578947368). Native `addEvent` repeatedly sorts by time only (`evidence/decompiled/Client.lua:5640`); no ordinal tie-break preserves the two fade calls. Native fade cancels the previous tween and explicitly reinitializes the fade endpoint (`evidence/decompiled/Events.lua:478`). Either reveal can therefore become the surviving 100-ms or 200-ms native tween at 1x, 50-ms or 100-ms at 2x. Both finish transparent: this does not establish a lasting black-screen bug. All 30 source BlackScreen cues use explicit linear easing or immediate assignment; the native handler constructs `TweenInfo.new(v15)` without porting that explicit linear choice (`:495`).

Fix method: for this reviewed identical-target pair, coalesce to the source-final 0.2-second reveal, or deliver through a source-ordered local fade track. Do not add arbitrary epsilon offsets to unrelated chart events. Preserve the other 28 BlackScreen cues and review shared-layer cancellation. Test both native equal-time permutations, 1x/2x, samples at +50/+100/+150/+200 ms, and Stop during fade. Live proof must trace the actual Underlay alias and measure its transparency over the interval; tracing the base handler alone misses cached native aliases.

### NOCT-06: P2, confirmed semantic restriction; shipped-chart late-hit outcome remains unknown

Source: `SRC/custom_notetypes/CustardNote.lua:48` heals and counts every successful goodNoteHit with that type, with no ending-time guard. It selects an image once at step 1248 (`:65`) and separately checks the mutable counter at step 1272 (`:98`). It does not change an already-created bad image when a later hit arrives.

Actual adapter: `runtime/fnfmodtest_loader.luau:4472` rejects collection, +0.23 healing and feedback whenever `nowMs >= ending` or `ctx.ending` is already set. Thus post-boundary successful callbacks are discarded rather than counted while leaving the image latched. The final charted custard is 196736.842105263 ms, 315.789895 ms before the rounded 197052.632 decision; the source-exact step is 197052.631578947 ms. This chart has no custard exactly on the decision. Do not report a normal valid tenth hit after that boundary as proven: the active native hit window, input offset, lag handling and source engine callback order were not measured. Native eligibility uses song position, safeZoneOffset and input offset (`evidence/decompiled/Client.lua:7683`), rather than this adapter cutoff alone.

The adapter scheduler samples every 0.05 seconds (`runtime/fnfmodtest_loader.luau:5655`), so branch presentation is sampled rather than tied directly to the source step callback. It samples the clock again inside the hit callback. The before/at/after decision ordering and the 0.000421-ms rounding difference require explicit tests; neither proves an observable wrong branch for the shipped chart.

Fix method: separate successful collection/heal/feedback state from the immutable step-1248 image decision; define delivery ordering at the step boundary using the native conductor/callback phase. Preserve or explicitly resolve the source's separate step-1272 count check. Deduplicate by stable per-head identity, not only timestamp/lane, if supporting genuine distinct stacked custards. Current timestamp/lane dedupe is adequate for this pack's ten unique keys, but would collapse two distinct same-lane heads if the engine allowed both to survive. Native already removes certain same-lane stacks within 5 ms (`evidence/decompiled/Client.lua:5797`), so regression expectations must account for that preprocessing.

Tests must cover nine, ten, duplicate callback, normal+custard stack, two custard identities, miss, opponent callback, sustain callback, late-but-valid hit before decision, exact-boundary callbacks in both orders and post-decision callbacks. Live proof needs native judgement/offset, note identity, raw type, conductor time, collection and decision timestamps. This is a confirmed adapter/source rule difference with unknown reachability for a legitimate post-boundary hit in the supplied chart.

### NOCT-07: P2, confirmed fail-open path, missing callbacks silently force a bad ending

Source collection is essential to the ending rule (`SRC/custom_notetypes/CustardNote.lua:48`, `:65`). Adapter discovery searches the upvalues of native goodHit for a callback-pack shape and can return false (`runtime/fnfmodtest_loader.luau:4415`). At `:7406` attachment failure is recorded in the report, but playback starts anyway at `:7415`. With no collection callbacks, `collected` stays zero and the scheduler chooses bad at 197052.632 ms despite actual player input. Whether this path occurs in the presently connected native client is unknown; the report's static shape dependency is confirmed.

There is also an uncontained scheduler error path: `syncGameplay` calls getHealthStats/setHealth outside the protected scene sync (`runtime/fnfmodtest_loader.luau:4383`, `:4393`, `:5633`). The branch is latched before the bad-health setter, so a setter error can terminate that scheduler task before scene sync. The outer launch at `:7437` is a bare task.spawn. This is an error-injection concern, not evidence that a real Nocturnal play failed.

Fix method: treat attachment as required for a pack with custard gameplay and abort through the existing teardown path before Start if unavailable. Protect/report critical scheduler failures and trigger owned cleanup rather than leaving a partially latched branch. Test absent callback pack, throwing add/getHealthStats/setHealth, failure during tenth-hit feedback and failure at decision. Then replay and play a nonconditional song, checking callbacks, timers, health settings, images, maps and guard state. Live proof must record callbacksAttached=true before any legitimate ending claim and demonstrate Stop/replay/error recovery.

### NOCT-08: P2, confirmed geometry/layer adaptation; ending fade composition is unproved

Source: ending images are world sprites at (95,280), scale 2, scroll factor (1,1), added in front (`SRC/custom_notetypes/CustardNote.lua:69`, `:84`). Source BlackScreen is in the HUD camera immediately below the health bar (`SRC/custom_events/BlackScreen.lua:5`). At 196894.736842105 ms it goes black, then reveals for two seconds at 197052.631578947 ms; later black/reveal/final-black cues occur at 201947.368421052, 202196.052631579 and 203052.631578947 ms (`SRC/...hard.json:2893`).

Actual adapter: both ending cues are full-screen stretch images until 204631.5789473682 ms (`converters/stage_scenes.py:425`, `PACK/manifest.json:1781`). The loader creates them in `PFNEvents` DisplayOrder 90 (`runtime/fnfmodtest_loader.luau:2490`), centered full-size with ScaleType.Stretch (`:3289`), while fades still target the native Underlay (`evidence/decompiled/Events.lua:469`). This changes coordinate space, aspect handling and ownership of the ending background. The cross-GUI render order of that native Underlay relative to PFNEvents was not established from a live frame, so the report does not claim that any particular fade is visibly bypassed. Conditional stills are not video cutscenes, and this source pack's videos directory contains no relevant ending video.

Fix method: place ending scenery in the appropriate 3D/source-stage layer, or provide an explicitly composed local ending plane with a shared fade above it and HUD/icon ordering matching the reviewed source. Preserve aspect and document intentional 3D deviations. Test both endings at 16:9, square and portrait, black/reveal/final-black times, good guardian visibility, and Stop during every phase. Live proof must capture composed frames and layer identities around those five fade cues, not merely log `ctx.ending` or image.Visible.

## Feedback, healing and evidence limits

The implemented feedback closely follows the source's text, placement and timer: source uses (320,600), width 600, size 28, black border and a restarted two-second timer (`SRC/custom_notetypes/CustardNote.lua:19`, `:54`). Loader uses those positions/width/size, text stroke and an invalidation token with task.delay(2) (`runtime/fnfmodtest_loader.luau:4340`). Its 1280x720 event canvas scales to the viewport (`:2500`). It uses Arial and a 60-pixel-high label, while the source's implicit font/height and border rendering were not verified. Timer wall-clock behavior under pause/playback-rate changes also remains unproved. Teardown marks the old context dead and invalidates the feedback token (`:5708`, `:5720`), which is good static protection against an old timer hiding a new run's message.

For each accepted pre-ending custard the loader adds 0.23 before native goodHit's normal health gain, capped at 2 (`runtime/fnfmodtest_loader.luau:4479`; `evidence/decompiled/Client.lua:6539`). The source Lua adds 0.23 to current health with no explicit cap (`SRC/custom_notetypes/CustardNote.lua:50`). Whether this differs after each original engine's ordinary note gain/clamp depends on engine order/settings not supplied as executed evidence. Do not treat 0.23 as a proved total per-note net gain: source drain, normal note gain and health caps must be measured independently. NOCT-01 is a confirmed health mismatch regardless of this unknown.

Existing tests are narrow. `tests/test_rehearsal.py:22` checks shared exported decision time and both labels only. `tests/test_loader_runtime.py:172` uses a stub callback pack and stub feedback; it checks one collection, normal-note noncollection and a rejected-hit case (`:220`, `:236`). It does not run nine/ten ending branches, the real ten-row whitelist construction, the real feedback delay, duplicate collection, the decision boundary, branch icons, guardian, either composed ending, failure/replay or the native callback pipeline. Neither file was changed or executed for this audit. Their hashes are respectively `8510835f3504ebc22182b17ab8a8c9a6881c0975faf08b33cefd2742a8894ad8` and `8b88a94b25c290cc4b2e5974f0c162c718c48a5f823102d8e3eecf9a9f25889a`.

`TODO.md:28`, `:29`, `:37`, `:50` correctly leave collection/ending/fade coverage open. `HANDOFF.md:17` keeps Nocturnal endings separate from the map import. The saved map boundary checks are not ending playthroughs. Current guarding, exported metadata, source hashes and passing unrelated playback runs do not close these items.

## Required validation before claiming ending parity

1. **Nine:** hit exactly nine of the real ten custards. Assert nine distinct successful callbacks, nine +0.23 source additions before normal gain/caps, restarted feedback timing, bad image only, source-appropriate icon hiding and health 0.01 exactly once at the decision. Verify final fades and natural cleanup.
2. **Ten:** hit all ten. Assert ten unique collections, no rejected ordinary simultaneous notes counted, good image only, guardian idle/walk/removal at source beats, icons and final fades. Capture raw chart/loader hashes and callback attachment.
3. **Late/order:** hit the final note late inside the actual native window before step 1248, and record why an after-boundary attempt is accepted or rejected. In fixtures, interleave hit/step/scene callbacks before, at and after the decision and assert the explicit source contract. Preserve the image after a post-decision count change; separately test the step-1272 source count check.
4. **Stacked:** replay duplicate callbacks for one object, normal+custard at equal time/lane, two lanes at equal time and two distinct custards at one key. Separate loader dedupe from native <5-ms note pruning. Confirm misses, opponent notes and sustain segments cannot increment the shipped collection goal.
5. **Feedback/health:** test consecutive collections less than two seconds apart, paused song, 0.5x/1x/2x, high-health cap behavior and source threshold values around 0.25. Measure native ordinary gain separately from custard addition and native/generic/source drain.
6. **Replay/Stop/error:** good-to-bad, bad-to-good, Stop during feedback, Stop during reveal, Stop during guardian walk, forced missing ending asset, callback discovery failure and health setter failure, then a song without conditional cues. Require zero old counters/branch/timers/objects/callbacks, restored native handlers/settings and an idle released guard. Do not inject faults into live source files; use isolated fixtures and explicitly authorized temporary runtime state.
7. **Live evidence:** authorized future native playback must log actual note identities, judgement/offset, raw type, clock/rate, health before/after, attached callbacks, decision timestamp, visible branch, icon/guardian state and fade-layer samples. Save composed screenshots/video at the key room and ending boundaries and inspect retained errors with coverage limits. This audit supplies no new live proof.

Scoped documentation delivery check: PASS for R-02/R-15/R-16 (plain technical prose, no generic calls to action), R-17/R-36/R-38 (counts/hashes tied to files and unknowns labeled), R-23/R-33 (only the requested report added; no visual assets or implementation patched), and R-31 (tables compare concrete source/adapter states). Copy checklist PASS: no invented playback, people or measurements. Untouched blocks: runtime, converters, source pack, tests, UI design, keys/config and git state. These documentation checks do not certify the audited gameplay.
