# Gameplay health and scoring fidelity research

Baseline requested: ff46c7b, loader 1.6.0, converter 1.8.10. Research worker 02. Source-only inspection on 2026-12-17; no original script, binary, live client, Studio or Frost execution. Only this report was written. No tests were run because this assignment permits source and tests read-only.

Paths below use `EXT` for `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted` and `FNF` for the repository's `FNFModTest (Uses Codename Engine)`. Runtime references use `runtime/fnfmodtest_loader.luau`; converter references use `converters/stage_scenes.py` unless otherwise specified. Line numbers refer to the inspected working files. Native client evidence is the retained `evidence/decompiled/Client.lua`, place version 1028; `evidence/manifest.json:39-45` explicitly cautions that recovered source requires runtime validation. That evidence is not a new live observation.

## Coverage and interpretation

Read HANDOFF.md and TODO.md before classifying differences. The four Aire songs' sprite policy and the other songs' 3D policy do not explain health-rule differences. The generic 0.03 drain is an acknowledged historical import approximation (`runtime/README.md:426-429`), not an undisclosed regression. Under the user's new request for original gameplay fidelity, it still needs replacement.

Traversed all 14 built manifests, all 113 built charts and the original text sources referenced by their script inventories. Resolved all 725 script entries by SHA-256 to 650 distinct source files, including `.hxs` and `.stahen`. Inspected health/scoring mutation and hit/miss/ignore candidates; mere script inventory presence is not evidence that an unused custom event or unused note type runs in a song. The generated older fidelity audit identifies the same 725 entries but references archived loader 1.5.10, so it was used for discovery, not as proof of current runtime behavior.

| Built pack | Songs / difficulties | Explicit `gameplay.drain` difficulties | Generic drain difficulties | Sans-skipped difficulties |
| --- | --- | --- | --- | --- |
| AireMuertoImport | 4 / 4 | 0 | 4 | 0 |
| BwesweesImport | 1 / 1 | 0 | 1 | 0 |
| FrenemyImport | 14 / 20 | 3 | 17 | 0 |
| GameoverseImport | 1 / 1 | 0 | 1 | 0 |
| ImportedMod | 8 / 8 | 0 | 7 | 1 |
| KoraImport | 4 / 4 | 0 | 4 | 0 |
| MesmerizedImport | 1 / 1 | 0 | 1 | 0 |
| MikuImport | 1 / 1 | 0 | 1 | 0 |
| NocturnalImport | 1 / 1 | 0 | 1 | 0 |
| OtherfloorImport | 6 / 6 | 1 | 5 | 0 |
| PibbyImport | 1 / 3 | 0 | 3 | 0 |
| SimpgirlImport | 5 / 5 | 5 | 0 | 0 |
| YenImport | 17 / 25 | 2 | 23 | 0 |
| YermanImport | 33 / 33 | 0 | 33 | 0 |
| Total | 97 / 113 | 11 | 101 | 1 |

The 101 generic routes represent 86 songs. Eleven explicit-drain routes represent 10 songs. `snowed-in/normal` is the single current Sans exemption. Thirty-nine difficulties declare some gameplay metadata, but only 12 have an actual health mechanic field: the eleven drain routes plus Nocturnal. Visibility/centering/wave metadata alone must not be counted as health parity.

## Confirmed differences requiring fixes

### HEALTH-01, High: generic drain is applied beyond the source that defines it

