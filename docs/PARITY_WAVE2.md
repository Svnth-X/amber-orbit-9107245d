# PFN parity implementation and further research

On 2026-12-17, loader **1.6.1** started five songs during a temporary Frost test. Four used the installed converter 1.8.10 packs. The fifth used a partial copy of Yuh from converter **1.8.11**. The complete candidate still needs live playback. The session ended with loader **1.6.0** idle and all 97 songs available.

The candidate passed **260 offline tests**. The separate Studio rehearsal passed **2,791 checks** across all 113 charts. See the [Frost results](../evidence/parity-wave2/frost-playtest.json), [Studio results](../evidence/parity-wave2/studio-playtest.json) and [remaining work](../TODO.md). Baseline commit `ff46c7b` remains local and unpushed. The [1.7.0 report](1.7/README.md) covers the later build.

## Frost playback

Frost 3.7.16 ran the temporary loader in Project: Afternight, place `13042495892`, version `1028`. The four 1× runs each allowed five seconds of wall time after startup. All four stopped cleanly, reopened the selector and returned to idle with zero reported cue failures.

| Song | Live observation | Still unverified in the live client |
| --- | --- | --- |
| Yuh / Normal, 2× | The candidate chart started. Both player-alpha events fired. The temporary copy lacked the intro manifest, and the observer collected zero receptor samples. | The muted intro, initial player-only hide, reveal from 8.333 to 9.222 s and reset on replay. |
| Bullshit / Stx, 1× | The Sex map loaded with 134 parts. | Normal-play note and HUD visibility through the later stage effects, especially at 51.9 and 93.4 s. |
| Shelixir / Normal, 1× | The intro appeared. The player preloaded 33 pages and one sound. | Audible playback, the end of the intro at 12.867 s, the 37.6 s lighting cue and replay. |
| Friedrice / Buck, 1× | The 17Buck map loaded with 28 parts. | The full eight-second reveal, camera roll and continued visibility after the opening. |
| Firebrand / Normal, 1× | All eight kiln lights loaded in mode 0. | All nine switches from 12.700 to 92.410 s, including the alternating light groups. |

The Yuh transfer contained the chart, two audio stems and an icon. The missing `YUHSTORYBOARD/cutscene.json` explains the failed video cue in that copy. The installed manifest lists 220 frames at 15 fps. All 37 page files were present and their sizes matched the inventory. The gameplay capture came after the opening. The later Stop found the player already idle.

All 14 installed manifest sizes and 113 chart sizes matched the local 1.8.10 baseline. File sizes alone cannot prove identical contents. The local copies of `paint.normal.json` have the same length and different hashes. Comparing the two local builds showed identical charts for Bullshit, Shelixir and Firebrand. Friedrice gained only the `Honebana` composer credit in its chart. The manifests matter here. All 113 candidate difficulties include `gameplay.health`, and none of the 113 baseline difficulties include it. The four short runs therefore leave the new health rules untested in live play.

The session restored loader 1.6.0 with 14 categories, 97 songs, zero failed reinstalls and the guard inactive. Cleanup removed the scratch pack and six transfer files. The transfer server stopped, and port `18763` had no listener. Earlier console history included MP4 and `ContentId` errors. The retained history did not establish a new cause for those messages.

## Work ownership

| Owner | Implementation or investigation | Evidence/output |
| --- | --- | --- |
| Parent | Integrate startup/cleanup, protect maps/saved players, update older expectations, compare candidates and run final checks | `tools/stage_rooms.py`, `tools/stage_rehearsal.py`, `tools/export_studio_maps.py`, integration tests |
| Implementation 1, agent key 4 | Source health programs, native drain ownership, Codename export and cumulative tempo anchors | [Health](fixes/2026-12-17-health.md), [tempo](fixes/2026-12-17-tempo.md) |
| Implementation 2, agent key 5 | Native Bop/reverse flashes, Yuh player alpha, source icons and HUD investigation | [Event/alpha evidence](fixes/2026-12-17-alpha-events.md) |
| Implementation 3, agent key 6 | Source media, subtitle clears, post-roll, difficulty countdown and composer binding | [Media](fixes/2026-12-17-media.md), [difficulty metadata](fixes/2026-12-17-converter-difficulties.md) |
| Research, agent key 7 | PFN contracts, active HUD topology and runtime defects during the research phase | [Native report](research/2026-12-17-wave2/01-pfn-runtime.md) |
| Research, agent key 8 | Saved-player drift and rehearsal input/scoring gaps; read-only Studio | [Studio report](research/2026-12-17-wave2/02-studio-rehearsal.md) |
| Research, agent key 9 | Additional source/converter losses across the real corpus | [Converter report](research/2026-12-17-wave2/03-converter.md) |
| Research, agent key 10 | Map serialization, source/model integrity and rendering contracts | [Map report](research/2026-12-17-wave2/04-map-build.md) |
| Original gameplay, agent key 11 | Run supplied originals, retain captures and restore owned settings; sole desktop input owner | [Original-gameplay report](research/2026-12-17-wave2/05-original-gameplay.md) |
| Independent reviewer, agent key 1 | Read-only review of concrete changes and corrections | Review findings folded into the relevant implementation below |

