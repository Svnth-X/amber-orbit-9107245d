# Notes and timing fidelity research

Research worker 01, 2026-12-17. Requested baseline: ff46c7b, loader 1.6.0, converter 1.8.10. Scope: chart note rows, ownership, additional strumlines, duplicate notes, sustain construction, tempo, offset, scroll speed, note types and ordering. No original Lua, Haxe, HScript, stahen or binary was executed. No live client, Studio or Frost calls were made. Findings below distinguish file observations from behavior predicted by archived native code.

## Evidence and coverage

All 113 manifest-selected source chart files were opened and their SHA-256 values matched `difficulties[].sourceSha256`. All 113 built charts were opened. An independent Python data scan compared every row, including its source order for Psych charts and the converter's documented `(time,lane)` sort for Codename. Result: **87,606 source heads, 87,606 exported heads, zero row mismatches** after the documented ownership mapping. This establishes export fidelity, not the number of heads or holds that native playback retains.

The scan found 13,700 positive source sustain lengths, 41 positive-time BPM transitions in 15 difficulties, five time-zero BPM entries, 22 exact same-side/same-lane duplicate adjacencies and four additional same-side/same-lane adjacencies less than 5 ms apart. All 12 Codename charts use type-0 notes, two populated four-key sides and no populated additional strumline. Eight have an empty third strumline; Memory Card's empty third line is type 0. All 101 Psych charts have no fifth-or-later note-row field to lose. No Codename note has fields beyond `time`, `id`, `sLen`, `type`.

| Built pack | Songs / difficulties | Heads | Positive holds | Absolute-player-first Psych charts | Positive-time BPM transitions |
| --- | ---: | ---: | ---: | ---: | ---: |
| AireMuertoImport | 4 / 4 | 1,861 | 23 | 0 | 7 |
| BwesweesImport | 1 / 1 | 812 | 234 | 0 | 0 |
| FrenemyImport | 14 / 20 | 12,843 | 1,859 | 0 | 19 |
| GameoverseImport | 1 / 1 | 1,108 | 286 | 1 | 2 |
| ImportedMod, Gumballs | 8 / 8 | 5,195 | 1,108 | 0 | 1 |
| KoraImport | 4 / 4 | 7,688 | 1,115 | 0 | 0 |
| MesmerizedImport | 1 / 1 | 783 | 146 | 0 | 0 |
| MikuImport | 1 / 1 | 833 | 96 | 0 | 0 |
| NocturnalImport | 1 / 1 | 978 | 166 | 1 | 0 |
| OtherfloorImport | 6 / 6 | 3,362 | 871 | 6 | 0 |
| PibbyImport | 1 / 3 | 5,324 | 1,133 | 3 | 0 |
| SimpgirlImport | 5 / 5 | 7,448 | 1,150 | 0 | 0 |
| YenImport | 17 / 25 | 22,051 | 2,269 | 25 | 11 |
| YermanImport | 33 / 33 | 17,320 | 3,244 | 0 | 1 |
| Total | 97 / 113 | 87,606 | 13,700 | 36 | 41 |

Source roots used below:

- `R = C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`.
- Gumballs: repository `FNFModTest (Uses Codename Engine)/`.
- Kora: `R/Vs Kora/assets/`; other packs use `R/<manifest.provenance.sourcePack>/` plus the exact difficulty `source` path.
- `N = evidence/decompiled/`. These are recovered native sources for Afternight place 13042495892, version 1028, captured on 2026-12-12. `evidence/manifest.json:2` and `:39` state capture date, selected-module coverage and the decompiler caveat. This investigation does not refresh that native snapshot.
- `CNE = CodenameEngine-main.zip/CodenameEngine-main/`. ZIP members were read as text in memory. ZIP SHA-256: `9e9ea48723500c2753ce971c0cb585e9051b1d46fa3a1a4626e300bb2c1cf3b3`. This supplied main-branch source is a semantics reference; its exact relationship to the packaged engine builds is unknown.

Working loader SHA-256 matched the handoff's deployed 1.6.0 snapshot: `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`. Converter hash: `d1d9b181bd4a5f2dba6397f9378cd544fc5a703ff014dcac118a8c5c1e9b9ce8`. Archived native Client hash: `66cd47dd0ec8eb20e3df9a507820995af1aceeed1bd995ac7d749516e9baa1ff`; native Conductor hash: `9cf7098a91b626d4228f9b4206625a47a84f88c129d0431b4b9bca000bb9f709`.