- Original: `FNF/songs/healthmechanic.hx:1-4` defines 0.03 per Dad-hit when health >0.2, except a Dad whose XML icon is `sans`. This belongs to the eight-song FNFModTest source collection. `EXT/FNF x Gameoverse/bin/mods/GameOverse/data/game-guardians/health drain.lua:1-4` instead specifies 0.01 when health >0.2; the supplied Blueballed scripts have no corresponding health mutation, as already documented in `runtime/README.md:426-429`.
- Adapter/runtime: converter `gameplay():36-63` has no source-gated rule for the FNF mechanic or Game Guardians. Runtime constants `:20-21`, `extractTimeline():2193-2200` and `dispatchTimelineItem():5294-5332` apply the 0.03 fallback to every chart without an explicit drain, subject only to the guessed Sans exemption.
- Affected: 101 difficulties / 86 songs take the fallback. Seven of those difficulties / seven songs are the intended non-Sans FNF source collection; 94 difficulties / 79 songs inherit behavior from another collection. This count describes scope, not 94 individually identical defects: several sources define a different drain, many define none. Definitive examples: Game Guardians Normal (one song/difficulty), Blueballed Easy/Normal/Hard (one song/three difficulties), all 33 Yerman songs/difficulties.
- Actual: source-specific rules are replaced by a universal chart-head penalty, including mod songs with no health-drain handler.
- Exact recommendation: emit explicit source-reviewed drain programs, including an explicit empty/disabled program for reviewed sources without drain; reserve the 0.03 rule for the hash `30ee72db1bc4ede0b939e9ab1a5eaa4031d54c0b50dda5b0114088111bc7487c`. Remove the unconditional fallback. Emit Game Guardians Normal's 0.01/>0.2 program; do not activate its `script.lua:5-7,15-17,25-27,35-37` Hard-only rules (`difficulty == 2`) for Normal. Keep independent simultaneously loaded source handlers additive where applicable.
- Proof plan: manifest matrix for all 113 routes with source hash and an explicit drain/no-drain decision; synthetic opponent heads and holds at identical health for FNF, Blueballed, Game Guardians and Yerman; live controlled no-input observations with native drain setting both off and on. Verify no score/persistence remotes are enabled by the correction.

### HEALTH-02, High, settings-dependent: generic charts can receive native drain as well

- Original: the one-source rule above is a single source callback (`FNF/songs/healthmechanic.hx:1-4`); it has no dependency on Afternight's player drain preference.
- Runtime: `attachGameplayCallbacks():4423-4427` disables `allowHealthDrain` only for explicit `gameplay.drain`. Generic scheduling at `:5294-5332` neither disables it nor consults the preference. The retained native `Client.lua:9190-9194,9234-9235` copies settings and enables drain for singleplayer; `:6608-6619` additionally drains when `HealthDrain` or `forceHealthDrain` is set, including native sustain scaling and user intensity/loss multipliers.
- Affected: 101 generic difficulties / 86 songs are exposed to duplicate drain; the Sans-exempt difficulty can still receive native drain even though its loader penalty is skipped. Explicit-drain routes correctly disable native drain after load, because attachment happens at loader `:7406`, before Start at `:7415`. Native Start (`Client.lua:10579-10633`) does not re-enable it in the retained source. Do not report attachment as missing or the explicit override as definitely overwritten.
- Exact recommendation: make source gameplay health own native drain suppression for every imported chart, including reviewed no-drain charts and Sans. Snapshot the actual post-load health-stat table, disable its native drain before Start, restore once on teardown, and retain ownership checks if another system replaces the table or state. Keep source callbacks as the only drain path.
- Proof plan: run each of source-drain, source-no-drain and Sans with native HealthDrain off/on and forceHealthDrain false/true; final health must be invariant to those settings. Recheck current native code/version before claiming this retained-source conditional is a live result. Cover Stop, failed Start, replay and switch to an ordinary native song.

### HEALTH-03, Medium: explicit rules turn threshold checks into hard floors