The initial research and implementation assignments used GPT-6.1 Sol. Two subsequent GPT-6.3 Astra reviews covered the rehearsal and build tools. The original-gameplay observations came from the supplied games' own menus. The importer kept the original scripts inert.

## Offline corrections

Health is explicit on all 113 represented routes. Hash-scoped programs replace universal chart-head damage, preserve independent additive handlers and distinguish a pre-hit threshold from a result clamp. Source selectors cover Nocturnal/Asylum heads, FNF's XML `sans` exemption, Game Guardians Normal, Frenemy global drain, Sebone Buck and J-crisis misses. Native drain is disabled after load and restored only while the same table/owned value remains current. The in-memory all-route matrix finds 38 opponent-drain routes after the Sans exclusion, plus J-crisis's extra miss rule. Native sustain segmentation and the unhandled Shatan operations remain qualified below.

Startup now rejects failed callback attachment when mechanics require it. Dead/superseded continuations are checked before registration and again afterward. Partial callback registration retains removal handles. Independent review found the need for the pre-attachment ownership check and the native gain-limit eligibility conjunction; both are corrected and covered by execution tests. Positive gain suppression now follows native's actual miss condition, while preserving negative `hitHealth` and the separate existing sprite/collection predicate.

The tempo wrapper runs only during the protected imported `loadSong` call. It invokes the native mapper, integrates each anchor over preceding native tempo segments before parsing continues, then restores its function slot on success/error while preserving a later replacement. Tests execute captured native map, clock and time-to-step bodies for all 41 positive transitions in 15 charts. Exactly 26 anchors change across 11 charts; all native row fields except `stepTime` remain unchanged. Original rows/audio are untouched. The reverse step lookup defect is separate.

Psych Bop conversion passes beats to the native handler, which multiplies by four itself. Codename reverse Camera Flash uses the exact native aliases and retains camera, color and fade direction. Tests execute the native cadence/flash handlers, including all 88 Kora reverse cues. Older expectations for doubled Bop values and synthetic flash fades were updated.

Yuh's source initial player-only hide and two-beat sineOut reveal now use local `PFN Player Alpha` cues. A named multiplicative Sprite offset covers player receptors and active notes, including `shareAlpha=false`, without changing raw alpha, per-note multipliers, opponent dimming or HUD state. Preparation runs after native load and before pre-roll/Start, aborts on failure, and cleanup is required/retryable before native abort. Tests run the captured Sprite/ScriptPack/inheritance implementations. Yuh's previously completed zoom reset remains intact. Full source camHUD alpha is still open.

Four Yerman icon paths resolve to the actual supplied art. Only the exact reviewed malformed Verb hash permits recovery of its single root `healthicon="cryp"`; strict global JSON validation remains. Aura/Neeb/Yuno receive the shared `face` fallback with case-insensitive mod precedence. Diagnostics record recovery, missing images and unreviewed malformed definitions. Pixel/provenance tests verify the staged icons.

Media retains the four source mute flags and Morado's rate 0.9. Mens fire keeps its hidden playback origin, loop, ten-second entrance to 0.5 opacity, later 0.25/rate-5 return and five-second exit. Both Mens clips continue through 134270.096 ms, independently of note reveal. Subtitle clears remain explicit. Converted pages apply opacity/fades. Faith/Hope/Salesday now wait the selected source's one second after natural intro completion; Skip/failure/watchdog bypass it, and ownership/cancellation checks interrupt the bounded wait. Media/input resources are removed before waiting. Chromokopia's requested background depth remains explicitly partial.