Existing check run: `python -B -m unittest discover -s tests -p test_codename_import.py -q`, **59 passed** in 18.035 s. The whole 174-test suite was not rerun. These tests exercise the repository importer, not original source scripts or native gameplay. Existing tests `tests/test_codename_import.py:94`, `:148`, `:183`, `:653` prove row retention, BPM export, stack retention and lane mapping respectively; they do not establish native hold construction or native queue behavior.

## NOTE-01: Native top-level BPM maps lose accumulated step position

**Severity: High. Status: confirmed native algorithm mismatch in archived code; live impact needs measurement.**

`converters/codename_to_afn.py:2241` accumulates Psych section time correctly, then `:2325` emits a top-level `bpmChanges` array. Native `N/Conductor.lua:117` takes that array preferentially. At `:137`, every transition gets `stepTime = startTime / Conductor.StepCrochet`, using the initial song step length. It does not integrate earlier tempo segments. Native playback uses this anchor directly at `N/Client.lua:7554` and `:7563`. The converter and loader do not repair these anchors (`runtime/fnfmodtest_loader.luau:5365` explicitly defers BPM handling to native).

The first transition after song zero is correct. Later transitions after a genuinely different tempo can jump the step/beat clock backward or forward while audio and absolute note heads remain at their original milliseconds. This affects beat callbacks, camera bops, character sync and any native step-based behavior. It is not evidence that audio or head timestamps themselves drift.

**Affected: 11 difficulties, 37 positive-time BPM cues in those difficulties.** The first cue in each difficulty still has a correct initial-tempo anchor; the later cues are exposed to accumulated-position errors. All source hashes were verified. The table gives the last transition's expected accumulated step versus the native anchor; source paths are relative to the pack source root above. Source line anchors identify chart/section data, with exact transition values available in the built chart and manifest provenance.

| Pack / song / difficulty | Original source file:line | Last transition ms | Expected step | Native anchor | Error in steps |
| --- | --- | ---: | ---: | ---: | ---: |
| Aire / detras-del-palo / normal | `AIREMUERTOHOTFIX/mods/AIRE MUERTO/data/detras-del-palo/detras-del-palo.json:1559` | 50830.284 | 520 | 481.193355 | -38.806645 |
| Aire / se-busca / normal | `AIREMUERTOHOTFIX/mods/AIRE MUERTO/data/se-busca/se-busca.json:175` | 50830.401 | 576 | 542.190944 | -33.809054 |
| Frenemy / shatan / normal | `data/Shatan/shatan.json:935` | 79160.940 | 768 | 738.835440 | -29.164556 |
| Frenemy / shatan / raffi | `data/Shatan/shatan-raffi.json:938` | 79160.940 | 768 | 738.835440 | -29.164556 |
| Frenemy / shatanr / raffi | `data/Shatanr/shatanr-raffi.json:938` | 79160.940 | 768 | 738.835440 | -29.164556 |
| Frenemy / shaubergine / normal | `data/shaubergine/shaubergine.json:24` | 341013.582 | 3280 | 2955.451044 | -324.548957 |
| Frenemy / shwardance / normal | `data/shwardance/shwardance.json:424` | 41405.577 | 384 | 207.027885 | -176.972117 |
| Gameoverse / game-guardians / normal | `bin/mods/GameOverse/data/game-guardians/game-guardians.json:118` | 106971.429 | 1176 | 1248.000005 | +72 |
| Yen / deadair70l / buck | `assets/shared/data/deadair70L/deadair70l-buck.json:1090` | 55529.509 | 576 | 518.275417 | -57.724579 |
| Yen / sweet-business / buck | `assets/shared/data/sweet-business/sweet-business-buck.json:405` | 104584.718 | 1024 | 1199.238100 | +175.238098 |
| Yen / sweet-business / old | `assets/shared/data/sweet-business/sweet-business-old.json:13` | 104789.720 | 880 | 1117.757013 | +237.757011 |

Examples of verified source hashes: Detrás `e5c0d9761e3cbfda2371d75c2318f69caa8563a255c3b281fe49982010f738f2`; Game Guardians `48a12b9be8c57aaa2b9f16eb2405afe783100825d7764775bbbbd54b2a4328d4`; Sweet Business Buck `e5717a09320e73e341dc7887cf69e537359a27b0a8f925ce0f2cf6b81d311f30`.

**Before / required after:** Game Guardians' second transition should continue from step 1176 at 106971.429 ms; the archived native code anchors it at 1248. Required behavior is continuity across each BPM boundary, with the next interval using its new step length. `CNE/source/funkin/backend/system/Conductor.hx:215` provides an explicit accumulated-position reference for Codename; Psych section integration already supplies the expected values here.