- Original: Furdevil `EXT/yen/assets/shared/data/furdevil/script.lua:38-43`, Shatan `EXT/frenemy update possibly/data/Shatan/shatanScript.lua:53-78`, Simpgirl `EXT/simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/scripts/stahenrule.stahen:379-385`, and Romitoaethos `EXT/otherfloor/bin/mods/otropiso april fools/data/romitoaethos/healthdrain.lua:1-4` all check current health >threshold, then subtract the complete amount. They permit one-hit undershoot.
- Adapter/runtime: converter `:45-55` stores thresholds as row field 3; loader `:4498-4499` clamps each result with `math.max(threshold, health-amount)`.
- Affected: 9 songs / 10 difficulties: Shatan Normal/Raffi and Shatanr Raffi; Romitoaethos Old; all five Simpgirl songs; Furdevil Buck. Asylum's zero clamp is a separate lethal-health error below.
- Example: Romitoaethos at 0.151 should become 0.135, not 0.15. Furdevil 0.101 minus 0.025 should become 0.076.
- Exact recommendation: represent `stopThreshold` separately from optional `clampMinimum`; default to no clamp for these source handlers and subtract the exact amount if pre-hit health exceeds the threshold. Preserve successive source-handler checks rather than combining thresholds mathematically.
- Proof plan: below/equal/one epsilon above threshold, large drain, zero drain and two same-time hits. Verify at 0.5x/1x/2x that damage per source hit is unchanged.

### HEALTH-04, High: Shatan loses its continuous health drain

- Original: `EXT/frenemy update possibly/data/Shatan/shatanScript.lua:73-79` subtracts 0.0003 on every `onUpdate` while 514 <curStep<1532 and health >0.05. `data/Shatanr/shatanScript.lua:73-79` is byte-identical. This is independent of the opponent-hit handler at `:53-71`.
- Adapter/runtime: converter `:48-51` exports only hit drain and resets; loader `syncGameplay():4378-4395` has no continuous drain. The 0.0195 row at step 515 correctly represents the overlapping 0.015+0.0045 opponent-hit conditions; it does not account for continuous drain.
- Affected: 2 songs / 3 difficulties (Shatan Normal/Raffi, Shatanr Raffi).
- Exact recommendation: add a separately clock-gated update rule for steps 515 through 1531 inclusive, threshold 0.05, amount 0.0003 per original update. Preserve source callback ordering with resets/randomization. Source behavior depends on update frequency: a stable elapsed-time normalization is an explicit approximation and must not silently be called exact. If choosing a documented 60-Hz adaptation, use 0.018 per real second only after policy approval; do not multiply by playback rate without deciding whether to preserve real-time updates or song-time accumulated damage.
- Proof plan: no-opponent-note intervals still lose health; deterministic 30/60/120-update traces, step 514/515/1531/1532, paused clock, and playback rates. Report the selected update-frequency policy and original engine uncertainty separately.

### HEALTH-05, High: Shatan's beat health randomization is absent

- Original: the same Shatan/Shatanr script `:43-50` sets health to a uniform random float in [0.5,1.5) on each beat when 1292 <curStep<1530.
- Runtime: converter `:48-51` omits it; loader beat callback `:4444-4445` only forwards scenery callbacks; health sync `:4378-4395` performs resets/endings only.
- Affected: the same 2 songs / 3 difficulties.
- Exact recommendation: export a reviewed beat-health rule, exclusive step boundaries 1292 and 1530, min 0.5/max 1.5; apply once per source beat using a run-local random generator, with injectable deterministic samples for tests. Coordinate the source order relative to Shatan's per-update subtraction and global hit drain. A fixed clamp or periodic heal is not equivalent.
- Proof plan: sampled random values 0/0.5/just below1 produce 0.5/1/just below1.5; no assignment outside range; replay clears beat-consumption state. Live observe multiple assignments and teardown without claiming identical random sequences across engines.

### HEALTH-06, High: Frenemy's global additional drain is omitted

