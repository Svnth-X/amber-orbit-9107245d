# Project handoff

## Current work, 2026-12-17

### 1.7.0 installation

Start with [TODO.md](TODO.md) and the [1.7.0 report](docs/1.7/README.md). The user installed loader **1.7.0** and converter **1.9.0** packs in Project: Afternight v1028 with Frost 3.8.0. The loader matches local commit `4f9fa43`. The [verification record](evidence/parity-1.7.0/verification.json) includes the installed file hashes and the scope of the live check.

`build/restart-1.7.0-install-verification.json` records 26 passing preflight checks, 14 installed categories and 113 successful previews with zero failures. The final check counted 97 songs in both the registry and `listSongs()`. The loader was idle with the guard inactive and zero calls blocked. The session ended without playing a song. Live 1.7.0 playback remains open.

`build/live-deployment-1.7.0.json` records 1,555 additions, 1,087 replacements and 802 identical files. The previous loader, all 1,087 replaced files, `plan.json` and `receipt.json` are in `%LOCALAPPDATA%\Temp\opencode\pre-1.7.0-dz22ilxf\`. Their hashes match the saved inventory and receipts. All 93 map models and the routing index match the candidate.

Use the [pack comparison](docs/1.7/README.md#check-and-update-pack-files) after each build. All 3,444 candidate files matched in the installed library. The extra 52 files are nine old countdown images and Chromokopia pages 170 through 212. The pack tool keeps those files separate from the 3,444 it verifies. It also preserves unrelated files in the same folders.

The nine [pack update tests](tests/test_promote_packs.py) brought the offline suite to 360 passing tests. A separate replay in a temporary library reproduced the 1,941 original file hashes from `plan.json`. With `--packs-first`, the tool preserved the 1.6.0 loader, copied exactly 862,962,614 bytes and backed up all 1,087 replacements. All 3,496 resulting pack files matched the installed library. A second run copied zero bytes and created no backup.

#### Pack update checks

- PASS (R-02, R-15, R-16, R-37, copy checklist). The release notes give the installed versions first and name the comparison command and its options. The added lines contain no em dashes.
- PASS (R-17, R-18, R-36, R-38, C-5). The file counts and hashes match the deployment plan and both receipts. The notes distinguish installation from live playback.
- PASS (R-24, R-35). All 108 local links, including 17 section anchors, resolved. The temporary upgrade matched the installed inventory, and the interrupted-copy test restored the original library.
- PASS (R-31, comment checklist). The copy-order comment explains why the tool publishes manifests after media and charts.
- Visual design, controls and layout fall outside this pack and documentation update.

### 1.7.0 offline and Studio checks

Keep the authored `build/StageRehearsalFull.rbxlx` and `build/StageMaps/` as the source of the rehearsal rooms. The prior 1.6.1 candidate supplies the reference inventory.

The standalone loader startup check used Luau with a local substitute for `Color3.fromRGB` and `Color3.fromHex`. The module returned version 1.7.0 in the idle phase. The full test suite also uses local mod folders, generated builds and captured fixtures outside the Git checkpoint.

The [verified candidate](evidence/parity-1.7.0/verification.json) is `build/parity-1.7.0/`. The full offline run passed 351 tests in 81.072 seconds. Studio passed 4,689 checks with zero failures on the revised copy. All ten bowl images, both ending branches, four background film cues, the separate Mens interlude and the 95-sheet pilot passed. Blueballed Hard loaded on the fresh run after an earlier two-second audio deadline proved too short. The earlier integration copy and interrupted run are separate from the verified build.

Open `verified-studio/StageRehearsalCandidate.rbxlx` inside the candidate to play. The test copy in the same folder matches the build receipt. Studio saved and closed that local test place after Play stopped. The reserialized XML is retained as `StageRehearsalChecks.studio-saved.rbxlx` with the same player source and all 113 track values. The simulator returned to the default device and automatic graphics with memory simulation disabled. Its inactive memory tier displayed 28 GB after the switch and 4 GB before it.

Memory Card needs matching audio through 169.929 seconds. The current recording ends at 114.857 seconds. The Studio warning for asset 203785492 also appeared three times on a clean Baseplate.

#### Scoped delivery checks for 1.7.0

- PASS for R-02, R-15 through R-18, R-36 and R-38. The release report ties its totals to the verification record. The warning gives the measured 180-note gap.
- PASS for R-03, R-25, R-32 and R-39. The 666×374 simulator showed no pad overlap or clipped labels on the four sampled songs. The five checked text pairs ranged from 9.67 to 17.02 in contrast ratio. Playback shortcuts, selection outlines and the Still control remain available.
- PASS for R-26, R-27 and R-35. Studio clicks covered the nine playback controls, Skip and Heal. The first audio timeout showed an error and Replay recovered. The fresh run loaded all charts.
- PASS for R-23, R-31, R-33, R-37 and R-40. The art comes from supplied sources. The player preserves chart timing and separates scenery from foreground video. The media report distinguishes estimated decoded sizes from measured Studio memory.
- The scoped review covers changed player surfaces, controls, comments and documentation. The installed client and original art are outside this review.

### Wave 2 playback and historical files

Wave 2 tested loader 1.6.1 and converter 1.8.11 against the previous 1.6.0 / 1.8.10 installation. The temporary test restored the older installation with 14 categories, 97 songs, zero failed reinstalls and the player idle. Baseline `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0` remains local and unpushed.

- [Frost results](evidence/parity-wave2/frost-playtest.json) cover five starts in place version 1028. The candidate Yuh chart fired both player-alpha events at 2×. The test copy lacked the intro manifest and the observer collected zero receptor samples. The 1.8.10 storyboard contained the manifest and all 37 pages. Bullshit, Shelixir, Friedrice and Firebrand each ran for five seconds after startup at 1× with the old packs. All four stopped and reopened the selector. Those manifests lack the new health rules. Cleanup removed the scratch pack and six transfer files and stopped the transfer server.
- [Studio results](evidence/parity-wave2/studio-playtest.json) record **2,791 checks with zero failures** on `build/parity-wave2-1.6.1/verified-studio-wave2/StageRehearsalCandidate.rbxlx`. [The test](tests/rehearsal_studio.luau) loaded and stopped 113 charts, checked 62 map changes in both directions and tested 12 endings and replays after seeking near the end. It verified 1,177 pages from 30 clips, 27 audio players, one pilot and 40 visible images. A separate run verified both Nocturnal endings. Eight additional image paths fall beyond the Chromokopia and Izzy Song recordings.
- Focused Studio checks covered all nine Firebrand kiln switches, first-hit health on six charts, Yuh's muted reveal and reset, Verbalase's receptor restore, Bullshit visibility, Friedrice's opening, Morado's 0.9× clock, Shelixir audio and playback controls. The iPhone 7 simulator at 666×374 showed four nonoverlapping 44×216 px pads and buttons at least 70×44 px. Play stopped and the simulator closed. The device, Play quality, saved quality and memory settings returned to default device, Level04, level 2 and simulation off at 4 GB. Three warnings for `rbxassetid://203785492` remain unexplained.
- [The original audits](docs/PARITY_RESEARCH.md) verified 113 chart pairs, 725 script entries from 650 distinct files and all 87,606 note heads with zero source-row mismatches. [Wave 2](docs/PARITY_WAVE2.md) covers the five follow-up investigations, fixes and playback limits. The [original gameplay](docs/research/2026-12-17-wave2/05-original-gameplay.md) captures show Bullshit's CPU-only hiding. The sampled Yerman songs were locked.
- `build/parity-wave2-1.6.1/test-verification.json` records **260 tests passed in 34.685 s**. All 15 source hashes match. The candidate contains 14 packs, 97 songs, 113 charts, 235 audio entries, 31 video cues and 24 reused clips. It updates 34 charts and 42 metadata files, adds `YermanImport/Assets/Icons/face.png` and removes nothing. `tools/refresh_rehearsal.py` changed only the player source and 113 track values in the separate copy. All 93 map hashes and the canonical `build/StageRehearsalFull.rbxlx` hash still match the originals.

| File | SHA-256 |
| --- | --- |
| `runtime/fnfmodtest_loader.luau` | `34d20ce0332c18c194c7610da61cc812148fa6985ee19b4e112102bd9939aa01` |
| `converters/codename_to_afn.py` | `90399396cbde83a57ba4ef53becfc586801b57a2bb68ff124d361da990d349e4` |
| `build/parity-wave2-1.6.1/candidate-verification.json` | `c1a00bcc0074cfeb5e0da03a86005b923371898ba7b26a52eb090770d595af63` |
| `build/parity-wave2-1.6.1/test-verification.json` | `fe4635cb9b9c7743865e75e2c1f25ffda50f00a848c80cbdaf8c6ac31e999a25` |
| `build/parity-wave2-1.6.1/verified-studio-wave2/StageRehearsalCandidate.rbxlx` | `90cb2816b9fd24e88e2db6068727a0b3306c2285117a41ac13f157dc54ebf3ab` |

The 769-check Studio run belongs to an earlier copy. Studio later rewrote the XML of the two earlier copies when closing them. Their original build hashes apply only to the files at build time.

Wave 2 identified gaps in Verbalase's HUD and receptor restore, layout and lighting effects, Shatan's update rules and native hold and duplicate handling. The 1.7.0 checklist supersedes these priorities. The user excluded the 32 cosmetic Yerman skins.

#### Scoped delivery checks

- R-02, R-15, R-16 and the copy checklist PASS. The playback table gives each song's tested version, observation and remaining check.
- R-17, R-18, R-36 and R-38 PASS. Both test records identify the tested files. The Frost record flags the missing intro and zero receptor samples, and the Studio record identifies seeks and simulated input.
- R-03, R-26, R-32, R-35 and R-39 PASS for the rehearsal controls. The simulator measured four aligned pads and buttons at least 44 px high. The click checks covered playback, navigation, reduced motion and healing. The earlier control checks covered keyboard focus.
- R-23, R-31, R-33 and the comment checklist PASS. The Studio test explains why it samples visible labels. All 93 map hashes and the authored place hash match.
- Outside this test and documentation pass were the installed packs, original character art and authored stage designs.

