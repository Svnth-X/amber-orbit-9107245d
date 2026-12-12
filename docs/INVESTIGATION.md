# Afternight / Frost investigation, 2026-12-12

The target is **Project: Afternight**, confirmed by the user, place
`13042495892`, universe `4557322431`, observed place version `1028`.
The initial folder was empty. This investigation covers the attached client,
its replicated code and remotes, bounded probes on temporary data/objects,
and the separate AfternightCustomSongs reference repository.

No custom song was started. Server code was not independently acquired or
executed: branches found in replicated ModuleScripts establish only that
those branches are present in the client-visible artifact. Their deployment
and server behavior remain unknown.

## Evidence and coverage

Capture labels are local investigation identifiers, not REA evidence IDs.
`evidence/manifest.json` records source selectors, byte lengths, SHA-256
hashes, original tool output paths, and capture coverage. Decompiled files are
kept in the ignored `evidence/decompiled/` folder for local inspection. File
line numbers below refer to those exact captures; they are distinct from
runtime `debug.info(..., "l")` source line numbers.

| Label | Evidence | Coverage / limitation |
| --- | --- | --- |
| F01 | `list_clients`, `bridge_status`, `get_game_info` | One attached client; public server contained only the local player when observed |
| F02 | `get_capabilities(verify=true)` | 28 owned-resource checks verified, 0 failed, 24 unverified; totals manually transcribed from the successful tool response, outside the two hashed archive inputs |
| F03 | Complete decompiles via `run_script` | Main Client: 386,527 UTF-8 bytes, 11,382 split lines including final empty line; selected supporting modules, not every game script |
| F04 | `getsenv`, loadSong upvalue shape inspection, GC discovery | Read-only function/table discovery and idle state; no load/start/end handler called |
| F05 | Remote inventory and connection inspection | 159 client-visible remotes; canonical selectors disambiguate duplicate stage names |
| F06 | Passive remote spy | A short idle capture returned zero calls; stopped; manually transcribed from read/stop responses, outside the hashed archive inputs |
| F07 | Owned-data compatibility probes | Identity switch/restore, detached ModuleScript Source limit, three synthetic charts through existing ChartFixing |
| F08 | Local audio probe | Generated 0.1s silent PCM WAV, custom asset URI, Content, AudioPlayer readiness and length; no Play, no output Wire; temporary file/object removed |
| F09 | Section-duration probe | Existing ChartFixing called with two synthetic input tables; confirmed it removes `lengthInSteps` without setting `sectionBeats` |
| F10 | Saved preflight diagnostic | `evidence/preflight-result.json`: passed live with idle flags, empty pools and audio, nil stage remote; temporary deployment file deleted |
| F11 | Supplied Codename pack / engine source | Eight chart/meta/audio inventories and three selected ZIP source members; Afternight Codename fixer captured; no supplied code executed |
| R01 | Reference source at `8e90f9c` | Current `src/afn_rayfield.lua` v2.4.1 and player_core; historical play claims in its docs are not current Frost verification |

Frost's regular `decompile_script` path truncated the main script at about
60,000 characters despite a larger max_chars argument. The first script
index therefore covered only the beginning of the Client, not its gameplay
code. A full direct `decompile` through the graph result transport recovered
the complete 386,527-byte source. Negative results from that initial index
must not be used as evidence of absence. The complete source contains
`parseChart`, `loadSong`, `startSong`, and `endSong`.

## Frost health and capabilities

Observed executor: Frost `3.7.10`. Proxy version: `0.3.0`, transport
`workspace-graph`, active build `exec-20261212-173401`; the health query
reported initialized/running and no last error. The initial Roblox PID was
`6860`; PIDs and build paths are observations, never permanent config.

Owned-resource verification covered GC enumeration, connection discovery,
file write/read/list/existence/delete, upvalue access and restore, gethui,
and several other APIs. Actual game reads separately confirmed getsenv,
decompile, and debug.info. `getthreadidentity`/`setthreadidentity` were
present, and a bounded probe observed `8 -> 2 -> 8`. A function's presence
does not establish behavior beyond these probes.

