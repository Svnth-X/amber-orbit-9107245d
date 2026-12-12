# Custom FNF song implementation plan

The research baseline targets Project: Afternight place `13042495892`.
These are proposed implementation milestones; none is marked playable
because the initial investigation did not load a custom song.

## 1. Offline FNF import

Start with the supplied Codename test pack's **paco** chart and sibling
meta.json, plus `song/Inst.ogg` and `song/Voices.ogg`. It has 320 opponent
and 225 player rows, base BPM 150, and Camera Movement events. Its third
strumline is empty. The input directory and engine ZIP are ignored local
assets; small authored synthetic fixtures belong in Git. A legacy/Psych
section adapter follows this first real input.

Codename import must merge meta.json explicitly, map strumline types 0/1
to opponent/player lanes, preserve `time`/`id`/`sLen` values, and handle
Camera Movement via a documented camera map. Refuse or report extra nonempty
strumlines and unsupported event/script behavior. Three other supplied songs
have split voice stems, so audio paths belong in the manifest rather than a
single guessed Voices filename.

For legacy/Psych sections, preserve both note sides, `mustHitSection`,
section animation flags, absolute millisecond times, sustain lengths, and
scroll speed. Normalize
`lengthInSteps` to `sectionBeats` before the engine's CameraFixing can remove
it. Validate finite numbers, lane range 0-7, section structure, positive BPM,
nonnegative sustains, and a two-side 4K layout. Negative-lane events are a
separate input shape, not malformed notes.

For the section adapter preserve the native sections described above. For
Codename, emit explicit L/R rows and derive BPM/camera maps from metadata
and supported events. Emit a marker-free engine chart wrapper plus a
versioned manifest with explicit title, artist, difficulty, chart path,
instrumental path, optional
voice path, offset policy, source format, and unsupported-feature report.
Never overwrite an existing import silently.

Keep section BPM changes with preserved section durations for the legacy
adapter; the Codename adapter derives explicit BPM events from its own input.
Do not add an empty top-level bpmChanges array, which disables the
engine's fallback. Later adapters for modern flat Psych and modern FNF
metadata/chart pairs must derive explicit timing and avoid running the
engine's special fixer twice.

Exit evidence: synthetic fixtures exercise all four side/lane combinations,
short/non-default sections, BPM changes, holds below/at/above a base step and
across a BPM change, offsets with afnOffset absent/zero/nonzero, events, invalid
lanes, duplicate notes, and multiple difficulty audio paths. Actual source
pack compatibility is reported separately from synthetic fixture passes.

## 2. Diagnostic and loader core

Keep `experiments/probes/preflight.luau` as a diagnostic. Resolve the current
Client environment by name and identify module/state/gameplay tables by
their keys. Runtime source lines and upvalue indices are evidence only.

Adapt the reference transaction pattern into a small loader with explicit
load/start/stop state. Retain the previous registry/settings/require values
before the first mutation and provide teardown after every error. Synthesize
chart Source in chunks strictly under 200,000 UTF-8 bytes **after escaping**
as a conservative bound; the measured limit used ASCII inputs.

Use local Content values for Instrumental and Voices. Do not import arbitrary
FNF Lua/Haxe scripts as executable Roblox code. Modcharts, custom note types,
sprites, stages, and engine-specific events require separate supported
implementations; report them as unsupported rather than claiming the entire
mod was imported.

The loader's own code should not call score, save-data, catalog, or gameplay
remotes. Existing engine side effects need a playback capture; source-only
mitigations are not evidence of silence. Account for current MedalAutoclip
and character replication behavior in temporary gameplay settings.

Exit evidence: a dry preflight passes on the active client, each mutation has
a restore path, failure leaves idle flags and pools clean, and wrong place
or unknown engine shape fails before changes.

## 3. Live proof in small steps

1. Audio-free taps covering both sides and both mustHitSection values.
2. Manual player hits and automatic opponent behavior.
3. Sustain heads/tails and a non-default section with a BPM change.
4. Instrumental only, then aligned Inst/Voices; verify OGG loading and both tracks.
5. A deliberately supported event and explicit reporting for an unsupported event.
6. Song completion, results, and Stop with network capture and pre/post state.
7. Two immediate replays gated on cleanup completion, including delayed audio unload.

For each step record source identity, imported chart hash, state/pools,
observed remotes, output errors, and visual/manual confirmation where needed.
Use assertions about actual behavior, not just absence of tool errors.

Exit evidence: a real FNF song plays with correct sides and sync, manual input
registers, completion and Stop restore state, and repeated play does not
retain listeners/notes or lose audio to an earlier cleanup timer.

## 4. Selection and broader formats

After the core passes, add grouped song/difficulty selection, optional cover
art, and persistent local settings. Pick a UI approach with the user before
implementing a menu. Keep the reference's skin/SV/stat systems out of the
initial core unless a concrete chart requires them.

Add modern BaseGame metadata pairs, flat Psych markers, separate voice
stems, or other FNF engines only with representative inputs and focused
conversion/playback proof. A named fixer in Afternight is not a guarantee
that every chart from that engine works.