- Original: `EXT/frenemy update possibly/scripts/hpdrain.lua:1-6` subtracts 0.01 on each opponentNoteHit while health >0.05. It is inventoried in Frenemy's manifest and included as a global handler by `converters/codename_to_afn.py:2564-2565`. Shatan additionally has its own song handler.
- Adapter/runtime: converter `gameplay():36-63` does not recognize this hash (`8543e90af96a93f9edb1682b31f3942e0b1c1d68be578dc3654e15a53dc3a0e5`). Seventeen Frenemy difficulties get generic 0.03/>0.2 instead; Shatan's three explicit routes suppress fallback but still omit this independent 0.01 component (`:5295`, `:4495-4500`).
- Affected: 14 songs / 20 difficulties, with Shatan overlap called out rather than counted as another independent population.
- Exact recommendation: emit additive ordered hit handlers from global and selected song scripts; global Frenemy 0.01/>0.05 applies outside Shatan's step window as well. Execute sequential checks against updated health. Do not merge 0.01+0.015 into one subtraction with one clamp near threshold. Preserve sustain behavior of each source callback.
- Proof plan: ordinary Frenemy song at health1 should lose0.01 per source callback, Shatan before400 should also lose0.01, and in active windows should execute both handlers. Test around0.05 and same-frame callback ordering; inspect the original loader's script order if exact near-threshold ordering is required.

### HEALTH-07, High: Nocturnal's head-only opponent drain is replaced

- Original: `EXT/nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/scripts/icons.lua:9-17` applies -0.019 only on non-sustain hits when health >0.25.
- Adapter/runtime: converter `:42-43` emits Custard metadata but no drain; loader generic path `:2193-2200,5294-5332` subtracts0.03 on chart heads above0.2.
- Affected: 1 song / 1 difficulty, Nocturnal Protocol Hard (533 opponent heads, 35 opponent hold heads in the built chart).
- Exact recommendation: source-gate a head-only 0.019 program with stopThreshold0.25 and no minimum clamp, overriding the fallback; disable native drain as in HEALTH-02. Custard collection and ending art remain the other worker's responsibility; coordinate this drain because it changes health before and after the ending.
- Proof plan: 1 ->0.981 on head; sustain tick unchanged; 0.251 ->0.232;0.25 unchanged. Repeat around the ending health assignment and on replay. Current head-only fallback coincidentally avoids sustain ticks but has the wrong amount/threshold.

### HEALTH-08, High: Asylum applies head-only damage to sustain ticks and prevents lethal subtraction

- Original: `EXT/yen/assets/shared/data/asylum/script.lua:16-28` explicitly wraps all damage in `if not isSustain`; before beat544 subtract0.00425, in section136 subtract0.05, from section137 subtract0.007. There is no health threshold or floor.
- Adapter/runtime: converter `:59-60` exports time rows with floor0 but no sustain filter. Loader `:4492-4500` drains on all native opponent-hit callbacks and skips when health<=0, then clamps to0. Native `Client.lua:6572-6588` permits opponent sustain callbacks.
- Affected: 1 song / 1 difficulty, Asylum Buck (1,587 opponent heads;12 hold heads produce additional native sustain objects).
- Exact recommendation: add `headsOnly=true`, preserve unbounded subtraction and the source beat/section boundaries; represent no threshold as absent, not0. At0.002 a qualifying head should set -0.00225. Use the original section progression, or prove step2176/2192 equivalence against chart section lengths; converter currently assumes those conversions.
- Proof plan: sustain head/tick/end across all three regimes, low-health lethal subtraction, beat543/544 and section136/137 transitions at0.5x/1x/2x; live confirm native defeat processing after negative setHealth rather than merely asserting a zero value.

### HEALTH-09, High: Sebone Conditioning's gated damage is missing

- Original: `EXT/yen/assets/shared/data/sebone-conditioning/scripts/scream.lua:39-60` subtracts0.05 on opponent hits above0.1 only while `raging`; `:152-153` enables at step1416 and `:170-171` disables at1528.
- Adapter/runtime: converter `:36-63` exports only centering for this song. Loader generic drain `:5294-5332` instead applies0.03 above0.2 throughout the entire song and only on chart heads.
- Affected: exactly 1 song / 1 difficulty, Sebone Conditioning Buck. The Old difficulty resolves `assets/shared/data/sebone-conditioning-old/script.lua:1-43`, which has no such damage handler; do not apply the Buck program to Old merely because the displayed song id matches. Built Buck has536 opponent heads and110 opponent hold heads; Old has590/90 respectively.
- Exact recommendation: hash-gate this handler, export disabled/enabled/disabled intervals at0/step1416/step1528 with amount0.05, stopThreshold0.1 and no clamp; permit sustain callbacks because this source handler has no sustain exclusion. Separately remove Old's unrelated fallback under HEALTH-01.
- Proof plan: heads/ticks immediately before/at/after both boundaries; 0.101 ->0.051; ensure Old stays unaffected; verify native damage does not stack.

