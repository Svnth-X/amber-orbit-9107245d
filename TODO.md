# PFN song compatibility

Baseline: loader 1.3.0 and the 14 packs in `build/rehearsal-packs` (97 songs, 113 charts). The import reports flag 97 unsupported source events. Separately, 73 `pfnEvents` in 21 charts have no matching local handler. Those counts overlap. Recount after rebuilding packs.

## P1: Playback and chart data

- [ ] Nocturnal Protocol: select one ending at step 1248 (197052.632 ms). Count successful player `CustardNote` hits once each. Test nine hits, all ten, late hits, and replay.
- [ ] Nocturnal Protocol: verify collection feedback, healing (+0.23), the bad ending's health change, and the guardian sequence separately from image selection.
- [ ] Yerman: resolve `CamZoom Change` in `contrast`. Check relative zoom against the prior zoom and report an empty amount accurately.
- [ ] Audit gameplay rules across the 39 difficulties that have them. Check `drain`, `resetHealth`, `gainLimit` and `spaceHeal` against the song clock, including zero drain and replay.
- [ ] Verify `hideOpponent`, `centered`, `laneWave`, `laneShake` and `lightPulse`. Check that a second song starts with its own settings.
- [ ] Review the 22 unsupported `Set Property` cases individually. Only translate properties with a known target and value range.

## P2: Events and assets

- [ ] Yerman: check `Health Bar Transition` (29), `ahha` (7), `zoom out` (3), `angela`, `unangela` and `HUD bye bye` (one each). The health bar Lua file is empty. Verify intended behavior before assigning a handler.
- [ ] Review `Alt Idle Animation` (19, Aire Muerto and Yen), `Toggle Trail` (1, Yen) and `onBeat` (3, Mesmerized) against their source scripts.
- [ ] Trace `Play Sound` (4, Mesmerized), `foto` and `playVideo` (one each, Miku) through the media path. Avoid duplicate playback and label preview-only cues accurately.
- [ ] Resolve 11 missing icon swaps: `dadq`, `raffismallfrenemyplayer`, `miku-1`, `miku-2`, `slender-1`, `slender-2`. Distinguish the 11 GF skips from visible swaps.
- [ ] Keep `beatSwitch` (9) and `tankShoot` (2) reported as no-ops until their stage effects exist.

## P3: Additional packs and verification

- [ ] Evaluate Dead Air's `MyCamZoom` and 77rings' `reddick` with source-specific fixtures before enabling either adapter.
- [ ] Rebuild affected packs into a temporary directory, compare routing and media with the baseline, and run `python -B -m unittest discover -s tests`.
- [ ] Check both Nocturnal endings, a retry and a song without conditional cues in playback. Record the loader version and chart used. Keep converter checks separate from playback evidence.

Use the original scripts as behavior references. All 615 inventoried Lua files have `imported=false`.