**Recommended method:** adapt native `BPMChangeMap` construction for local songs using accumulated steps and preserve/restore the original mapper. Alternatively, for these section-based Psych charts, omit the top-level map only after proving native section-derived mapping preserves all boundaries and time-zero tempo policy. Native `N/Conductor.lua:154` already has an accumulated-section branch. Do not remove maps globally without considering arbitrary-time Codename BPM events. Do not compensate by shifting note times.

**Regression:** execute extracted native map/clock logic against all 15 tempo-changing difficulties and assert continuity before/at/after every transition, including time-zero tempo overrides and three different consecutive tempos. Include fractional sections and the 72-step Game Guardians jump. **Live verification:** sample `DecimalStep`, `Step`, `Beat`, BPM and song milliseconds around every boundary in these 11 difficulties, then replay and Stop; compare note-head timestamps independently. Native archived behavior has not been newly observed live.

## NOTE-02: Floating sustain lengths can turn full-step Codename holds into taps

**Severity: High. Status: confirmed arithmetic/data mismatch; native visual and scoring effect predicted from recovered code.**

Converter note rows preserve `sLen` exactly at `converters/codename_to_afn.py:1229` and `:1233`. Native `N/Client.lua:5497` computes `sustainMs // StepCrochet`; only a positive result builds any sustain. Many authored decimal values are infinitesimally below an exact one-step value. For example, Funk101 exports 108.695652173913 ms while `15000/138` is approximately 108.69565217391305 ms. The floor is zero. This is substantially different from deliberately retaining the source's milliseconds.

The supplied Codename source tests `sLen > stepCrochet*0.75` and retains partial final segments, `CNE/source/funkin/game/StrumLine.hx:158` and `:179`. Thus these values create source holds under that source implementation but no native hold under the archived Afternight implementation. ZIP member StrumLine hash: `1e63b1900f6b5faf49da29ee2d6ad8a6a0c18ec6070d624ced7a7c1e8ca8567b`.

**Affected: 496 one-step holds in seven Codename difficulties.** All source files are minified JSON, so line 1 is the exact source line. The raw-data count uses `0 < stepMs-sLen < 0.001 ms`; all values also exceed the source's 0.75-step threshold.

| Pack / song / difficulty | Source file:line | Hold-to-tap candidates |
| --- | --- | ---: |
| Gumballs / funk101 / normal | `songs/funk101/charts/normal.json:1` | 18 |
| Gumballs / memory-card / normal | `songs/memory card/charts/normal.json:1` | 224 |
| Gumballs / oh-brother / normal | `songs/oh brother/charts/normal.json:1` | 4 |
| Gumballs / snowed-in / normal | `songs/snowed in/charts/normal.json:1` | 20 |
| Kora / da-pulse-fox / hard | `songs/Da Pulse Fox/charts/Hard.json:1` | 142 |
| Kora / love-flower / hard | `songs/Love Flower/charts/Hard.json:1` | 55 |
| Kora / not-triple-times / hard | `songs/Not triple times/charts/hard.json:1` | 33 |

Verified example hashes: Funk101 `14a255075e7d6a983b6a53bbc15ed2505ec8e21149fe5460a25a04f1d4b7dead`; Memory Card `f4004ac0896847c60f7d26dd03f4afed77038396e2c3b674054b053ce7b4dfb6`; Da Pulse Fox Hard `5823e51064bf8e861f122b2c8961ee6c939304868c4926aa7d29457315fa69c8`.

The same scan across all 113 exports found **1,023** positive holds within 0.001 ms below the initial one-step length: the 496 above, Otherfloor 3, Pibby 73, Simpgirl 66, Yen 375 and Yerman 10. An additional **159** positive lengths are genuinely shorter than that initial step. Those Psych counts are native quantization exposure, not proof that every original Psych version would treat them differently. Do not conflate the two.

**Before / required after:** a source one-step hold becomes a tap in native construction; the adapted note must retain its intended one-step body and scoring interval. A tiny negative representation error must not erase the hold. Do not globally round chart timestamps or automatically extend deliberately short notes.

**Recommended method:** preserve original rows/provenance and use a local-song sustain adapter with a narrowly bounded epsilon at the step quotient. Explicitly distinguish representation tolerance from format-specific hold thresholds. Prefer fixing construction over destructive rounding of stored source data. Record any normalization. **Regression:** port the actual native floor/build expression into the regression, use the real seven chart datasets, exact-step, just-below-step, genuine half-step and over-step lengths, and verify retained heads, bodies, tails and end times. **Live verification:** count actual created sustain objects and scoring times for Memory Card, Funk101 and all three affected Kora difficulties, both simple and segmented native hold settings, then normal-speed release tests and replay/Stop. Existing row-retention tests cannot close this item.