The detached Source probe accepted 100,000 and 199,999 characters, rejected
200,000, 200,001, and 250,000, and destroyed its ModuleScript. The error says
the provided length is greater than or equal to the max of 200,000. Future
chart synthesis must measure the **escaped Luau Source**, not just JSON size,
and chunk below that limit. The reference's roughly 100KB chunks are a
starting point, subject to the escaped output size. This ASCII-only probe
does not distinguish byte and Unicode-character limits; count final escaped
UTF-8 bytes conservatively.

The local WAV probe returned a custom `rbxasset://...` URI, a `Content`
value, `IsReady=true`, `TimeLength=0.1`, and `scratchRemoved=true`.
This verifies local audio loading under Frost. It does not verify OGG,
audibility, simultaneous Inst/Voices playback, or sync over a full chart.

No Roblox Studio instance was connected. Official Studio skill/best-practice
queries require a studio_id, so that path was unavailable. This was a live
Frost investigation, with behavior grounded in the observed client and the
local Luau skill; no Studio place was edited.

## Runtime structure and locators

The gameplay entry point is `Players.LocalPlayer.PlayerScripts.Client`.
Its environment exposes `loadSong`, `parseChart`, `startSong`, `endSong`,
`abruptGameEnd`, `clearUp`, and `enterLoadingState` by name. Prefer getsenv
and shape checks, falling back to GC discovery if needed. Do not locate
functions by source line alone.

| Function | Runtime source line | Decompiled capture line |
| --- | --- | --- |
| loadSong | 8097 | Client.lua:9146 |
| parseChart | 5311 | Client.lua:5929 |
| startSong | 9447 | Client.lua:10579 |
| endSong | 9929 | Client.lua:11130 |
| abruptGameEnd | 6634 | Client.lua:7461 |

The reference searches for `loadSong` at runtime source line **8058**
(`src/afn_rayfield.lua:58,386`); this is stale for version 1028.

loadSong currently has 84 upvalues. Observed positions are useful evidence,
not stable interfaces:

- 1: loading flag, observed false.
- 3: module registry with `NetworkFunctions`, `ChartFixing`, `SongPlayer`, `songIds`.
- 5: state with `inSong`, `loadedSong`, `inSongSelect`.
- 6: gameplay globals with `parseChart`, `UnspawnedNotes`, `Notes`, `Strums`, `Strumlines`, `songPlayer`.
- 17: options including `skipCountdown`, `useModcharts`, `useGimmicks`.
- 55: songPlayer instance table.

Observed state: `inSong=false`, `loadedSong=false`, `inSongSelect=false`;
all four note/strum pools empty; `NetworkFunctions.stageRemote=nil`;
songPlayer paused, no paths or audio objects, timeLength -1. The loaded song
registry contained 392 mod entries. No registry entries were changed.

Workspace attributes report game version `1.9.2` / `Cutie Beam`, while
`EngineVersion.lua:40` returns `1.9.1`. Preserve both facts instead of
assuming they are the same version field.

## Chart shape and note routing

`loadSong` JSON-decodes `require(state.Chart)`, swaps the chart ModuleScript
for a Folder, and calls `ChartFixing.fixChart` (Client.lua:9146-9180).
The runtime package requires Chart, Song, and Mod instances; metadata comes
from `songIds[Mod.Name].Songs[Song.Name .. "-" .. Difficulty]`, falling back
to the song name alone (Client.lua:9340-9376).

`parseChart` reads `chart.song`, initializes Conductor, maps BPM changes,
creates strumlines, and reads top-level `sliderVelocities` when SVChanges is
enabled (Client.lua:5929-6003). Rows use milliseconds:
`[strumTimeMs, lane, sustainMs, optionalNoteType, ...]`.

For two symmetric 4K sides, createNote applies this mapping
(Client.lua:5342-5385):

| mustHitSection | Input lane | Side | Column |
| --- | --- | --- | --- |
| false | 0-3 | Opponent L | lane |
| false | 4-7 | Player R | lane - 4 |
| true | 0-3 | Player R | lane |
| true | 4-7 | Opponent L | lane - 4 |

The engine applies lane modulo totalKeys before routing, so an importer must
range-check invalid lanes rather than allowing silent wrapping. Negative
lanes take a separate event path (Client.lua:5681-5688). More than two chart
players has different routing; keep the initial implementation at 4K/two
sides and report unsupported layouts explicitly.

