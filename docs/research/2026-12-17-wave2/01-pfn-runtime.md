# PFN runtime contracts, second research wave

Read-only native capture, 2026-12-17. Place 13042495892, version 1028; Frost 3.7.16; attached PID 22404. The capture used the already running client. No gameplay, playback, imported script, setting, input, loader reload, desktop or Studio operation was invoked. Only this report and version/hash-stamped evidence under `evidence/parity-wave2/` are owned by this worker.

Capture root: `evidence/parity-wave2/pfn-v1028-20261217/`. Each `.lua` filename contains the SHA-256 of its exact UTF-8 bytes; corresponding `.json` receipts retain raw tool responses and their own hashes. The full Client body is `client-c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a.lua`. References below use captured source line numbers. Recovered source remains decompiler evidence, not original authored source or live behavior verification.

The [capture index](../../../evidence/parity-wave2/pfn-v1028-20261217/capture-index-b3be590622b5c53ca4128db8e915b30320737d325cc73ebfb6bdef125726667a.json) records all 43 evidence/receipt files, byte counts, hashes and source line counts. The index is itself SHA-256 stamped. Game metadata receipt: `Game-metadata-abd98f0cf906b8d054a64c1a3fd4240a79cd10ba17c85ac14bfcd2bdb6ca92a1.json`.

| Requested body | Exact source filename in capture root |
| --- | --- |
| Note | `Note-e14d8642daf3c61afe039a44741a97190cc62f0cb0e16849cffc00eecb767439.lua` |
| Strum | `Strum-586b99b5bb7c5666ac33ec7e9685e368d8b14390677146e819d2038278c04fd4.lua` |
| Strumline | `Strumline-e3654df76e1d120cba4bb0606e4839c4bcc0980335f362e73729db95252f1fec.lua` |
| HUDClass / BaseHUD | `BaseHUD-beb44ae1635a528b65d720d875e02d4aaa24460bed20fff8b8d085e7c5ee94ff.lua` |
| Sprite, full | `sprite-4d81faeefb1226322285574cb32af0938e1ee62be50198933f23c76f17dbde84.lua` |
| RGBSprite | `RGBSprite-d4ccd9b48387e73e77cc31a40533b0eb899e3f45f04398941df26c0758bfb02b.lua` |
| ScriptPack | `ScriptPack-4d3683aca513e07385a0859f950840baf11adf9db3a5a71d1fe8deb30836420c.lua` |
| TimeFunctions | `TimeFunctions-b66f2d0baef31b751682223ad143c2e5a081485622a9f8ade27cfd5a4bac5f37.lua` |
| Adapters | `Adapters-76d4328d4a0986e038f1c3d995bab6447a4a91802802f760f4845d19e73f9ec7.lua` |
| VarTweener | `VarTweener-4ec5523601dbc9d96fb600aceb78b3bd723d66dcafc4fda5c48c0501415d90b9.lua` |
| Tween ease registry | `Eases-5c509ee9e1e08f10c9d7dfb14ba50a0d1e4a7794a2a778d556af20e0ef70450e.lua` |
| Camera ease registry | `Easings-6f78f8ea7eff0ea5c936f60113dbb3f265efd9b62af66b378d454c73ecc19823.lua` |
| Signal | `Signal-08ec45aa0ca6689fc4fd374d3cc9675ab1b688ff3471af7a17d606edd7c825a3.lua` |

## Immediate implementation contracts