Countdown decisions bind reviewed scripts to each difficulty's resolved resources. Sebone Buck keeps skip and Old selects the pack default; Raevejagt Remix retains its own skip provenance. Registry installation and Play share difficulty/song/pack/native precedence. All 23 Yen composer strings survive per difficulty, and Play displays the selected recording's title/artist. Mixed-credit songs keep pack authorship separate from variant credit.

The map builder now checks an existing map/image/index destination before conversion or writes. Direct single-map export also checks its exact model and image targets before generation. An explicit empty `--map-output` directory supports disposable legacy previews. Profiled/nested maps cannot silently pass through the older player serializer, and a saved authored StageLook player cannot be replaced by the older source refresh path.

The exporter checks every destination, the chart list, `StageLook` and all models before writing. The legacy preview builder rejects geometry it cannot preserve, keeps disabled `PointLight` instances off and omits decals for lamps without textures. All 15 tests in `tests/test_map_build_preservation.py` pass. They include late invalid models, nonfinite values, output preservation and video playback rate.

## Further research and evidence boundaries

The native reader retained version/hash-stamped Note, Strum/Strumline, Sprite, ScriptPack, Conductor, TimeFunctions, BaseHUD and tween/easing bodies for place version 1028. A supplement identifies the idle Default skin, relevant rating/icon writers and actual GUI topology. There is no existing gameplay CanvasGroup. HUD switching can replace roots/icons, ratings can move into a BillboardGui, and native writers animate independent transparency/transforms. No new grouping container is established as preserving clipping, ordering and replacement. Verbalase's full HUD-camera restore remains unresolved; Yuh's separate player channel is fixed offline.

Studio research verified all 113 saved note arrays. It found obsolete Bullshit event data in the saved snapshot, canonical roll/easing consumer drift, blanket video mute losing source-unmuted Shelixir audio, paused hold release, invisible late-hit heads, negative pilot seek and narrow playback controls. The new candidate rehearsal refreshes event/camera arrays and fixes those player-specific behaviors while preserving the authored map library. Studio checks cover all 113 chart loads and 62 map transitions. Centered touch pads are already corrected in both inspected sources, superseding MOD-12. Bl3h/Chromokopia/Yuh are source-muted and stay silent in the refreshed player; audio intent remains source-gated.

Converter research found the now-corrected Sebone Old countdown and 23 composer losses. The omission of 32 Yerman note-skin/RGB bindings remains open pending a verified native atlas/preference contract. Map research reconfirmed all 93 model hashes, 113 routes and 62 transitions; it separated current serializer/export gaps from conditional same-path cache staleness and unmeasured rendered appearance.

The original-gameplay worker launched supplied Yerman and Simpgirl executables through their UI under the user's authorization. Yerman's sampled target entries were locked, so no requested song interval was obtained. Bullshit ran in non-Botplay Practice and built-in Botplay; a focused Botplay replay sampled later stage phases. Captures show the original's death presentation during misses, CPU-only receptor hiding, and white/mirrored/trailing stage compositions while HUD survives. These support the source distinction behind keeping ordinary PFN notes visible. They do not establish exact shader parameters, manually completed gameplay or a new PFN playback result. Recovery closed only the launched Simpgirl process, restored the backed-up game modifier save after verifying its current hash, verified all 253 screenshot hashes, and retained engine-written settings files without deleting unknown state. Evidence and limits are in [the original-gameplay report](research/2026-12-17-wave2/05-original-gameplay.md).

## Offline verification

`python -B -m unittest discover -s tests -q` passed **260 tests in 34.685 s**. The checks cover loader and rehearsal compilation, converter behavior, mobile lane positions, media timing and the copy builder's handling of authored XML, mixed audio and player opacity. All 15 source hashes in `build/parity-wave2-1.6.1/test-verification.json` match the candidate report and the working files.

`build/parity-wave2-1.6.1/candidate-verification.json` records **14 packs, 97 songs, 113 charts, 87,606 note heads, 235 audio entries, 31 video cues and 24 reused converted clips**. The builder verified each reused clip's source and conversion recipe. The 1,933 candidate files include 76 updates to existing files (34 charts and 42 metadata files) and one addition, `YermanImport/Assets/Icons/face.png`. The builder removed no files and kept the empty Yerman `Assets/Scenes/images/stages/cryp` directory.

## Studio rehearsal

