# Playtest log

## 2026-12-15 deployment

- Live place: Project: Afternight (`13042495892`), client version `1028`.
- Live loader `PFNCustomSongs/fnfmodtest_loader.luau`: `1.3.2`, 154325 bytes, contains `stageSceneInfo`; runtime `swapIcons` and Nocturnal custard handling are not implemented yet.
- Updated live pack metadata and local `build/rehearsal-packs`:
  - `YermanImport`: `manifest.json` 278765 bytes, `.pfn-codename-import.json` 32993 bytes.
  - `FrenemyImport`: `manifest.json` 211384 bytes, `.pfn-codename-import.json` 16817 bytes.
  - `MikuImport`: `manifest.json` 66749 bytes, `.pfn-codename-import.json` 1434 bytes.
- Rebuilt packs add converter `swapIcons` metadata only. Loader `1.3.1` ignores `swapIcons`; no runtime behavior change from that metadata.
- Other 11 pack manifests kept their existing installed bytes.

## Output baseline

- Pre-play console cursor: `next_since=747`.
- Mesmerized stopped mid-song at `songPlayer.timePosition=118.044s` (`inSong=false`, `loadedSong=false`, `paused=true`), 7.0s before `Camera Switch` / `Afternight Fade Underlay` at 125052.63 ms. `Conductor.SongPosition` had frozen earlier at 85.316s and loader stayed phase `playing`. No Lua error logged; console was flooded with repeated `rbxasset://dPR94nirDc/*.mp4` load failures and dropped old lines. Client still rendered at ~138 fps. Ran `m.stop()` (ok, reopened solo selector, 14 mods still installed). Loader `1.3.2` adds watcher cleanup for premature `inSong=false`/`loadedSong=false` engine exits and was redeployed with all 14 packs reinstalled (idle).
- Re-executed loader `1.3.1` and installed all 14 packs into the live session after a rejoin had cleared `__PFNCustomSongsLoader`. Screenshot confirms the `local` category with 14 pack categories visible.
- Fixed Da Pulse Fox rejection (`chart-source-too-large`, escaped source 206488 chars over the 190000 limit). Loader 1.3.1 uses UTF-8-safe chunked long-bracket literals; all 113 charts now encode under the limit (largest Da Pulse Fox at 185531 chars), verified round-trip in Luau CLI.
- Pre-play noise already present (not from playtest): animation load failure `rbxassetid://100531289776679`, missing PBR texture on `Workspace.culanches1.Head.SurfaceAppearance`, missing `rbxasset://dPR94nirDc/*.mp4` media loads, `[Combined]` stagger/auth messages, and an earlier `[string ""]:2: attempt to index nil with 'preflight'` script error.
- Collect warnings and errors after the play session with `read_output` from cursor `413`.

## Warnings and errors during play

- Mesmerized replay after loader `1.3.2` redeploy: user reports it worked. Console lines `747..758` contained only the pre-existing `rbxasset://dPR94nirDc/*.mp4` load failures; no loader/PFN errors. Loader ended idle, `lastReport.stage="stopped"`, 14 packs installed.