| Need | Captured answer | Evidence |
| --- | --- | --- |
| HUDClass path | `Modules.Customization.HUD.BaseHUD`; source recovered completely, 541 lines | Client:99; `BaseHUD-beb44ae1635a528b65d720d875e02d4aaa24460bed20fff8b8d085e7c5ee94ff.lua` |
| Strum inheritance | Strum extends RGBSprite, which extends Sprite. Alpha offsets multiply, position offsets add. `offsets.set(property,key,value)` is a dot-call closure; `GetProperty` evaluates the composition. | Strum:10; RGBSprite:9 and its Sprite:Extend call; full sprite:725–928 |
| Incoming note alpha | Note defaults `alpha=1`, `multAlpha=1`, `shareAlpha=true`. Each active update assigns raw `strum.alpha * note.multAlpha` if sharing; `shareAlpha=false` bypasses it. Sprite offsets are applied later in rendering. Receptor alpha offsets alone do not carry into incoming notes. | Note:72–73,118; Client:7752–7756; sprite:812–848,1223–1230,1515–1517 |
| Native drain suppression timing | `loadSong` copies player settings at 9190, resets/initializes native health state, and sets allowHealthDrain=true for solo or MultiplayerDrain at 9234–9235. Suppress on the post-load health table before Start. A pre-load write can be overwritten. Native opponent drain follows `onOpponentNoteHit`. | Client:9190–9194,9234–9235,6588–6619; cleanup reset:8657 |
| Note construction hooks | Head and every sustain call a separate `scriptPack2` onNote pack. Registration is exactly ModFile, SongFile and DiffFile child `NoteGroup` at load time, with `flag=true` (no clone). No universal default note-type registry is established by these bodies. | Client:5448,5588,9428–9430; ScriptPack:111–137 |
| Hold floor | Native `rawData[3] // initial StepCrochet` controls eligibility and endpoint. Segmented mode creates indices 0..N inclusive, with a sustain at the head timestamp and an end object at head+N steps. Simple mode creates one body plus end, retaining N scoring timestamps at head+i*step for i=0..N-1. | Client:5497–5524,5574–5588 |
| Tween cancellation | Explicit VarTweener Cancel sets Cancelled and removes running ownership; it does not fire Completed. Normal completion fires Completed with no arguments. Property replacement removes keys from previous tween targets; when all targets are gone its next Update follows the completion path. | VarTweener:194–208,626–638,728–739 |

Both construction and hit packs were empty in a focused idle inventory (`Note-registration-inventory-ca9725dab1fe68cfd874bdc813d5cd9c183abfc04f78baf401fd159a89e2dd06.json`): createNote reaches the onNote pack, goodHit reaches the gameplay pack, and loadSong reaches both. `list_game_scripts(query="NoteGroup")` returned no entries. Neither observation proves that a song cannot register a NoteGroup after loading. No song was loaded for this assignment. NoteGroup bodies therefore remain unavailable. Native registration paths and dispatch implementation are recovered; inventing a default Custard/GF/custom-note handler would exceed the evidence.

ScriptPack add accepts a table directly, maps function keys into ordered callback arrays, and catches each callback using xpcall (ScriptPack:32–45,78–108,111–137). Callback exceptions reach onError and do not stop subsequent callbacks. remove identifies the original script/table key, removes its registered functions and only destroys owned clones (140–179). `onNote` uses scriptPack2, while hit/miss/update/beat hooks use scriptPack. Installing onNote into the gameplay pack after loadSong will not mutate already constructed notes. The loader's existing gameplay attachment discovers goodHit's pack; it is not a construction hook.

BaseHUD ShowHUD/HideHUD run their own TweenService tweens and icon VarTweener tweens and return no cancellation handle (359–493). Client's `cancelTweensOf` and `tweenProperty` accept roots camHUD, camGame, cameraInfo and healthStats only (3706–3768); they are not generic sprite or HUD-instance tween cancellation APIs. Use direct VarTweener ownership for sprite offsets where appropriate. Preserve existing offsets, including introOffset, missOffset and sustainTransparency, and remove only the adapter's own named factors.

## New findings

### PFN2-01: repeated native HUD hides overwrite the restoration baseline

Confirmed in recovered source, P1 adapter risk; new relative to the first 15 reports. BaseHUD `fadeClass` at 319–346 writes current text/image/stroke/background transparency into module-level cache `v3` whenever called with its save flag. `HideHUD` calls it with true on every hide, including already hidden or mid-fade elements (445–482). `ShowHUD` restores those cached values (379–410). Thus hide to transparency 1, finish, hide again, show restores 1. A hide during another fade saves an intermediate state. This is separate from MOD-10/11's different note/HUD target sets.

