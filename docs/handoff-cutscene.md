# Game Guardians cutscene conversion

`converters/cutscene_convert.py` converts the pilot's source MP4 into the
`cutscene/cutscene.json` contract. It samples the video at 15 fps, preserving
the source aspect ratio inside 512×288 RGB frames, and packs those frames in
reading order into PNG pages no larger than 1024×1024. Unused cells on the last
page remain black. `durationMs` uses the longest measured video, audio, or
container duration, falling back to container duration when a stream has no
duration metadata. FFmpeg extracts the full source soundtrack as Vorbis audio.
If audio extends past the last decoded picture, the converter repeats that
picture for the remaining sampled frames. The converter writes only under the
requested output root's `cutscene/` directory.

```powershell
$mods = Join-Path $env:USERPROFILE 'Desktop/Referencesandmods/(Zipped) Mods/extracted'
$source = Join-Path $mods 'FNF x Gameoverse/bin/assets/videos/gameGuardiansCutscene.mp4'
python -B converters/cutscene_convert.py $source --output-root build/pilot
```

The resulting manifest is `build/pilot/cutscene/cutscene.json`. Its PNG and
audio paths are relative to `build/pilot/`, so each page is listed as
`cutscene/page_000.png` and the soundtrack as `cutscene/audio.ogg`. Set a
different integer frame rate with `--fps 24`, or a different frame size with
`--frame-size 640x360`. Each frame dimension must be at most 1024 pixels.
FFmpeg and FFprobe must be on `PATH`; override their executable names with
`--ffmpeg` and `--ffprobe` if needed.

The converter reports the measured video duration, extracted frame count,
page count, and combined byte size of its output files. `tests/test_cutscene_convert.py`
checks frame order, unused cells on a partial page, image bounds, duration when
a stream lacks its own timing fields, and soundtrack preservation.

## Pilot output

Converted the pilot's 6.283333-second HEVC video and 6.293333-second AAC
soundtrack into 95 sampled frames, 16 PNG pages, and a 6.293333-second Vorbis
track. The 302,080 decoded audio samples are all present in the export. The
unused cell on the final page is black. The manifest, pages, and soundtrack
total 10,532,110 bytes (10.04 MiB).

All three focused converter tests pass. An independent FFmpeg decode matched
all 95 exported frames byte for byte; the manifest paths, PNG limits, partial
page padding, and output audio duration also passed validation. Frost confirmed
the live client is in Project: Afternight; live playback of the pilot remains
unverified.
