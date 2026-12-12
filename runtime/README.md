# Local Codename pack loader for Afternight (Frost)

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
5. A polling scheduler (50 ms) dispatches `pfnEvents` and the health hook
   (below); a watcher ends the song at the audio clock via `endSong(true)`.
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

## Event ports and health hook

- **BPM Change**: native (converter already emits top-level `bpmChanges`);
  the runtime does not re-dispatch it.
- **Camera Movement**: `globals.doCamEvent({Target=..., Position=Vector2.zero})`
  plus `globals.setTarget(target)` when present. The pack's one-second custom
  camera tween is not reproduced; Afternight receives the target directly.
- **Camera Modulo Change** → `"Codename Camera Bop"`, **Play Animation** →
  `"Codename Play Animation"`, **Scroll Speed Change** →
  `"Codename Scroll Speed Change"`, via `globals.triggerEvent` /
  `EventManager.callEvent`, each dispatched under `pcall` and counted. (The
  Afternight scroll handler reads params\[2..5\] as speed/steps/ease/dir and
  treats the speed as absolute; the Codename params\[1\] flag is not ported.)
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

- No stages, full character rigs, dialogue, shaders, cutscenes, pause menus,
  or pack scripts (Haxe/HScript/Lua are never executed). Song head icons and
  the countdown-GF presentation are imported (countdown steps are static
  first-frame crops with the pack's 3/2/1/Go sounds, not the animated
  sprite), but in-world bot/player bodies remain Afternight's default rigs.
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
- Coach/GF strumline (Codename target 2) notes are not in the converted
  charts; camera target 2 is passed through to `doCamEvent` as-is.
