# PFN Custom FNF Songs

Custom Friday Night Funkin' song support for **Project: Afternight** on Roblox.
The user confirmed Afternight as the target on 2026-12-12; the folder's PFN
name is retained as the project name.

The initial Frost and game investigation is complete within the scope below.
**An importer and playable loader have not been built yet.**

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

Read [the investigation](docs/INVESTIGATION.md) for evidence and limitations,
[the implementation plan](docs/IMPLEMENTATION_PLAN.md) for the proposed next
work, and [the handoff](HANDOFF.md) to continue the project.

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

This baseline contains research and the diagnostic only. Run the diagnostic
through Frost on a freshly resolved client; it neither loads a song nor calls
any remote. Recheck place/version and reported shapes after game updates.

The diagnostic passed live on place version 1028; StyLua also accepted its
formatting. The retained source hashes and JSON/CSV evidence were checked
before the initial commit. Raw captures can be archived again with
`python tools/archive_investigation.py <session-capture.json> <support-capture.json>`;
the original capture locations are recorded in the manifest.

The supplied `FNFModTest (Uses Codename Engine)/` directory and
`CodenameEngine-main.zip` are preserved locally and excluded from Git.
The first proposed real import is **paco**, which has a single Voices track
and simple camera events; its metadata must be merged to get the correct
150 BPM. No supplied chart or engine script has been executed.
