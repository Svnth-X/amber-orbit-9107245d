# Original executable gameplay observation, wave 2

Date: 2026-12-17. Worker scope: this report and `evidence/original-gameplay-wave2/` only. Original native executables were launched with user authorization and operated through their own menus. No imported script was separately evaluated, injected or edited. PFN, Roblox and Studio received no input or mutation from this worker.

## Evidence method and identity

The desktop had no FNF original running initially. Installed Python libraries provided target-window capture and keyboard/mouse input. `observe.py` enumerates windows by the selected PID, requires exactly one visible window, focuses it, checks foreground ownership before input/capture, and writes PNGs plus UTC, elapsed command time, HWND, PID, window rectangle, input and SHA-256 in `observations.jsonl`. Captures contain the target window rectangle only. The window border is included. No audio loopback, internal health values, engine song clock or frame-rate trace was captured.

The first keyboard attempt omitted scan codes and did not move the title screen. Adding scan codes made keyboard navigation work. Yerman's main-menu choices required mouse clicks. Failed focus and missing `MapVirtualKeyEx` attempts changed no game source; the installed binding uses `MapVirtualKey`. These setup failures must not be counted as gameplay.

| Original | Exact executable and working directory | PID / HWND | Executable SHA-256 |
| --- | --- | --- | --- |
| Yerman | `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/yerman/YeahMan.exe`, working directory its parent | 27088 / 87362714 | `b255f0c8db5ae5486ac79427ea41710baced1206918306bb246879f0f56c5fb1` |
| Simpgirl | `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/simpgirl/SIMPGIRL STAHEN REDMIX V1/Stahen Engine.exe`, working directory its parent | 26392 / 21826966 | `c0f43bfb398a6a4d9eaecb417092610f7899e6731dce90124fdba2013b685b03` |

Both windows occupied screen rectangle `[1272,689,2568,1448]`, including borders, during recorded captures. Full current comparison hashes are in `source-hashes.json`. Runtime/converter hashes are observation-time identities of shared working files, not a claim that their concurrent edits were deployed or tested here. The original rule script hash remains `4aab373d9d66d2d3eb5726532aa9adeb597fb3fb25f6c23764c1f7d613e641d5`.

## Yerman: menu access, no song observation

Launched at local `2026-12-17T03:05:52-03:00`. `title-000.png` records the title screen. Enter with scan codes reached the main menu. Clicking Freeplay at window-relative `(350,435)` opened the album selector. Yuh and the adjacent Contrast/Paint entries visibly carried padlocks (`freeplay-click-000.png`, `album-next-000.png`). This is evidence for those visible entries only, not every album. Tab and clicking the tab control did not expose a playable target in the sampled state.

Back, Play and the residence hub were accessible with mouse clicks. The map showed locked destination markers (`play-menu-000.png`); the unlocked Yeah Residents area opened Fuego/Chroma/Naji doors (`residents-000.png`). No progression data was changed to unlock songs. No Verbalase, Bl3h, Morado, Nova or Yuh interval was obtained, so their existing source findings remain runtime unknowns. Yerman was closed with `CloseMainWindow` on its launched PID.

## Simpgirl: Bullshit, practice and built-in Botplay

The warning/title sequence and ordinary keyboard selection reached Freeplay. Two Down presses selected Bullshit. Ctrl opened the documented Gameplay Changers menu. Scroll type was Multiplicative and scroll speed 1x. Practice Mode and Botplay were independent visible checkboxes. Instakill on Miss was off.

### Run A: non-Botplay practice, no successful note-playing claim

Enabled Practice Mode and left Botplay off (`simpgirl-practice-enabled-000.png`). Started with `ESC,ENTER`. Captured 55 PNGs from `06:15:25.866763Z` to `06:16:30.222302Z` (`bullshit-run-a-000` through `054`). No directional note input was supplied. This was a real game run with misses, not a manually completed song.

By frame 010 (`06:15:37.548356Z`) the native game displayed a large red `wasted!` message, a depleted health bar, 21 misses and a fallen player actor. Later frames retain player receptors while the player actor is absent/fallen and incoming player-note visibility is no longer an ordinary live-player reference. Practice mode therefore did not prevent this game's authored death presentation. Frame 025 records 38 misses and its continued stage animation. This is a newly observed original-game caveat, not a verified PFN defect: PFN's ordinary death behavior and the mod's engine-specific `isSuckerDead` contract were not compared live.