### Initial 182-test checkpoint (superseded by Wave 2 above)

- Committed all existing work before research as `ff46c7b1b6ee3674ee8372ef5c197ed8dc6c12c0` (`Preserve loader 1.6.0 map upgrade and FNF compatibility baseline`). Its 174-test baseline passed. All new research, documentation, source and test changes remain uncommitted.
- The initial 182-test candidate fixed LIFE-01/02/03/04/08 and CODE-02/03. It covered the extracted loader lifecycle functions, converter-to-kiln integration and scenery/lighting tests. The hash `526551652b50a27cb74fd089cbcbf040a88b1ce4b72780f07e866cd46bc75c54` belongs to that earlier snapshot.
- At this checkpoint, health, timing, alpha, media metadata, map preservation and native contracts were still the next planned work. Wave 2 above records the subsequent changes and rebuild.
- The earlier evidence corrections remain useful historical context: first-batch Firebrand samples stayed at kiln mode 0 after its first two switches, Detrás' previous live record sampled 74 of its 77 exported intro frames, and Reflejo cue-name coverage did not prove every jumpscare frame appeared.
- The remaining Memory Card availability defect is unchanged. Both supplied recordings end at 114.857 s with 180 later chart heads; the recording/audio was not retimed or padded.

### Loader 1.6.0: polished Studio maps deployed

- The user authorized adding the finished map upgrade after the earlier read-only review. Exported the saved `build/StageRehearsalFull.rbxlx` without modifying or rebuilding the open Studio place. Source SHA-256: `3518cbc0322391958fe26d15f169ebf0fbc7301b711168747f0107b1c81010c3`. Its library contains 93 map models: 89 with `ProfileVersion=3` across 18 palettes, plus four Aire sprite-only placeholders. Models contain 26,805 Parts and 136 PointLights, with no scripts or backdrop decals.
- Added `tools/export_studio_maps.py` to preserve each model's geometry, attributes, nested folders, lights, primary-part references and required shared strings. Export checks all 113 chart routes against the saved Studio tracks; all 62 timed changes match the existing index exactly. Candidate and inventory: `build/map-upgrade-1.6.0/StageMaps/` and its `export-report.json`. The saved Studio `StageLook` is retained there as a behavior reference, never executed as imported source.
- Loader 1.6.0 accepts the larger model files (largest 2,762,785 bytes, bounded at 8,000,000), caches templates by full path and destroys cached templates on eviction. Authored SceneVersion 2 models retain black colors, shadows and lamps rather than inheriting the legacy grey lift and added fill lights. The map adapter reads model lighting attributes, owns one temporary color-grade effect, restores fog/global shadows and post-effect flags, and temporarily neutralizes existing atmosphere density/haze/glare with restoration.
- Ported the saved StageLook scenery behavior into the loader source: tempo-aware Firebrand kiln modes, Ena floating geometry, Fracture bursts, GuardianRed rifts, Philly window colors, Shelixir lanterns and Mesmerized portal responses. Transition durations follow the Studio rules and the song clock. Reduced motion reads `GuiService.ReducedMotionEnabled`; motion and pulses become steady while chart-timed map changes remain.
- Promotion backed up both old map libraries and the live loader at `%LOCALAPPDATA%/Temp/opencode/maps-pre-1.6.0-808jf4gn/`. All 93 live model files were updated, with the routing index unchanged. Hash comparison preserved all 1,941 files under the live pack directories; no charts, audio or other pack files were written. Receipt: `build/live-deployment-1.6.0.json`. Loader SHA-256: `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0`; archived source: `build/deployed-fnfmodtest_loader-1.6.0.luau`. All 14 categories were reinstalled.
- All 174 automated tests passed, including loader compilation, attribute decoding, tempo/cue selection, five kiln patterns across eight lights, reduced motion and interrupted/replayed lighting restoration. All 93 files loaded through live `game:GetObjects` with matching Part/PointLight counts and profile versions: `build/stage-upgrade-1.6.0-model-verification.json`.
- The extracted deployed map functions passed 248 runtime boundary checks across all 62 changes, sampling before/at/after each boundary and then seeking back. Checks include Nocturnal Protocol and all three Blueballed difficulties, but do not play those songs end to end. Seven reduced-motion scenarios kept geometry, colors and opacity unchanged between sampled times: Ena, Fracture4, GuardianRed, Firebrand, Philly, CloudDoors and OpenField. Evidence: `build/stage-upgrade-1.6.0-transition-verification.json`.
- Six focused 2x playback/Stop checks started from game identity 2 and passed their recorded assertions: Backrooms through 3.059 s, Ena through 4.074 s (145 moving parts), Paco/Philly through 9.036 s (100 responsive windows), Mesmerized through 5.031 s, Shelixir through 42.640 s (including the 37.6 s lighting cue) and Firebrand through 20.542 s (all eight kiln lights present). Later source review found Firebrand's recorded kiln mode remained 0 after the first two switch times, so this record does not prove their delivery. Every Stop restored measured lighting, removed the map/grade, released the guard and reopened the selector. Evidence: `build/stage-upgrade-1.6.0-playback-verification.json`.
- An additional 1x Backrooms replay was captured with its corridors, ceiling fixtures, avatars and native notes/HUD visible: `build/map-upgrade-1.6.0-backrooms.png` (displayed song time 83.66 s). Stop at 117.684 s returned idle with the guard inactive, the map/grade removed and the selector open. Evidence: `build/stage-upgrade-1.6.0-capture-verification.json`. The earlier `map-upgrade-1.6.0-playback.png` capture is Shelixir during its dark blue glow cue and does not show the other maps' final appearance.
- The retained console after the six sampled runs contains their passing check messages and no intervening new error lines. Earlier history includes existing MP4 errors and five `Unable to cast double to ContentId` entries before map validation. This is a retained-log review, not a complete console history. Temporary verification scripts and their plan file are removed from the live workspace after the evidence is copied.
- Earlier converter/event-fidelity records and the generated fidelity audit remain tied to archived loader 1.5.10. The authored Studio Izzybg profile is a daytime coast scene; the older night-preset check does not establish the new profile's source fidelity. Keep full-song source-room comparison, Nocturnal endings and the other pending fidelity items separate from this map import.

Scoped delivery checks: PASS for the map integration and the added documentation. R-17/R-36/R-38: map, test and timing counts come from the export, promotion and named observations. R-23/R-31: geometry and visual settings come from the user's finished Studio library. R-33: integration lives in loader source and exports use an XML parser. R-35: automated tests, all-model loading, transition checks, reduced-motion checks and six playback/Stop observations passed. R-02/R-15/R-16 and comment/copy checks: added prose and comments name the behavior and evidence directly. Untouched blocks: UI layout, typography, controls and imported chart/audio data.

## Current work, 2026-12-16

### Loader 1.5.10 / converter 1.8.10: Bullshit note visibility

- The user reported missing notes in Simpgirl's Bullshit and supplied a screenshot with stage/miss feedback visible but no lanes. The native trace on loader 1.5.9 recorded `Afternight Game Fade` at 51.884 s (hide), 72.643 s (show) and 93.402 s (hide). All receptors had alpha 0 throughout observed 53-71 s and 95-114 s; the last hide had no later restore. Record: `build/note-visibility-bullshit-1.5.9-observation.json`.
- The original `stahenrule.stahen` section callbacks tint characters and fade `WHATTHESEX`, a stage backdrop. They do not hide notes or HUD. Its separate receptor hiding is conditional on CPU/showcase mode. Normal local play must not inherit that automation-only state. Converter 1.8.10 removes the three incorrect Game Fade cues and emits `stage-silhouette-unported` so the missing character-tint/backdrop/bloom effects stay explicit. No note alpha surrogate replaces the source stage effects.
- All 170 tests pass, including coverage through all 96 section boundaries, preservation of note rows, absence of HUD/note hiding from the reviewed Bullshit callback, and source-gating for the warning. The deployment changed only Bullshit's chart plus owned metadata (30 files), verified 1,932 files, preserved notes/timing and 235 audio entries across 113 charts, and wrote no maps. Loader 1.5.10 changes only the release version from 1.5.9. Receipt: `build/live-deployment-1.5.10.json`; backup: `%LOCALAPPDATA%/Temp/opencode/event-ports-pre-1.5.10-deploy-r9t16r0n/`. Loader SHA-256: `cf98edfa117a6018f4eaa4b6f66115d11e0143233a3fe3d91db9b1e1c053c570`.
- Static source comparison covered all 113 charts' explicit Game Fade/Game Alpha/Strums Alpha routes. Miku's screen fade is intentional; Verbalase's 64000 ms alpha 0.3 remains fractional; Yuh's `fadeHUD` is an intended reveal, though its current all-receptor/native-HUD target and missing initial player-only hide remain partial. Other zero/one `HUD bye bye` endpoints still use the existing HUD-only route, so note-camera parity for those endpoints is not established. Evidence: `build/note-visibility-route-audit-1.5.10.json`. This is not a blanket runtime audit of all HUD/layout effects.
- Bullshit / Stx completed a 2x natural ending at 129.442 s (534 samples), a 2x replay through 116.066 s (486 samples), and a 1x check through 70.002 s (317 samples). All three recorded zero hidden receptor samples and no Game Fade/Game Alpha/Strums Alpha calls. HUD visibility and sampled note opacity stayed positive through the reviewed intervals. Verbalase / Normal at 2x reached 68.029 s; its 64000 ms cue set Game Alpha and Strums Alpha to 0.3, and all seven samples from 64.7-66.5 s retained 30% receptor opacity. Every run restored cameras/handlers, removed the stage/media, released the guard and reopened the selector with all 14 categories. Checked summary with evidence hashes: `build/note-visibility-1.5.10-summary.json`.
- The `visual-1x` record contains sampled runtime state only. Frost's capture returned white; no Bullshit screenshot was saved. These opacity observations do not establish every-frame rendering or complete stage fidelity.
- The user is editing `runtime/fnfmodtest_loader.luau` separately. Preserve their in-progress files and edits. Stage-lighting profiles and grading were observed earlier; the working file changed again during checkpoint cleanup, so its current content must be checked before future work. No further deployment or reload was performed here. The exact tested loader is saved at `build/deployed-fnfmodtest_loader-1.5.10.luau` with the receipt hash above; the regenerated fidelity audit reads that snapshot. The 170-test result and playback records apply to the archived version. Resume deployment only after the user finishes editing.
- Final live state: loader 1.5.10 idle, 14 categories / 97 songs, both fade layers transparent, both cameras reset, no temporary stage/event/sprite objects and selector open. Removed the live `verify-note-visibility.luau` and cleared only its `__PFNNoteVisibilityChecks`/`__PFNNoteVisibilityLabel` globals. Record: `build/final-state-1.5.10-verification.json`. The retained console tail contains the completed passing checks and existing native MP4 load errors; output reports dropped history, so it is not a complete console audit. Studio/maps were untouched and all work remains uncommitted.