The same source unconditionally restores icon-sprite `alpha=1` (415–419), losing independently dimmed/hidden icon bases. In ShowHUD's generic descendant branch, line 410 indexes the folder's saved transparency for every descendant instead of each descendant's own saved transparency, although HideHUD stores them separately at 482. These are additional native baseline/identity hazards.

Fix direction: use an owned source-alpha factor that composes with independent visibility/dimming; preserve each element's baseline and identity once per ownership lifetime. Explicitly cover note objects with shareAlpha=false and future spawned objects. Do not use repeated native HideHUD/ShowHUD as snapshot/restore. Verification should include two hides, interrupted fade, initially hidden text/icon, and different parent/child transparency. No native HUD method was invoked here.

### PFN2-02: native step-to-time chooses a BPM segment using the wrong unit

Confirmed recovered-source algorithm defect, P1 conditional downstream impact. TimeFunctions `getTimeFromStep(p)` at 75–77 calls `getBPMFromTime(p)`, whose map selection at 56–60 compares `songTime` (milliseconds) against p (steps). It then applies a step-based formula to the wrongly chosen segment. This is distinct from NATIVE-01's incorrect `stepTime` anchors: correcting map anchors alone does not correct segment selection.

`getTimeFromBeat` and `getChartSongLength` delegate to this function (80–95); Client exposes getTimeFromStep at 7016 and `addSectionsFromChart` consumes chart length to append timed sections/camera events at 5881–5921. A correct map with stepCrochet=100 at step0/time0, then stepCrochet=150 at step16/time1600 should map step32 to 4000ms. Native lookup compares 32 to 1600 and selects the first segment, returning 3200ms. These are direct arithmetic consequences, not a played fixture. Fix direction: find the latest map entry by cumulative stepTime when converting steps to milliseconds; keep time-based lookup for the reverse conversion. No native function was invoked. Current imported-chart use of addSectionsFromChart was not established, so no shipped-song timing failure is asserted for this separate API defect.

### PFN2-03: sustain score budget includes an extra end-cap interval and depends on rendering mode

Confirmed recovered-source arithmetic, P2 conditional on the native PBOT scoring feature. Client creates sustain objects for indices 0 through v128 inclusive (5519), and sets *every* object's susEndTime to the following interval boundary, including the end cap (5520–5523,5575–5581). On head hit, maxScore sums each sustain object's susEndTime minus strumTime (6464–6475), with no isEnd exclusion. Native end handling later awards the unearned budget remainder minus missed-duration damage (6412–6430).

For N whole steps of size C and hold scoring S points/second, segmented construction budgets `(N+1)*C*S/1000`. Simple construction uses a body and an end object, both of length N*C, budgeting `2*N*C*S/1000`. A four-step, 100ms-step hold at S=250 budgets 125 points in segmented mode and 200 in simple mode, against a 100-point duration budget. Both end objects trigger at the quantized 400ms endpoint, so this is additional to NATIVE-02's floor loss. Rendering mode should not silently define the score budget.

Ratings:342–347 returns positive hold score only when PBOTScoring:IsEnabled(), whose source gates `feature_pbot1_scoring` and returns 250 points/second. The feature's current enabled state was not inspected or changed. Native default simpleSustains=true is at Client:239; no scoring delta was measured live. Source-score adapters should derive head/hold budgets from their reviewed source contract, exclude end-cap geometry from duration totals, and test both native sustain modes before relying on native maxScore. Do not change published/native scores or server remotes as part of local parity work.

### PFN2-04: resetting lane settings to neutral leaves stale sprite offsets