The reference's `readChart` only retains lanes in the player range
(`src/afn_rayfield.lua:665-691`). Raw FNF sections cannot use that validation
unchanged: it would discard legitimate player and opponent rows.

Sustain construction floors `sustainMs / StepCrochet` at parse time and
only creates a sustain when that count is positive
(Client.lua:5497-5524). At 120 BPM the base step is 125ms: a 60ms hold
becomes a tap, while 312.5ms ends at 250ms. With simpleSustains enabled,
the engine makes body/tail objects and a separate scoring-time array;
one scoring segment does not imply one visible object. These are recovered
source expectations, pending gameplay proof. Duplicate/near-stacked notes can be removed by
engine deduplication (Client.lua:5691-5718,5796 onward). Preserve the source
lengths and report normalization choices; do not automatically apply the
osu converter's short-hold extension to FNF without a tested format rule.

## Format fixers and a duration hazard

The current ChartFixing module includes ModernPsych, BaseGame, Codename,
ModernCF, HoloFunk, ModernDNB, NightmareVisionV2, EventRenamer, CameraFixing,
and OffsetFixing. Only the focused modules in the manifest were decompiled;
the mere presence of a fixer does not prove every mod using that engine is
supported.

Three synthetic tables were passed to the **already-loaded** ChartFixing
function, without loading a chart into gameplay:

- A wrapped legacy section chart retained its rows and produced camera
  targets at 0ms and 2000ms.
- A flat `format="psych_v1"` chart had lanes swapped and a 500ms sustain
  shortened to 312.5ms at 120 BPM (ModernPsych.lua:18-28). This format
  marker is not interchangeable with legacy wrapped Psych charts.
- A synthetic modern BaseGame chart selected difficulty `normal`, retained
  its two note rows, read meta.timeChanges, and emitted a `BPM Change`
  vanilla event at 2000ms. This is a narrow shape probe, not proof against
  an actual modern FNF pack. Its source guard is `generatedBy` and `version`
  (BaseGame.lua:35), with metadata handling from line 78 and difficulty note
  selection at line 127.

**Confirmed hazard:** CameraFixing computes a section's duration from
`lengthInSteps`, then deletes `lengthInSteps` without writing `sectionBeats`
(CameraFixing.lua:19-24). Conductor's later fallback uses `sectionBeats` or
`lengthInSteps/4`, defaulting to four beats (Conductor.lua:185-192).
The 8-step synthetic section lost its duration field while camera timing
correctly switched at 1000ms. Supplying `sectionBeats=2` preserved the
duration. Inference: legacy charts with non-default section lengths can
produce mismatched BPM timing after this fixer unless normalized first.

The 312.5ms Psych probe result above is fixer output; the engine's later
sustain quantization can reduce it again. Test both stages separately.

OffsetFixing subtracts `offset` from note times, leaving that field in the
table (OffsetFixing.lua:5-16). Normalize offsets once and avoid double
application. The recovered parseChart expression is
`tonumber(song.afnOffset) or 0 + downscrolls.AudioOffset / 1000 * v18`
(Client.lua:5937). Under Luau precedence a numeric afnOffset, including
zero, bypasses the player AudioOffset expression. Do not insert a default
afnOffset=0 casually; verify absent/zero/nonzero cases at runtime before
choosing the converter's offset policy.

Plan: preserve legacy FNF sections and their mustHitSection/animation data,
normalize sectionBeats, and use explicit adapters for flat Psych and modern
BaseGame formats. Produce a marker-free engine wrapper after conversion so
fixer-specific transforms are not accidentally applied twice. BPM handling
must be fixture-tested; do not emit an empty top-level bpmChanges array when
intending to use section BPM fallback (Conductor.lua:117).

## Audio path

`SongPlayer.lua:273-393` builds `SoundNames` from `Instrumental` and `Voices`
when not explicitly supplied. A direct `Content` value is accepted at line
322; a table-form Id is treated as a Roblox asset ID and should not wrap a
local asset URI. AudioPlayer objects and Wires are created per track.

Use Content values for both local Inst and Voices. Separate BF/Dad stems
could use explicit SoundNames because parsing iterates arbitrary names, but
mixing, note-linked muting, and end timing are unverified. The main track
controls the path length (SongPlayer.lua:402 onward). Use explicit manifests
to avoid guessing which of several `Inst.ogg` files belongs to a difficulty.