## NOTE-03: Native holds quantize endpoints and use the initial tempo during parsing

**Severity: Medium to High depending on chart. Status: known historical native limit, now quantified across all difficulties; no blanket parity claim.**

`N/Client.lua:5935` initializes the conductor once, `:6108` parses all notes, and `:5497`/`:5500` floors every source length to multiples of that initial `StepCrochet`. Section BPM metadata does not update the conductor during `addNotesFromChart`. Millisecond preservation in the converter does not preserve the constructed native hold endpoint.

Across 13,700 positive holds, **9,543** differ from the raw native floor endpoint by more than 0.000001 ms. The arithmetic model uses `math.floor(length / stepMs)` to model native floor division; Python's floating `//` can differ at representational boundaries and is not used for this final endpoint count. This count includes NOTE-02's representation issue and ordinary substep remainders; it is not 9,543 independently proven source gameplay bugs. **626 holds begin at or after a positive-time BPM transition**, exposing initial-tempo construction. Source/native hold-tail behavior varies by engine, and original Psych engine code was not present in the inspected loose sources. The existing history already documents this limit in `docs/INVESTIGATION.md:150`; keep it separate from the resolved ModernPsych format-fixer shortening described below.

Concrete Codename source difference: Backrooms contains `[40000,7,333.333333333328,""]`; native initial step at 90 BPM is 166.66666666666666 ms, so its raw floor endpoint loses almost one step. Source `StrumLine.hx:179` segments with a remaining length and `Note.hx:155` advances each segment by the accumulated sustain offset. Source `songs/backrooms/charts/normal.json:1`, hash `c78cbcd5dc9a332a008b23b14b4b1996cbed3d4632465f5ab5919f36139d6772`. Firebrand's final player hold is `[92409.756097561,5,2845.52845528454,""]` after the 76800 ms change from 150 to 123 BPM; native still uses the 100 ms initial step, producing an endpoint 45.528455 ms earlier than the stored endpoint. Source `songs/firebrand/charts/normal.json:1`.

There is one clear hold crossing a true tempo boundary: Game Guardians at 75942.8571428571 ms, lane 0, length 514.285714285714 ms, crossing 76114.286 ms. Two further apparent crossings in the data scan are rounding artifacts: Asylum at 145806.451612903 versus rounded transition 145806.452, and Sweet Business Old at 104789.719626168 versus 104789.720. Do not call all three substantive cross-tempo holds.

**Before / required after:** source milliseconds survive JSON but native heads store `susEndTime = head + floor(length/initialStep)*initialStep`; a faithful local adapter must deliberately specify source-equivalent tail/scoring construction and boundary handling. **Recommended method:** first resolve NOTE-02, then implement format-specific endpoint and scoring policies from matching engine source. Do not extend every positive `sLen` or assume current Codename main is the bundled engine. If exact endpoint parity cannot be safely implemented, emit per-chart counts and a named adaptation rather than claiming sustain parity.

**Regression:** real Firebrand, Backrooms and Game Guardians examples, partial final segments, long holds, both native simple-sustain modes and a synthetic hold crossing two tempo changes. Assert actual construction, not JSON equality. **Live verification:** compare body/tail endpoint times, release behavior and scoring at 1x, changed playback rate, replay and Stop in the named charts. The retained native source supports this risk; no fresh source-engine or native runtime comparison was permitted.

## NOTE-04: Native duplicate removal is broader than the import report warns

**Severity: Medium; High for semantically different stacked notes. Status: confirmed row preservation plus native deletion algorithm; original-engine parity unresolved for some stacks.**

Converter `converters/codename_to_afn.py:1106` reports only exact timestamp/raw-lane groups. `:1281` and `:2330` warn that native *may* coalesce exact stacks. Archived native `N/Client.lua:5693` always removes all but one same-time same-side/same-lane head, preferring the longer sustain and the later source row on equal lengths. A second pass at `:5797` also removes heads less than 5 ms apart, preferring longer holds, then typed notes, then step proximity. Native `:5751` sorts notes independently of original chart ordering.

**Affected source inventory, all difficulties searched:**

