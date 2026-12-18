# PFN Custom FNF Songs

A local player for imported Friday Night Funkin' songs, custom 3D stage maps
and song effects. It has two parts that run differently.

- **Live game:** [`runtime/fnfmodtest_loader.luau`](runtime/README.md) runs
  through Frost, a third-party executor, inside the live **Project:
  Afternight** client (place `13042495892`). It reads packs from the Frost
  workspace with `readfile` and `getcustomasset`, hooks the game's client
  code, and blocks outgoing remote calls while an imported song runs. That
  block is not a guarantee of network silence.
- **Studio:** [`runtime/StageRehearsal.client.luau`](runtime/StageRehearsal.client.luau)
  runs the rehearsal in a separate Studio place.

Use only audio, images and builds you have the rights to use.

The [offline converter](converters/codename_to_afn.py) imports Codename and
Psych Engine charts. See [camera and event delivery](runtime/README.md#camera-and-event-delivery)
for the timing rules, supported effects, and example turns.

The [latest verified installation](evidence/parity-1.7.0/verification.json)
uses **loader 1.7.0 and converter 1.9.0 packs**. All 26 preflight checks
passed. The loader listed 97 songs across 14 categories with zero preview
failures. The session ended idle before anyone played a song. The
[release checklist](TODO.md) tracks the remaining live playback checks.

[Version 1.7.0](docs/1.7/README.md) adds collectible Custards, Mesmerized
note movement, timed health changes and higher-resolution cutscenes.
Use the [pack comparison](docs/1.7/README.md#check-and-update-pack-files)
to check for missing or changed files. It lists retained files separately.

The [earlier Frost test](evidence/parity-wave2/frost-playtest.json) started
five songs with loader 1.6.1. Four short runs used older packs. Yuh used
the candidate chart, but its temporary copy lacked the intro video and
the observer missed the arrow reveal. The session restored loader 1.6.0.
See the [1.6.1 rehearsal results](evidence/parity-wave2/studio-playtest.json)
for the previous candidate.

See the [song-by-song results and remaining work](docs/PARITY_WAVE2.md),
[source research](docs/PARITY_RESEARCH.md), [earlier chart inventory](docs/FIDELITY_AUDIT.md)
and [deployment history](HANDOFF.md).

## Stage rehearsal in Roblox Studio

Open `build/parity-1.7.0/verified-studio/StageRehearsalCandidate.rbxlx`
to test the current candidate. `build/StageRehearsalFull.rbxlx` remains
the preserved authored snapshot. The refreshed copy covers 14 packs, 97 songs,
113 charts, 93 maps and 62 mid-song map changes. Press **M** to jump to the next pack, **Q** or **E**
for the previous or next chart, **Z** or **X** to seek ten seconds, **P** to
pause or replay, **R** to reduce motion. Play the lanes with **D F J K** or
the arrow keys. Seeking starts a fresh scoring run at the chosen time.

The older standalone `build/PFNStagePlayer.luau` embeds the maps,
charts, cameras and effects. It builds its own models when
the script starts. It reads audio and cue images from the local Studio
install's `content` folder. `build/PFNStagePlayer.rbxmx` holds the same
script with the data as child folders for places that prefer instances.
The Studio projects in `build/` are kept for inspection and rebuilding.
Set `StartChart` (a StringValue value in the rbxmx, or edit the `startChart`
value in the standalone script) to `gameoverse/game-guardians/normal`, or
leave it empty to start with Scream.

The map index at `build/StageMaps/index.json` lists the opening room and
timed changes for each difficulty. The music clock selects the room even
when you seek backwards. At the end of the recording, the preview closes
and the player stands on the permanent rehearsal deck. Only the preview
uses temporary rooms. The deck and spawn stay in Workspace.

To rebuild 1.7.0 in a fresh directory, follow the [candidate build instructions](docs/1.7/README.md#rebuild).
For the older standalone pack generator, use Python, Pillow, Mutagen and FFmpeg.

```powershell
$mods = "$HOME\Desktop\Referencesandmods\(Zipped) Mods\extracted"
python -B tools/stage_rehearsal.py $mods --convert
```

This writes importer-owned packs to `build/rehearsal-packs/` and records totals
and timing gaps in `build/stage-verification.json`. The finished maps and saved
Studio player have a richer contract than the legacy generator. The builder
refuses to overwrite those authored outputs or serialize them with lost
attributes/nesting. `tools/refresh_rehearsal.py` builds a new copy after
hash-checking the authored place, map library and candidate sources. It
requires the installed `RobloxStudioBeta.exe` to resolve local media. For
disposable legacy previews, use `--maps --map-output` with an empty scratch
directory.
Memory Card has 180 notes beyond the supplied audio. Pure uses a 3D field
because the source release lacks its five scenery images. Chromokopia
and Izzy Song have audio for every note. Each keeps five late image cues in
`scene.unreachableCues` for [source comparison](docs/1.7/recordings.md).

## One-shot packs

Converter 1.4 reads the extracted releases below. It selects the named mod
and keeps each chart's original difficulty, note times and audio files.

| Pack | Song | Music | Difficulties | Output folder |
| --- | --- | --- | --- | --- |
| Pibby Rescripted | Blueballed | Juno | Easy, Normal, Hard | `build/PibbyImport` |
| FNF x Gameoverse | Game Guardians | JabaNSL | Normal | `build/GameoverseImport` |
| Miku x Slenderfan | Stalker-a-Idol (Miku Mix) | Jaxxestapillado | Hard | `build/MikuImport` |
| Nocturnal Protocol (Fan Recreation) | Nocturnal Protocol | Sanco The Fox | Hard | `build/NocturnalImport` |
| Mesmerized | Mesmerized | Uncredited in the pack | Mesmerized | `build/MesmerizedImport` |

Run these commands from the project directory in PowerShell. Set `$mods` to
the folder containing the extracted releases.

```powershell
$mods = "$HOME\Desktop\Referencesandmods\(Zipped) Mods\extracted"
python -B converters/codename_to_afn.py convert "$mods\Pibby Rescript (PC)" --output build/PibbyImport --id pibby-rescripted
python -B converters/codename_to_afn.py convert "$mods\FNF x Gameoverse" --output build/GameoverseImport --id gameoverse
python -B converters/codename_to_afn.py convert "$mods\Miku x Slenderfan" --output build/MikuImport --id miku-slenderfan
python -B converters/codename_to_afn.py convert "$mods\nocturnal_protocol_fan_recreation_1_" --output build/NocturnalImport --id nocturnal-protocol
python -B converters/codename_to_afn.py convert "$mods\mesmerized" --output build/MesmerizedImport --id mesmerized
```

For a rebuild, append `--replace` to each conversion command. The converter
checks the previous export against its recorded file hashes before replacing it.
The report in each pack lists the source events and any approximations.

### What to check in the new charts

- Miku x Slenderfan uses the only recording in the release, `inst.ogg`.
  The chart requests a vocal track, but the pack supplies none. The converter
  recognizes this recording by hash. It skips the transparent 1 × 1 health
  icon. The first `Kaboom` at 71.273 s moves the lanes up 18 px and tilts
  the stage and HUD. Studio plays the original static frames.
- Nocturnal Protocol assigns all 81 sections to the player. Its camera swings
  from 10.105 to 49.895 s. A stage tilt approximates the character swing from
  136.421 to 156.632 s. Each Custard Note awards 0.23 extra health in Studio.
  Collect all ten in one run to see the good ending at 197.053 s.
- Mesmerized combines a vertical bounce with alternating HUD tilt at
  37.895–58.105 s and 107.368–125.053 s. The tilt doubles from 2° to 4° in
  the second chorus. The original `back.json` lacks a comma. The converter
  recognizes that file by hash and uses its 0.9 zoom. Version 1.7.0 applies
  two [movement patterns](docs/1.7/gimmicks.md) to 185 note heads.

## Preview camera turns and effects

With converted packs in `build/<pack>/`, run `python tools/preview_cameras.py`
with FFmpeg on your path. Open `build/camera-preview.html` next to those
pack folders. Choose a difficulty, select a cue or drag the waveform, then
press **Play**. Each color on the waveform identifies a camera subject.
The arrows show note movement against a fixed baseline. The readout gives
the vertical offset and tilt separately. The cue list groups motion samples
by peak and flags events and notes beyond the recording. The preview estimates
camera motion and follows the system's reduced-motion preference during play.

The preview plays Miku's muted intro video and closing image, and cycles
through Nocturnal's supplied images in a repeatable order. FFmpeg mixes
the split vocals for Nocturnal and Mesmerized into `build/preview-audio/`.
Mesmerized's mix includes its four count-in sounds at 106.105–107.053 s.
The exported chart uses flashes or zooms for the Nocturnal images. The
video, closing image and count-in sounds also play in the Studio rehearsal.

Run `python -B -m unittest discover -s tests` to check the importer.
See [test setup](tests/README.md) for dependencies and optional local integration fixtures.

## Original investigation, December 2026

The following findings and open questions describe the initial investigation.

| Item | Investigated result |
| --- | --- |
| Target | Place `13042495892`, universe `4557322431`, observed place version `1028` |
| Game version | Workspace reports `1.9.2`, update `Cutie Beam`; EngineVersion module reports After Engine `1.9.1` |
| Executor | Frost `3.7.10`, attached client and working MCP proxy |
| Engine access | Named client functions, module tables, state, and gameplay globals located without calling gameplay handlers |
| Charts | FNF sections, `mustHitSection`, both note sides, BPM changes, sustains, and event paths mapped |
| Local audio | Generated WAV loaded as `Content` in an `AudioPlayer`, `IsReady=true`, length `0.1s`; never played |
| Song audio | Engine supports `Instrumental` and `Voices`; combined playback still needs testing |
| Remotes | 159 client-visible remotes inventoried; networking dispatcher and gameplay call sites mapped |
| Remaining proof | Custom chart load, human input, vocals sync, song end, Stop, replay, and traffic during playback |

The [investigation](docs/INVESTIGATION.md), [original plan](docs/IMPLEMENTATION_PLAN.md)
and [initial handoff](HANDOFF.md) record that baseline.

The reference is `C:\Users\Administrator\Desktop\Referencesandmods\AfternightCustomSongs`
at commit `8e90f9c`, whose current player is v2.4.1. It remains a separate,
unchanged repository. Its osu!/mania player provides a useful loading and
cleanup design, but its player-only note filter and single-track audio
selection need changes for FNF.

Project files:

- `docs/INVESTIGATION.md`: live findings, source locations, remote map, and unknowns.
- `docs/IMPLEMENTATION_PLAN.md`: FNF conversion and runtime milestones.
- `evidence/manifest.json`: capture identities, source hashes, and coverage.
- `evidence/remote-inventory.csv`: canonical selectors for the observed remotes.
- `evidence/probe-results.json`: bounded format, local audio, identity, and source-size probe results.
- `evidence/runtime-state.json`: selected idle state and compatibility facts.
- `evidence/preflight-result.json`: live result from the saved diagnostic.
- `evidence/supplied-pack-summary.csv`: eight Codename test songs and their input shapes.
- `evidence/decompiled/` and `evidence/local/`: ignored local source/capture artifacts.
- `experiments/probes/preflight.luau`: a diagnostic that reads engine state and returns JSON-friendly facts.

The diagnostic passed live on place version 1028; StyLua also accepted its
formatting. The retained source hashes and JSON/CSV evidence were checked
before the initial commit. Raw captures can be archived again with
`python tools/archive_investigation.py <session-capture.json> <support-capture.json>`;
the original capture locations are recorded in the manifest.

The supplied `FNFModTest (Uses Codename Engine)/` directory and
`CodenameEngine-main.zip` are preserved locally and excluded from Git.
The **paco** chart has a single Voices track and simple camera events.
The converter reads its 150 BPM from the sibling metadata file.