Scoped delivery checks: PASS for the Bullshit converter correction, saved observations and checkpoint documentation.

- R-02/R-15/R-16 PASS: added text names the cues, versions and observations directly, without em dashes, generic calls to action or marketing language.
- R-17/R-36/R-38 and copywriting checklist PASS: counts and timings match the receipt and checked observation files; the missing screenshot, unported effects and untested working edits are explicit. Text uses plain sentences and includes no fabricated identities, claims or testimonials.
- R-23/R-33 PASS: the fix lives in converter source and preserves existing media; checkpoint cleanup generated no visual assets and wrote no maps.
- R-26/R-35 PASS: natural ending, replay, normal-speed playback, fractional-opacity behavior and Stop cleanup passed for the named intervals; all 170 pre-deployment tests passed. Current idle/selector/fade/camera checks passed without a reload. Console coverage is limited to the retained tail.
- R-31 PASS: the source callbacks establish the intended direction: character/backdrop effects with notes visible in normal play. The deployed snapshot keeps test evidence separate from concurrent working edits.
- Untouched blocks outside this checkpoint: interface design, layout, typography, controls, themes and accessibility behavior.

### Loader 1.5.9 / converter 1.8.9: Friedrice opening fade

- The user reported Friedrice / Buck remaining black. Loader 1.5.8's native underlay was opaque at 118.439 s and after a focused 15-second intro replay. The earlier Friedrice camera checks did not measure this layer and do not establish fade visibility.
- Native `Events` resolves aliases to function values once, so tracing `eventCases["Afternight Fade"]` misses `Afternight Fade Underlay`. Tracing the actual alias recorded the eight-second reveal first, then the instant-black cue at the same observed 113.190 ms. The latter cancels the reveal. Native `Client.addEvent` repeatedly sorts only by timestamp, allowing equal-time cues to change order. Evidence: `build/friedrice-fade-alias-before-1.5.8.json` and the retained native Events/Client reviews.
- The original `friedrice/script.lua` creates its opaque `darka` in `onCreate` and fades it at step 1. Converter 1.8.9 now exports the initial blackout at 0 ms and the eight-second reveal at 115.385 ms. The existing camera/HUD cues retain their timing. Loader 1.5.9 changes only the release version from 1.5.8; native handlers remain responsible for the fade.
- All 168 automated tests pass, including reviewed-source gating, exported fade timing and a native cancellation model tested with both equal-time orderings at 1x/2x. The old sequence remains a failing reproducer inside that test. Deployment changed only Friedrice's chart and pack version metadata (29 files), verified 1,932 pack files, preserved notes/timing and 235 audio entries across 113 charts, and wrote no maps. Receipt: `build/live-deployment-1.5.9.json`; backup: `%LOCALAPPDATA%/Temp/opencode/event-ports-pre-1.5.9-deploy-gwkva_d0/`. Loader SHA-256: `3c588f579632231eb3c26e99cd3cfcc57c4c09683647411e9a80d8d965399ff5`.
- All 14 categories / 97 songs were reinstalled. The final 2x natural-end check reached 148.789 s with 1,245 samples. The first fully transparent underlay sample was 8191.274 ms; every sample after 9 seconds stayed transparent, including the 118-second stage/HUD observation. A 1x replay reached 15.004 s and first measured full transparency at 8235.310 ms. Stopping a separate 1x run at 2.006 s interrupted the reveal and cleared both fade layers. All three checks restored cameras and the native alias, removed stage/event/sprite objects, released the guard and reopened the selector. Records: `build/friedrice-fade-1.5.9-{natural,replay,stop-during-fade}-verification.json`; checked summary: `build/friedrice-fade-1.5.9-summary.json`.
- The earlier complete 1x observation reached 147.772 s with zero opaque underlay samples after 9 seconds. Its raw `ok=false` is retained: that observer incorrectly required every receptor alpha to be 1, while dimmed native receptors were visibly drawn at 0.25. The corrected observer requires positive alpha and passed the final checks above. Its separate first attempt also stopped on an observer-only helper error and cleaned up; `build/friedrice-fade-1.5.9-observer-error.json` preserves that failure. Neither record is substituted for the final passing checks. A Frost screenshot during the 1x run at 52.57 s showed the 3D stage, avatars, notes and HUD.
- Final live state is idle on loader 1.5.9 with 14 categories / 97 songs, transparent native fade layers, reset cameras, native alias restored and no temporary stage/media. Removed both live diagnostic scripts and the focused verification script after saving the evidence. Record: `build/final-state-1.5.9-verification.json`. Studio and maps were untouched; all changes remain uncommitted.
- Scope limit: this fixes the fade ordering and duration. The native fade easing remains an approximation of the source's `cubeOut`; other source events, full gameplay parity and the ordering candidates in `TODO.md` remain separate work.

Scoped delivery checks: PASS for the Friedrice fade fix, verification helpers and documentation.

- R-02/R-15/R-16 PASS: added prose uses direct cue/version names, with no em dashes, generic calls to action or marketing claims.
- R-17/R-36/R-38 PASS: all counts and timings come from the deployment receipt and retained playback records; observer failures and the easing limit are explicit.
- R-23/R-33 PASS: the change is in converter source and creates no new visual assets or maps.
- R-26/R-35 PASS: native playback, replay and Stop during the fade completed; both fade layers and cameras reset, the selector reopened, 168 automated tests passed and the console retained only the existing native MP4 load errors.
- R-31/comment checks PASS: one comment explains the equal-time cancellation hazard. The original song script supplies the visual direction: begin black and reveal the existing stage.
- Untouched blocks outside this edit: layout, typography, controls, themes and accessibility behavior. The eight-second song effect retains the existing Stop path.

### Loader 1.5.8 / converter 1.8.8: source zoom completion

- Yuh's source `zoomIn` handler tweens with `circInOut`, then changes only `defaultCamZoom` to 0.625 in `onComplete`. The timestamp-based adaptation raced the tween's final write at 2x: the 1.5.7 / 1.8.7 run retained 1.333333 instead of returning its default to 1.041667 (0.625 / source stage zoom 0.6). That run is retained in `build/event-ports-yuh-1.5.7-1.8.7-final-verification.json` and is not a passing reset result.
- Converter 1.8.8 attaches the final default to the native zoom cue as an optional ninth parameter. Loader 1.5.8 observes completion of that cue's native default-zoom tween, then applies the source default after the final write. Other cues retain native delivery. Newer zoom cues invalidate an earlier completion, replaced camera tables are checked, and teardown disconnects owned completion listeners and restores the previous handler. Native errors also restore the temporary tween helper.
- All 165 tests pass, including native-error restoration, overlapping cues, replaced camera tables, completion ordering, cleanup and preserving a later handler replacement. The rebuild changes only Yuh's chart plus owned metadata and preserves notes/timing and audio across all 113 charts / 235 audio entries.
- Deployed loader 1.5.8 and converter 1.8.8, then reinstalled all 14 categories / 97 songs from the prior registry. Promotion changed 30 pack files, verified all 1,932 files and wrote no maps. Loader SHA-256: `1e10fdec59a4eaa90b7fdd81c048c4152d16bacc32e0370386bc8c4b5c51ca4f`. Receipt: `build/live-deployment-1.5.8.json`; backup: `%LOCALAPPDATA%/Temp/opencode/event-ports-pre-1.5.8-deploy-gvvfgza2/`. Install record: `build/restart-1.5.8-install-verification.json`.
- Live Yuh / Normal at 2x through 70.023 s: completion handling installed, default zoom returned to 1.041667 by 28.670 s and held through the pre-`testZoom` interval. Later cubic cues reached game default 1.0875 and HUD default 1.4437. Stop restored the native zoom handler, reset both cameras, removed stage/media, released the guard and reopened the selector with all 14 categories. Record: `build/event-ports-yuh-1.5.8-final-verification.json`.
- Yuh replay / Normal at 2x through 32.002 s also retained the completion reset and restored the handler/cameras/selector on Stop. Record: `build/event-ports-yuh-1.5.8-replay-verification.json`. `build/event-ports-1.5.8-summary.json` checks both resets and ten named playback/cleanup observations. Its Friedrice comparison uses 29 samples: cubic-out RMSE 0.00493 versus linear RMSE 0.19490, establishing the easing correction rather than just its final target.
- Live Izzy Song / Normal at 1x: opening `Izzybg` used ClockTime 0, Brightness 0, zero environment diffusion/specular and disabled lobby post effects. The current index maps `Izzyday` at 17454.545 ms; the first day sample was 17656.837 ms with ClockTime 14 and Brightness 1.2. Stop restored every captured lighting property and effect enable flag, removed the room, released the guard and reopened the selector. Record: `build/lighting-izzy-song-1.5.8-verification.json`. The earlier 1.5.7 lighting check stopped before this swap and verifies only the night state/restoration.
- Live Lágrimas de Sangre / Normal at 0.5x: the sprite canvas, full-screen black backdrop and visible video-cue container stayed within their GUI bounds while resizing through 1280x720, 800x800 and 800x1000. The observer recorded 110, seven and one samples respectively. Stop removed the event/sprite/stage objects and restored the environment. Record: `build/presentation-lagrimas-de-sangre-1.5.8-verification.json`; combined summary: `build/presentation-lighting-1.5.8-summary.json`. Bounds use the ScreenGui coordinate origin, with raw positions retained.
- Frost's native portrait screenshots returned a white image even while instance measurements continued. A direct desktop capture showed the black background, original sprite and native notes/HUD at portrait size: `build/layout-lagrimas-portrait-1.5.8.png`. No Frost bridge change was made. The Roblox window was restored to its saved placement. This checks the measured sprite/video containers, not every subtitle or credit layout.
- Final client state is idle on loader 1.5.8 with 14 categories / 97 songs, no temporary stage/media, guard inactive and selector reopened. Console review retained the existing native MP4 load errors; converted-sheet/audio observations above do not establish native MP4 support. Studio, the rehearsal place and the map library were not edited in this continuation.

