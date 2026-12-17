# PFN 1.7.0

The installed loader and the Studio player both use version 1.7.0 with converter 1.9.0 packs. Open `build/parity-1.7.0/verified-studio/StageRehearsalCandidate.rbxlx` in Studio and press Play. The [release checklist](../../TODO.md) tracks remaining work.

## Verification

All **351 offline tests** and **4,689 Studio checks** passed. The [verification record](../../evidence/parity-1.7.0/verification.json) includes the file hashes, Studio results, sampling times and known limits. The build covers 14 packs, 97 songs, 113 charts, 87,606 note heads and 235 audio entries. All 725 original script entries remain inert. The authored place and all 93 room models match the reference hashes.

The Studio run loaded and stopped every chart, checked all 62 map transitions in both directions and sampled 12 endings and replays. The test moved the music clock between Nocturnal pickups and used lane inputs. It observed the bad ending with nine pickups and the good ending with ten. Only the selected image appeared in each run.

Studio checked 2,913 sheets across 30 clip instances plus 95 Game Guardians intro sheets. These counts include reused clips. At 145 seconds, the second fire loop appeared behind the Freefall scenery. At 119 seconds, the Mens interlude was in front of the scenery and the player arrows were hidden. The iPhone 7 simulator showed four aligned touch pads at least 44×216 pixels and nine playback buttons at least 70×44 pixels. Memory Card's warning fit the header.

The measured Studio session ranged from 3,159 MB before the full test to 6,153 MB at the Chromokopia sample and 4,171 MB after Stop. These samples include the whole session and caches. They cannot establish per-clip usage or peak memory. Over 89 samples during Shelixir, the largest observed difference between the song and clip clocks was 68 ms. Morado tracked its 0.9× rate at each sampled seek.

## Live installation

On 2026-12-17, the user installed loader 1.7.0 and all 14 converter 1.9.0 packs in Project: Afternight v1028 with Frost 3.8.0. All 26 preflight checks passed. The loader registered 97 songs and loaded 113 previews with zero failures. The session ended idle with no song played. Live rendering, native sustain callbacks, actor availability and full-song playback still need testing.

The deployment added 1,555 files and replaced 1,087, copying 862,962,614 bytes. Another 802 files already matched. The [verification record](../../evidence/parity-1.7.0/verification.json) includes the deployment and installation receipt hashes. All 3,444 candidate files matched on disk. The routing index and all 93 map models matched too.

The 14 installed folders contain 3,496 files because the update kept 52 older images. Nine packs use a sound-only first countdown beat (`steps.three = ""`). Their old `three.png` files have no countdown reference. Chromokopia now ends at `page_169.png`, leaving 43 older pages numbered 170 through 212. The converter omits these images from fresh builds.

## What to play

| Song | What changed |
| --- | --- |
| Nocturnal Protocol, Hard | Collect all ten pink bowls for the good ending. Each successful pickup adds 0.23 health on top of the usual gain, up to the health cap. The ending locks at 197.053 seconds. A seek starts a fresh run. |
| Mesmerized | Two note types change the approach of 185 heads. The nine holds keep their tails attached. Select **Still** to keep these notes on their regular paths. |
| Shatan and Shatanr | Drain, resets and random beat assignments use the current section and step. The number of updates affects the total loss. |
| Furdevil, Buck | While the domain is active, health above 0.2 at the start of an update blocks positive note healing for that update. |
| Verbalase | The visible lanes return from 30% to full opacity between 66.8 and 67.2 seconds. Opponent hiding is independent. |
| Yuh and 12am | Temporary zooms use a separate track. Yuh retains the default change after its earlier zoom. The 12am intro takes ten seconds each way. |
| Chromokopia and Mens Finale | The stage film sits behind foreground scenery. **Still** hides background motion. The Mens interlude fills the stage. |
| Game Guardians | The converted intro uses 189 frames at 896×504 and 30 fps. **X** skips to the song. |

The five [bright rooms](lighting.md) use softer colors on the cloned surfaces. The [recording check](recordings.md) explains why Memory Card ends before its last 180 notes. It remains playable and carries a short recording label. Chromokopia and Izzy Song each retain five later shared-stage images in the manifest outside the playback list.

## Conversion and playback details

- [Gameplay notes and source artwork](gimmicks.md)
- [Health update order](health.md)
- [Music timing, holds and stacked inputs](timing.md)
- [Lanes and visibility](lanes.md)
- [Camera movement, HUD and flashes](events.md)

