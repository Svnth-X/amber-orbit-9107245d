# Shatan and Furdevil health in 1.7.0

`convert_psych_chart` adds timed health rules for Shatan Normal, Shatan Raffi, Shatanr Raffi and Furdevil Buck. `_psych_health_updates` checks the selected script hashes and converts steps to song milliseconds using the chart's section and tempo map. Regenerate the difficulty manifests to use the rules. The earlier [health report](../fixes/2026-12-17-health.md) describes the 1.6.1 candidate.

## Shatan and Shatanr

Both `frenemy update possibly/data/Shatan/shatanScript.lua` and `data/Shatanr/shatanScript.lua` have hash `dcef85b6…`. The three charts change tempo from 140 to 158 to 190 BPM. The first drain update uses step 515, which begins at 55,141.953 ms.

| Source lines | Condition | Effect |
| --- | --- | --- |
| 73–79 | Steps 515 through 1531, health above 0.05 | Subtract 0.0003 on each playing update. A value of 0.0501 falls to 0.0498. |
| 100–102, 120–121 | Step 1024 or 400 | Set health to 1 on every update of that step, after the subtraction. A skipped step causes no reset. |
| 43–51 | On a beat while `1292 < curStep < 1530` | Assign `0.5 + math.random()`. With continuous step delivery, the 59 beats run from step 1296 through 1528. |
| 53–71 | Opponent hits except `No Animation` | Subtract 0.015 at steps 400 through 515 and 0.0045 from 515 onward. Check health above 0.05 separately for each subtraction. |

`scripts/hpdrain.lua` (`8543e90a…`, lines 1–6) runs first and subtracts 0.01 above 0.05 on every opponent hit. At step 515 a hit starting at 0.071 leaves 0.046. The last check sees health below its threshold and skips the 0.0045 subtraction. The song script references an undefined `i` when reading the note type. Both players retain the reviewed exclusion using the actual note type. The original release's handling of that index remains unknown.

## Furdevil

`yen/assets/shared/data/furdevil/script.lua` (`722cf445…`, lines 36–58, 82–85, 102–105, 113–125 and 135–145) enables `DomainExpansion` at steps 528 and 1488 and disables it at 1040. During the domain, each update samples whether health exceeds 0.2. The result governs all positive note gains until the next update. Two hits worth 0.03 each can take 0.199 to 0.259 in one update. The next update blocks healing. Health exactly 0.2 permits gain.

Opponent hits outside the domain subtract 0.007 above 0.1. From step 1296 up to step 1424 they subtract 0.025 instead. The loader retains the existing successful-note eligibility, preserves negative `hitHealth` and restores temporary changes after the hit or during cleanup. This adapts the source's `healthGain` multiplier to positive note healing. Other healing paths and sustain callback counts remain unverified.

## Update order and integration

The supplied reference tree under `Referencesandmods/Source Code Engines/FNF-PsychEngine/source` gives the ordering used here. `states/PlayState.hx` lines 434–439 and 590–595 load global scripts before song scripts. `psychlua/FunkinLua.hx` line 71 appends each script, and `PlayState.hx` lines 3372–3383 call them in that order. The exact release builds may differ.

`PlayState.hx` lines 1688–1690 call `onUpdate` before `backend/MusicBeatState.hx` lines 57–66 update the step. A new step divisible by four triggers the beat (lines 170–180). `PlayState.hx` lines 3199–3237 publish `curStep` after the beat callback. Both implementations therefore evaluate the update and beat condition with the last published step, then use the newly observed step for hit damage. Entering a domain affects opponent damage immediately and the gain decision on the next update.

`SongHealth.advance` processes one playing update per call. Playback speed changes how long the clock stays within a step. The code uses no fixed frame rate or elapsed-time multiplier. It draws once on entry into an eligible beat step and never replays skipped beats. Tests inject samples through the frame's `random` function. Playback uses the local runtime's random draws, so the original random sequence and frame counts can differ.

The rehearsal calls `SongHealth.update(ms)` at the start of `tickNotes` and resets the frame in `seek`. Seeking starts at health 1 and skips prior rolls and damage. Paused draws defer due opponent damage on these routes.

The loader calls `SongHealth.update(ctx)` from `onUpdate` before note judgment. The helper handles paused playback, negative time and rewinds. Cleanup clears the frame. An explicit forward seek should clear `ctx.healthFrame` before the next update so a jump cannot inherit a previous step. The update already handles beats, so a second beat call would double-count them.

## Offline checks

`python -B -m unittest discover -s tests -p test_health_parity.py -k timed_health -k additive_shatan -k gain_limit_matches -k existing_sources_subtract -v` passed nine tests. They read the four original charts, check hash selection, exercise loader arithmetic and simulated hit callbacks, and run the rehearsal's health, seek and note processing code with local fixtures. Coverage includes 0.5×, 1× and 2× rate settings, repeated and skipped steps, pause, replay, threshold crossings and positive and negative note health. These tests call the loader update helper directly. They do not establish playback callback delivery or live frame timing.