Scoped delivery checks: PASS for the source zoom-completion fix, verification helpers and documentation.

- R-02/R-15/R-16 PASS: added prose uses direct version/cue names, no em dashes and no generic calls to action.
- R-17/R-36/R-38 PASS: counts and outcomes reference the deployment, audit and named live records; partial ports and missing coverage remain explicit.
- R-23/R-33 PASS: this continuation changes source/data and verification helpers; it creates no new visual assets or map models.
- R-35 PASS: 165 automated tests, final Yuh playback/replay, handler restoration, measured resize observations and the Izzy night/day/restore check passed. The native capture and MP4 console limitations are recorded above.
- R-31/code-comment checks PASS: the new comment explains completion ordering in one line; the implementation lives in loader/converter source.
- Untouched blocks: visual design, controls, themes and accessibility behavior. Resolution evidence covers only the named containers and viewports.

### Loader 1.5.7 / converter 1.8.7: event ports and actual-image readiness (deployed)

- Firebrand now has the reviewed crowd-head modes, burst sheets, gun sound and opponent displacement/return for both real `tankShoot` cues (32000 and 49900 ms). This is a partial port: the selected 3D avatar lacks the original tank `die`/`walk`/`idle` clips. Unreviewed HScript is never evaluated; the generic no-asset fixture remains a counted no-op.
- Fixed Mesmerized's empty `onBeat` disable cue, Yen camera offsets/targets and game/HUD zoom decay, and Friedrice's initial absolute 0.2 zoom plus 3D camera roll. Source pixel offsets are adapted at 100 pixels per stud with inverted camera Y.
- Cutscene, image-cue and callback preload now warms the actual playback `ImageLabel` objects. Loaded cloned labels had left the real labels unloaded. The loader temporarily draws the real objects in a 3-pixel container, waits under the existing readiness deadline, then restores parent/layout/visibility. Sprite sheets retain their separately tested warmup path. Timeout counts remain available.
- Converter 1.8.6 corrected native cubic tween names from `cubic*` to `cube*` for Friedrice, 12am and Yuh. Converter 1.8.7 corrected `CircularInOut` to `circInOut` for Yuh and Bl3h. All 821 exported native zoom tweens were inspected against the decompiled native easing registry; no unsupported non-linear alias remained. Linear variants deliberately retain linear behavior.
- The initial 1.5.7 / 1.8.5 deployment changed 54 pack files, including 12 callback assets. The cubic update changed 31 files; the circular update changed 30 files. Each comparison checked all 113 charts and 235 audio entries. Final 1.5.7 promotion verified 1,932 pack files, with zero maps written. Receipts: `build/live-deployment-1.5.7-initial.json`, `build/live-deployment-1.5.7-cubic.json`, `build/live-deployment-1.5.7.json`. Circular-update backup: `%LOCALAPPDATA%/Temp/opencode/event-ports-pre-1.5.7-deploy-22e06cld/`. Loader SHA-256: `feca948a58e6a41e906b570ecc886b2cc44d5385e6b88853e2d3bdbb5987a03d`.
- Camera-observer correction: Afternight replaces camera tables between songs. Earlier multi-song records that retained `globals.camGame` have invalid camera samples after the first Stop. Final checks fetch `globals.getCamera("camGame")` / `getCamera("camHUD")`; the earlier records remain useful for their separate sound/media/event/cleanup observations.

Focused live results on Afternight place 13042495892, version 1028, Frost 3.7.16 (2x unless stated):

| Song / difficulty | Observed interval and result | Evidence under `build/` |
| --- | --- | --- |
| Firebrand / Normal | Through 95.010 s: all five crowd modes, nine switches, both shots, all ten burst frames, 11/11 callback images ready, zero unloaded callback images, displacement 6.9288 studs and completed return. Eleven events fired, none failed/unsupported. | `event-ports-firebrand-1.5.7-verification.json` |
| Mesmerized / Mesmerized | Natural end at 130.933 s. Beat-idle enabled at 38.126 s, disabled at 58.323 s, re-enabled at 107.553 s. Event sound loudness reached 273.314; eleven events fired, none failed/unsupported. | `event-ports-mesmerized-1.5.7-verification.json` |
| Reflejo / Normal | Opening through 14.001 s: 24/24 intro pages, 85 distinct frame offsets, no unloaded visible page/image. Audio advanced to 9.344 s with zero loudness, matching the silent source. Two local cues fired. | `event-ports-reflejo-1.5.7-final-verification.json` |
| Friedrice / Buck | Through 15.032 s: cubic zoom approached 0.875 (0.477 at 1.080 s, 0.796 at 3.976 s, 0.875 at 7.985 s); roll reached 30 then decayed to zero. The first sample precedes cue application. | `event-ports-friedrice-1.5.7-final-verification.json` |
| Asylum / Buck | Through 136.029 s: the 132903.226 ms cue reached offset (5.5, -1), matching source (550, 100) after conversion. | `event-ports-asylum-1.5.7-final-verification.json` |
| Sweet Business / Buck | Through 126.025 s: target offsets reached (-0.75, -0.75) then (0.75, -0.75); both decay speeds reached 2 then returned to 1. Trail fired. One alternate-idle cue remains unsupported on this avatar. | `event-ports-sweet-business-1.5.7-final-verification.json` |
| 12am / Normal | Through 23.031 s: cubic opening zoom approached 1.333333, then returned to 1 by 20.062 s. This interval does not cover the later relative-delta cues. | `event-ports-12am-1.5.7-final-verification.json` |
| Yuh / Normal | Through 70.018 s: circular and cubic changes advanced; HUD default reached 1.4437. All 37 storyboard pages and 136 distinct frame offsets were observed without unloaded pages/images. Video audio volume stayed 0, matching `[VideoSprite.muted]` in the source. The later-discovered default-reset race above prevents calling this full camera parity. | `event-ports-yuh-1.5.7-1.8.7-final-verification.json` |
| Bl3h / Normal | Through 71.003 s: circular zoom reached 1.2 and returned to 1. All 24 intro pages / 88 frame offsets were observed without unloaded pages/images; audio advanced to 9.3 s with loudness 166.749. | `event-ports-bl3h-1.5.7-1.8.7-final-verification.json` |

Every named run above finished or stopped with idle phase, guard inactive, no temporary stage/sprite GUI, selector reopened and all 14 categories retained. `ok=true` in these records checks playback and cleanup; unsupported-event counts and the source-specific limitations above must still be read.

Remaining source questions: Yerman Aura contains three `zoom out` chart cues but no matching handler in the supplied pack; Contrast resets its zoom every update and includes an empty relative amount; Miku's six character definitions declare the same `no` icon while rig/identity changes remain unported. The original Yerman `YeahMan.exe` was launched for reference, but no song-level runtime observation of those uncertain cues was obtained. Their unsupported reasons remain explicit. Speaker-output loopback was not recorded; audio evidence combines runtime readiness/position/volume/loudness and offline source comparisons.

The generated audit now covers 725 resolved/hash-confirmed source scripts and all 113 source/built chart hashes. Nine difficulties contain unsupported/ignored/no-op routes; 60 have partial ports. Those are route coverage counts, not a fidelity score. Full-song/per-clip, gameplay-rule, icon/rig, subtitle/credit, resolution and lighting coverage remain in `TODO.md`. All work is uncommitted. Studio and map files remain outside this compatibility pass.

### Loader 1.5.6 / converter 1.8.4: Aire sprite animation routing (deployed)