### HEALTH-10, High: J-crisis's extra miss penalty is absent

- Original: `EXT/yen/assets/shared/data/j-crisis/script.lua:13-15` subtracts another0.5 on every noteMiss, without sustain exclusion. This is separate from ordinary engine miss health.
- Adapter/runtime: converter `:36-63` emits no miss rule; callbacks `:4443-4503` have no `onNoteMiss`. Retained native `Client.lua:6677-6694` offers that callback before its normal `removeHealth(data.missHealth)`.
- Affected: 1 song / 1 difficulty, J-crisis Buck.
- Exact recommendation: export source-gated `onNoteMiss` absolute delta -0.5 and apply through setHealth, preserving the ordinary native miss subtraction. Do not attach to `onGhostMiss` because original noteMissPress is not supplied, and do not multiply the extra0.5 by native user loss multipliers. Respect native callback duplicate/hold semantics explicitly rather than suppressing all sustain misses.
- Proof plan: one missed head, a missed sustain sequence, successful hit, ghost press, and two simultaneous misses; verify additional0.5 per source noteMiss and ordinary miss loss separately. Include death and replay cleanup.

### HEALTH-11, Medium: source scoring scripts are not ported

- Original: `FNF/songs/vslice scoring.hxs:1-5` computes per-hit score as trunc(500*(1-1/(1+exp(-0.080*(clamp(abs(songPosition-strumTime),5,160)-54.99))))+9). `FNF/songs/sustain score bonus.hxs:7-20,24-49` adds trunc(250*elapsed) each update while a successfully started hold's timer is active; it tracks CPU flags and strumline/lane.
- Adapter/runtime: Codename conversion `converters/codename_to_afn.py:1224-1233` emits ordinary notes without this scoring metadata. Loader callbacks `:4450-4490` do not alter the native judgement object or hold scoring. Native `Client.lua:6386-6390,6500-6502` uses the selected native rating module; `:6412-6429,6467-6475` has its own sustain scoring path. The guard's ban on remote score submission is intentional and must stay.
- Affected: 8 songs / 8 difficulties in ImportedMod, including Sans-exempt Snowed In. The exact native score difference depends on the player's rating module and sustain-score setting; source-rule omission itself is confirmed.
- Exact recommendation: emit hash-gated source scoring metadata. Adapt the native per-hit judgement's score in the callback before consumption, without changing unrelated judgements shared by other songs. Provide a local source hold-score accumulator faithful to the timer/CPU rules and avoid also counting native sustain bonus. Keep scores local and clearly distinguish adapted local results from submitted/native results.
- Proof plan: timing offsets5/54.99/160 and outside clamps; head vs sustain callbacks; two lanes held together; CPU line; release/re-hit and frame-rate integer truncation. The source hold script checks its timer rather than current key state, so a more forgiving or stricter modern hold model would be a deliberate policy change. Live compare displayed local score with a deterministic calculation; do not enable submission to obtain parity.

## Approximation, policy, and lifecycle issues

### HEALTH-12, Medium approximation: Shatan resets run once after a crossing, not throughout the source step