The Mesmerized approach uses a normalized 60 Hz interpolation so seeks and frame rate changes keep heads on their receptors at the hit time. The original sustain expression is invalid. The player applies the head displacement to the tail. The rehearsal uses one judgment per hold and checks early releases. Singer assignments stay in the data where the game lacks the matching actor. Aire remains the only pack with imported character sprites.

## Video quality

The converter decoded all 24 original MP4s into 6,396 frames on 2,501 PNG sheets. Larger frames improve fine detail. Long clips use a lower frame rate to limit memory use. The converter fits the source aspect ratio within a 1024-pixel sheet limit and caps automatic choices at 216 sheets per clip.

| Clip | Earlier active picture | New active picture | Earlier sheets | New sheets | Estimated decoded RGBA |
| --- | --- | --- | ---: | ---: | --- |
| Game Guardians | 512×288 at 15 fps | 896×504 at 30 fps | 16 | 95 | 54 to 327 MiB |
| Chromokopia | 384×288 at 15 fps | 448×336 at 12 fps | 213 | 170 | 719 to 586 MiB |

Across 95 matching Game Guardians timestamps, luma PSNR improved from 32.53 to 38.89 dB at 1280×720. Higher values mean the decoded picture is closer to the original. All 189 frames matched the independent extraction of every second source frame. Decoded audio matched byte for byte for both clips. `build/quality-lab-170/` contains the local measurements and comparison script. The decoded RGBA figures estimate uncompressed sheet size before device caching or texture sharing.

## Rebuild

Run these commands from the project root with the original mod folders, the previous candidate and the Studio content folder available. The output directory must be new. The converter caches video sheets under the hashes of the converter recipe and original MP4, and verifies each sheet and audio file on reuse.

```powershell
$out = "build/parity-1.7.0-rebuild"
$studio = "C:\Program Files\Roblox\Versions\version-9b2d1d8c74404035\RobloxStudioBeta.exe"
python -B tools/build_candidate.py --output $out
python -B tools/refresh_rehearsal.py --candidate $out --output "$out/verified-studio" --studio $studio --include-checks
```

The second command verifies the build and test receipts and adds content-addressed PNG and OGG files to that Studio installation. It writes the playable copy and `StageRehearsalChecks.rbxlx`. The checks copy has the same player and chart data plus a callable copy of [the Studio test](../../tests/rehearsal_studio.luau). In the checks copy, start Play, wait for a track to load, then run the following in the client command bar.

```luau
print(require(game:GetService("ReplicatedStorage").PFNRehearsalChecks)())
```

The test selects charts, seeks to media and room changes, checks visible frames and ends each chart with Stop. The results count repeated pages when multiple playback cues use the same video. The sample points cover playback transitions. They do not measure a complete continuous performance of every song.

## Check and update pack files

After a build, compare the verified candidate with the folder containing the individual packs. This PowerShell example checks the installed 1.7.0 files without writing to the library. For a new build, set `$out` to its output directory.

```powershell
$out = "build/parity-1.7.0"
$library = "$env:LOCALAPPDATA\Frost\data\Workspace\PFNCustomSongs"
python -B tools/promote_packs.py --candidate $out --target $library
```

The [pack tool](../../tools/promote_packs.py) checks the build and test receipts, converter ownership records and references to charts, audio, countdowns and video sheets. It compares every candidate file by SHA-256. `added` counts missing files and `overwritten` counts files with different bytes. `liveOnlyRetained` lists extras separately when you add `--details`. A clean 1.7.0 comparison found 3,444 identical files, 52 retained files and zero bytes to copy.

For a pack update, append `--apply` to the comparison command. The tool saves a plan and the files it will replace under `build/pack-promotions/packs-*/`. It copies only new or changed files, checks the result against both inventories and saves `receipt.json`. If a copy fails, it attempts to restore its own changes from the backup. Repeating a completed update creates no new backup.

If you update the packs before the loader, as in the 1.7.0 deployment, use `--apply --packs-first`. This leaves the existing loader in place and records its hash in the pack receipt. Run the comparison again after the loader update to check both versions. A read-only comparison returns exit status 1 while pack changes or a loader mismatch remain.

By default, `--apply` stops before copying if the loader hash differs. Both update modes check the routing index when the library includes `StageMaps` or a loader. If the loader changes during the copy, the tool rolls back its pack writes and preserves the new loader. In a standalone pack library with neither file, `loaderMatches` and `stageMapsIndexMatch` are `null`.