- Aire's eight `Play Animation` cues were still routed to native avatar animations, leaving Reflejo's special sprite sequences idle or singing. Converter 1.8.4 moves those cues to `pfnEvents` only for the reviewed Aire character sources and preserves source order. The sprite handler reports a missing animation/side as unsupported and lets special animations persist until a note or event replaces them.
- Rebuilt Aire in a temporary directory and compared it with both the rehearsal and live copies before promotion. Loader 1.5.5 changed only six Aire metadata/chart files (two Detrás del Palo, five Reflejo and one Se Busca animation cue); all 153 media files stayed identical. Record: `build/live-deployment-1.5.5.json`; backup: `%LOCALAPPDATA%/Temp/opencode/aire-pre-1.5.5-xqf27bwb/`.
- Reflejo's first 1.5.5 check reached all five expected special animation names but caught one unready visible sheet at the first jumpscare. Loader 1.5.6 preloads every sprite sheet with a temporary visible 3-pixel sample, uses the existing readiness deadline, and removes the samples before playback. The failed observation remains in `build/aire-reflejo-1.5.5-verification.json`.
- Loader 1.5.6 is installed in all 14 live categories (97 songs). Source/deployed SHA-256: `a21cf2df8d12172f13f20365fbc963fd760661b62405a4a52c79044d0b8b198c`. All 1,920 rehearsal-pack files matched live at promotion; this loader update changed no pack files. Record: `build/live-deployment-1.5.6.json`; previous loader backup: `%LOCALAPPDATA%/Temp/opencode/aire-pre-1.5.6-oqc47p6w/`.
- Live 1.5.6 Reflejo (Normal, 2x): all five special animation cues matched, all four directional animations advanced, 18/18 sheets preloaded, and continuous observations found no unready or missing visible page. Se Busca (Normal, 2x): its special animation plus all 15 idle-suffix changes matched, with 2/2 sheets preloaded and no missing/unready page. Both Stops removed the sprite/stage, released the guard, reopened the selector and retained all 14 categories. Evidence: `build/aire-reflejo-1.5.6-verification.json` and `build/aire-se-busca-1.5.6-verification.json`.
- Live 1.5.6 Detrás del Palo (Normal, 2x): the time-zero `intro` showed 74 distinct frame indices before note interruption; the source/export contains 77 intro frames. Its 48001.713 ms cue returned the sprite to idle. All four directional animations advanced, 17/17 sheets preloaded, and no observed visible page was missing or unready. Evidence: `build/aire-detras-del-palo-1.5.6-verification.json`.
- Live 1.5.6 Lágrimas de Sangre (Normal, 2x, opening through 32 seconds): 4/4 sprite sheets, 63/63 cutscene sheets, the title image and cutscene sound preloaded. The observer recorded 226 distinct cutscene frame offsets across all 63 pages, with no unready visible page; the title image was visible in 112 samples. The sound loaded, advanced to 25.088 seconds and stopped after the cue. Its zero measured loudness matches the supplied video's silent audio track (`build/video-audio-audit.json`, source and converted peak -91 dB). Only the idle sprite was observed during this opening interval; directional animation remains outside this check. Detrás and Lágrimas both passed Stop cleanup, removed the sprite/stage, released the guard and reopened the selector with 14 categories. Evidence: `build/aire-lagrimas-de-sangre-1.5.6-verification.json`.
- All 154 tests pass, including full-loader compilation, source-order/routing fixtures, special animation persistence, missing-animation reporting, successful-note animation callbacks, drawn-sheet preload readiness, timeout counts and sample cleanup. Full playthroughs and the remaining per-asset/media/layout checks are tracked separately in `TODO.md`. No commit.
- Final receipt check confirmed the live loader hash above, all 23 expected animation cues, 41/41 preloaded sprite sheets and all four Stop cleanups. `git diff --check` passed. The console retains native MP4 load errors; the converted image-sheet observations above do not establish native MP4 support.

Scoped delivery checks: PASS for the animation routing, preload and documentation changes.

- R-02 PASS: new documentation uses periods, commas and parentheses without em dashes.
- R-15 PASS: this change adds no calls to action.
- R-16 PASS: documentation names the affected cues, versions and remaining checks directly.
- R-17 PASS: chart totals come from the generated audit; cue, sheet and frame counts come from the named playback records.
- R-23 PASS: the routing deployment preserved all 153 Aire media files; the preload update changed no pack files.
- R-33 PASS: routing and preload behavior are implemented in the converter and loader source.
- R-35 PASS: all four focused live playback/Stop checks and 154 automated tests passed; observed console limitations are recorded above.
- R-36 PASS: full-song and resolution parity remain unverified in `TODO.md`.
- R-38 PASS: documentation distinguishes imported assets, implemented routes and observed playback results.
- Untouched blocks outside this edit: visual design, controls, themes, accessibility and responsive layout.

### Loader 1.5.4: reviewed event ports and per-difficulty audit (deployed)

- Added source-reviewed alternate idle, 3D character trails, Mesmerized beat-idle and timed sound cues, Yerman relative zoom/HUD routes, and explicit reporting for source no-ops. Valid zoom deltas are sustained only when the source song does not overwrite zoom each update; `contrast` retains its section zoom and leaves the transient delta unsupported. Empty zoom amounts remain unsupported. Yerman's empty `Health Bar Transition` handler is reported as a source no-op. Runtime fixtures cover sound seek/replay/cleanup and source-specific property/event behavior.
- Live Mesmerized (Mesmerized, 2x) reached its natural ending: all four event sounds loaded, advanced, produced nonzero loudness and stopped afterward; beat-idle advanced from beat 120 to 408. Reported 10 fired events, zero failed/unsupported events, and clean natural-end restoration. Evidence: `build/event-ports-1.5.4-mesmerized-verification.json`.
- Live Yen `sweet-business` (Buck) showed the requested trail, then removed it and the temporary stage on Stop; the guard was inactive afterward. Evidence: `build/event-ports-1.5.4-yen-verification.json`. These observations do not verify every alternate idle track or event in those packs.
- Character presentation policy: only Aire Muerto uses imported character sprites. Yerman's Angela/Sofia character overlays are omitted while its 3D opponent and emote rigs remain visible; original `ahha` lettering and cutscenes remain eligible. The live Crypwalk policy check confirmed visible 3D rigs, no sprite stage, preloaded video sheets/audio and clean Stop. Evidence: `build/yerman-character-policy-verification.json`. Earlier Yerman character-overlay projection checks are superseded by this policy.
- Generated `docs/FIDELITY_AUDIT.md` and `docs/fidelity-audit.json` for 14 packs / 97 songs / 113 difficulties. They include source/build hashes, per-chart note types and events, gameplay rules, media/credits, script inventories and literal callback markers. Converter routes, source references and named live observations remain distinct; the static callback scan does not review script semantics or establish runtime parity.

### Loader 1.5.3: Shelixir fade and stage glow (deployed)

- The native `BlammedLights` module destroys its effect during `clearUp` but retains its active flag. Later plays take the active branch with an unparented effect. The loader now owns the `Blammed Lights` handler only during a local song, creates fresh color correction/map darkening/avatar highlights, cancels obsolete fade-outs, and restores the previous handler and highlights during cleanup.
- Converter 1.8.1 restores Shelixir's eight-second intro fade only when its song script matches the reviewed SHA-256. Rebuilt Frenemy and deployed its manifest plus the three changed Shelixir charts. All 113 live chart files match `build/rehearsal-packs`.
- Loader 1.5.3 is installed in all 14 live categories (97 songs). Source and deployed SHA-256: `6285281f7b8f23a1c142c0239019ee1d4f179461d58aa343112aa549f0d6a973`. Previous loader and changed pack files are backed up under `%LOCALAPPDATA%/Temp/opencode/shelixir-pre-1.5.3/`.
- Shelixir's native enable cue at 37600 ms created three highlights (map and two avatars) on both plays, observed at 38210.757 ms and 38960.912 ms. The user confirmed the appearance. Natural end and Stop removed the effect and restored the native handler; switching to Mesmerized loaded CloudDoors and advanced its song clock without retained glow. Evidence: `build/stage-glow-1.5.3-verification.json` (`job_mxqhv01r_01orsl`).
- The live check exposed an empty folder left after glow cleanup. Teardown now removes the glow before checking whether its owned stage folder is empty. A regression test exercises the actual cleanup steps and folder-removal helper.
- Final live follow-up (`job_mxqhzz34_2dpb7r`) passed rapid on/off/on cancellation, Stop with no remaining stage folder, and another switch to Mesmerized. Final state: idle, guard inactive, original handler restored, no glow or temporary stage, selector reopened, 14 categories installed. Evidence: `build/stage-glow-1.5.3-cleanup-verification.json`; deployment record: `build/live-deployment-1.5.3.json`.
- All 102 tests pass, and the loader compiles with the Luau CLI. Runtime tests cover replay, off/on cancellation, restoring disabled highlights, preserving a later handler replacement, and removing the owned stage folder. The chart audit found only Shelixir's enable cue and Mesmerized's disable cue among 113 charts: `build/stage-glow-chart-audit.json`. Other effects and full song playthroughs remain tracked in `TODO.md`.

### Loader 1.5.2: Mesmerized loading fix (deployed)

- Mesmerized failed because its native `Friday Night Funkin'` countdown was missing from the client cache. The local-song guard blocked AssetReplicator's request, leaving an empty pending queue that suppressed retries. The failure occurred in the game's countdown loading code.
- Prepare native countdown assets before enabling the guard, retry the native asset request directly, and preserve cached game assets during custom-countdown cleanup. A failed custom countdown uses the explicit native registry entry for that run, then restores the previous value. Native preparation has a five-second deadline and supports cancellation.
- Loader 1.5.2 is installed in all 14 live categories. Source and deployed loader SHA-256: `333811664408d6f427a9fc814cf4dc5d970db6b50d5082b6e9ac1240417bac94`. The previous live loader is backed up at `%LOCALAPPDATA%/Temp/opencode/fnfmodtest_loader.pre-1.5.2.luau`.
- Live recovery check (`job_mxqgj0he_ltl5ql`): the native countdown was initially absent and arrived during preparation. Mesmerized finished its countdown, advanced to 17.776 seconds, and loaded CloudDoors (36 parts). Stop cleaned up the stage and guard, reopened the selector, and retained the native countdown cache. Raw evidence: `build/mesmerized-1.5.2-verification.json` (also in the live `PFNCustomSongs/` workspace).
- Switching check (`job_mxqgmc1e_y13lkv`): Kora's `da-pulse-fox` (Hard) loaded its custom countdown (3/3 images, 4/4 sounds), then Mesmerized replayed successfully with the native countdown. Both songs advanced beyond zero, cleaned up, and reopened the selector. The native cache survived both runs, and the temporary custom countdown was removed. Final state: idle, guard inactive, no temporary stage, 14 categories and 97 songs. Evidence: `build/countdown-switch-1.5.2-verification.json`; deployment record: `build/live-deployment-1.5.2.json`.
- All 98 tests passed, including retry, cache reuse, guard ordering, timeout and cancellation checks for native countdown preparation.