Confirmed source branch defect, P2 conditional on changing an existing line. Strumline `updateOffset` only writes strumGapOffset when its computed value is nonzero (299–310), laneHeight when nonzero (312–316), and sizeOffset when NoteScale differs from 1 (318–322). The neutral branches never remove a previously set value. `recalculateStrums` calls resetStrum, which rewrites base x/y/Scale then calls updateOffset (223–249,282–297), leaving the named offset active. Thus changing LaneHeight from 20 to 0 leaves the strum's laneHeight offset at 20; changing NoteScale from 0.5 to 1 retains the 0.5 sizeOffset. `updateAnchorOffsets` does clear the corresponding note offsets at neutral (341–375), allowing strums and notes to diverge.

Fix direction: an adapter that reuses existing native lines must remove its owned offsets explicitly or recreate/fully reset the line. An engine-level correction would write nil to each native offset on neutral values. A newly created line has no stale value, so this is not a claim that current startup layouts all fail. Verify nonzero-to-zero gap/height and nonunit-to-unit scale on one line, with spawned and unspawned notes.

## Resolved tween/easing unknowns and bounded risks

VarTweener uses Modules.Lib.Eases for string eases, not Modules.Other.Easings (VarTweener:10–11,49–70). Eases accepts case-insensitive Flixel cubeIn/cubeOut/cubeInOut and circIn/circOut/circInOut through its lowercased registry (Eases:569–609). It does not register cubicOut there; direct case-sensitive keys such as OutCubic are a separate fallback. An unrecognized string falls back to InLinear (VarTweener:60,70). Thus the first report's generic cubic alias uncertainty is now resolved for this native implementation; the first report counted zero current exported cubic-prefixed zoom triggers, so this remains a latent converter case rather than a new affected-song count. Modules.Other.Easings remains the separate camera-movement registry with Cubic/Circular/Exponential keys.

Explicit Cancel does not fire Completed, resolving that branch of NATIVE-06. Replacement is different: new tween Play removes overlapping properties from the former tween's Target and SubjectLerps (626–638); losing its last target causes the old Update to take the Completed path even before its nominal time expires (194–208). A completion observer therefore also needs event/target ownership checks. Completed sends no success/cancel enum argument. Client tweenProperty calls Play before connecting its optional completion callback (3762–3765), so zero-duration completion can occur before that optional observer attaches. The loader's existing token and camera identity guards remain necessary; this capture does not establish a new observed failure of them.

## Note and health details that must survive implementation

Note defaults are hitHealth=0.035, missHealth=0.07, scoreMult=1, ignoreNote=false, shouldBeHitted=true, hitCausesMiss=false, killOnHit=false (Note:86–126). The native constructor handles No Animation and Alt Animation directly and injects GF Sing from section metadata; a GF label alone does not choose a GF charSide in the captured constructor (Client:5422–5448). Preserve custom-type initialization as a separate problem from per-hit callbacks.

Native onPlayerNoteHit runs before score and health mutation; onPlayerNoteHitPost follows them (Client:6390,6535–6559). Hit-causes-miss is the conjunction `not shouldBeHitted and hitCausesMiss` (6392). Texture notes bypass the rating-dependent health factor (6539). Sustain gain uses factor 0.1 unless texture is nonnil; native ordinary gain is not suppressed by a raw CustardNote type string in these captured bodies. This establishes the default addition; it does not establish whether the original source intends ordinary gain plus its explicit 0.23, which the first health report leaves for source-order review.

Head-only handlers must test truthiness of sustainNote: native replaces the constructor's boolean with the parent-note table for actual sustain objects (5562). Both simple and segmented modes create an endpoint object, and simple bodies also carry sustainTimes. A floor-boundary adapter must preserve body/end eligibility and callback counts, not just set a head endpoint. There is no separately named holdfloor API in these captured modules; the concrete floor expression is Client:5497. No blanket length rounding or timestamp jitter is justified by this capture.

Native health cleanup replaces/reset state, including allowHealthDrain=false (Client:8657); loadSong enables it later. Source-scoped suppression should therefore retain table identity and ownership checks on restoration, and avoid restoring an old boolean into a newer song's stats. Current working loader lines 4422–4444 already implement an identity-checked override after native load and before Start (7446 onward), as observed during this research. Other workers are editing that file; these line references are a transient working-tree observation, not a worker-owned change or frozen source version.

