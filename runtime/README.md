# Local Codename and Psych pack loader for Afternight

Loader 1.3.2 adds custom stage maps, mid-song map swaps, cue placement and
opacity, a hidden floor under the solo spots, and softer room lighting. The
standalone Studio player is documented in the [stage rehearsal section](../README.md#stage-rehearsal-in-roblox-studio).

`fnfmodtest_loader.luau` adds the imported Codename pack as a **PFN Custom
Songs** category in Afternight's native song selector and plays the selected
chart locally through the game's own `loadSong`/`Start` path. It is a
review-gated source file: nothing is deployed by executing it in this repo.

## Expected layout (executor workspace, relative paths)

The loader uses executor-relative paths only — never a `Workspace/` prefix
inside game calls:

```text
PFNCustomSongs/
  fnfmodtest_loader.luau
  ImportedMod/
    manifest.json
    Charts/<song>.<difficulty>.json
    Audio/<song>/<stem>.ogg
```

(The pack under `build/ImportedMod/` is copied here by the parent session
before live use; game-side calls then use
`readfile("PFNCustomSongs/ImportedMod/manifest.json")` and
`getcustomasset("PFNCustomSongs/ImportedMod/" .. path)`.)

## Usage

Execute the loader file, then:

```lua
local loader = <returned module>          -- also getgenv().__PFNCustomSongsLoader
loader.preflight()                        -- read-only gates; check .lastReport
loader.install()                          -- default pack (PFNCustomSongs/ImportedMod)
loader.install({basePath="PFNCustomSongs/FrenemyImport", modName="FrenemySongs"})
loader.listSongs()                        -- all installed packs' songs/difficulties
loader.soloStage()                        -- read-only solo Speaker context check
loader.play("paco")                       -- only from a real solo Speaker spot/selector
loader.status()                           -- phase, guard/fireServer counters, mods, last report
loader.stop()                             -- end current local song and tear down
loader.uninstall("FrenemySongs")          -- remove one pack; uninstall() removes all
```

- Supported entry flow: walk to a solo Speaker yourself, choose BF (R) or Dad
  (L), and wait for Afternight's native solo selector. Picking a PFN song
  fires the selector's `picked`/`play` signals. The loader patches
  `NetworkFunctions.fireServer`: local `PickSong` is swallowed, local `Play`
  invokes the local player, and every other tag passes through unchanged
  while idle. On local Play it hides Afternight's selector through the local
  `SetSongSelector(false)` handler; it suppresses that handler's
  Favorites/Recents writes and blocks/counts all remote sends during the run.
- Multiple packs can be installed side by side (one selector category and
  registry entry each); Play routing dispatches by category mod name, and
  `uninstall(modName)` removes just that pack.
- Direct `play(songIdOrTitle, {difficulty=..., rate=...})` finds the
  installed pack containing the song (installing the default pack if none
  does) but still requires that same solo Speaker context; arbitrary-place
  plays from the lobby are rejected as `no-solo-stage`.
- Re-executing the file cleans up the previous instance (stop, category,
  registry, hooks) before the new one is used.

## What it does during a run

1. Installs a temporary `__namecall` guard blocking outgoing
   RemoteEvent/UnreliableRemoteEvent/RemoteFunction `FireServer`/`InvokeServer`
   calls (counted in `status().guard`). It stays on until teardown finishes,
   then the original hook is restored.
2. Temporarily sets `FakeOpponentInput=true`, `DisableOpponentStrums=false`
   (opponent receptors/notes stay visible like native solo),
   `MedalAutoclip=false`, `AutomaticBotplay=false`, and `SVChanges=true` on
   the live DataManager table so `loadSong`'s clone captures them; when the
   song has an imported head icon it also substitutes `OpponentIcon`/
   `OpponentIconPack` for the load clone only. All are restored immediately
   after `loadSong` returns. Player autoplay stays off.
3. Captures the nearest matching solo Speaker stage/spot (BF→R, Dad→L),
   pre-flips the loading state with empty sides (avoids the overhead
   `InvokeServer`), builds a temporary chart ModuleScript (chunked string
   literals, rejected at ≥190,000 source chars) plus Song/Mod folders under
   ReplicatedStorage, narrowly patches client `require` for that
   ModuleScript only, installs a temporary local `PFNCountdown` asset under
   `PlayerGui.__AssetContainer` (countdown-GF step images + 3/2/1/Go sounds
   when the manifest carries them), and loads with modcharts/gimmicks
   disabled **with that stage** so Afternight's Singleplayer/camera/bot path
   is used. `loadSong` sets `stageRemote` from the stage's `Hits` remote,
   but the active namecall guard blocks/counts sends such as SongLoaded/
   SongStarted.
4. Audio is local `Content` only: Inst/Voices, or split stems as
   `SoundNames={"Instrumental","VoicesBF","VoicesOpp"}`, `MainSound="Instrumental"`.
   The native category uses the pack title and local pack icon; song rows
   and the solo bot HUD icon use the song's imported head icon when present.
5. Charts from converter 1.2 use Afternight's song clock for camera turns
   and native effects. The 50 ms scheduler handles remaining `pfnEvents`
   and the health hook. A watcher ends the song at the audio clock via `endSong(true)`.
   After a short results grace it auto-cleans and reopens the solo selector
   (when still on the spot) so another song can be picked without restarting;
   `play()` also auto-cleans a previous finished run. Manual `stop()` does
   the same teardown/reopen.
6. Teardown restores settings, `stageRemote`, `env.require`, registry audio,
   and the temporary countdown assets, then destroys the temporary package,
   waits out `clearUp` and the ~1 s delayed audio unload, and only then
   removes the namecall guard before reopening the selector.

Locators are by name/shape only: `getsenv` names, upvalue tables classified by
keys (`NetworkFunctions`+`songIds`, `loadedSong`+`inSong`,
`parseChart`+`UnspawnedNotes`), `modules.SongSelect.mainSS`, and a
`getgc` DataManager found by its `GetData`/`SetData` shape. Preflight rejects
the wrong place, non-idle/non-empty pools, a playing song player, foreign
registry/category slots, and missing executor APIs.

## Solo board and bot avatars

During an imported Solo song, the selected Speaker shows the pack title,
song title and difficulty. For example, the board reads
`FNF x Gameoverse - Game Guardians (Normal)`. It uses the manifest title
even when the internal category has a shorter name. The opponent portrait
goes on the side opposite the player. The original title and portrait return
when the match ends, unless another match has already changed them.

Blank bots use the username, user ID or outfit ID in **Bot Settings**. An
explicit choice takes priority over a cached description. With an empty
choice or `0`, the bot can reuse its match outfit or the game's friend
selection. The opponent, emote character, song slots and Duo or Trio animation
partners have separate settings. A replacement animation rig gets its own
appearance check. The loader skips player characters, hidden characters and
rigs that opt out of avatar descriptions.

The match report records `soloBoard` and `avatars` by role. `waiting-for-rig`
means the bot model hasn't appeared yet. `unresolved` means the selected
name or ID could not be resolved. `fetch-failed` and `apply-failed` include
the Roblox error. `clothing-missing` means the avatar update returned but
the expected clothing or accessories were missing. The board can still show
the song if a bot fails to load.

Both one-shots started on Normal in Afternight with the earlier loader. In
those matches the board still showed Bopeebo and the opponent was blank.
Roblox Studio verified the new presentation with R6 and R15 rigs, both
player sides, a replacement rig, and all 32 exported difficulty labels.

Loader 1.1.1 was then run live in Afternight. Blueballed on Normal showed
`Pibby Rescripted - Blueballed (Normal)` on the selected Speaker, with the
opponent applied from the configured username and its board portrait set.
The match report recorded `soloBoard: shown` and an applied opponent avatar.

## Custom 3D stage maps (loader 1.2.0)

Converter 1.5 difficulties carry a `scene` (layered reference art plus timed
image/video cues), and `PFNCustomSongs/StageMaps/index.json` maps each
pack/song/difficulty to a model (`<Map>.rbxmx`, with `<Map>.png` when the
model has a backdrop decal). At play time the loader resolves the map,
instantiates it with `game:GetObjects(getcustomasset(...))`, clones it under
`workspace.PFNCustomSongsStage` (never `workspace.Stages`), pivots and scales
it (1.5x) to the selected Speaker's pivot with its floor seated under the
song rigs, and adds two overhead point lights. It hides the booth meshes
(`Internals.Speaker`/`Speaker_Outline`/`Bolts`, the same set
`MapService:HideSpeaker` toggles) and the hologram screen, and parks
`workspace.Map`/`workspace.Shop` exactly as `MapService:CreateStage` does.
Native `Spots`/`Cameras` are unchanged, so rig placement and camera control
stay Afternight's. Image cues play through the event overlay on the song
clock; pre-roll cues use wall-clock time until the song clock reaches zero.
Video cues cannot load through Frost custom assets in the live client
(verified with direct, preload, and write-custom-asset variants); they are
counted in the report instead of blocking the song.

The report records `stageScene` (`present`, `map`, `parts`, `bgChanges`,
`cuesTotal`, `cuesFailed`, `prerollMs`, `error`). A missing map, model, or
cue never blocks playback. Teardown (step `custom-stage`) restores booth and
hologram transparency (the hologram value is captured before `loadSong`),
reparents `Map`/`Shop`, and destroys the clone and its folder. On a natural
finish the watcher restores before calling `endSong`, so `clearUp` sees the
lobby again. If a run still leaves the local character falling far below the
stage, `stop()` teleports it back to a lobby spawn with zero velocity.

Verified live on 2026-12-15: Chickensandwich (generic room) and Scream
(Mustard) presented their maps with the lobby enclosed, and stop/restore
left the character standing, the hologram visible, and `Map`/`Shop` back in
Workspace.

## Camera and event delivery

Rebuild older charts to get these changes. Each difficulty's manifest
`stats.cameraCues` and `stats.nativeEffects` count scheduled cues. Runtime
event counters cover only `pfnEvents`. The full source list is in
`import-report.json` under `charts[].sourceEvents`. An exact match across a
chart and its sibling `events.json` plays once per pair. Repeated effects
within one file and different effects at the same time are preserved.

Psych difficulties use the chart's declared song name to find the matching
recording and external events. Five Frenemy Raffi charts under the base
song folders refer to a second folder. For example, `shh.raffi` uses the
128.83 s `shhr` recording and its credit at 22.59 s. The report identifies
each difficulty's `audioFolder` and `eventsFile`.

### Psych 1.x one-shots

Converter 1.3 reads both flat and nested song objects. `psych_v1` and
`psych_v1_convert` charts assign lanes 0 through 3 to BF throughout the song.
The converter swaps the two banks in opponent sections to keep the same singer
and direction in Afternight. It preserves the original timestamps, hold lengths,
note types and scroll speeds. `sourceLaneMode` records the input convention.

The [one-shot imports](../README.md#one-shot-packs) each have a separate
manifest. The loader reads one folder per category. Adding the files to disk
doesn't refresh an open selector.

| Category | Pack folder | Chart files |
| --- | --- | --- |
| Pibby Rescripted | `PFNCustomSongs/PibbyImport` | `blueballed.easy`, `blueballed.normal`, `blueballed.hard` |
| FNF x Gameoverse | `PFNCustomSongs/GameoverseImport` | `game-guardians.normal` |

Blueballed uses `camera_target` for holds and snaps. The `all` target holds
center. Release tokens such as `x` resume the current section. `camera tween`
and `Camera zoom with tween` use the tempo at the cue to convert seconds to
steps. Camera and HUD zoom pulses approximate the original shader.

Game Guardians uses its chart and `events.json`. The bars sit behind the notes.
The converter samples the HUD bounce eight times per beat and resets the
position and angle at the end of the sequence. Each offset is emitted on
both `camGame.y` (notes frame) and `camHUD.y` (HUD overlay), because
Afternight rotates both frames by `camHUD.angle` but translates them from
different properties. The source stage's individual
icon animations, videos and shaders depend on the original engine. Character
changes use the supplied health icons.

The existing loader applies its own 0.03 health drain per opponent note when
health exceeds 0.2. Game Guardians on Normal uses 0.01 in `health drain.lua`.
The supplied Blueballed scripts contain no equivalent drain. The converted
charts preserve note timing, but health can fall faster than in either mod.

### Event types

- **Camera turns** use `song.camEvents`. Target 0 is Dad, 1 is BF and 2 is the
  center of the stage. The chart sets an initial target at 0 ms. A second
  cue at the same time wins and an unchanged focus keeps its current pan.
  The game's camera movement and zoom settings still apply.
- **Psych** follows `mustHitSection` and prioritizes `gfSection` for center
  shots. Timing uses the actual section lengths and tempo changes, including
  empty sections. `Duet Cam` and `Cam Both` hold center, then return to the
  current section. `Camera Follow Pos` approximates a forced 2D position with
  center framing until both coordinates clear. The reviewed `Shh` and `Shhr`
  camera scripts select a fixed center shot via their file hashes.
- **Codename** resolves `Camera Movement` by strumline index, including
  reversed sides. Gumballs' reviewed camera script selects one-second linear
  pans measured in tempo-relative steps. Other charts can specify easing,
  duration and offsets directly. The converter only checks script hashes.
- **Native effects** use `song.events`. Psych zoom, shake, lighting, scroll
  speed and animation cues pass separate values. Frenemy's `Set Cam Zoom`
  uses the ratio to the source stage's `defaultZoom` where available.
  Codename camera bops, animation and scroll changes keep their parameter
  arrays. A zero-duration scroll change applies immediately. Animation
  playback depends on the active rig. BPM changes use `bpmChanges`.
- **Local effects** include song credits, icon swaps and overlays. `Image Flash`
  uses a white flash in place of the original image. `Philly Glow` uses the
  game's Blammed Lights effect. Full stage scripts and rigs are omitted.

### Visual checks at normal playback speed

| Song | Expected camera and effects |
| --- | --- |
| `paco` | Center at the start, Dad at 3.2 s, BF at 9.6 s, Dad at 16 s. |
| `shelixir` (Normal) | Dad at the start, BF at 3.2 s, Dad at 6.4 s. Lights at 37.6 s, one zoom pulse at 38.4 s. |
| `shungover` (Normal) | Center from 43.2 to 57.6 s with a shake at 44.8 s, then Dad. An eight-second zoom starts at 59.2 s. |
| `shh` and `shhr` | Center throughout. |
| `blueballed` (all difficulties) | Start centered, BF at 2 s, Dad at 8.324 s. Pan to BF at 13.179 s over 0.7 s. Hold center from 75.087 to 102.659 s. |
| `game-guardians` (Normal) | BF at 9.6 s, Dad at 10.286 s. Tempo drops to 140 BPM at 76.114 s and returns to 175 at 106.971 s. The first set of bars runs from 76.971 to 107.657 s. |

### Other local callbacks
- **HScript Call**: whitelist only — `beatSwitch("0".."4")` and
  `tankShoot("")` are counted no-ops (no Afternight stage port exists without
  imported stage assets). Input is never evaluated; anything else is counted
  unsupported.
- **Health**: timing-derived approximation of the pack-wide script — when
  song position crosses an opponent note head, drain 0.03 via the engine's
  direct health setter while health > 0.2, unless the opponent icon is `sans`.
  Sustain ticks are counted once at the head, not per tick, and polling can
  batch overdue hits after a hitch. The engine's own health drain (user
  `HealthDrain` setting) may additionally apply on opponent hits.

## Limitations (not imported, not proven)

- Full character rigs, dialogue, and shaders are not imported; see
  [Custom 3D stage maps](#custom-3d-stage-maps) for the stage and cue support
  that exists. Pack scripts (Haxe/HScript/Lua) are never executed. Song head icons and
  the countdown-GF presentation are imported (countdown steps are static
  first-frame crops with the pack's 3/2/1/Go sounds, not the animated
  sprite). Afternight supplies the animation rigs. The [Solo avatar update](#solo-board-and-bot-avatars)
  dresses blank bots using Roblox avatars.
  Firebrand's tank callbacks remain counted no-ops until stage support exists.
- Selector preview audio is local: install attaches each imported song's
  Inst/Voices (or split stems) as `Content` on the registry entry that
  Afternight's native preview reads by display title, so selecting a
  difficulty previews through the selector's separate local preview player.
  Play still goes through the loader's local interception; previewing does
  not send server `Play`/`LoadSong` calls.
- Live-proven on this client: paco selector preview + full natural-finish
  run with selector auto-reopen/replay, paco countdown step images changing
  on the overlay, funk101/Senpai gameplay from a real solo Dad spot (chart
  parse, Inst + split-voice playback advancing in sync, opponent notes
  visible, opponent-hit health drain, guard-blocked stage/character
  attempts, clean stop/teardown), and firebrand natural finish on the
  previous build. The other songs still need individual live checks
  (notably split-voice playback in backrooms/oh brother).
- "Local-only" means the loader issues no catalog/score/persistence/gameplay
  calls itself and blocks/counts remote attempts while a run is active; it is
  not a network-silence guarantee. Blocked `InvokeServer` calls return `nil`,
  which a caller may not expect — the counters in `status()` show what was
  blocked. `endSong(true)` may attempt engine side effects; the guard remains
  active through teardown for exactly that reason.
- The results screen after a natural finish is the engine's; the loader tears
  down its temporary package only after explicit `stop()`; keep the local
  remote guard active while the results screen is open. Results dismissal
  remains with Afternight.
- If no Normal-like difficulty type exists, install registers one
  (`addDifficulty`); uninstall removes the category/registry/hooks but an
  added difficulty type stays registered (no removal API).
- Extra nonempty strumlines are unsupported. Center shots use the shared
  stage camera even when a third character is absent.