### Loader 1.5.1 compatibility pass (deployed)

- All 14 packs rebuilt with converter 1.8.0: 97 songs, 113 charts, 29 video cue entries and 24 distinct converted clips; 4 Aire Muerto sprite presentations, 10 pack countdowns and 29 source countdown skips. Every video cue references a converted clip, and every referenced page/audio file exists. The existing 93 maps and 113 map mappings remain intact.
- Copied the final packs and loader to the live `PFNCustomSongs/` workspace and reinstalled all 14 categories successfully. The final copy updated 32 pack files (3,080,654 bytes); 1,887 files already matched. Loader SHA-256: `57f8570d9d1ae774ffca56a9db860362f2c111756bbb62d2c5ca312a928265a9`. Deployment record: `build/live-deployment.json`. No commit.
- Fixed mid-song cutscene creation (`loadPilotAsset` needed a forward declaration), retained preload diagnostics in the final stage report, and made song-time videos wait for song zero. Audio follows cue time, seeks with the song, and stops at the cue boundary. Avatar preparation and rig-asset preloading finish before Start, subject to the readiness timeout.
- Live checks passed for Aire's black sprite screen, Mesmerized's native countdown fallback, avatar dressing before Start, Pibby's 3200 ms pre-roll (8/8 pages, audio ready, natural end), and Shelixir's credit card (`adam` on three lines, y=750 -> 415 -> 750, removal after 8.14 s).
- Final Kora check (`da-pulse-fox`, Normal): the native countdown displayed a blank first beat followed by the imported Ready, Set and Go images; 3/3 images and 4/4 sounds preloaded. Opponent/emote appearance was applied, 598 rig assets preloaded, with no pending/failed roles. Stop restored idle, removed temporary assets, and reopened the selector.
- The user's video concern was missing **video audio**. Compared all 24 converted audio tracks with their source videos: 7 contain audible sound, 12 have silent source soundtracks, and 5 have no source audio stream. No audible source track was lost. See `build/video-audio-audit.json`. Source-muted cues, including Yuh's storyboard, retain their mute setting.
- Shelixir live audio check: 33/33 sheets and 1/1 sound preloaded; playback produced a nonzero loudness signal, followed the video, and stopped at the 12.9-second cue boundary. Manual stop restored the prior native health-drain setting, removed the stage/media, and reopened the selector.
- Final Bl3h check: 24/24 sheets and 1/1 sound preloaded on `Josee`. The 9.3-second audio stayed stopped through the countdown, advanced with the song after zero (maximum measured playback loudness 163.263), and stopped/reset at the cue end while the song continued. Stop cleanup succeeded and reopened the selector. Final client state is idle with all 14 categories installed.
- All 97 unit tests passed, including runtime checks for countdown precedence, the song-zero boundary, cutscene audio stop/seek, successful-note callbacks, health cleanup, and the song clock. Full playthroughs of all 113 charts and live checks of every converted clip are still pending; see `TODO.md` for the remaining gameplay, layout and fidelity checks.

### Frenemy song credit fix (deployed and checked live)
- Converter 1.7.0 parses the original `custom_events/Frenemy Song Credit.lua` credit tables as data, stages each song's `images/frenemy/credits/<song>-paper.png` plus `papertemplate.png`, and records per-song `credits` (`artists`, `charters`, `coders`, `paper`) in the manifest.
- Rebuilt `build/rehearsal-packs/FrenemyImport` with `python -B tools/stage_rehearsal.py <extracted> --convert Frenemy`; all 14 songs now have `credits` and 15 paper PNGs are under `Assets/Credits/`. `shelixirr` has no entries in the original lua tables, so its three lines render `N/A` (paper art still matches its song).
- Loader `showCreditOverlay` now builds a centered 1280x720 UIScale layer: per-song paper image at original x=20 (flipped 830) and y 750->415, rotation -10->0 (1s quint out), 7 second hold then y->750, with a RobotoMono 24 black text block 72/216 px from the paper showing artist, charter and coder lines and following the paper rotation/tween. Teardown/next event disconnects the heartbeat and destroys the card.
- Verified: loader parses; the complete suite now passes 97 tests. The rebuilt pack is deployed, and Shelixir's credit art, three `adam` lines, entrance/exit motion and removal were checked live. Other songs' tables/art were checked during conversion; each song's rendered credit event has not been individually replayed.

## Role C, 2026-12-16

### Step 1: Studio player (complete, waiting for OK before Step 2)
- Rebuilt the local Studio place with the current player: `python -B tools/stage_rehearsal.py <source> --studio <RobloxStudioBeta.exe> --output build/StageRehearsalFull.rbxlx --refresh-pilot`. Kept 113 charts and 93 maps; updated `build/StageRehearsalFull.rbxlx`, `build/PFNStagePlayer.rbxmx`, and `build/PFNStagePlayer.luau`. No runtime source edit was needed.
- Verified `build/pilot/stage/stage.json` and `build/pilot/cutscene/cutscene.json` load (version 1). Game Guardians is Track110 and carries the pilot data: 28 assets, 27 image sizes, 16 cutscene pages.
- Studio playtest of `StageRehearsalFull.rbxlx`: intro preloaded 16/16 pages (`PreloadedPages=16`), frames advanced with audio (`CutsceneFrame=48/Page8`), natural end stopped at `CutsceneFrame=95/Page16` and went straight to `SongMs>=0` with `IntroActive=false`. Stage used 7 `stage2` layers; seeking to 188400 ms showed `stage2`, then 188833 ms showed `guardianred` with 11 layers and laser offsets advancing (`348,512`).
- Skip: replaying to intro at `SongMs=-5418`, `CutsceneFrame=14/Page3`; pressing X cleared the intro (`IntroActive=false`) and started the song at `SongMs=397`.
- Replay/Stop: Replay button restarted intro (`SongMs=-6080`, frame 4, page 1); Stop button cleared pilot stage/audio/intro, hid viewport, set `Stopped=true`, `Finished=true`, `SongMs=0`, Map/Variant cleared. Replay from stopped restarted intro; X skipped into song.
- Existing map/song unaffected: selected `bweswees/scream/hard`, TrackIndex 1, Map `Mustard`, room present, no pilot stage, song advanced 503 ms over 0.5 s.
- Media failure pathverified in-memory only: temporarily pointed one pilot page at a missing asset on the client (restored afterward); `PreloadedPages=15`, `MediaError`/notice showed `Intro media could not load. Starting the song.`, and the song started at `SongMs=85` with `IntroActive=false`.
- Screenshots captured: `rehearsal-intro` (cutscene + Skip button), `rehearsal-current` (stage2 song), `rehearsal-stagechange` (guardianred + lasers), `rehearsal-stopped` (stopped screen).
- Step 2 (add same to `runtime/fnfmodtest_loader.luau`, no live game run): implemented in source as loader 1.4.0.
  - Resolves Game Guardians (`gameoverse` / `game-guardians`, or a difficulty `pilot` flag) against sibling `pilot/stage/stage.json` and `pilot/cutscene/cutscene.json`; missing/invalid pilot files fail soft and leave the existing 3D stage map path unchanged.
  - Presents a 2D layered pilot stage (`PFNPilotStage`, `zoom` 0.7, variants `stage2` / `guardianred`, timed variant changes, 24 fps laser sheet frames, flipX/size handling from PNG headers) behind the HUD.
  - Preloads cutscene pages and audio before Start, shows `PFNPilotIntro` with frame/page sampling from intro `AudioPlayer.TimePosition`, X/R2 and Skip button skip, natural end/skip -> engine Start; media failures show the Studio notice strings (`Intro media could not load. Starting the song.`, `Some stage media could not load. Replay to try again.`, `Some media could not load. Playback may be incomplete.`).
  - `restoreCustomStage` marks `Stopped`/`Finished`/`SongMs=0`, clears pilot attributes, destroys pilot GUI/audio/pages/input, and restores booth/lobby/deck; stop report includes `pilot` and `stageScene`. Loading screen is dismissed via `leaveLoadingState` before the intro so the cutscene is not hidden behind it.
  - Verification limits: source-only step; `luau` parse (`loadstring`) passed, no live client run or deployment. Live Frost workspace still has no `pilot/` folder and its Gameoverse manifest has no scene/pilot fields, so live behavior remains untested until pilot assets are copied and a live check is done. No commit.
  - Live Frost run (after user request): copied loader 1.4.0 to `Workspace/PFNCustomSongs/fnfmodtest_loader.luau` (190345 bytes, SHA-256 `07F687530092DF0F4933C1DF9C0E38345367296F703C526E86306C04C3FD4692`, matches local source), executed it in client pid 23056 (place 13042495892, version 1028), and reinstalled all 14 packs. Result: `version=1.4.0`, `installed=true`, `mods=14`, `playing=false`, `phase=idle`; pack song counts 4+1+14+1+8+4+1+1+1+6+1+5+17+33. No Lua errors. Live workspace still has no `pilot/` folder, so pilot path remains untested live and Game Guardians falls back to the 3D stage map until pilot assets are copied.