## Capture coverage and limits

Complete bodies recovered: Note, Strum, Strumline, ScriptPack, TimeFunctions, Adapters, VarTweener, Easings, Eases, FlxEase, Signal, RGBSprite, BaseHUD, LaneBG, Ratings, PBOTScoring, Conductor, and full Client/Sprite. The first Sprite `decompile_script` response truncated at 50,000 characters despite max_chars=250000; it is retained as a partial capture. A separate `run_script` returned full decompile strings through the graph transport: Client 386,527 UTF-8 bytes, Sprite 54,525 bytes; capture.truncated=false. Both end in their expected module/script terminators. That establishes transport completeness, not semantic decompiler correctness. Text hashes include the decompiler banner and are not bytecode/source revision hashes.

The submitted capture scripts only called `decompile`, read existing upvalues/tables, and returned data. Bounded loops inspected loadSong's upvalues and the directly reachable parseChart/goodHit packs. No module was required or callback invoked. Frost availability was checked with verify=false: 52 checks were unverified, zero behavior probes were run. The tool's verification_complete=true flag does not override verification_requested=false.

No tests, source, builds, git state, deployments, configuration or credentials were changed. No playback or scoring verification is claimed. The report extends the earlier native unknowns with captured bodies and four distinct native defects/risks; previously known floor, step-anchor, duplicate-note, callback-health ordering and note-type coverage findings are not counted again.

## HUD skin and topology supplement for the alpha implementation

Follow-up request reviewed against `docs/fixes/2026-12-17-alpha-events.md:91–95`. This supplement retains the first capture index unchanged. Its [separate supplement index](../../../evidence/parity-wave2/pfn-v1028-20261217/hud-supplement-index-e6d35078fbb7ff9285a66a7f02134903a3568387746347c9596fe0d1b7f18d40.json) references that original index and hashes 14 additional evidence/source files. All observations remain place version 1028, idle `inSong=false`. No song, method, callback, module require, UI action or property write was performed.

The HUD is mounted while idle, but hidden at the GUI root. `globals.HUDApi.Obj` points to `Players.s_v4x.PlayerGui.Main.HUD`, a Frame parented directly under Main. `HUDApi.Data.Setup` and the other four function fields have environment `script` pointing to a detached ModuleScript named Default, with Parent=nil. Decompiling that existing script gives the same body/hash as stored `Modules.Customization.HUD.HUDs.RoFNF.Default`. There is no active Data.Update/PostSetup/GetModchart in its function inventory. HUDApi.Children and ExtraInstances, shared.iconSprites and native notes are empty at this boundary. These are idle-state facts, not an inventory of every object present during playback.

| Evidence | Retained filename |
| --- | --- |
| Exact existing HUDApi/Data fields and 82 dormant HUD module paths | `HUD-active-references-d9c0fa4440c7fa2a1c811b7aed84194224b4ee847f98988feba7d4355ec6272f.json` |
| Environment script identities, detached active Default body and stored Default/FunkyFriday bodies | `HUD-skin-bodies-25b1df20042fff4002cf7ecea0542fe83f76f5bb79836d7b7895a934f6c0b52a.json` |
| Active Default source | `HUDSkin-Default-9445e643efa92b82b45c01c85af069efb862c82a2b3707f583a0b9c7a767c11c.lua` |
| Stored FunkyFriday source, precautionary dormant capture | `HUDSkin-FunkyFriday-161891b8d4f0df9095427f5e42a53575232bc9d5affccd47de6042b0e9de4efd.lua` |
| Typed GUI topology: Main children, HUD/Game/Overlay/Underlay descendants, Default/FunkyFriday templates and CanvasGroup inventory | `HUD-topology-typed-cbac1c7e5080f478626be504179556840a7fe90ccd08a21029a39ccdea950ac4.json` |
| Selected render preferences, missing FF module/template search, selected rating style sources | `HUD-selected-style-9bdff8ceed855932fd5261339564b8033f7864b436befdc4e1725326f3f6bf85.json` |
| Native rating object factory | `RatingManager-2683898f9473599135bc2647db67ba94452467d3c723e9169fb44a7dc5a47f22.lua` |
| Current osu!mania rating style | `RatingStyle-osumania-b9c477125c12a21647bac8d676ae853b0114fe47a9cc6c058fba6778cc1f6b90.lua` |
| Fallback Afternight rating style | `RatingStyle-Afternight-cc8bc59967b371a8cf148908f0e2330373cc46559eea9a52671b125ff90446f0.lua` |
| Icon widget/Sprite implementation | `IconV2-994677c73b3eca7cd18f9eaa0ea26cbc198f012a847665fff9604ce4db8ed5d8.lua` |
| Accuracy animation ownership | `AccuracyBops-25d2a66ce4849c46d26e1fa8c781a618407339b69a9516c1bb2875d0a4ab08f6.lua` |