Pause is Enter. The pause menu offers Resume, Restart Song, Toggle Practice Mode, Autopilot Mode and Exit to Menu (`simpgirl-pause-lower-000.png`). Exit to Menu returned to Bullshit selection. Health Loss Multiplier was reduced through the UI from 1x to 0.5x, then further left input left it at 0.5x (`simpgirl-healthloss-min-000.png`). Thus the attempted zero-loss workaround was unavailable in this menu. Ten Right presses then attempted to reset it. Recovery found `healthloss=1.5` in the persisted settings, so the automated retries must not be described as verified 1x health-loss runs. Final byte restoration is recorded below.

### Run B: automated stage interval

Enabled the game's own Botplay checkbox while Practice remained enabled (`simpgirl-botplay-enabled-000.png`). No script-generated hits, chart-driven key bot or engine patch was used. Started with `ESC,ENTER`. The first automated capture block contains 48 frames from `06:23:24.340093Z` through `06:24:19.106118Z`, including loading/countdown and gameplay. This establishes roughly a 55-second wall-clock interval, not an exact 55 seconds of song time.

The ordinary composition is visible in `bullshit-bot-a-010.png` and `040.png`: three performers, background, health bar, colored icons and score/miss text. Receptors are absent in this Botplay state. Frame 047 shows a radically different white scene with repeated, inverted/mirrored performer copies and strong motion trails. Health/score/icon HUD remains visible and misses remain zero. That is a real executable observation of the composite stage/shader presentation, not proof of each individual shader parameter or pixel identity.

The next block (`bullshit-bot-b-*`, `06:26:39Z` onward) had already returned to the song selector. The interval between these blocks was not captured. It cannot establish the ending choreography, exact natural-end time, later restoration or every-frame receptor state. A focused replay was subsequently captured under the same menu modifiers; its selected frames and cleanup follow below.

### Run C: focused replay through return to Freeplay

The existing `bullshit-bot-full-*` block contains 75 captures from `06:28:29.792654Z` to `06:31:10.391061Z`, spanning 160.598 seconds of wall time. Its first input was Enter from the Bullshit selector; subsequent frames record no further input. It followed Run B without a recorded modifier change. This supports inherited built-in Botplay and Practice, also consistent with the persisted `botplay=true`, `practice=true`, `songspeed=1`, `scrollspeed=1` settings found at closure. The saved health-loss multiplier was 1.5x. The chart comparison file is `bullshit.stx.json` and the save uses `bullshit-stx`; the screenshots do not independently establish the displayed difficulty label. No successful manual note-playing was recorded.

The table uses seconds since frame 000, which includes loading. These are sampled visual states, not event onset times, beat/section positions, engine song times or measured effect durations. Each sample links to the original PNG; its UTC and SHA-256 are in [observations.jsonl](../../../evidence/original-gameplay-wave2/observations.jsonl).

| Frame | Wall seconds | Visible state |
| --- | ---: | --- |
| [010](../../../evidence/original-gameplay-wave2/bullshit-bot-full-010.png) | 21.713 | Dark, desaturated stage with three actors and background; colored health icons and HUD remain; receptors absent. |
| [025](../../../evidence/original-gameplay-wave2/bullshit-bot-full-025.png) | 54.188 | Bright white stage with repeated actor copies and ghosted outlines; colored icons and score text survive. |
| [035](../../../evidence/original-gameplay-wave2/bullshit-bot-full-035.png) | 75.683 | Recognizable background and colored actors return under a blue tint; HUD has colored offset outlines. |
| [045](../../../evidence/original-gameplay-wave2/bullshit-bot-full-045.png) | 97.299 | Large black actor silhouettes repeat against white; icons and HUD remain colored. |
| [050](../../../evidence/original-gameplay-wave2/bullshit-bot-full-050.png) | 108.035 | Enlarged, rotated black silhouettes on white; HUD remains along the bottom. |
| [055](../../../evidence/original-gameplay-wave2/bullshit-bot-full-055.png) | 118.801 | Colored actors and speakers reappear in a rotated, repeated composition on gray; bottom HUD remains upright. |
| [060](../../../evidence/original-gameplay-wave2/bullshit-bot-full-060.png) | 129.535 | Stage is black with actors/background no longer visible; health bar, colored icons and score text remain. This does not identify which object or shader caused the black result. |
| [061](../../../evidence/original-gameplay-wave2/bullshit-bot-full-061.png) | 131.775 | Bullshit is selected in Freeplay again. |
| [074](../../../evidence/original-gameplay-wave2/bullshit-bot-full-074.png) | 160.598 | Freeplay remains visible. |

The game returned to Freeplay between sampled frames 060 and 061 without recorded keyboard or mouse input during that capture block. This supports an automatic return, while the exact song-end time and any intervening transition remain unmeasured. Run C improves late-stage coverage over Run B; it still cannot prove every-frame visibility, exact actor fade timing, audio synchronization, shader parameters or PFN parity.