| Pack / song / difficulty | Exact duplicate adjacencies | Additional near adjacencies | Original source file:line |
| --- | ---: | ---: | --- |
| Frenemy / shelixir / normal | 4 | 0 | `data/shelixir/shelixir.json:3434` |
| Gumballs / paco / normal | 1 | 1 | `songs/paco/charts/normal.json:1` |
| Yen / am2-00 / buck | 7 | 2 | `assets/shared/data/am2-00/am2-00-buck.json:455` |
| Yen / friedrice / old | 4 | 0 | `assets/shared/data/friedrice/friedrice-old.json:1111` |
| Yen / pao-de-queijo / buck | 1 | 0 | `assets/shared/data/pao-de-queijo/pao-de-queijo-buck.json:870` |
| Yerman / deluxe / normal | 2 | 0 | `mods/data/deluxe/deluxe.json:3604` |
| Yerman / faith / normal | 1 | 1 | `mods/data/faith/faith.json:2608` |
| Yerman / untitled / normal | 2 | 0 | `mods/data/untitled/untitled.json:3603` |
| Total | 22 | 4 | 8 difficulties |

These are adjacency counts in each sorted physical side/lane, not double-counted cross-bank chords. All 26 groups contain two heads. All source hashes matched provenance. Paco hash `b59e25e07fb919361038fd1634c930aa608e75b9900690a71cf6c0192b71f89f`; AM2:00 hash `5955dfa3cdd96f4362672aef0923652304105564aebb2028b905abe7c7c87725`.

Concrete consequence: AM2:00 has simultaneous normal and `GF Sing` opponent-lane heads at 42000 and 42642.8571428572 ms. Native exact deduplication keys omit note type and character identity, so one row's independent singer behavior is lost. At 47142.8571428572 ms a normal tap shares the lane with a 214.285714285714 ms `No Animation` hold; the longer hold wins. Source contains two independent rows, exported rows retain both, native representation retains one. Paco's opponent right lane contains 59999.9961 ms tap plus 60000 ms/300 ms hold: the near pass deletes the tap. Its existing report counts only the unrelated exact 56599.9961 ms stack and does not identify this near pair. Faith similarly has a ~1e-10 ms pair at 99310.3448275861/99310.3448275862.

**Recommended method:** add a distinct physical-side/lane near-stack inventory with survivor reasoning and differing-type/character flags. Preserve the source rows. For genuinely separate singers at a shared lane/time, adapt animation callbacks or metadata independently of the deduplicated playable head. Do not jitter timestamps to evade native deduplication. Whether identical duplicates should count as one original playable hit requires matching source-engine behavior; some original engines also remove near duplicates.

**Regression:** actual AM2:00 mixed types and both source orders; Paco 0.0039 ms tap/hold pair; true chord across different lanes; equal lane on opposite physical sides; 4.999/5.000 ms boundary; identical duplicates. Assert report and native survivor semantics independently. **Live verification:** collect pre/post-parse head counts and survivor types for all eight difficulties, confirm AM2:00 singer actions, then compare source-engine behavior from authorized recordings or matching engine source. Current data supports a report gap and native deletion, not the claim that all 26 removals are wrong gameplay.

## NOTE-05: Funk101's opponent speed override is exported as chart-wide speed

**Severity: Medium. Status: confirmed intentional unsupported adaptation, already warned; not a newly silent bug.**

Original `FNFModTest (Uses Codename Engine)/songs/funk101/charts/normal.json:1` sets chart `scrollSpeed=2.6` and opponent line 0 `scrollSpeed=2`. There are **388 opponent heads** and 362 player heads in this Normal difficulty. The empty third line also declares 2 but has no heads. Source hash `14a255075e7d6a983b6a53bbc15ed2505ec8e21149fe5460a25a04f1d4b7dead`.

`CNE/source/funkin/game/StrumLine.hx:450` copies line speed into each strum; `CNE/source/funkin/game/Strum.hx:123` prioritizes note speed, then strum speed, then global speed. Converter `converters/codename_to_afn.py:1234` validates and warns without porting the override; built `Charts/funk101.normal.json` keeps `song.speed=2.6`. The difference is 30% greater opponent travel speed at source-default settings, with unchanged hit timestamps. Native user speed settings can alter the observed scale.

Only this populated line differs from chart speed among all 12 Codename charts. Firebrand's player override equals its global 2.5 and is not a defect.

**Recommended method:** add a per-side native strum/note speed multiplier for this reviewed case, preserving user scroll-speed settings and restoring it on Stop. If user policy intentionally keeps a shared speed, retain the warning and document the adaptation. **Regression:** source 2/2.6 per-side ratio, correct unchanged head/hold times, default/equal/no override, side reversal and empty third line. **Live verification:** observe both sides at a fixed lead time under default and forced speed settings, replay, Stop, and a following song without overrides. Do not report native event naming as proof of per-side speed support.

## NOTE-06: Mesmerized's custom note motion is preserved only as labels

**Severity: Medium. Status: confirmed unported source behavior; original source also contains an error path.**