### Gameoverse map follow-up: 3D map, not 2D (loader 1.4.1)
- User requirement: Gameoverse must import as a 3D map like the other built-in Studio maps, not the layered 2D `PFNPilotStage` ScreenGui.
- Loader `1.4.1` (`runtime/fnfmodtest_loader.luau`, 171742 bytes, local SHA-256 `7A548994EF3A8EE1A302DB5A0C526EB7FD3FDA76AC01B8BD2EE3762D67CC7BEC`): removed the 2D pilot stage path (`normalizePilotStage`, `presentPilotStage`, `syncPilotStage`, `PFNPilotStage`). Game Guardians now always presents its 3D `StageMaps` room (`GuardianStage`, switching to `GuardianRed` at 188571.429 ms via `StageMaps/index.json`); the sibling `pilot/` folder supplies only `pilot/cutscene/cutscene.json`, cutscene pages and dialogue audio. Cutscene failures still fall back to the song immediately; missing `pilot/` keeps the 3D map path.
- Live workspace deployment (`C:/Users/Administrator/AppData/Local/Frost/data/Workspace/PNFCustomSongs/`): copied loader 1.4.1 (hash matches local) and only `pilot/cutscene/*` (18 files, 10,532,110 bytes); `pilot/stage/` is intentionally not deployed. Live `StageMaps/index.json` maps Game Guardians to `GuardianStage` -> `GuardianRed`.
- Live Frost verification (pid 23056, place 13042495892, version 1028, executed loader and reinstalled 14 packs, all ok): played Game Guardians Normal. `PFNPilotIntro` appeared with cutscene page and Skip button; `PreloadedPages=16`, `failedPreloads=0`, `missingSamples=0`, `audioReady=true`; natural end at `introEnded=true`, `introMs=6293`, frame 95/page 16; then `phase=playing`, `stage=playing`, `stageScene={present=true, map="GuardianStage", parts=43, bgChanges=4, changesTotal=1, cuesTotal=1, prerollMs=6293, switches=0}`. `workspace.PFNCustomSongsStage/GuardianStage` was a Model with 36 BaseParts and one decal; no `PFNPilotStage` GUI existed; screenshot showed the 3D room (curtains, footlights, backdrop floor, 3D avatars). `stop()` returned `phase=idle`, removed the stage folder and all pilot GUIs, and left the character at the original lobby spot.
- Studio rehearsal mirror updated: `runtime/StageRehearsal.client.luau` keeps the `ViewportFrame` 3D room active for Game Guardians and overlays only the cutscene pages/audio (skips the pre-roll video cue when pilot cutscene is present); `tools/stage_rehearsal.py` now installs only cutscene pilot media. Re-ran `python -B tools/stage_rehearsal.py "FNFModTest (Uses Codename Engine)" --studio "C:\Program Files\Roblox\Versions\version-9b2d1d8c74404035\RobloxStudioBeta.exe" --output build\StageRehearsalFull.rbxlx --refresh-pilot`, updating `build/StageRehearsalFull.rbxlx`, `build/PFNStagePlayer.rbxmx`, and `build/PFNStagePlayer.luau` (113 charts, 93 maps; Gameoverse track has `pilot` with 17 cutscene assets and no `stage` data; `GuardianStage`/`GuardianRed` both embedded). Studio playtest of the refreshed place was not rerun; both Luau files pass `luau` parse, and live client verified the same behavior.
- Verification limits: the live run stopped at ~7.5 s, so the 188571.429 ms `GuardianRed` swap was not observed live; `GuardianRed.rbxmx` is present in live `StageMaps` and `index.json` maps the change (the swap mechanism was live-verified earlier on other songs). The refreshed Studio rehearsal place was not re-playtested in Studio.
- `runtime/README.md` updated for loader 1.4.1. All work uncommitted.
- Follow-up request ("add the other maps that are on Roblox Studio"): verified no maps are missing. The Studio place (`build/StageRehearsalFull.rbxlx`) and `build/StageMaps` contain 93 map models; live `Workspace/PNFCustomSongs/StageMaps` contains the same 93 `.rbxmx` files (0 hash differences) plus 76 backdrop PNGs. Live `StageMaps/index.json` has 113 entries matching all 14 live packs' difficulties, and all 93 models are referenced by an opening room or timed change. Live-checked another song: Scream (Hard) presented `Mustard` (`stageScene.present=true`, `map=Mustard`, `parts=71`, `workspace.PFNCustomSongsStage/Mustard`) and `stop()` restored idle with the stage folder removed. No loader or workspace change was needed.

### Mesmerized missing map fix (loader 1.4.2)
- Reported issue: "currently playing mesmerizer and theres no map." Live status showed `phase=playing`, `stageScene={present=false, map="CloudDoors", error="... stage model unavailable: CloudDoors ..."}` despite `CloudDoors.rbxmx` reading and loading fine from an executor script.
- Root cause: `game:GetObjects` (`LoadLocalAsset`) requires RobloxScript capability. Called from the game UI thread (thread identity 2), it failed with `The current thread cannot call 'LoadLocalAsset' (lacking capability RobloxScript)`, while executor-triggered tests ran at identity 8 and succeeded. Songs started from Afternight's selector therefore failed stage-model loading even though direct `play()` tests passed.
- Loader `1.4.2` (`runtime/fnfmodtest_loader.luau`, 172862 bytes, SHA-256 `25B75BD618649AFA69725E8F23906CC9CB26846F6ED27EF66C00A3D88B43001A`): added `atAssetIdentity` (captures the executor identity at load, falls back to 8) and wrapped `getcustomasset` + `game:GetObjects` inside `loadStageTemplate`, restoring the prior identity afterwards. Covers the opening map and timed map swaps; missing maps still fail soft.
- Deployment and live verification: copied loader 1.4.2 to live `Workspace/PFNCustomSongs/fnfmodtest_loader.luau` (hash matches local), re-executed it (cleanup ok), reinstalled all 14 packs (all ok, `version=1.4.2`, `phase=idle`). Called `play("mesmerized", {difficulty="Mesmerized"})` with `setthreadidentity(2)` to match the game UI: `phase=playing`, `stageScene={present=true, map="CloudDoors", parts=36, bgChanges=4, changesTotal=0, cuesTotal=0, prerollMs=0, switches=0}`, `workspace.PFNCustomSongsStage/CloudDoors` Model with 36 descendants; screenshot showed the 3D room (sky, clouds, blue doors, green floor) with the song running. `stop()` returned `stage=stopped`, `phase=idle`, removed the stage folder and restored the lobby.
- `runtime/README.md` updated for loader 1.4.2. `stylua --check` parsed the loader with only pre-existing formatting differences; `python -B -m unittest tests.test_stage_convert tests.test_cutscene_convert -q` passed 11 tests. All work uncommitted.

## Current work, 2026-12-15

### Frost loader 1.3.0 (live)
`runtime/fnfmodtest_loader.luau` now drives the 93 maps and 113 charts inside
Frost. The mirror workspace holds all 14 rebuilt packs, 93 room models, their
backdrops and `index.json`. Swaps follow the song clock and keep one clone at
a time. An invisible `PFNCustomSongsDeck` under the solo spots stops void
falls during and after a song. Room lights are 0.35 brightness, range 22.
Image cues honor `rect`, uniform fit or stretch, and opacity; the title strip
and the 0.3 Nocturnal screamer images were checked live. Verified live on
Izzy Song (13.2 s swap Izzybg to Izzyday, natural ending restored lobby and
left the character standing), Nocturnal Protocol (Forest, DeadLight, Forest2
swaps; stop restored with map and folder clean) and the loader error traceback.

**Project scope:** local custom FNF songs for Project: Afternight. The live
path is `runtime/fnfmodtest_loader.luau`, run through Frost (a third-party
executor) in the live client, place `13042495892`. It hooks the game's client
code and blocks outgoing remote calls during an imported song, which is not a
guarantee of network silence. The Studio player (`build/PFNStagePlayer.luau`)
is a separate ordinary LocalScript that needs no executor. Use audio, images
and builds you have the rights to use. Studio projects in `build/` are kept
for inspection and rebuilding and must not be deleted.

`build/PFNStagePlayer.luau` is the standalone script: all 93 maps, 113 charts
and their effects are embedded as Luau data and built at startup. It was
verified in Studio from an empty place: 113/113 charts started, 62/62 map
swaps resolved both ways, 12 natural endings stayed on the permanent deck and
29/29 video cues loaded. `PFNStagePlayer.rbxmx` and
`StageRehearsalFull.rbxlx` carry the same active player code.

### Studio stage library, converter 1.6.0