The current copy is `build/parity-wave2-1.6.1/verified-studio-wave2/StageRehearsalCandidate.rbxlx`. The builder replaced only the player source and 113 track values in the authored XML. The new tracks contain 17,250 events. Re-exporting the copy reproduced all 93 model hashes, 26,805 parts and 136 point lights. The canonical `build/StageRehearsalFull.rbxlx` and the map library still match their original hashes. The earlier 769-check run belongs to a previous copy.

[The Studio test](../tests/rehearsal_studio.luau) passed **2,791 checks** with zero failures. Each chart loaded, advanced and stopped. The test sought to each of the 62 map changes and back to 1 ms before it. For the 12 charts with map changes, it also sought to 300 ms before the recording ended, let playback finish and checked replay. The run checked 30 converted clips, 1,177 pages, 27 audio players and one Game Guardians pilot. Audio readiness alone cannot establish audible output.

An initial check found 43 of 49 image labels reporting `IsLoaded=false` while hidden. A follow-up found 39 ready on the first visible frame. Scream's card appeared during the intro and cleared at song time zero. The revised test verified 40 visible images at their cue times. A separate run verified Nocturnal's good ending. The other eight image paths cover ten cues after the Chromokopia and Izzy Song recordings end.

| Focused Studio check | Observation |
| --- | --- |
| Firebrand | All nine kiln switches followed modes 1, 2, 1, 2, 0, 3, 1, 3, 4. The odd lamps at 19.100 s changed to the even lamps at 19.200 s. |
| Health starting at 1 | The first opponent head left Firebrand at 0.97, Shelixir and Bullshit at 0.99, and Snowed In, Yuh and Friedrice at 1. |
| Yuh | All 37 pages loaded. The muted intro had no clip audio player. Receptor opacity rose from 0 at 8 s to 0.7061 at 8.777 s and 1 at 9.5 s. Seeking back to 1 s hid the receptors again. |
| Verbalase, Bullshit and Friedrice | Verbalase rose from 0.3 at 66.8 s to 1 at 67.2 s. Bullshit's four samples from 53.1 to 113 s all showed full receptor opacity. Friedrice's blackout and roll reached zero by 8.3 s. |
| Shelixir and Morado | Shelixir audio advanced after resume, sought to 6.45 s while paused and stopped on exit. Morado's 0.9× clip clock read 1.44, 2.88 and 5.4 s at song times 1.6, 3.2 and 6 s. The legacy preview transcode measured 9.2 s from an 8.291534 s source. |
| Nocturnal Protocol | Nine pickups showed only the bad ending. Replay reset the count to zero and ten pickups showed only the good ending. Both runs used timed lane inputs and jumped the music clock between pickups. Both cleaned up at the end. |
| Controls and layout | Clicks covered Pause, Skip, Forward, Back, Replay, Next, Prev, Pack, Motion, Heal and Stop. On the 666×374 iPhone 7 simulator the four 44×216 px pads had zero overlap and less than 0.00001 px center error. Playback buttons measured at least 70×44 px. |

Studio logged three `Asset type does not match requested type` warnings for `rbxassetid://203785492`. Neither place XML contains the ID. Its source remains unknown. Play stopped, the simulator closed and the default device returned. Play quality was Level04, saved graphics quality was level 2 and memory simulation was off with the original 4 GB tier.

## Remaining work

1. **Playback coverage.** The complete candidate still needs the song intervals above, health thresholds and recovery, interrupted playback, replay and end-of-song cleanup. The [Studio observations](../evidence/parity-wave2/studio-playtest.json) used seeks and the rehearsal player's own rendering.
2. **Loader behavior.** Verbalase still needs the native HUD and receptors to recover together. The loader lacks `hideOpponent`, `centered`, `laneWave`, `laneShake` and `lightPulse`. The 32 Yerman arrow-skin and RGB bindings, Shatan's per-update and random rules, sustain boundaries, duplicate notes, reverse step lookup and variable section callbacks remain open.
3. **Media and original comparisons.** Background video depth, stage choreography, reduced motion and subtitle reconstruction need further work. Memory Card has 180 note heads after both supplied recordings end at 114.857 s. It needs a matching recording or a decision on availability. The original Yerman entries sampled during gameplay were locked.

Keep the finished maps, Aire-only imported character sprites, omitted Angela/Sofia overlays, ordinary-play Bullshit visibility, Friedrice opening order and Yuh zoom reset.