Affected: Mesmerized / Mesmerized difficulty, **41 `SwicthYtrolled` heads and 144 `GoFasttrolled` heads**, 185 total. Source chart `R/mesmerized/Mesmerized/data/Mesmerized/mesmerized-mesmerized.json:4961`; SHA-256 `c7119ae2f60f9364c33879cd24934e4784c526d770f6ac3c14b1ffee4782b998`.

Source `Mesmerized/custom_notetypes/SwicthYtrolled.lua:5` and `:17` offset notes vertically by +/-360 depending on scroll direction and rotate by -360; `:37` returns heads toward baseline near their hit time. SHA-256 `ad58fe18c5af9ebb31983525515dec68189031a341f0db40face2bd03dd8f068`. `GoFasttrolled.lua:5`, `:17`, `:35` starts notes +/-4160 pixels away and returns heads near the receptor; SHA-256 `36bc91ea08fd84fc3d1824f1c390218368e4a8d569b019906ca2b7764b78bc02`.

Converter `converters/codename_to_afn.py:2271` preserves the strings and the source scripts are inventoried rather than executed. Loader `runtime/fnfmodtest_loader.luau:4443` installs beat/hit callbacks, with no `onNote` implementation or handler for either string. Those imported offset/rotation behaviors are not implemented by this project. The retrieved native Client's generic `scriptPack2:call("onNote", note)` at `N/Client.lua:5448` is an extension point, not proof that an unknown custom name is supported. Native built-in note-module coverage is incomplete, so this report does not assert every possible native same-named behavior is absent.

**Before / required after:** notes keep custom names but no reviewed adapter applies source approach motion; the intended custom paths must be explicitly adapted or reported as unported. Source scripts contain a separate questionable sustain branch: `GoFasttrolled.lua:43` and `SwicthYtrolled.lua:46` multiply a numeric interpolation factor by the `math.cos` function value. That expression is not a valid numerical interpolation. Do not copy it blindly or claim the original sustain animation was observed working.

**Recommended method:** implement reviewed per-note motion using source head formulas and explicitly decide the invalid sustain path, or retain an unsupported-note-behavior report with counts. Do not evaluate the scripts. **Regression:** both note types, up/downscroll, head versus hold, changed scroll speed, near-hit return, seek/replay and cleanup. **Live verification:** observe every one of the two type intervals, compare head trajectories against authorized original recordings or matching source execution evidence, and separately establish the original error behavior. Existing Mesmerized natural-end event/audio checks do not validate custom-note paths.

## NOTE-07: Pibby's alt2 and Nocturnal's Custard note setup lack source-specific note initialization

**Severity: Medium. Status: partial ports and source behavior gaps; character policy and incomplete native module coverage must remain explicit.**

Pibby original `R/Pibby Rescript (PC)/mods/Pibby Rescript/custom_notetypes/alt2.lua:1` selects `dad`'s directional `-alt2` animation on opponent hits. Source script SHA-256: `407d8e3ee58e4ca18d0bc3ea149af9a9a144f514b3d143f5eb5dbd7b90264b3b`. Charted counts: **Normal 92, Easy 85, Hard 99**, 276 total `alt2` heads. Original chart anchors: `data/blueballed/blueballed.json:1491`, `blueballed-easy.json:1438`, `blueballed-hard.json:1523`. Their SHA-256 values respectively are `8e7da24a4c3778b56c787029b57ec436e1f220b1e40a0a945477cba8afba5108`, `649fd558651b9b108a3e3a11602e40d1ba6137cd0186c1b2013774929fb993b1`, `08a10594dc0a2a88f38d30a491845cd70533869e01c8e07061432fc4b0d6c8f5`.

The converter retains names at `converters/codename_to_afn.py:2272`; loader `runtime/fnfmodtest_loader.luau:4492` calls its generic animation helper and does not implement this source `-alt2` selector. Native `N/Client.lua:5423` recognizes `Alt Animation`, which is a different string. A matching imported character/rig clip is not established. This is a character-animation adaptation gap, not a lane ownership error. **Method:** report these 276 heads as requiring `-alt2` clips on the selected 3D avatar, or deliberately map to a reviewed available animation and label the adaptation. **Regression:** all three difficulties, only opponent hits, all directions and holds, and unchanged chart rows. **Live verification:** capture the actual chosen native animation names around these notes, replay/Stop, and verify the target rig has suitable clips. Original sprite rig identity remains intentionally adapted to 3D.

Nocturnal original `R/nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua:33` applies the custard texture, 0.7 scale and `noAnimation=true`; `:48` heals by +0.23 and increments collection. The chart has **10 CustardNote heads, no positive CustardNote sustains**. Chart `data/nocturnal-protocol/nocturnal-protocol-hard.json:3205`, hash `505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a`.