- Original: `EXT/frenemy update possibly/data/Shatan/shatanScript.lua:100-102,120-121` assigns health1 on every update where curStep equals1024 or400; Shatanr's handler is identical.
- Adapter/runtime: converter `:50` stores two timestamps; `syncGameplay():4384-4388` consumes each only once. Scheduler `:5631-5655` polls every0.05 real seconds and can apply a crossed reset after the source step or after nearby hits.
- Affected: 2 songs / 3 difficulties. At step400 an opponent hit after the one reset leaves health below1; the source's next update in that same step sets it back to1. At increased playback rate, fixed polling consumes a larger span of song time (about100ms at2x).
- Exact recommendation: represent equality-step assignments as active step windows, apply in the source update phase for every update in the window, and preserve source ordering relative to continuous damage and beat randomization. If intentionally keeping once-only robust crossing semantics, label that as an adaptation and test it; it is not strict source parity.
- Proof plan: several updates and opponent hits within one reset step, a delayed frame skipping a complete step,0.5x/1x/2x and replay. Source behavior on a skipped step is also different: equality may never fire, while the current catch-up reset always fires.

### HEALTH-13, Medium approximation/unknown: Furdevil gain gating is evaluated at hit time instead of source update time

- Original: `EXT/yen/assets/shared/data/furdevil/script.lua:47-58,82-85,102-105,135-145` updates healthGain every update:0 when DomainExpansion and health>0.2, otherwise1. It affects gain multiplication generally, not an explicitly named note property.
- Adapter/runtime: converter `:47` encodes0.2/2/0.2 thresholds. Loader `:4455-4467` temporarily sets only `note.hitHealth=0` at hit time; `:4485-4490` restores it. Native `Client.lua:6390,6539,6559` confirms the callback runs before health addition and post callback after it; `:6749-6751` shows native gain multipliers. Therefore the basic temporary note suppression is attached and ordered correctly, contrary to a possible missing-callback hypothesis.
- Affected: 1 song / 1 difficulty, Furdevil Buck. Ordinary isolated hits at stable health have the intended threshold behavior. Same-update stacked hits crossing0.2 can differ because source healthGain can remain1 until the next onUpdate while the adapter recomputes immediately; a non-note native gain path is not gated at all. No source non-note heal path was identified for this song, so do not inflate that hypothetical into a confirmed current-chart defect.
- Exact recommendation: export DomainExpansion boolean intervals and set a source-owned gain factor during native update at the corresponding source phase; restore the prior multiplier on cleanup. If retaining per-note mutation to avoid global interference, explicitly adopt hit-time gating as a policy and restrict suppression to positive gains so a future damage note is not neutralized. Never treat a 2-health threshold as proof of general `healthGain=1` semantics.
- Proof plan: health0.199 with two simultaneous healing hits, health0.2 exactly, existing gainMult/globalGainMult values, a negative hitHealth fixture, error/early return, Stop while pending, and replay. Existing test `tests/test_loader_runtime.py:220-257` checks basic mutation/restoration but not update-phase parity or stacked threshold crossing.

### HEALTH-14, Medium limitation: source update/frame frequency needs an explicit playback-rate contract

- Original: Shatan's continuous update and reset handlers (`.../shatanScript.lua:73-79,100-102,120-121`) and FNF hold score (`FNF/songs/sustain score bonus.hxs:7-20`) have different units: per original update vs elapsed seconds. Per-hit rules such as Furdevil `script.lua:38-43` are yet another unit.
- Adapter/runtime: `nowMs():2250-2268` follows source song position rather than multiplying timestamps by rate, which is appropriate for timed boundaries. `schedulerLoop():5655` uses a fixed real0.05s poll. Per-hit callback amount at `:4499` is not multiplied by rate, also appropriate for per-hit damage. The defect is not a missing blanket rate multiplier.
- Affected: exact frame-frequency choices apply to Shatan (2 songs/3 difficulties) and FNF hold scoring (8/8); boundary delivery quality affects all12 health-rule difficulties and101 generic routes.
- Exact recommendation: tag operations with `perHit`, `perSourceUpdate`, `perBeat`, `perRealSecond` or `stepAssignment` units and schedule each accordingly. Preserve fractional song-time boundary calculations. Document any normalized source-update rate; never multiply all damage or healing by ctx.rate. The runtime currently offers rate selection0.5-2 at `:6775-6783`; mid-song interactive rate changes were not found in this health adapter.
- Proof plan: identical hit sequences at0.5x/1x/2x lose the same per-hit total; elapsed-based bonuses follow the chosen source's elapsed units; frame-dependent rules use explicit deterministic update sequences. Separate input healing per real key press from song-time events.