### Current GUI identities and rendering properties

These values are observed static properties. They do not demonstrate rendering after reparenting or CanvasGroup behavior. The typed topology receipt contains 206 runtime rows and 104 template rows; relevant descendants were fully covered: HUD 43, Game 3, Overlay 110, Underlay 19, Default template 43 and FunkyFriday template 59. Per-root inspection caps were 600 and did not truncate these sets. There are 27 CanvasGroups elsewhere under Main, all outside the current HUD/Game/Overlay/Underlay branches. They belong to settings, selection, simulated-window and other unrelated interfaces; none is an existing gameplay camera-alpha container.

| Runtime identity, relative to PlayerGui.Main | Class / parent | Relevant properties |
| --- | --- | --- |
| Main | ScreenGui / PlayerGui | Enabled=true, DisplayOrder=0, ZIndexBehavior=Sibling, IgnoreGuiInset=true |
| HUD | Frame / Main | ZIndex=2, Visible=false, ClipsDescendants=false, BackgroundTransparency=1, AnchorPoint=(0.5,0.5), Position scale=(0.5,0.5), Size scale≈(1.003663,1.003663) |
| Game | Frame / Main | ZIndex=1, Visible=false, ClipsDescendants=false, BackgroundTransparency=1, centered full-scale frame |
| Overlay | Frame / Main | ZIndex=3, Visible=true, ClipsDescendants=false, BackgroundTransparency=1, centered full-scale frame |
| Underlay | Frame / Main | ZIndex=0, Visible=true, ClipsDescendants=false, BackgroundTransparency=1, centered full-scale frame |
| Game.RatingsContainer | Frame / Game | ZIndex=0, Visible=true, ClipsDescendants=false, BackgroundTransparency=1, centered full-scale frame; no transient rating objects at idle |
| HUD.HPBar | Frame / HUD | ZIndex=45, Visible=false, ClipsDescendants=false, BackgroundTransparency=0 |
| HUD.HPBar.Player1 and Player2 | Frames / HPBar | ZIndex=2, ClipsDescendants=false, existing nonzero rotations and four-times-height sizes; no live icon Sprite objects in shared.iconSprites |
| HUD.Accuracy | TextLabel / HUD | ZIndex=50, Visible=true under hidden root, TextTransparency=0, ClipsDescendants=false |

Both stored Default and FunkyFriday template roots are unclipped, transparent Frames, ZIndex=2, centered full-scale size. HUD descendants have their own heterogeneous ZIndex/transparency/visibility values, fully retained in the receipt. GUI FullName values are human-readable identity paths, not duplicate-safe selectors: Main has duplicate Loading siblings. The named HUD/Game/Overlay/Underlay roots in this inspection are resolved from the native references or their existing direct children, not an inference from those duplicate names.

### Source ownership and parent-sensitive operations