Loader `runtime/fnfmodtest_loader.luau:4471` implements successful-head collection, deduplication, healing and ending cutoff. It does not initialize texture/scale/no-animation for this type; native `N/Client.lua:5422` disables animation only for exact `No Animation`. The original custom setup is not ported by this project. Native built-in same-name module support remains unknown; therefore appearance and animation are unverified rather than claimed visibly wrong. **Method:** add a reviewed note-initialization hook, preserving the source type for collection, and report asset availability. **Regression:** exactly ten heads, zero holds, type preserved for counting, no singing animation from a custard head, healing once per successful hit, miss/late-hit behavior. **Live verification:** nine/all-ten/late/replay ending scenarios from TODO plus actual note texture/scale and animation state. This report does not treat the existing collection callback as proof of a complete custom note port.

## Intentional policies, resolved history and non-findings

- **Ownership:** all 36 Psych 1.x difficulties use `psych_v1` or `psych_v1_convert`; their bank swap only in opponent sections preserves physical player identity. All other Psych charts retain section-relative banks. Both formats agree with native `N/Client.lua:5371`. All 12 Codename charts use line `type`, not list index, to assign sides. There is no confirmed conversion-side ownership loss in the shipped set.
- **Additional strumlines:** rejection at `converters/codename_to_afn.py:1219` is intentional fail-closed behavior. None of the 12 shipped charts has a populated third line. Do not file a missing-GF-notes bug for empty lines. Memory Card's empty duplicate type-0 line is correctly ignored before role validation.
- **Custom Codename types:** all 12 charts use type 0. Rejecting nonzero types at `:1230` prevents silent gameplay loss; no shipped chart is affected. Kora's bundled Alt/No Anim definitions alone do not establish chart use.
- **Offsets:** seven Psych source charts explicitly declare `offset=0`; no selected chart declares a nonzero offset. Codename charts/meta have no nonzero offset fields. The exporter omits `afnOffset`, intentionally preserving native player audio calibration. Native `N/OffsetFixing.lua:6` subtracts a legacy chart offset from note times; `N/Client.lua:5937` treats an explicit numeric `afnOffset=0` differently from absence. Current absence is justified for this dataset. Nonzero-offset import remains a future-format risk, not a confirmed current pack bug. Test absent/zero/nonzero, playback rate and player calibration before expanding support.
- **Resolved historical format hazard:** converter output has no Psych or Codename format marker. The source lane adapter applies once and `sectionBeats` is written. Native ModernPsych's additional 1.5-step sustain subtraction (`N/ModernPsych.lua:26`) and CameraFixing's deletion of `lengthInSteps` are not current double-transform bugs. This does not resolve native hold construction in NOTE-02/03.
- **Ordering:** all Psych rows retain original section and row order. The all-chart scan found 3,558 decreases in head timestamp in exported traversal order, originating in source ordering; native sorts by time/lane at `N/Client.lua:5751`. Codename intentionally sorts `(time,lane)` while retaining stable within-lane ties (`converters/codename_to_afn.py:1242`); cross-lane source tie order is not preserved. No data loss follows from that sort alone. Miku's chord ghost script (`R/Miku x Slenderfan/scripts/doublenoteghost.lua:9`, `:27`, `:46`, hash `dbaa34a0207e29aab0fa369bf0982070c72fba60f20127616df47c73d665339b`) stores previous chord animation state, so callback ordering could matter if it is later ported. Its ghosts are not currently ported; do not infer an additional active timing defect from source order alone.
- **Scroll events:** export contains 21 Psych `Change Scroll Speed` cues over nine difficulties and two Codename `Scroll Speed Change` cues in Oh Brother Normal. All are routed to native handlers; Oh Brother uses absolute targets 2.8 and 2.0 over four steps. Psych handler `N/Events.lua:221` uses the native speed-balancing function and Sine InOut tween; Codename handler `:811` consumes target, duration and easing. Runtime meaning of the balancing function and original Psych ease have not been fully compared, so route status `native` is not speed-curve parity. Source-selected settings can also disable SV changes (`N/Events.lua:222`). No source-backed claim of a current multiplier bug is made here.
- **Nocturnal holds:** the ten collectible notes all have zero stored sustain; source forcing `isSustainNote=false` does not erase any positive charted collectible sustain in this pack.
- **Frenemy source types:** existing `GF Sing`, `No Animation`, `Alt Animation`, section `gfSection` and `altAnim` survive export. Native recognizers exist for the last two exact note labels. This establishes string/rule availability, not matching avatar clips.
- **Yen Asylum types:** 220 `GRIM Sing` and 355 `Kokorate Sing` heads are preserved. The corresponding `custom_notetypes/*.txt` files are empty; they are not gameplay implementations. Matching runtime behavior may live in compiled engine or other source. No speculative effect was invented from the names. This remains an engine-evidence unknown.
- **Bullshit/Friedrice history:** the fixed false note hiding and equal-time initial fade ordering are presentation issues documented in HANDOFF/TODO. This scan found no note-row regression from those fixes. Their passing visibility/fade observations do not validate hold fidelity or step-clock continuity.