The reference only wires Instrumental
(`src/afn_rayfield.lua:2151-2175`). Its stem-based automatch and loader need
dual-track support. Actual OGG loading and Inst/Voices alignment need a real
source pack and a full playtest.

## Remotes and client handlers

F05 enumerated 159 remotes: 126 RemoteEvents, 31 RemoteFunctions, and 2
UnreliableRemoteEvents. Of these, 58 are under ReplicatedStorage.Events and
89 under Workspace.Stages. See `evidence/remote-inventory.csv` for the
complete observed list, not a list of remotes the importer should call.

| Remote / local dispatcher | Observed role | Evidence |
| --- | --- | --- |
| Events.EngineControl | Outgoing action tag + args; incoming dispatcher | NetworkFunctions.lua:68-74,43-45 |
| Events.InputControl | Incoming tagged dispatcher | NetworkFunctions.lua:46-48 |
| Events.DataControl | readyServer outgoing tags; incoming dispatcher | NetworkFunctions.lua:56-62,49-51 |
| Workspace.Stages.Speaker[n].Hits | stageRemote for gameplay hits/status | Client.lua:9199; NetworkFunctions.lua:76-108 |
| Events.Assets.GetMods | Native song/mod catalog request | Client.lua:429 |
| Events.Engine.RequestEvent | Missing replicated assets | AssetReplicator.lua:194-225 |
| Events.Overheads.GetPreviewOverheadData | Loading UI data per non-bot side | Loading.lua:119-142 |
| PlayerGui.Main.Character | Character replication send path | Character.lua:949-953; Client character creation |
| Events.CharacterReplication | UpdPreferences / Sync | CharacterReplicator.lua:433-468 |
| Events.SetData / SetStatData | Data/stat surfaces; not needed for local import | Inventory; DataManager.lua:476-480 |

EngineControl/InputControl/DataControl each has a NetworkFunctions
OnClientEvent consumer. It looks up `remoteListen[tag]` and calls that local
function. Relevant handler names observed in the live table include
`LoadSong`, `Start`, `EndSong`, `Clear`, `SetSongSelector`, `ReplicateInput`,
`ReplicateMiss`, and `UpdateStats` (F04). Calling a handler locally is a
different operation from firing the remote and still may run engine code
with network side effects.

Native selection calls EngineControl `Play` and `PickSong`
(Client.lua:409-423). Stage calls include `NoteHitBatch`, `NoteMissBatch`,
`UpdateSustainScoringBatch`, `SongLoaded`, `SongStarted`, and `SongSkip`.
NetworkFunctions's stage send helpers return early when stageRemote is nil.

The intended loader should use the game's local loading path with no stage
and restore everything it changes. Its own code should not send catalog,
score, persistence, or gameplay remotes. **This is not a network-silence
claim:** source confirms character preference changes can send
UpdPreferences/Sync, asset misses can request assets, loading UI can invoke
the overhead remote, and reset/death paths send EngineControl tags.
These require measurement during a future custom playback.

F06's idle spy returned zero calls. No recorded remote was replayed or
blocked. Spy stop reported recording=false, but later connection inspection
still showed an additional `[string ""]:157` callback. Its timing is
consistent with Frost's spy instrumentation; it was not disconnected
manually because its ownership was not independently established. Do not
count it as game-owned or claim the original connection count was restored.

## Loading, end, and cleanup implications

The reference's useful sequence is preflight -> synthesize chart package ->
temporary local registry entry -> identity-2 loadSong -> local Start handler
-> local end/results -> teardown. It also handles the engine's inability to
require executor-created ModuleScripts with a narrow require substitution.
This sequence is a design reference, not a current runtime pass.

Current loadSong sets stageRemote from the passed stage and clones settings
(Client.lua:9190-9204). `Start(0)` is a local handler that shows the playfield,
leaves loading, waits, sets loadedSong, and begins countdown
(Client.lua:11097-11128). `EndSong` merely invokes the modchart callback;
`Clear` calls endSong, which creates results and runs clearUp
(Client.lua:11130-11161). A local song completion mechanism therefore needs
an explicit tested result/cleanup path.