## Unknowns and cases that must not become false positives

### HEALTH-15, Medium unknown: Space healing's engine message dispatch is not established

- Original: `EXT/simpgirl/SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/stages/sexALT.stahen:108-113` checks keyJustPressed('space') inside `onMessageStahen`, then adds0.10. The trigger dispatch frequency and focus/consumption semantics belong to the original engine, not this script alone.
- Adapter/runtime: converter `:57-58` emits0.1; loader `:4506-4516` grants0.1 on unprocessed physical Space InputBegan while phase isplaying, clamped to maxHealth. This is a reasonable local input port, but not source-proven timing/focus parity.
- Affected: 1 song / 1 difficulty, Iwannahangmyslf Stx.
- Recommendation: retain physical press semantics pending original engine dispatch evidence; record the message dispatcher and whether a message arrives each update before declaring exactness. If the message is regular update delivery, bind once to the equivalent input edge. Do not add a cooldown absent from source. Keep native gain multipliers out of the absolute+0.1 source mutation.
- Proof plan: press vs hold, rapid release/press, key bound to a lane, focused textbox/processed input, countdown/pause/Stop and0.5x/2x. Current mock tests `tests/test_loader_runtime.py:245-249` cover only the local adapter's processed/unrelated-key guard. Source cap behavior and original key/message ordering remain unknown.

### HEALTH-16, Medium unknown: Custard heal amount/order, late heals and native custom-note initialization

- Original: `EXT/nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua:33-44,48-60` changes texture, sets isSustainNote=false and noAnimation=true, and adds0.23 on every successful Custard callback; it never sets hitHealth/missHealth/ignoreNote/hitCausesMiss. Therefore there is no source basis for turning Custards into ignored misses, hurt notes or zero ordinary heal notes. `:65-91` makes the ending decision and bad-health assignment separately.
- Adapter/runtime: `:4471-4482` identifies rawData[4], excludes sustains, deduplicates by timestamp/lane and adds0.23 clamped2 before native `Client.lua:6539` ordinary hit heal; collection and heal are both disabled after the ending boundary. Source heal callback itself has no late-hit cutoff. `:6992-6996` builds a per-run key set; `:6918-6922` correctly initializes counters/maps. All10 built Custards have sustain length0; last is196736.842ms,315.789ms before the197052.632ms decision. Consequently a source sustain-conversion discrepancy is not demonstrated by current chart rows, and a late hit after the ending depends on the effective hit window/rate.
- Affected: 1 song / 1 difficulty,10 Custard heads. Ending-story worker owns decision/art; these health observations are shared overlap.
- Recommendation: verify native Note/custom-type initialization and ordinary Psych health callback order before changing total healing. Preserve+0.23 in addition to ordinary heal unless source engine evidence says otherwise. Separate `canHeal` from `canAffectEndingCount` if late successful callbacks are possible; source allows healing after its decision even though it cannot change an already chosen image. Apply noAnimation through source-reviewed note initialization rather than making it a gameplay miss/ignore flag. Do not invent a Custard miss penalty.
- Proof plan: one real successful Custard's pre/post/native heal total, failed/hurt callback fixture, stacked ordinary note same timestamp/lane, duplicate callback, last Custard near boundary at0.5x/1x/2x, end-clamped health, replay and Stop. Existing tests `tests/test_loader_runtime.py:220-241` mock callback invocation; they prove local dedup/success guards, not native successful-input delivery or final ordinary heal. Native `Client.lua:6373-6397` also permits another callback to destroy a note after the pre callback, so authoritative success should be finalized after native validity if coexistence is supported.