## Difficulty coverage index

Every entry below was checked, including alternate/old/Raffi charts rather than one representative fixture.

- Aire: detras-del-palo, lagrimas-de-sangre, reflejo, se-busca, all Normal.
- Bweswees: scream Hard.
- Frenemy: shatan Normal/Raffi; shatanr Raffi; shaubergine Normal; shelixir Normal/Raffi; shelixirr Raffi; shh Normal/Raffi; shhr Raffi; shlanshlan Normal; shlasher Normal; sholyfuckimgonnashum Normal/Raffi; sholyfuckimgonnashumr Raffi; shungover Normal/Raffi; shungoverr Normal/Raffi; shwardance Normal.
- Gameoverse: game-guardians Normal.
- Gumballs: backrooms, ena, firebrand, funk101, memory-card, oh-brother, paco, snowed-in, all Normal.
- Kora: da-pulse-fox, love-flower, not-triple-times, sum-dubstep-with-beep, all Hard. The current build has no Kora Normal difficulty, despite historical playback labels mentioning Normal.
- Mesmerized: mesmerized / Mesmerized.
- Miku: stalker-a-idol-miku-mix Hard.
- Nocturnal: nocturnal-protocol Hard.
- Otherfloor: bubble Swag; chickensandwich Buck; kiwi Shuzakimix; n3ru Teto; pepe Pepe; romitoaethos Old.
- Pibby: blueballed Normal/Easy/Hard.
- Simpgirl: bullshit, deathstruck, iwannahangmyslf, painless, shrimpfatuated, all Stx.
- Yen: 17-tax Buck; afro-demon Buck; am2-00 Buck; asylum Buck; deadair70l Buck; dekkai Buck/Old; friedrice Buck/Old; furdevil Buck; j-crisis Buck; mens-finale Buck-2/Buck; pao-de-queijo Buck/Old; raevejagt Buck/Remix; real-gold Buck/Null; revolution Buck; sebone-conditioning Buck/Old; sweet-business Buck/Old; weaker-yen Buck.
- Yerman: 12am, 1k, 50cents, adspace, aura, biz4rr3, bl3h, chromokopia, contrast, croc64, crypwalk, deluxe, devilkid, dogshi, faith, fuhgeddaboudit, hope, interesting, izzy-song, kidnplay, mono, morado, neeb, nova, paint, pizza-time, salesday, slitherman, untitled, verbalase, wingz, yuh, yuno, all Normal.

## Remaining unknowns and handoff

No original engine executable was inspected or executed. Matching Psych engine implementations, native Note modules/ScriptPack registration and user setting combinations remain incomplete. Supplied Codename main source is not authenticated as the exact packaged release. Native evidence is an archived decompile rather than a fresh live capture. Numerical predictions here need actual native object/scoring observation before a runtime fix is described as verified. Current tests passing is not evidence against the identified construction and conductor issues.

Priority order: reproduce NOTE-01 and NOTE-02 with the actual native functions under an authorized live check; implement narrowly scoped corrections; then quantify NOTE-03 endpoints and add NOTE-04's truthful survivor/near-stack reporting. Keep Funk101's warning until a per-side speed adapter is proven. Treat custom note motion/animation as explicit ports with matching rig/assets and source-error decisions.

Scoped documentation checks: PASS. R-02/R-15/R-16: direct technical prose, no em dashes or marketing calls to action. R-17/R-36/R-38 and copy checklist: counts are from the all-chart scan, source/native observations are separated from predictions, and missing live evidence is stated. R-33: only the assigned Markdown report is edited. Untouched blocks: source code, charts, UI, maps, media, configuration and live clients.

**Summary:** 113/113 source hashes and all 87,606 exported heads match. Seven NOTE entries identify native step-anchor errors, hold-floor precision and quantization, near-stack reporting/deletion, the warned Funk101 speed adaptation and incomplete custom-note behaviors. Highest-priority measurable exposures are 11 difficulties with incorrect later BPM step anchors and 496 Codename one-step holds at risk of becoming taps. Report: `docs/research/2026-12-17/01-notes-timing.md`.