Open `build/StageRehearsalFull.rbxlx` for the complete local rehearsal.
The same `PFNStagePlayer` LocalScript, including its chart and room folders,
is in `build/PFNStagePlayer.rbxmx`. See the [rebuild instructions](README.md#stage-rehearsal-in-roblox-studio).
`build/rehearsal-packs/` keeps the regenerated exports separate from earlier
builds, including the modified Gumballs countdown art. This work covers the
Studio player. The earlier live loader still has the reported fall issue.

All 113 charts started in Studio. Seeking forward and backward across 62
changes selected the expected room. All 12 charts with changes finished and
replayed on the same character with a solid floor. The permanent deck and
spawn belong to Workspace. Only the ViewportFrame replaces its room.
Nocturnal selected the good ending after ten hits and the bad ending after
a fresh seek. Studio played 29 video cues. The ten image cues after the end
of Chromokopia and Izzy Song appear in `build/stage-verification.json`.
`tests/rehearsal_studio.luau` runs on the Studio client during a playtest.

### Earlier imports

The user confirmed that **Bite Fernan and IDOL already exist in the game**.
Skip both local imports. Stalker-a-Idol (Miku Mix) is a separate song.

Converter 1.4.0 built the three requested releases. The copies in the local
`PFNCustomSongs` library match all 44 files in the three builds. The library
now contains seven packs and 35 charts. All three were then installed live
(`MikuSongs`, `NocturnalSongs`, `MesmerizedSongs`) in the current Frost
session under loader 1.1.1, and Mesmerized was started from the selector:
report showed `playing`, `soloBoard: shown`, opponent `applied` from the
configured Username with portrait, emote `applied` from Outfit ID. Miku and
Nocturnal appeared as selector categories but were not started live.

| Build | Difficulty | Notes | Holds | Camera cues | Native effects |
| --- | --- | ---: | ---: | ---: | ---: |
| `build/MikuImport` | Hard | 833 | 96 | 48 | 1,834 |
| `build/NocturnalImport` | Hard | 978 | 166 | 1 | 1,076 |
| `build/MesmerizedImport` | Mesmerized | 783 | 146 | 14 | 2,552 |

See [the build commands and timing notes](README.md#one-shot-packs).
All 50 tests passed. The three charts retain all 2,594 notes and the original
hold lengths. All seven source audio hashes match. No note or cue starts
beyond its recording. The importer only hashes scripts. Mesmerized has 149
matching copies across its chart and sibling events file. The converter
schedules each pair once and reports five miscapitalized bar cues that the
original handler ignores.

`build/camera-preview.html` includes the three songs, timed preview media,
and separate readouts for note movement and tilt. Chromium checks covered
the new playback and seeking paths, both Mesmerized chorus resets and the
Game Guardians 15 px bounce at 151.629 s. Game Guardians still needs live
confirmation. The browser preview cannot verify the in-game board or bots.

Loader 1.2.0 (2026-12-15) connects the 48 `StageMaps` models in the live
Frost session. Models load via `game:GetObjects(getcustomasset(...))`, clone
into `workspace.PFNCustomSongsStage` (never `workspace.Stages`), pivot to the
Speaker pivot with floor top at spot Y + 0.5 - 3.2 (rigs pivot ~3 studs above
their feet), scale 1.5x, and get two overhead point lights. The booth meshes
and hologram are hidden (hologram value captured before `loadSong`), and
`workspace.Map`/`Shop` are parked/restored exactly as
`MapService:CreateStage`/`Destroy` do; the watcher also restores before
`endSong` on a natural finish, and `stop()` has a void-fall spawn safety net.
Verified live on Chickensandwich and Scream: `stageScene.present=true`,
lobby enclosed, restore clean (character standing, hologram 0, Map/Shop
back, no stage folder left). MP4 cues do not load through Frost custom
assets in the live client (all variants tested) and are counted in
`rep.stageScene.cuesFailed`; image cues work.

## Research baseline, 2026-12-12

Initial investigation completed on 2026-12-12. User request: inspect Frost,
the game, code and remotes, then establish Git for this custom FNF song
project. User confirmed that **Project: Afternight** is the intended target
and explicitly allowed subagents.

The working directory started empty:
`C:\Users\Administrator\Desktop\PFN Custom FNF songs`.
The reference repository at
`C:\Users\Administrator\Desktop\Referencesandmods\AfternightCustomSongs`
was read-only throughout. Its HEAD is `8e90f9c`, current player v2.4.1;
its README version is stale. Its old session approval rules and live claims
do not establish this project's authorization or current Frost behavior.

Completed:

- Confirmed attached Frost 3.7.10 / proxy 0.3.0; place 13042495892,
  universe 4557322431, place version 1028.
- Captured complete main client and selected supporting decompiles using
  full result transport after detecting the normal tool's 60KB truncation.
- Located named gameplay functions and engine table shapes; measured idle
  state and empty note/strum pools without loading a song.
- Enumerated 159 client-visible remotes and mapped relevant dispatcher and
  side-effect call sites. Idle spy recorded zero calls and was stopped.
- Verified owned-resource capabilities (28 verified / 0 failed / 24 unverified),
  temporary identity switch and restoration, Source limit, and local WAV
  Content loading. Source/audio test objects and generated WAV were removed.
- Ran existing ChartFixing on small synthetic tables, revealing format-specific
  lane/sustain changes and removal of legacy section length fields.
- Added the investigation, implementation milestones, local evidence archive,
  tracked evidence summaries, and a diagnostic preflight probe. The saved
  probe passed live on version 1028; its temporary Frost workspace copy was
  deleted. StyLua formatting check passed and source archive hashes matched.
- User input paths appeared during work: `FNFModTest (Uses Codename Engine)/`
  and `CodenameEngine-main.zip`. Preserved them and added exact Git ignore
  entries. Structurally inspected eight Codename charts, their meta.json,
  audio names, and three focused source members from the ZIP. Captured the
  current Afternight Codename fixer. No Haxe script/engine code was run.

Critical facts for the next implementation:

- The reference's hardcoded loadSong line 8058 is now 8097. Use named
  getsenv functions and shape checks; debug line numbers are not APIs.
- Both FNF sides must survive validation. mustHitSection changes which side
  lanes 0-3 and 4-7 belong to; the reference retains only mania player lanes.
- Normalize sectionBeats before CameraFixing deletes lengthInSteps.
- Modern `psych_v1` is a separate adapter; its fixer swaps lanes and shortens
  long sustains. A synthetic 500ms hold became 312.5ms at 120 BPM.
- Source must be strictly less than 200,000 characters after escaping.
- Local Content audio works in an AudioPlayer. Inst/Voices support exists
  in SongPlayer, but combined playback and real OGGs have not been tested.
- Current MedalAutoclip=true can trigger a recording clip at endSong; current
  FakeOpponentInput=true, DieOnHealthLoss=false, AutomaticBotplay=false.
- clearUp can defer audio unload by one second; wait for actual cleanup
  before permitting replay.
- StageRemote=nil suppresses stage helpers, not all engine networking.
  Capture a future custom play before making network claims.
- Frost spy stop left an additional anonymous signal callback visible.
  Ownership was not independently established; do not remove it blindly or
  count it as game code. Recording itself reported stopped.

No custom gameplay, importer, UI, published artifact, or remote repository
exists from this work. No Play/LoadSong/Start/Clear handler was called and no
remote was replayed or blocked. A new live preflight is required on reconnect
because target version/PID/settings can change.

Local Git was initialized on branch `main`; the initial commit contains only
the research baseline, retained summaries, and diagnostic/archive tooling.
No Git remote was configured or push performed. The initial commit identity
comes from the existing Git user configuration. Frost game notes were saved
for future sessions.

Next: implement milestone 1 in `docs/IMPLEMENTATION_PLAN.md` using synthetic
FNF fixtures and the supplied Codename **paco** chart. It has 320 opponent
notes, 225 player notes, 150 BPM from sibling meta.json, Inst.ogg and
Voices.ogg, and only Camera Movement events. Three other supplied songs have
split voices; some use HScript/BPM/scroll events. Report unsupported behavior
explicitly. Then adapt and live-test the small loader.

Evidence is indexed in `evidence/manifest.json`. Raw captures and decompiled
third-party source are ignored local artifacts; they are not needed in Git.

## Previous session, 2026-12-14

Loader 1.1.1 (`runtime/fnfmodtest_loader.luau`, Solo board + bot avatars) was
run live in Afternight through Frost `execute_script` and live-verified on
Blueballed (Normal): board showed `Pibby Rescripted - Blueballed (Normal)`,
opponent applied from the configured Username with portrait. Evidence in
`build/oneshot-checks.md`, `build/afternight-updated-*.png`,
`build/solo-studio-*.png`, `build/SoloPresentation.rbxlx`.

Live Frost instance state: loader 1.1.1 with all four packs installed
(PibbySongs, GameoverseSongs, FrenemySongs 14 songs, PFNCustomSongs/Gumballs
8 songs). Frost clicks use `tools.frost.click` at 1206x817 window coords;
join a spot with Frost `press_key` E held ~950 ms; take screenshots with
`C:\Users\Administrator\AppData\Local\Temp\opencode\pfn-stage-screenshot.py
<name> <offsets...>` (shell, window capture). Re-executing the loader file
uninstalls the previous instance; do not rerun it mid-song.

### Priority tasks from the user (2026-12-14)

1. **Missing mods: DONE.** Re-executing loader 1.1.1 had removed the Frenemy
   and Gumballs categories. Both were reinstalled live (`FrenemyImport` as
   FrenemySongs, `ImportedMod` as PFNCustomSongs). All four categories are
   back. Note: Frenemy/Gumballs exports are still converter 1.2 output;
   rebuilding them with converter 1.3.0 is still an open decision.
2. **Gameoverse note bounce bug: FIXED IN CONVERTER, needs live visual check.**
   Symptom: notes rotated but did not bop during ModchartBounce.
   Root cause: Afternight positions the notes' Game frame from `camGame.y`
   and the HUD overlay from `camHUD.y`, while `camHUD.angle` rotates both, so
   emitting only `camHUD.y` tilted the notes without translating them.
   Fix: `_hud_bounce` in `converters/codename_to_afn.py` now emits each
   sampled offset on both `camHUD.y` and `camGame.y` (512 events each in the
   rebuilt chart). Tests updated and passing (45). Gameoverse pack rebuilt
   with `--replace`, synced to the Frost workspace (chart SHA verified), and
   reinstalled live. NEXT: play Game Guardians and watch the bounce window
   at song time 151.5-173.4 s; notes should bob with the tilt. If camera
   cues at 157.0/162.5/168.0 s fight the offsets, fall back to a loader-side
   per-frame `camGame.y` offset during the window.
3. The user narrowed the original import list to the three releases above.

Still open from earlier: `sholyfuckimgonnashum.normal` tempo mismatch
(150 vs 145 vs metadata 120 BPM) and `memory-card.normal` audio ending
~55 s before its chart ends.