### HEALTH-17, Low unknown: callback discovery failure silently degrades health rules

- Original: each reviewed source health callback above presumes normal engine registration. Representative exact source: `EXT/yen/assets/shared/data/furdevil/script.lua:38-58`.
- Adapter/runtime: `attachGameplayCallbacks():4415-4422` locates a native script pack by upvalue shape and can returnfalse; call `:7406-7408` records callbacksAttached but Start continues. Timeline fallback returns immediately whenever a drain table exists (`:5295`), regardless of actual attachment. A discovery failure therefore removes source drain, gain limits, Space healing and Custard collection without a blocking error. This is a concrete failure-path weakness, not evidence that current attachment fails; parent and prior fixtures establish attachment exists.
- Affected if discovery fails:12 health-rule difficulties /11 songs; stage/animation callbacks may broaden impact outside this worker's scope.
- Recommendation: before Start, require callbacksAttached for any imported rule needing callbacks and produce an actionable local compatibility failure, or install a verified alternative native hook. Do not silently substitute chart-head damage for sustain-sensitive source programs. Keep teardown safe for partial registration.
- Proof plan: missing pack, add() throws before/after partial registration, replaced health-stat table, failed Start, replay, and successful attachment. Record callbacksAttached and expected mechanic count in live evidence.

## Reviewed exclusions and remaining evidence needs

No current built chart contains `MissNote`, `mimi`, `Hurt Note`, `connorhurt`, `connorshoot` or `connordefence`. Mesmerized's supplied `custom_notetypes/MissNote.lua:1-7` and `mimi.lua:1-16` set ignoreNote, but those types have zero occurrences in its represented chart; do not report their missing ignore behavior as a current-song health defect. Its41 `SwicthYtrolled` and144 `GoFasttrolled` notes have position/rotation handlers (`.../SwicthYtrolled.lua:6-50`, `.../GoFasttrolled.lua:6-48`) with no heal/damage/miss override. Their visibility/movement fidelity belongs to the note-modchart worker. Likewise Asylum `script.hx:332-408` routes singing/miss animation, not health; its source noMissAnimation changes are presentation concerns.

Frenemy `custom_events/Health Limit.lua:11-40`, Otherfloor `custom_events/Health Drain.lua:1-11`, `healthlmao.lua:1-9`, and `PlayAsDad.lua:129-233` contain potential gameplay code but must be matched to chart event occurrences before application. No Health Limit/Health Drain/healthlmao/PlayAsDad event occurrence was identified in the represented built event inventory. A custom-event file present in a pack does not establish activation. Frenemy `data/fortnite.hx:75` and `data/shranny/sugar.hx:87` are outside represented song routes; they are not missing mechanics in this113-chart build.

Sans handling currently guesses from icon/character metadata (`loader:2222-2247`), whereas source checks Dad's XML icon. Current Snowed In matches the exemption; no mismatched represented source was established. Extend source-gated metadata to record the actual resolved source icon instead of relying on character id for future packs.

The default timeline contains only note heads (`loader:2188-2200`) and is dispatched by a fixed poll (`:5633-5655`), while native opponent callbacks include sustain objects (`Client.lua:6585-6588`). This is a confirmed architectural mismatch for source callbacks that run on all source sustain ticks, but the exact count/timing of Psych vs Afternight sustain objects depends on their generation code and source playback rate. Do not assume native tick count is automatically exact after moving all rules to callbacks. Build fixtures from each original engine's hold segmentation, including simple-sustain mode; source head-only Asylum/Nocturnal are unambiguous and should be fixed first.

Existing tests validate the current adapter contract, including the clamped drain behavior (`tests/test_loader_runtime.py:242-244`), restoration and successful-note guards. They do not establish source parity. Required follow-up evidence is current native callback/health-stat version confirmation, deterministic source-semantic unit fixtures, and controlled live health deltas for the named songs/rates/settings. Full-song tests alone would obscure threshold, duplicate-native-drain and callback-order defects.
