# Project handoff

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

**Project scope:** this is a local Roblox script for your own Project:
Afternight private server build, using only your own imported assets and
builds. It runs as an ordinary LocalScript in a place you open yourself; no
external executor or injection is needed. Use audio, images and builds you
have the rights to use. Studio projects in `build/` are kept for inspection
and rebuilding and must not be deleted.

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
