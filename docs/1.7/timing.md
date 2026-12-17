# Offline rehearsal timing in 1.7.0

The rehearsal reads the music position when a player presses or releases a lane. A frame stall can otherwise leave the judge using the previous frame's position. The hit window stays at ±145 ms of song time. Pause freezes scoring and seek starts a fresh run.

## Builder integration

`tools/stage_rehearsal.py` imports `rehearsal_timing` from `converters.chart_timing`. In `stage_rules` it merges timing metadata from the normalized chart with the difficulty's gameplay rules.

```python
rules.update(rehearsal_timing(chart, manifest.get("provenance", {}).get("sourceFormat")))
```

Both the initial builder and `tools/refresh_rehearsal.py` use `stage_rules`. Include these fields in each new track's `gameplay` object. Keep the existing `tempo`, `camera` and sorted `notes` arrays. The helper returns an empty dictionary when the source format is unknown.

| Field | Source | Meaning |
| --- | --- | --- |
| `sectionClock` | PsychEngine | Pairs of section start in milliseconds and cumulative step, in source order |
| `psychHoldChecks` | PsychEngine | Last required segment start in song milliseconds, or `false` for a tap, in the order of positive player lengths in `track.notes` |
| `codenameStepMs` | Codename | Initial step length for generating sustain segments, including the converter's time-zero BPM override |

The player checks the Psych hold count at load. Older tracks without timing metadata use the integrated BPM curve, nearest head and a 95 ms release allowance bounded by the head time. Duplicate handling and fresh input timestamps also work on those tracks.

## Section boundaries

The [earlier timing audit](../research/2026-12-17/01-notes-timing.md) documents a separate native clock problem. The rehearsal already integrated successive BPM changes. At 16 of the 41 positive-time transitions across nine charts, rounding to 0.001 ms left the computed beat just below an integer. For example, the former calculation returned 75.9999998667 at 32112.676 ms in Detrás del Palo. Taking the floor gave beat 75.

The helper accumulates section lengths before rounding each start to the converter's cue precision. The player finds the latest start at or below the song position and interpolates to the next. The boundary above now lands on beat 76. Game Guardians switches at steps 888 and 1176. Seeking backwards uses the same lookup. Codename keeps its arbitrary-time BPM changes, with the last change at a shared time taking effect. Explicit camera cues still use their own milliseconds.

## Holds and simultaneous presses

The supplied Psych reference is `Referencesandmods/Source Code Engines/FNF-PsychEngine/source/`. `states/PlayState.hx` lines 1338–1403 round the length divided by the step duration for the section containing the row. Four player holds would use a different BPM if selected by head timestamp alone. Asylum Buck's 225 ms hold at 145806.451613 ms belongs to the 200 BPM section, so its last check is 145956.451613 ms. Game Guardians' hold at 75942.857143 ms starts at 175 BPM, crosses the change to 140 and keeps all six checks at the original spacing. The last check is 76371.428571 ms.

Of 5,817 positive Psych player lengths, 5,814 produce at least one check. Two 3 ms lengths in the Raffi charts of Sholyfuckimgonnashum and Sholyfuckimgonnashumr and the 41.899441 ms length in Mens Finale Buck-2 round to zero. `objects/Note.hx` lines 319 and 476–477 and `states/PlayState.hx` lines 2840–2852 require held input after the segment starts. The player takes the earliest eligible Psych head in a lane, following the time ordering at lines 2715–2744 and 2769–2777. Codename selects the nearest head.

The supplied [Codename StrumLine](../../evidence/local/codename-source/StrumLine.hx) lines 158–189 and 286–315 require more than 0.75 step and build segments while more than 10 ms remains. The rehearsal checks release against the last segment start. This keeps 242 player holds among the 496 lengths just below one initial step. Firebrand's final player hold needs input past 95209.756098 ms and its charted tail ends at 95255.284553 ms. Oh Brother uses the converted 185 BPM at zero. Its metadata starts at 92.5 BPM, and the packaged engine's generation order remains unverified.

One press or one missed window resolves each exact same-type player stack. Shelixir Normal repeats taps at 102400 and 103400 ms. Deluxe and Untitled each pair a tap with an 87 ms hold at 97413.793103 ms. The rehearsal keeps the longer tail as a local choice because the sorted rehearsal rows lose source order. The supplied Psych reference can remove the earlier matching note during generation, which would favor the later tap in both Yerman charts. Separate lanes still require separate inputs. All four additional pairs less than 5 ms apart belong to the opponent. The rehearsal leaves their individual callbacks intact.

## Verification and limits

The read-only source comparison checked the source and converted chart hashes and matched all 87,606 rows across 113 charts, including 45,520 player rows. The 101 Psych charts contain 10,312 sections, with 19 charts using variable lengths. An independent pass over the original sections matched all 5,817 Psych player hold decisions. The six focused tests execute the rehearsal's Luau timing and judgment code with a simulated music clock. They cover those section starts, all 41 positive BPM changes, all 1,101 Codename player holds, the four player stacks, chords, pause, seek, hit-window edges and simulated 0.5×, 1× and 2× playback.

```powershell
python -B -m unittest discover -s tests -p test_rehearsal_timing_170.py -v
python -B -m unittest discover -s tests -p test_event_runtime_ports.py -k test_complete_rehearsal_player_compiles -v
```

The rehearsal counts one hit per playable head and at most one additional miss for an early release. It keeps the charted visual tail. The engine references can also check individual segments each frame, permit recovery on a later press and run per-segment callbacks. Those behaviors, precise playback latency and packaged engine versions remain unverified. The tests use chart data even where the [recording ends early](recordings.md). A separate camera test samples the midpoint, return, interruption and backward seeks.

For local sync checks, use `ffprobe` to compare stem start times and sample counts as in the recording audit. In Audacity, compare waveform attacks against a label track of section times in seconds. Check the same passages before and after a tempo change to distinguish a fixed offset from gradual drift.
