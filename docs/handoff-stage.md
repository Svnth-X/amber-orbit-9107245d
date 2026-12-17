# Game Guardians stage

Run these commands from the project root with Python and Pillow installed.

```powershell
$mods = Join-Path $env:USERPROFILE 'Desktop/Referencesandmods/(Zipped) Mods/extracted'
$source = Join-Path $mods 'FNF x Gameoverse/bin'
python -B converters/stage_convert.py $source --output-root build/pilot
python -B -m unittest discover -s tests -p 'test_stage_convert.py' -v
```

The converter defaults to those paths. It writes `build/pilot/stage/stage.json`,
11 scenery textures, and two previews. Each manifest image path starts with
`stage/` and resolves from `build/pilot/`. The source folder stays read-only.

## Layer order and timing

Under `mods/GameOverse/`, `stages/stage2.json` supplies the zoom of 0.7,
object order, transforms and scroll factors. `z` is the one-based index in
the original object list. Draw from lowest to highest. The gaps preserve the
positions of the excluded performers and background characters (`bola`,
`flappers`, `dino` and `dad4`).

| Source sprites in draw order | Textures in `stage/` | Visible in |
| --- | --- | --- |
| 1, 2, 4 | `cielo.png`, `nubes.png`, `ciudad.png` | Both variants |
| 13, 15, 14, 12 | `cielo2.png`, `laser2.png`, `laser1.png`, `ciudad_copia.png` | `guardianred` only |
| 3, 5, 6, 7 | `stageback.png`, `stagefront.png`, `lamparas.png`, `stagecurtains.png` | Both variants |

`stages/stage2.lua` hides sprites 12 through 15 at creation. In
`data/game-guardians/`, `fondo.lua` reveals them on beat 532. The converter
reads these visibility assignments as text. It calculates the change time
from `game-guardians.json`, starting at 175 BPM, switching to 140 BPM on
beat 222 and returning to 175 BPM on beat 294. The song clock reaches the
change at **188571.429 ms**. The seven original layers stay visible under
and around the four added layers, giving `guardianred` eleven layers.

## Textures and previews

The art comes from `images/stage2/`. Position is the top-left corner in
source pixels. Width and height include the source scale. Downsampling each
PNG to fit 1024 × 1024 leaves these dimensions intact. For example, draw
`stagefront.png` at 3072 × 561 even though its PNG is 1024 × 224.

Each laser uses a 247 × 1447 source canvas. The converter restores the XML
trim offsets before resizing each frame. Both 783 × 1024 sheets use
`[87, 512, 9, 18]` in PNG pixels, with nine columns and two rows. Read
left to right, then top to bottom at 24 fps. Repeated frames preserve the
original holds. `personajes.lua` last restarts the lasers on beat 530 while
they are hidden. Version 1 has no restart or phase field, so the first
visible frame can differ from the source.

`preview_stage2.png` and `preview_guardianred.png` show the same 1024 × 576
crop with the first frame of each visible sheet. I chose a fixed camera
center of `(998, 584)` for a 1280 × 720 reference viewport. That choice
only affects the previews. The manifest contains the source coordinates.

## Verification

All eight fixture tests passed without the external mod. On the supplied
release, the chart importer agreed on the change time. All 13 PNGs passed
the size and integrity checks, and all 36 laser cells matched their
reconstructed source frames. Rebuilding produced identical file hashes.
The Frost screenshot showed the lobby. Live playback and the transition
remain unverified.