clearUp restores controls, clears notes/strumlines and connections, and can
schedule songPlayer:unload one second later (Client.lua:8166-8301).
Immediate replay can race that delayed unload; a future player must verify
cleanup completion before admitting the next run.

The current user setting `MedalAutoclip=true` matters: endSong may trigger
an external recording clip (Client.lua:11133-11146). A custom player should
handle that in its temporary gameplay settings and restore the prior value.
Current `FakeOpponentInput=true`, `DieOnHealthLoss=false`, and
`AutomaticBotplay=false` were read, not changed. Opponent auto-hit and manual
player judgement still require real gameplay verification.

## Checklist and open questions

| Question | Status |
| --- | --- |
| Frost attached/healthy and correct target? | Answered by live calls and user confirmation |
| Basic file/introspection/local audio capability? | Answered for bounded probes; OGG/multi-track playback remains open |
| Current client functions, state, chart shape, routing? | Mapped from complete source and live introspection |
| Remote catalog and dispatcher consumers? | Mapped client-side; server validation and gameplay argument captures remain unknown |
| Can reference be reused unchanged? | No: stale locator, note-side filter, audio selection, and lifecycle assumptions need adaptation |
| Custom FNF gameplay works on Frost? | Unresolved; no gameplay attempt in this investigation |
| Actual mod events, note types, Lua/Haxe scripts, stages, sprites? | Supplied Codename pack inspected structurally below; gameplay/scripts/assets remain unsupported until adapters and tests exist |
| Runtime cleanup, results, manual hits, vocals sync, replay? | Unresolved; implementation and live ladder required |

## Supplied Codename test pack

During the investigation two new user input paths appeared in the workspace:
`FNFModTest (Uses Codename Engine)/` and `CodenameEngine-main.zip` (385,159,821
bytes). They were preserved and excluded from Git. The pack contains eight
normal-difficulty charts: backrooms, ena, firebrand, funk101, memory card,
oh brother, paco, and snowed in. `evidence/supplied-pack-summary.csv` records
note counts, BPM, event names, audio filenames, and chart hashes.

All eight charts use `codenameChart=true` with `strumLines`, millisecond
`time`, lane `id`, sustain `sLen`, and numeric `type`; initial BPM is in the
sibling meta.json, absent from the chart root. The current inspected notes
all have type 0, the noteTypes arrays are empty, and each third/extra
strumline is empty. The first two strumlines carry opponent and player notes.
The provided engine source confirms time/sLen are milliseconds and
strumline types 0/1/2 are opponent/player/additional
(`ChartData.hx:61-65,81-93`, read from the ZIP). Chart.hx:226-234 explicitly
merges the separate metadata. Three focused source members were retained
locally; no engine code was executed or archive extracted wholesale.

Afternight's Codename fixer was then captured (Codename.lua). It reads
data.meta.bpm when present (line 32), maps type-0 notes to the opponent and
type-1 notes to player lanes (lines 39-65), and handles Camera Movement
events separately (lines 94-102). Passing these raw chart JSONs without
their metadata would default to 100 BPM (line 28). Its recovered
section-duration calculation has a suspicious extra factor of 1000
(line 81); do not use that as the importer's timing calculation.

Five songs use `Inst.ogg` + `Voices.ogg`. backrooms, funk101, and oh brother
instead have two voice stems named for BF and opponent. The pack also has
28 `.hx` and 3 `.hxs` files. firebrand uses HScript Call, Play Animation,
Camera Modulo Change, and BPM Change events; oh brother has BPM and Scroll
Speed Change; snowed in has Camera Modulo Change. These require explicit
support or an unsupported-feature report. Scripts were inventoried, not run.

The recommended first real fixture is **paco**: BPM 150 in meta.json,
320 opponent rows, 225 player rows, Inst plus one Voices track, only Camera
Movement events. Its source contains stacked/near-stacked rows, so report
deduplication rather than treating runtime row-count differences as a loader
failure. It has not been converted or played.

The next useful implementation is now a focused **Codename adapter for this
pack**, with a synthetic side-routing fixture, explicit metadata merge,
Inst/Voices manifest, and unsupported-feature report. Retain legacy/Psych
sections as the next adapter with sectionBeats normalization. Build and test
the loader afterward against the observed engine shapes.