## Comparison with PFN and existing static findings

| Finding | Evidence and implication | Classification |
| --- | --- | --- |
| Original Botplay intentionally produces a different note-visibility reference | Botplay checkbox and zero-miss stage captures show hidden receptors while HUD remains. The matched source rule at lines 507-542 gates receptor hiding on `cpuControlled`. | Runtime support for the prior source distinction. Do not port CPU hiding into ordinary PFN play. |
| Bullshit's mirror/white-background presentation is active in the supplied executable | `bullshit-bot-a-040.png` versus `047.png` shows ordinary composition changing to repeated inverted actors on bright white while HUD survives. RULE lines 235-302 and 458-460, plus prior worker 07 SIMP-01/02/03/04, describe tint/backdrop/bloom/mirror channels. | Reconfirmed active original effects; exact tint/zoom/mirror decomposition remains source-supported inference. |
| The observation-time converter explicitly omitted these stage effects | The earlier source inspection at `converters/codename_to_afn.py:2367` found `stage-silhouette-unported` listing sections 40/56/72/88, without the late 90/92/94 actor fades. The converter identity is recorded in `source-hashes.json`; concurrent parent-session changes may supersede it. | Existing omission at that source snapshot, now supported by native early and late presentation evidence. No fresh PFN playback was done. |
| Practice can continue through an engine-specific fallen/dead-player presentation | Run A frame 010 and 025 show `wasted!`, fallen/absent player, misses and continuing stage with player receptors. | New original-engine observation. Health arithmetic, exact death trigger and PFN parity unknown. |
| Yerman remains blocked for the intended comparison on this save | Named locked album and map screenshots, with residence hub reachable. | Concrete original-access blocker for this attempt. No claims about Verbalase restore, video rate/mute or Nova rooms from gameplay. |

Keep the finished 3D maps and existing avatar policy. The useful follow-up is semantic: separate stage tint/opacity, mirror/zoom, HUD, receptor visibility and engine-specific death state. Reintroducing a whole-note-camera fade would conflate them again. Source-only comparison is already detailed in [worker 07](../2026-12-17/07-frenemy-simpgirl.md); this report adds bounded runtime evidence rather than another independent defect count.

## Recovery, settings and evidence integrity

Recovery used the existing files and made no additional gameplay run. Yerman PID 27088 was already absent. Simpgirl PID 26392 still matched the recorded executable path and HWND 21826966. `CloseMainWindow` was accepted and the process exited at `06:41:36Z`; see [recovery-close.json](../../../evidence/original-gameplay-wave2/recovery-close.json). No other process was closed and no unrelated window was moved.

After exit, recovery preserved Simpgirl's current save as `simpgirl-after-close-before-restore.sol`, verified its expected SHA-256 immediately before writing, and restored the exact 133-byte `simpgirl-before-modifiers.sol` backup to `C:/Users/Administrator/AppData/Roaming/Stahen/Stahen Engine/ninjamuffin99/funkin.sol`. The restored SHA-256 is `ce97a59d6fd1eb30e17f22dc754ecc578a96c6478a45c9368e1adfa95843819a`. This baseline predates the modifier changes but was taken after launch/menu access, so it is not a claim of complete prelaunch filesystem restoration. Yerman's save was already byte-identical to `funkin-before-menu.sol` (`1e9ed91780359131d33bb2fc778c2fb20a5fdf40ab3f03414524095bda87145b`), requiring no write.

Simpgirl also flushed `flixel.sol` and `controls_v2.sol` on exit. Neither has a prelaunch byte backup or conclusive proof of prior absence; recovery retained these engine-written files instead of deleting unknown state. They were not manually edited. [recovery-settings.json](../../../evidence/original-gameplay-wave2/recovery-settings.json) records the restoration hashes and this limit.

All 253 PNGs match their individual recorded SHA-256 values in `observations.jsonl`. [evidence-index.json](../../../evidence/original-gameplay-wave2/evidence-index.json) lists final file sizes and hashes, including the report, helper, logs and settings evidence. It excludes itself to avoid a self-hash cycle. The selected sample links above are the smallest useful replay review set; the remaining frames remain available for closer inspection.

Scoped prose gate: PASS for R-02 (no em dashes), R-15/R-16 (specific labels and plain wording), and R-17/R-18/R-36/R-38 (counts, intervals and claims tied to the capture log, screenshots or identified source snapshot). Copy checklist PASS: uncertainty and control modes are explicit; no invented gameplay, performance or completion claims. UI, layout, accessibility, visual assets and code-comment blocks are outside this report edit.