The captured Default skin Setup changes existing child visibility and positions from settings, including independent HPBar/Accuracy/HitError/sidebar visibility (Default:6–32). Its SetTimeColor mutates existing gradient/color state (42–48). It does not provide a widget opacity composition layer. Current settings contain DefaultHUD="FF", ForceHUD=false, HUDOverNotes=true, RatingsOverNotes=false, UseWorldSpaceRatings=false, RatingsMethod="osu!mania", Downscroll=true. There is no descendant named FF under the HUD module/template subtree. Client:2769–2777 uses the exact preferred name after punctuation stripping, and BaseHUD:79–90 falls back to RoFNF.Default if module/frame lookup fails. This supports why Default is mounted; it does not authorize replacing the preference or establish a future song's selection.

Client switchHUD:2782–2892 detaches a child clone, clears the prior skin's modchart, destroys current icon Sprites, switches/replaces the HUD root, refreshes globals.HUDApi and globals.HUD, changes root ZIndex from HUDOverNotes, creates icons from HPBar.Player1/Player2, reparents its child clone to the new root, runs PostSwitch, installs the selected skin's GetModchart, then emits onHUDSwitch. BaseHUD:74–134 creates the replacement root under `self.Obj.Parent`, reparents owned Children, destroys the old root and resets ExtraInstances. A generic wrapper around the old HUD root must therefore account for replacement and cannot assume stable root identity.

Playback writes Game and HUD Position/Size/Rotation independently every update through cached property writers (Client:7938–8045); viewport scaling also reads the HUD root's constraint (2755–2764). Moving them into different-sized or clipped parents changes the inputs to those transforms. Captured FunkyFriday GetModchart reads native receptor absolute positions and its HUD parent's AbsolutePosition to place text, then clones a new OpponentAccuracy under that root (FunkyFriday:188–329). It is dormant here, but demonstrates why a universal wrapper needs a selected-skin scope or broader skin evidence.

RatingsContainer has independent topology. Client:9655 reparents it to Overlay or Game according to RatingsOverNotes. With UseWorldSpaceRatings, Client:9657–9677 reparents it again under a stage BillboardGui. RatingManager creates transient rating/combo/offset widgets, assigns/churns their ZIndex, initializes transparency and lets style handlers return a replacement label/container before parenting (RatingManager:219–287,300–366,381–455). Current osu!mania style uses native TweenService ImageTransparency fades and independent size/aspect animations; fallback Afternight also owns native transparency fades. These transient native effects are confirmed source writers, not merely hypothetical races. A widget-alpha multiplication pass that overwrites ImageTransparency cannot preserve them by keeping only an initial baseline.

AccuracyBops independently caches widget size and runs native size or rotation tweens (8–34). Icon rendering uses Sprite semantics and independent parent/offset geometry; the exact icon implementations are captured, but no populated icon topology was observable at idle. The active Default implementation and Client paths above are available; the other 81 dormant HUD skin bodies were not captured or audited, and imported run-specific extras/sprites were not created for research.

### Remaining alpha decision and inspector limits

There is no demonstrated existing postcomposition widget-alpha channel in this active skin or hierarchy. The new evidence resolves the missing active-skin/body/current-parent inventory. It does not prove that introducing CanvasGroups preserves clipping, transforms, sibling ordering, world-space ratings, replacement roots or all other skin callbacks. A scoped prototype would still require implementation and rendered checks under separate authorization. No claim that this evidence alone clears full camHUD alpha for deployment is made.

The first broad topology inspector attempted many properties on arbitrary classes and hit its 20-second deadline before returning topology (`HUD-GUI-topology-result-423566a13fc05b8c0581ceada0d325788037a9a0cf7a05cb91aecd5031d124b1.json`). The replacement inspected only class-appropriate known properties and completed with capture.truncated=false. Both receipts are retained. Read inspectors created no Instances, listeners, hooks, tasks that persist after completion, or native property mutations. No CanvasGroup behavior was tested. The follow-up writes only this report and its hash-stamped evidence supplement.
