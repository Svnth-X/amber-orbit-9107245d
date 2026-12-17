# Recording limits in 1.7.0

Memory Card needs a matching instrumental and vocals through at least **169.929 s** to cover the final hold. Both supplied stems end at 114.857 s. The last 180 heads remain in the chart.

Chromokopia and Izzy Song have audio for every note. Their shared stage also defines five image cues per song that start after the music ends. The converter hook keeps those ten cues in `scene.unreachableCues` for inspection. Adspace uses the same stage and reaches all five.

## Measurements

I compared `FNFModTest (Uses Codename Engine)/songs/memory card/` and `Referencesandmods/(Zipped) Mods/extracted/yerman/mods/` with `build/parity-wave2-1.6.1/packs/{ImportedMod,YermanImport}`. The source and packed audio SHA-256 values match. Each listed Ogg stream starts at zero. `ffprobe` reported a time base of 1/44100 s. The converter's measured durations agree with `duration_ts / 44100`.

| Normal chart | BPM | Samples per stem | Audio end (ms) | Final note or hold end (ms) | Chart span (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Memory Card | 140 | 5,065,200 | 114857.143 | 169928.571 | 171428.571 |
| Chromokopia | 145 | 1,460,432 | 33116.372 | 32689.655 | 120827.586 |
| Izzy Song | 110 | 962,182 | 21818.186 | 21570.591 | 159272.727 |
| Adspace | 145 | 4,543,784 | 103033.651 | 96936.000 | 120827.586 |

### Memory Card

`meta.json` specifies four steps per beat. All 78 chart events are `Camera Movement`. `songs/ui.hx` lines 88–101 read the music length and conductor position for the timer. I found no tempo change, loop, splice or offset instruction for this song. At 140 BPM, the recording ends at step 1072. The last in-range head is at 113142.857 ms. Both sides resume at step 1232 (132000 ms), and the last holds run from step 1584 to 1586. The overrun is 55071.429 ms.

The 928 heads include 91 opponent and 89 player heads beyond the recording. Of those 180 heads, 134 begin holds. No earlier hold crosses the endpoint. The autosave `autosaves/normal01-01_23-05.json` has 835 heads and exactly the same late rows by side, time, lane, length and type. Some patterns repeat earlier in the song. No single earlier passage matches the whole tail. Fourteen late camera rows produce seven camera turns.

### Shared Izzy stage

All three Yerman charts have 73 four-beat sections. Every `changeBPM` flag is false, including the first section with `bpm=174`. The supplied Psych source uses `song.bpm` until a flagged change (`source/backend/Conductor.hx` lines 98–121). `source/states/PlayState.hx` lines 1234–1258 start the instrumental, bind completion to `finishSong` and read its length. This is reference engine evidence. The packaged Yerman executable was not run.

`mods/stages/izzybg.lua` lines 159–209 define the following callbacks. Times use `step × 15000 / BPM` with the converter's section rounding. Chromokopia ends near step 320.125 and Izzy Song near step 160. Adspace reaches step 995.992.

| Step | Stage action | Chromokopia and Adspace (ms) | Izzy Song (ms) |
| ---: | --- | ---: | ---: |
| 128 | Reveal daytime layers | 13241.379 | 17454.545 |
| 444 | Show `speakerblast`, `speakerblast2` and `speakerflash` | 45931.034 | 60545.455 |
| 664 | Show `activationWindows` animation 1 | 68689.655 | 90545.454 |
| 696 | Show `activationWindows` animation 2 | 72000.000 | 94909.091 |

The two animation cues reuse a path. `tests/rehearsal_studio.luau` lines 86–94 count each path once per track, which explains the eight labels for ten cues in the [earlier rehearsal](../PARITY_WAVE2.md). Step 128 remains reachable on both short songs. Chromokopia's `script.hx` lines 114–125 and 167–190 load a muted video and start it at that step. The MP4 lasts 84.887438 s. Its 1.6.1 cue runs from 13241.379 to 98128.379 ms, with only the first 19874.993 ms inside the song. Its audio stream cannot establish the song length.

Chromokopia has notes through section 19 and Izzy Song through section 9 (zero-based). Chromokopia and Adspace have identical embedded event arrays, including the 64 of 93 event rows beyond Chromokopia's music. Izzy Song's three chart events all fit. The 1.6.1 native output separately contains 83 late effects and 16 late camera turns for Chromokopia, and 33 effects and 27 turns for Izzy Song. These counts include generated callbacks. They do not measure playback.

## Alternate recordings

I measured 2,170 audio files under the supplied Codename pack and the extracted mods (2,079 Ogg, 80 MP3, 11 WAV). Searches for song paths and relevant archive names under `Referencesandmods` found no other release of these three charts. The separate extracted `gumball` pack uses different song names. A byte comparison found a second copy of Izzy Song's instrumental in `yerman/mods/songs/neeb/Inst.ogg`. Neeb also shares its full notes and events, with a different stage and opponent. Both recordings last 21.818 s.

I screened the 104 files long enough to cover Memory Card's final hold against both stems. I also screened the longer Yerman recordings against Chromokopia (82 files) and Izzy Song (85 files). I decoded mono audio at 4 kHz and compared 100 ms energy envelopes using Pearson correlation at offsets from −1 to +1 s in 100 ms increments. The reference windows started at 1 s and lasted 90 s for Memory Card and 18 s for Yerman. Best correlations for Memory Card were 0.265 for the instrumental and 0.256 for vocals. Izzy Song peaked at 0.346 among longer candidates. Its same-length Neeb copy scored 1.000. This search can miss edits with larger offsets, speed changes or different mixes.

Adspace's instrumental scored 0.999983 against Chromokopia's opening. Comparing all 1,460,432 samples of Chromokopia to the same interval in Adspace (44.1 kHz signed 16-bit mono, zero lag, normalized dot product) gave **0.998348 for the instrumentals and −0.000210 for vocals**. Adspace also has 330 heads after Chromokopia ends. They share backing music, but there is no supplied instruction to continue Chromokopia with Adspace's performance.

## Converter and player integration

Both converter paths call `recording_gaps.annotate_recording(difficulty, chart, report, artifacts)` once after assembling the scene and before appending the chart report. The hook checks the Normal route and source chart hash, then measures each selected stem. It uses the instrumental as the song clock. Heads and image starts at the endpoint fall outside the recording. Only earlier holds get the rehearsal verifier's 1 ms tail allowance.

- Prefer `difficulty.stats.recordingMs` for the selector's `AudioLength`, converting milliseconds to seconds. `stats.durationMs` retains the chart span for older consumers.
- `stats.recordingCoversNotes=false` and `recording-note-gap` identify incomplete note coverage. Surface that limitation for Memory Card. The hook preserves the full chart and leaves the availability decision to the player.
- `stats.unreachableImageCues` and `recording-unreachable-images` account for shared stage images outside the song. Players can consume `scene.cues` as usual. The manifest retains the full inactive cue records. The report keeps `sceneCues` and adds `recording` with stem hashes, durations, side counts, overrun, source event counts, native effect counts, camera counts and image intervals.

The [focused tests](../../tests/test_recording_gaps.py) exercise the hook against the original charts, freshly assembled Yerman scenes and the 1.6.1 packs. Run `python -B -m unittest discover -s tests -p test_recording_gaps.py -v`. All six passed locally. This evidence covers offline conversion and classification only.

## SHA-256 values

| Source file | SHA-256 |
| --- | --- |
| Memory Card `charts/normal.json` | `f4004ac0896847c60f7d26dd03f4afed77038396e2c3b674054b053ce7b4dfb6` |
| Memory Card autosave | `cb77bef69ba8cedf479c990eb1fff2ba68a68423caac2a83a1dfe9c4046418f2` |
| Memory Card `Inst.ogg` | `37b5ed15340d184e51c20ed9c6a05169574b6e99435e42c53b2ca40643887fb0` |
| Memory Card `Voices.ogg` | `cf9b82ef0fe9be224dc43796b7015591f36870041ea5227e7803f161cade566a` |
| Chromokopia `chromokopia.json` | `9fb391705454459e8a4e1e50bb9b5937df5aece25f6d67dd7ddf2dd7b9323954` |
| Chromokopia `Inst.ogg` | `2bdede1f62a5bc6d629a79403c5d58247c5de5dc4bc84596fc448808e58de5b0` |
| Chromokopia `Voices.ogg` | `00444dfe438493d0127f7a9de57eaf1a3f5b0d2de192e13c49c7e40d9d14bf7f` |
| Chromokopia `script.hx` | `e7322f18f576f29c6a64a542410f7dd9914aa39b1a2062320d5dff626fb22473` |
| `videos/chromokopia.mp4` | `9c14de2b1735be975c86404211d0f6c0cb3bdff60c4c9bce1d49ca5447b388da` |
| Izzy Song `izzy-song.json` | `6c5e07cbeff2d956d0908c0667c3097b31a15c12c430859d9f954b93691715ed` |
| Izzy Song and Neeb `Inst.ogg` | `996d435549f6ba6acb85c1d16cac4524c6681d3585df32b65df8ae94a3eb9cca` |
| `stages/izzybg.lua` | `9d30087e6a523049a541e0bdafeebb83bf6519f5e8bcd1180f009d19bfaec746` |
| Adspace `adspace.json` | `7d1c4c43eb97211384ce0a3a5d4f8d1df8b79599cc7d1788ce6ae7451a2cb284` |
| Adspace `Inst.ogg` | `9f0c0c3fc31302911eab6679520b89e2f4e4e2e1949fa71d749d00c7f349650f` |
| Adspace `Voices.ogg` | `14d8ce4306a36fc080783eb229e082d6fc7d92e6a3339aa95a62efddb58be4c3` |
