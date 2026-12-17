# White stage glare in 1.7.0

Four rooms fill the view with a single near-white Neon surface. Together they account for 21 chart routes. A fifth room, `WhiteGallery`, has a bright rear wall behind the artwork. Both local players now soften these surfaces when they clone the room.

## Which surfaces fill the camera

I checked the 93 models and 113 routes in `build/StageMaps/`. Each of the first four rooms has 21 visible parts, all opaque Neon (`288`) in `#EFEFEF`. The floor curves into the back wall through 16 parts named `Sweep`. Two wings and a canopy enclose the set. All 5,184 samples hit the shell at each of the three zoom levels I checked.

| Room | Chart routes | Floor at 35° | Sweeps at 35° | Back wall at 35° |
| --- | ---: | ---: | ---: | ---: |
| `17Buck` | 15 | 40.7% | 38.9% | 20.4% |
| `Buck` | 1 | 38.9% | 31.5% | 29.6% |
| `Buck2` | 4 | 42.6% | 44.4% | 13.0% |
| `White` | 1 | 37.0% | 59.3% | 3.7% |

`WhiteGallery` accounts for one more route. Its opaque `#FDFDFD` SmoothPlastic (`272`) rear wall covers 26.4% of the centered view at 35°. Including the pillars, bridge and other details, 37.8% of samples hit surfaces with all three input channels at least 230. The stone floor (`#BCBCC2`) covers 31.0%. The lighter correction applies to the rear wall, both return walls and the ceiling so the gallery keeps its artwork and floor contrast.

The six `paper` profiles share brightness 1.95, exposure compensation +0.05, white tint, viewport ambient `#E1E2E5` and key light `#FAFAFA`. The sixth room, `NotebookCity` (Morado), has a `#D6D8DE` floor, `#D3D5DC` offices and darker windows. None of its samples passed the 230 threshold. `Ravejagt` has a brighter exposure setting (+0.16), but its near-white patches were clouds (18.5%). Its snow floor starts at `#D6D8DB`. `Izzybg` had 16.3% near-white coverage and `CloudDoors` had 7.5%. These rooms keep their original colors.

I estimated coverage offline with a 96 × 54 grid of rays from `(0, 5.8, 22)` toward `(0, 3.95, 0)` after subtracting the models' `(0, 8, 0)` origin. I used the rehearsal's centered 35° vertical field of view across the library and checked the six `paper` rooms at 20° and 43° too. The calculation used part transforms, sizes, depth order and opacity, with ellipsoids for balls, cylinders for round columns and box bounds for wedges. The percentages describe visible material inputs before lighting, shadows, motion, actors or overlays. They cannot predict final pixel brightness.

## What the renderers change

`buildStageModel` in [the loader](../../runtime/fnfmodtest_loader.luau) and `showRoom` in [the rehearsal](../../runtime/StageRehearsal.client.luau) call `softenBackdrop` once per new clone. Both require the reviewed room name, `SceneVersion=2`, `ProfileVersion=3`, `Grade=paper`, an opaque direct child of `Scenery`, its role, material and original neutral RGB value.

| Target | Input | Clone color before grading | Reason |
| --- | --- | --- | --- |
| `Floor`, `Sweep`, `Cyclorama`, `Wing`, `Canopy` in the four Neon rooms | `#EFEFEF` | `#929292` | SmoothPlastic brings back the floor and the curve at the rear of the room. |
| `RearWall`, `ReturnWall`, `Ceiling` in `WhiteGallery` | `#FDFDFD` | `#AEAEAE` | Darkening the SmoothPlastic walls separates them from the pearl, armillary, pillars, insets and trim. |

The saved `StageLook` module grades the SmoothPlastic after the correction, so the final color can differ from the table. The loader scales the clone to 1.5 and applies the existing world lighting profile and color correction. Neither correction writes to lighting settings, source templates or timed cues. None of these 22 routes includes a timed map swap.

## Offline checks

`python -B -m unittest discover -s tests -p 'test_stage_glare.py' -v` passed all three tests. They exercise the local mount functions with mock objects, including real part data from the five affected rooms and three controls. The tests check 84 shell parts and four gallery surfaces, replay from frozen templates, and exclusions for art, tinted parts, other materials, partial transparency and different profiles. The six `test_stage_upgrade.py` checks and both `test_complete_` compile checks in `test_event_runtime_ports.py` also passed.

All 93 model hashes and the saved `StageRehearsalFull.rbxlx` hash matched `build/map-upgrade-1.6.0/StageMaps/export-report.json`. The routing index matched the saved export byte for byte.

## Studio checks

The first 1.7.0 Studio check showed a white field at 8.2 seconds in Friedrice and 60 seconds in Paint. The cloned material was Neon and its color read `#A8A8A8`. Lowering the RGB value alone still left the rendered picture saturated. Trying SmoothPlastic on the playback clone made the curved floor visible. A second comparison at 12 seconds in Friedrice and 10 seconds in Pao-de-queijo established the values in the table.

| Chart | What to inspect |
| --- | --- |
| Friedrice / Buck | Follow the opening roll and eight-second reveal. The short white flash at 6 s should remain distinct. Check `17Buck` at 8.2 s and 12 s for a steady neutral field, including the corners. |
| Kiwi / Shuzakimix and Bubble / Swag | Pause each at 10 s. Inspect the floor and curved backdrop in `Buck` and `Buck2` for bright bands or seams. |
| Paint / Normal | Compare `White` at 60 s and 64 s. Watch the stepped fade from 60.896 s to blackout near 62.239 s and the return beginning at 62.687 s. Seek back to 60 s and repeat with reduced motion. |
| Pao-de-queijo / Buck and Old | At 10 s, check the pearl, rings, pillars and wall recesses against `WhiteGallery` on Buck. Old uses `17Buck`. Stop, switch back to Buck and check that the wall does not darken again. |
| Morado / Normal and Shelixir / Normal | At 12 s in Morado, check the notebook lines and office windows. In Shelixir compare the lanterns before and after 37.6 s. Check that Stop clears the room and replay restores its starting look. |

The workspace camera, fog and exposure can produce a different result from the rehearsal viewport. Check the live renderer separately.
