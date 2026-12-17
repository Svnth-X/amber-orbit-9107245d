# Source-fidelity audit

Inventory generated from 14 rehearsal-pack manifests, 97 songs and 113 difficulty charts.

## Evidence and limits

- The inventory reads the built manifests, chart files, import reports and source file hashes. When a source chart is available, the generator checks its declared and observed custom note types and confirms source hashes. Source script text is only scanned for literal callback-name markers. No imported Lua, HScript, Haxe or Stahen source is executed.
- Converter labels (`native`, `supported-port`, `partial-port`, `unsupported`, `ignored`, `preview-only`, `counted-noop`, `source-noop`) describe conversion/import routing, not proof that an event worked in Afternight. `native` means the converter routes it to an engine event slot; it is not a live result. `partial-port` is explicitly approximate. `preview-only` is not a runtime port. `source-noop` means the reviewed source handler itself does nothing.
- Current loader references are source inspection only. Gameplay rule keys with a code reference are not thereby proven in a live session. Unsupported or partially translated `Set Property` calls are listed by original property and value in the JSON evidence samples.
- Inspected loader: `build/deployed-fnfmodtest_loader-1.5.10.luau`, version 1.5.10, SHA-256 `cf98edfa117a6018f4eaa4b6f66115d11e0143233a3fe3d91db9b1e1c053c570`. This identifies the source used for code references; it does not validate later working edits.
- Imported script inventories show `not-executed`/`imported=false`. Callback markers do not establish that a callback ran or that every callback has been found. Candidate source-handler links are filename/path matches, not semantic proof.
- Text-related event names, explicit cue text fields and credit metadata are inventoried where present. Dynamic script-generated subtitles are not extracted by this static scan; video/audio was not transcribed or OCR-scanned.
- The live verification ledger below points to the project handoff and recorded checks. Do not extend those observations to other songs, difficulties, later source changes, or full event fidelity.
- Machine-readable detail: [`fidelity-audit.json`](fidelity-audit.json). Rebuild with `python -B tools/fidelity_audit.py --runtime "build/deployed-fnfmodtest_loader-1.5.10.luau"` from the repository root. The script uses only the Python standard library.

## Aggregate counts

- Event conversion-route rows across difficulty charts: `{"ignored": 8, "native": 134, "partial-port": 155, "source-noop": 11, "supported-port": 28, "unsupported": 3}`.
- Difficulties containing at least one unsupported, ignored, preview-only or counted-noop event: 9.
- Difficulties containing at least one partial-port event: 60.
- Source chart files resolved and source hashes confirmed: 113/113; built chart hashes confirmed: 113/113.
- Source scripts inventoried: 725; resolved and hash-confirmed: 725/725 and 725/725.
- Source charts with declared custom note-type definitions: 1; with observed non-default values: 36; built charts retaining non-default note type labels: 36. See each chart's JSON evidence for names and counts.
- These counts are coverage indicators, not a fidelity score. Event counts are per event name in each difficulty, not unique source event occurrences across all packs.

## Per-difficulty inventory

Each row reports note counts, imported event routes, gameplay rule keys, media and presentation evidence. The JSON carries source samples, event parameters, cue paths, hash checks and complete script inventories.

### AireMuertoImport (Aire Muerto)

Source: `airemuertohotfix` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 4 difficulty charts.
Source scripts: 11 inventoried; 8 callback/stage review candidates by static name scan; 11 resolved and 11 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| detras-del-palo / normal | 1/352, 17; 175 / 1 | no non-default type observed | Add Camera Zoom ×151 [native; song.events]; Play Animation ×2 [supported-port; local-runtime] (Routes to the imported sprite animation on the local song clock.); Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'scripts/camGameWhite.lua'}; stage=palo; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=sprite-black (1 sprites); audio=1; credits=no song metadata, credit events=0 |
| lagrimas-de-sangre / normal | 0/567, 4; 3 / 1 | no non-default type observed | Change Scroll Speed ×1 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'scripts/camGameWhite.lua'}; stage=florecita; layers=0; scene cues=2; media cues=0; text-named events=none identified; presentation=sprite-black (1 sprites); audio=1; credits=no song metadata, credit events=0 |
| reflejo / normal | 1/600, 2; 181 / 1 | source No Animation ×445 -> built 445 | Add Camera Zoom ×181 [native; song.events]; Play Animation ×5 [supported-port; local-runtime] (Routes to the imported sprite animation on the local song clock.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'scripts/camGameWhite.lua'}; stage=reflejo; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=sprite-black (1 sprites); audio=1; credits=no song metadata, credit events=0 |
| se-busca / normal | 1/339, 0; 440 / 1 | no non-default type observed | Add Camera Zoom ×179 [native; song.events]; Alt Idle Animation ×15 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); Play Animation ×1 [supported-port; local-runtime] (Routes to the imported sprite animation on the local song clock.); Screen Shake ×1 [native; song.events] | laneWave (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'scripts/camGameWhite.lua'}; stage=delgado; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=sprite-black (1 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/scripts/New folder/4by3.lua`: onCreate, onCreatePost.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/scripts/VideoSpriteScript.hx`: onCreate, onUpdate.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/scripts/camGameWhite.lua`: onCreate, onCreatePost, onUpdatePost, onEvent.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/scripts/hfhsadhdsahsd.lua`: onCreate.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/stages/delgado.lua`: onCreate, onCreatePost, onUpdatePost, onStepHit, onTimerCompleted.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/stages/florecita.lua`: onCreate, onCreatePost, onStepHit, onTimerCompleted.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/stages/palo.lua`: onCreate, onCreatePost, onStepHit, onTimerCompleted.
- `AIREMUERTOHOTFIX/mods/AIRE MUERTO/stages/reflejo.lua`: onCreatePost, onStepHit, onTimerCompleted.

### BwesweesImport (Vs bweswees)

Source: `Vs bweswees` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 1 difficulty charts.
Source scripts: 18 inventoried; 18 callback/stage review candidates by static name scan; 18 resolved and 18 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| scream / hard | 463/349, 234; 132 / 587 | source Alt Animation ×197 -> built 197 | Add Camera Zoom ×128 [native; song.events]; Set Cam Zoom ×4 [native; song.events] | no manifest rules | countdown=no pack-specific metadata; stage=Mustard; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `custom_events/Black Camera Fades.lua`: onCreate, onEvent.
- `custom_events/Cinematics (UnderLap).lua`: onCreatePost, onEvent.
- `custom_events/Fade Screen.lua`: onEvent.
- `custom_events/Flash Camera.lua`: onEvent.
- `custom_events/HideHUD.lua`: onEvent.
- `custom_events/RedFlash.lua`: onEvent.
- `custom_events/RedVG.lua`: onEvent.
- `custom_events/Replace stage layer.lua`: onEvent.
- `custom_events/Set Cam Zoom.lua`: onEvent, onTweenCompleted.
- `custom_events/WBG red.lua`: onCreate, onEvent.
- `custom_events/Zoom.lua`: onEvent.
- `custom_events/light Flash Camera.lua`: onEvent.
- `custom_events/lyrics.lua`: onCreatePost, onEvent.
- `custom_events/reddick.lua`: onEvent.
- `custom_events/zooming.lua`: onEvent.
- `data/Scream/Loading Screen.lua`: onCreatePost, onTimerCompleted, onTweenCompleted.
- `data/Scream/cameraMovement.lua`: goodNoteHit, opponentNoteHit, onMoveCamera.
- `stages/Mustard.lua`: onCreate.

### FrenemyImport (FRENEMY ECHOES OF THE PAST 2.8)

Source: `frenemy update possibly` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 20 difficulty charts.
Source scripts: 128 inventoried; 116 callback/stage review candidates by static name scan; 128 resolved and 128 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| shatan / normal | 305/352, 42; 7 / 35 | no non-default type observed | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | drain (loader source reference), laneShake (no direct loader reference), resetHealth (loader source reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/Shatan/shatanScript.lua'}; stage=satan; layers=3; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shatan / raffi | 305/352, 42; 7 / 35 | no non-default type observed | none reported | drain (loader source reference), laneShake (no direct loader reference), resetHealth (loader source reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/Shatan/shatanScript.lua'}; stage=satan; layers=3; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=metadata, credit events=0 |
| shatanr / raffi | 305/352, 42; 7 / 35 | no non-default type observed | none reported | drain (loader source reference), laneShake (no direct loader reference), resetHealth (loader source reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/Shatanr/shatanScript.lua'}; stage=satan; layers=3; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=metadata, credit events=0 |
| shaubergine / normal | 190/327, 89; 1 / 10 | no non-default type observed | Change Scroll Speed ×1 [native; song.events]; Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=aub; layers=1; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shelixir / normal | 344/357, 204; 101 / 26 | no non-default type observed | Add Camera Zoom ×64 [native; song.events]; Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Philly Glow ×1 [partial-port; song.events] (Uses Blammed Lights for the stage lighting effect.); Set Cam Zoom ×35 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/shelixir/script.lua'}; stage=pure; layers=0; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| shelixir / raffi | 254/257, 92; 1 / 28 | no non-default type observed | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/shelixir/script.lua'}; stage=pure; layers=0; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| shelixirr / raffi | 254/257, 92; 1 / 28 | no non-default type observed | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/shelixirr/script.lua'}; stage=pure; layers=0; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| shh / normal | 289/247, 3; 0 / 1 | source GF Sing ×52 -> built 52 | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=crip; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shh / raffi | 470/500, 140; 0 / 1 | source GF Sing ×156 -> built 156 | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=crip; layers=1; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shhr / raffi | 470/500, 140; 0 / 1 | source GF Sing ×156 -> built 156 | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=crip; layers=1; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shlanshlan / normal | 215/372, 90; 0 / 22 | source GF Sing ×47 -> built 47 | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=crunch; layers=1; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shlasher / normal | 391/329, 179; 0 / 20 | no non-default type observed | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=jeff; layers=1; scene cues=0; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| sholyfuckimgonnashum / normal | 241/244, 95; 0 / 31 | source Alt Animation ×17 -> built 17; source GF Sing ×109 -> built 109; source No Animation ×16 -> built 16 | Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rer; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| sholyfuckimgonnashum / raffi | 192/210, 69; 1 / 41 | source Alt Animation ×6 -> built 6; source GF Sing ×74 -> built 74 | Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rer; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| sholyfuckimgonnashumr / raffi | 192/210, 69; 1 / 41 | source Alt Animation ×6 -> built 6; source GF Sing ×74 -> built 74 | Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rer; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=2; credits=metadata, credit events=1 |
| shungover / normal | 271/285, 45; 12 / 31 | no non-default type observed | Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Play Animation ×3 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×1 [native; song.events]; Set Cam Zoom ×8 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rafg; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shungover / raffi | 173/565, 137; 15 / 27 | source GF Sing ×37 -> built 37 | <blank> ×1 [ignored; report] (Blank source event.); Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Image Flash ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.); Play Animation ×7 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×1 [native; song.events]; Set Cam Zoom ×7 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rafg; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shungoverr / normal | 173/565, 137; 16 / 27 | source GF Sing ×37 -> built 37 | <blank> ×1 [ignored; report] (Blank source event.); Change Character ×3 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Image Flash ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.); Play Animation ×8 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×1 [native; song.events]; Set Cam Zoom ×7 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rafg; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shungoverr / raffi | 173/565, 137; 15 / 27 | source GF Sing ×37 -> built 37 | <blank> ×1 [ignored; report] (Blank source event.); Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Image Flash ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.); Play Animation ×7 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×1 [native; song.events]; Set Cam Zoom ×7 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=rafg; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |
| shwardance / normal | 349/441, 15; 41 / 31 | no non-default type observed | Add Camera Zoom ×41 [native; song.events]; Frenemy Song Credit ×1 [supported-port; local-runtime] (Per-song paper art with artist, charter and coder credits.); Image Flash ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=dombedroom; layers=1; scene cues=1; media cues=0; text-named events=Frenemy Song Credit; presentation=- (0 sprites); audio=3; credits=metadata, credit events=1 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `characters/ritz.lua`: onCreate.
- `custom_events/Bluescreen.lua`: onCreate, onUpdatePost, onEvent, onTimerCompleted.
- `custom_events/Cam_Both.lua`: onCreatePost, onEvent.
- `custom_events/Chroma_Video.lua`: onUpdatePost, onEvent, onTimerCompleted, onTweenCompleted.
- `custom_events/Cinematics (With HUD).lua`: onCreatePost, onEvent.
- `custom_events/Duet Cam.lua`: onCreatePost, onEvent.
- `custom_events/Fade UI.lua`: onEvent.
- `custom_events/Flash Camera.lua`: onEvent.
- `custom_events/Frenemy Song Credit.lua`: onCreatePost, onUpdate, onEvent, onTimerCompleted.
- `custom_events/Health Limit.lua`: onCreate, onEvent, goodNoteHit, onTimerCompleted.
- `custom_events/Image Flash.lua`: onEvent.
- `custom_events/LinearAlphaBF.lua`: onEvent.
- `custom_events/LinearAlphaOPT.lua`: onEvent.
- `custom_events/Mario_Start.lua`: onCreate, onUpdatePost, onEvent, onTimerCompleted.
- `custom_events/Set Cam Zoom.lua`: onEvent, onTweenCompleted.
- `custom_events/Set_Cam_Zoom.lua`: onEvent, onTweenCompleted.
- `custom_events/bopnospin.lua`: onEvent, onTweenCompleted.
- `custom_events/boppin.lua`: onBeatHit, onEvent, onTimerCompleted, onTweenCompleted.
- `custom_events/change_stage.lua`: onEvent.
- `custom_events/creditsMC.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `custom_events/minecraftChat.lua`: onEvent, onTimerCompleted.
- `custom_events/mirrorAngle.lua`: onEvent.
- `custom_events/mirrorZoom.lua`: onEvent.
- `custom_events/msgWindow.lua`: onEvent.
- `data/Final.lua`: onCreate, onUpdate.
- `data/Shatan/fliparrows.lua`: onCreatePost.
- `data/Shatan/script.lua`: onCreate, onUpdate.
- `data/Shatan/shatanScript.lua`: onCreate, onCreatePost, onUpdate, onUpdatePost, onBeatHit, opponentNoteHit.
- `data/Shatan/test.lua`: onCreatePost.
- `data/Shatanr/fliparrows.lua`: onCreatePost.
- `data/Shatanr/script.lua`: onCreate, onUpdate.
- `data/Shatanr/shatanScript.lua`: onCreate, onCreatePost, onUpdate, onUpdatePost, onBeatHit, opponentNoteHit.
- `data/Shh/Middlescroll.lua`: onCreatePost.
- `data/Shh/cam.lua`: onUpdate.
- `data/Shh/shadermaybe.lua`: onCreatePost.
- `data/Shh/vicroy.lua`: onCreatePost, noteMiss, onTimerCompleted, onEndSong.
- `data/Shh/yyyaaahahaha.lua`: onCreate, onUpdatePost, onTimerCompleted, onTweenCompleted.
- `data/Shhr/Middlescroll.lua`: onCreatePost.
- `data/Shhr/Pause Menu Break.lua`: onUpdate, onUpdatePost, onTimerCompleted, onTweenCompleted.
- `data/Shhr/cam.lua`: onUpdate.
- `data/Shhr/rain.lua`: onCreate, onUpdate.
- `data/Shhr/shadermaybe.lua`: onCreatePost.
- `data/Shhr/vicroy.lua`: onCreatePost, noteMiss, onTimerCompleted, onEndSong.
- `data/Shhr/yyyaaahahaha.lua`: onCreate, onUpdatePost, onTimerCompleted, onTweenCompleted.
- `data/Shivenightsatfreddys/video.lua`: onBeatHit.
- `data/Shlumped/script.lua`: onCreate, onUpdate, onTweenCompleted.
- `data/Shnightmare/script.lua`: onTimerCompleted.
- `data/Shungover/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/Shungover/video.lua`: onBeatHit.
- `data/Shungoverr/goldenraffi.lua`: onCreatePost, onBeatHit, onTweenCompleted.
- `data/Shungoverr/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/Shwifebeater/MinecraftFunkinHUD.lua`: onCreatePost, onUpdate, onUpdatePost, noteMiss, onTimerCompleted, onTweenCompleted.
- `data/asojl.lua`: onGameOver.
- `data/fortnite.hx`: onCreatePost, onUpdate.
- `data/introText.lua`: onCreatePost, onUpdate.
- `data/shaderScript.lua`: onCreate, onCreatePost.
- `data/shaker/KE1.2_HUD.lua`: onCreate, onCreatePost, onUpdatePost, opponentNoteHit.
- `data/shaker/gameoverstate.lua`: onCreate, onUpdatePost, onGameOver.
- `data/shaker/introScreen.lua`: onCreate, onTimerCompleted, onTweenCompleted.
- `data/shelixir/script.lua`: onCreate, onUpdate, onTweenCompleted.
- `data/shelixirr/script.lua`: onCreate, onUpdate, onTweenCompleted.
- `data/shlanshlan/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/shlasher/shadermaybe.lua`: onCreatePost.
- `data/shoestring/FRENEMY_UI.lua`: onCreatePost, onUpdatePost.
- `data/sholyfuckimgonnashum/JJ.lua`: onCreate, onBeatHit, onEvent, goodNoteHit, opponentNoteHit, noteMiss.
- `data/sholyfuckimgonnashum/cat.lua`: onCreatePost, onUpdatePost.
- `data/sholyfuckimgonnashum/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/sholyfuckimgonnashum/schmovingChar.lua`: onCreatePost, onUpdate, opponentNoteHit.
- `data/sholyfuckimgonnashum/video.lua`: onBeatHit.
- `data/sholyfuckimgonnashumr/cat.lua`: onCreatePost, onUpdatePost.
- `data/sholyfuckimgonnashumr/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/sholyfuckimgonnashumr/schmovingChar.lua`: onCreatePost, onUpdate, opponentNoteHit.
- `data/sholyfuckimgonnashumr/video.lua`: onBeatHit.
- `data/shranny/sugar.hx`: onCreate, onCreatePost, onUpdatePost, onBeatHit, onGameOver.
- `data/shtigma/fliparrows.lua`: onCreatePost.
- `data/shtigma/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `data/shtigma/shadermaybe.lua`: onCreatePost, onUpdate.
- `data/so_retro_border_i_guess.lua`: onCreatePost, onUpdatePost.
- `scripts/ChangeWindowIcon.lua`: onCreate.
- `scripts/FRENEMY_UI.lua`: onCreatePost, onUpdatePost.
- `scripts/GhostNoteRewrite.hx`: onCreatePost, onUpdate, onEvent, goodNoteHit, opponentNoteHit.
- `scripts/antibucksrepelant.lua`: onCreate.
- `scripts/basegamenoteanim.lua`: onCreatePost, goodNoteHit, opponentNoteHit.
- `scripts/catchup.hx`: onUpdate.
- `scripts/clocktime.lua`: onCreate, onCreatePost, onUpdate, onBeatHit, onEndSong.
- `scripts/goldenraffi.lua`: onCreatePost, onBeatHit, onTweenCompleted.
- `scripts/hpdrain.lua`: opponentNoteHit.
- `scripts/nochart.lua`: onCreatePost, onUpdatePost.
- `scripts/pause.lua`: onCreatePost, onUpdatePost.
- `scripts/pausesongcustom.lua`: onCreatePost.
- `scripts/thuing.lua`: onCreatePost.
- `stages/aub.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/blergh.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/crip.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/crunch.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/dombedroom.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/dream.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/head.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/jeff.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/lyndark.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/lynmall.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/night.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/nineeleven.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/popeyes.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/pure.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/rafg.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/rer.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/satan.lua`: onCreate.
- `stages/sh95.lua`: onCreate.
- `stages/shaker.lua`: onCreate.
- `stages/shitass.lua`: onCreate.
- `stages/shive.lua`: onCreate.
- `stages/shtickyicky.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/shtig.lua`: onCreate, onUpdate, onUpdatePost.
- `stages/skatepark.lua`: onCreate, onCreatePost, onUpdate, onUpdatePost.
- `stages/sugarshit.lua`: onCreate, onUpdate.

### GameoverseImport (FNF x Gameoverse)

Source: `FNF x Gameoverse` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 1 difficulty charts.
Source scripts: 16 inventoried; 16 callback/stage review candidates by static name scan; 16 resolved and 16 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| game-guardians / normal | 581/527, 286; 1440 / 42 | source Alt Animation ×9 -> built 9 | Cam Speed ×5 [native; song.events]; Camera Follow Pos ×2 [partial-port; song.camEvents] (Forced stage coordinates hold the center camera until released.); Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Cinematics ×4 [partial-port; song.events] (Underlay bars and a HUD fade keep the note lanes visible.); Flash Camera ×1 [native; song.events]; Hey! ×1 [native; song.events]; ModchartBounce ×2 [partial-port; song.events] (The HUD bounces on each beat. Separate icon motion depends on the active HUD.); Play Animation ×11 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Cam Zoom ×4 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/game-guardians/countdown.lua'}; stage=stage2; layers=6; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `bin/mods/GameOverse/custom_events/Cam Speed.lua`: onEvent.
- `bin/mods/GameOverse/custom_events/Camera Set Target.lua`: onEvent, goodNoteHit, opponentNoteHit.
- `bin/mods/GameOverse/custom_events/Cinematics.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/GameOverse/custom_events/Flash Camera.lua`: onEvent.
- `bin/mods/GameOverse/custom_events/ModchartBounce.lua`: onCreatePost, onBeatHit, onEvent, onTweenCompleted.
- `bin/mods/GameOverse/custom_events/Set Cam Zoom.lua`: onEvent, onTweenCompleted.
- `bin/mods/GameOverse/custom_events/smooth_camera_zoom.lua`: onEvent.
- `bin/mods/GameOverse/data/game-guardians/countdown.lua`: onCreate.
- `bin/mods/GameOverse/data/game-guardians/cutscene.lua`: stage/data path match.
- `bin/mods/GameOverse/data/game-guardians/dad.lua`: onBeatHit.
- `bin/mods/GameOverse/data/game-guardians/effects.lua`: onCreatePost, onStepHit.
- `bin/mods/GameOverse/data/game-guardians/fondo.lua`: onBeatHit.
- `bin/mods/GameOverse/data/game-guardians/health drain.lua`: opponentNoteHit.
- `bin/mods/GameOverse/data/game-guardians/personajes.lua`: onStepHit, onBeatHit.
- `bin/mods/GameOverse/data/game-guardians/script.lua`: onStepHit, opponentNoteHit.
- `bin/mods/GameOverse/stages/stage2.lua`: onCreate.

### ImportedMod (Gumballs)

Source: `FNFModTest (Uses Codename Engine)` (Codename); converter `codename_to_afn.py` 1.8.10; 8 difficulty charts.
Source scripts: 31 inventoried; 5 callback/stage review candidates by static name scan; 31 resolved and 31 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| backrooms / normal | 270/266, 105; 0 / 26 | no non-default type observed | Camera Movement ×25 [native; song.camEvents] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=backrooms; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |
| ena / normal | 309/311, 231; 0 / 28 | no non-default type observed | Camera Movement ×34 [native; song.camEvents + coalesced] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=ena; layers=3; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| firebrand / normal | 296/235, 9; 4 / 14 | no non-default type observed | BPM Change ×1 [native; bpmChanges]; Camera Modulo Change ×2 [native; song.events]; Camera Movement ×14 [native; song.camEvents]; HScript Call ×11 [partial-port; local-runtime] (Reviewed crowd beat modes, burst art, gun sound and 3D opponent return; original tank-character animations require a matching rig.); Play Animation ×2 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=tank; layers=6; scene cues=2; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| funk101 / normal | 388/362, 45; 0 / 16 | no non-default type observed | Camera Movement ×16 [native; song.camEvents] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=highschool; layers=6; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |
| memory-card / normal | 467/461, 474; 0 / 39 | no non-default type observed | Camera Movement ×78 [native; song.camEvents + superseded + coalesced] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=room; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| oh-brother / normal | 338/349, 123; 2 / 25 | no non-default type observed | BPM Change ×1 [native; bpmChanges]; Camera Movement ×26 [native; song.camEvents + coalesced]; Scroll Speed Change ×2 [native; song.events] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=bro; layers=8; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |
| paco / normal | 320/225, 38; 0 / 16 | no non-default type observed | Camera Movement ×16 [native; song.camEvents] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=philly; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| snowed-in / normal | 243/355, 83; 3 / 25 | no non-default type observed | Camera Modulo Change ×3 [native; song.events]; Camera Movement ×24 [native; song.camEvents] | no manifest rules | countdown=pack metadata, assets 11/11 present; stage=snowdin; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `data/stages/backrooms.hx`: stage/data path match.
- `data/stages/ena.hx`: stage/data path match.
- `data/stages/highschool.hx`: stage/data path match.
- `data/stages/philly.hx`: stage/data path match.
- `data/stages/tank.hx`: stage/data path match.

### KoraImport (Vs Kora)

Source: `assets` (Codename); converter `codename_to_afn.py` 1.8.10; 4 difficulty charts.
Source scripts: 35 inventoried; 8 callback/stage review candidates by static name scan; 35 resolved and 35 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| da-pulse-fox / hard | 1500/1500, 413; 316 / 681 | declared mi pene | Add Camera Zoom ×21 [native; song.events]; Camera Flash ×124 [native; song.events]; Camera Position ×680 [native; song.camEvents]; Camera Zoom ×90 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=kora we; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| love-flower / hard | 840/840, 144; 89 / 264 | no non-default type observed | Add Camera Zoom ×34 [native; song.events]; Camera Flash ×11 [native; song.events]; Camera Position ×263 [native; song.camEvents]; Camera Zoom ×44 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=kora we; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| not-triple-times / hard | 705/687, 234; 45 / 3 | no non-default type observed | Camera Flash ×6 [native; song.events]; Camera Position ×2 [native; song.camEvents]; Camera Zoom ×34 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=kora we; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| sum-dubstep-with-beep / hard | 807/809, 324; 139 / 328 | no non-default type observed | Add Camera Zoom ×35 [native; song.events]; Camera Flash ×76 [native; song.events]; Camera Position ×328 [native; song.camEvents + superseded]; Camera Zoom ×27 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=kora we; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `data/discord.hx`: onGameOver.
- `data/stages/limo.hx`: stage/data path match.
- `data/stages/mall-evil.hx`: stage/data path match.
- `data/stages/philly.hx`: stage/data path match.
- `data/stages/school-evil.hx`: stage/data path match.
- `data/stages/school.hx`: stage/data path match.
- `data/stages/spooky.hx`: stage/data path match.
- `data/stages/tank.hx`: stage/data path match.

### MesmerizedImport (Mesmerized)

Source: `mesmerized` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 1 difficulty charts.
Source scripts: 61 inventoried; 61 callback/stage review candidates by static name scan; 61 resolved and 61 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| mesmerized / mesmerized | 434/349, 146; 2552 / 14 | source GF Sing ×3 -> built 3; source GoFasttrolled ×144 -> built 144; source No Animation ×19 -> built 19; source SwicthYtrolled ×41 -> built 41 | Add Camera Zoom ×32 [native; song.events]; Blammed Lights ×1 [native; song.events]; CInematics (with HUD) ×5 [ignored; report] (The supplied handler compares the event name case-sensitively and ignores this spelling.); CamBoomSpeed ×7 [native; song.events]; Camera Switch ×1 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); Change Character ×8 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Change Scroll Speed ×5 [native; song.events]; Cinematics (With HUD) ×4 [partial-port; song.events] (Underlay bars follow the source height and duration. The original bar color is omitted.); HUD Bounce ×4 [partial-port; song.events] (Samples the alternating back-out tilt. The HUD zoom follows the original beat strength.); Hide_HealthBar ×1 [partial-port; song.events] (Hides the HUD as a group.); NewBounceHUD ×4 [partial-port; song.events] (Samples the half-beat vertical tweens on both the note lanes and the HUD.); Play Sound ×4 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.); Set Cam Zoom ×70 [native; song.events]; onBeat ×3 [partial-port; local-runtime] (Restarts idle tracks on each beat while enabled; singing and action tracks keep playing.) | no manifest rules | countdown=no pack-specific metadata; stage=back; layers=1; scene cues=4; media cues=4; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `Mesmerized/custom_events/Alt Flash Camera.lua`: onEvent.
- `Mesmerized/custom_events/Alter Visibility.lua`: onUpdate, onEvent.
- `Mesmerized/custom_events/Blammed Lights.lua`: onCreatePost, onEvent.
- `Mesmerized/custom_events/BotPlay.lua`: onEvent.
- `Mesmerized/custom_events/CInematics (with HUD).lua`: onCreatePost, onEvent.
- `Mesmerized/custom_events/CamBoomSpeed.lua`: onBeatHit, onEvent.
- `Mesmerized/custom_events/Camera Flash.lua`: onEvent, onTweenCompleted.
- `Mesmerized/custom_events/Camera Set Target.lua`: onEvent, goodNoteHit, opponentNoteHit.
- `Mesmerized/custom_events/Camera Switch.lua`: onEvent.
- `Mesmerized/custom_events/Camera Twist.lua`: onStepHit, onBeatHit, onEvent.
- `Mesmerized/custom_events/CameraZoom V2.lua`: onEvent, onTweenCompleted.
- `Mesmerized/custom_events/CameraZoom.lua`: onEvent.
- `Mesmerized/custom_events/Change Note Skin.lua`: onCreate, onCreatePost, onEvent.
- `Mesmerized/custom_events/Change Note Splashes.lua`: onCreatePost, onUpdatePost, onEvent.
- `Mesmerized/custom_events/Change Scrolltype.lua`: onCreate, onCreatePost, onUpdate, onUpdatePost, onBeatHit, onEvent.
- `Mesmerized/custom_events/Cinematics.lua`: onCreate, onUpdate, onEvent.
- `Mesmerized/custom_events/Erect Flash.lua`: onEvent.
- `Mesmerized/custom_events/Extra Cam Zoom.lua`: onEvent.
- `Mesmerized/custom_events/Fast Cam Zoom.lua`: onEvent.
- `Mesmerized/custom_events/Flash Camera.lua`: onEvent.
- `Mesmerized/custom_events/Flash.lua`: onEvent.
- `Mesmerized/custom_events/HUD Bounce.lua`: onBeatHit, onEvent.
- `Mesmerized/custom_events/Hide_HealthBar.lua`: onEvent.
- `Mesmerized/custom_events/Lyrics_BF.lua`: onEvent, onTweenCompleted.
- `Mesmerized/custom_events/MoveArrowsSwap.lua`: onEvent.
- `Mesmerized/custom_events/MoveArrowsToMiddle.lua`: onEvent.
- `Mesmerized/custom_events/NewBounceHUD.lua`: onUpdate, onStepHit, onEvent.
- `Mesmerized/custom_events/Note Fade.lua`: onEvent.
- `Mesmerized/custom_events/OpponentNotesFade.lua`: onEvent.
- `Mesmerized/custom_events/Play Sound.lua`: onEvent.
- `Mesmerized/custom_events/Set Cam Zoom.lua`: onEvent, onTweenCompleted.
- `Mesmerized/custom_events/Set Text.lua`: onEvent.
- `Mesmerized/custom_events/Toggle Special Trail.lua`: onCreate, onEvent, goodNoteHit, opponentNoteHit, onTweenCompleted.
- `Mesmerized/custom_events/Unown.lua`: onCreate, onUpdate, onUpdatePost, onEvent, onTimerCompleted.
- `Mesmerized/custom_events/badapplelol.lua`: onEvent.
- `Mesmerized/custom_events/bounce.lua`: onEvent.
- `Mesmerized/custom_events/health.lua`: opponentNoteHit.
- `Mesmerized/custom_events/lyrics.lua`: onCreate, onUpdate, onEvent.
- `Mesmerized/custom_events/no more hud moment.lua`: onEvent.
- `Mesmerized/custom_events/note dance.lua`: onUpdate.
- `Mesmerized/custom_events/shadowevent.lua`: onUpdate, onEvent, goodNoteHit, opponentNoteHit, onTweenCompleted.
- `Mesmerized/custom_events/silhouette.lua`: onEvent.
- `Mesmerized/custom_events/spin bump camera.lua`: onEvent.
- `Mesmerized/custom_events/stage test.lua`: onEvent.
- `Mesmerized/custom_events/txtevent.lua`: onCreatePost, onUpdatePost, onEvent.
- `Mesmerized/custom_notetypes/GoFast.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/GoFasttrolled.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/Goback.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/MissNote.lua`: onCreatePost, onUpdate.
- `Mesmerized/custom_notetypes/Swicth.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/Swicth2.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/SwicthY.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/SwicthYtrolled.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/Swicthnormal.lua`: onCreatePost, onUpdatePost.
- `Mesmerized/custom_notetypes/mimi.lua`: onCreate.
- `Mesmerized/custom_notetypes/osu.lua`: onCreate, onUpdatePost.
- `Mesmerized/custom_notetypes/p2o.lua`: onCreate.
- `Mesmerized/custom_notetypes/plr3.lua`: stage/data path match.
- `Mesmerized/scripts/Instant.lua`: onCreate, onMoveCamera.
- `Mesmerized/scripts/charDance.lua`: onCreatePost, onUpdatePost, onBeatHit, onEvent, goodNoteHit, opponentNoteHit, onTimerCompleted.
- `Mesmerized/stages/back.lua`: onCreate.

### MikuImport (Miku x Slenderfan)

Source: `Miku x Slenderfan` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 1 difficulty charts.
Source scripts: 13 inventoried; 13 callback/stage review candidates by static name scan; 13 resolved and 13 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| stalker-a-idol-miku-mix / hard | 343/490, 96; 1834 / 48 | source GF Sing ×147 -> built 147 | Cam Boom Speed ×15 [partial-port; song.events] (Uses the beat pulses. The extra pulse conditional on live zoom is omitted.); Cam Zoom Tween ×2 [native; song.events]; Camera Switch ×1 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); Change Character ×9 [unsupported; local-runtime] (All characters use the same transparent health icon.); Custom Flash ×3 [native; song.events]; Flash Camera ×8 [native; song.events]; IntroMusic ×2 [partial-port; song.events] (Shows the credit text as a timed subtitle.); Kaboom ×5 [partial-port; song.events] (Samples the alternating tilt and offsets on each beat and resets them on release.); TooSlowFlashinShit ×169 [partial-port; song.events] (A half-opacity dark pulse follows each static toggle. The pack supplies no buzz sound.); foto ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.); playVideo ×1 [supported-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification.) | no manifest rules | countdown=no pack-specific metadata, song override {'skip': True, 'source': 'data/Stalker-a-Idol-miku-mix/skipCountdown.lua'}; stage=M; layers=1; scene cues=97; media cues=2; text-named events=IntroMusic; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `custom_events/Cam Boom Speed.lua`: onBeatHit, onEvent, onEndSong.
- `custom_events/Cam Zoom Tween.lua`: onEvent.
- `custom_events/Camera Switch.lua`: onEvent.
- `custom_events/Custom Flash.lua`: onEvent.
- `custom_events/Flash Camera.lua`: onEvent.
- `custom_events/Kaboom.lua`: onStepHit, onBeatHit, onEvent.
- `custom_events/TooSlowFlashinShit.lua`: onCreate, onUpdate, onEvent, onTimerCompleted.
- `custom_events/foto.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `custom_events/playVideo.lua`: onEvent.
- `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`: onCreate.
- `scripts/doublenoteghost.lua`: goodNoteHit, opponentNoteHit, onTweenCompleted.
- `scripts/events.lua`: onCreate, onEvent, onTimerCompleted.
- `stages/M.lua`: onCreate.

### NocturnalImport (Nocturnal Protocol (Fan Recreation))

Source: `nocturnal_protocol_fan_recreation_1_` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 1 difficulty charts.
Source scripts: 11 inventoried; 11 callback/stage review candidates by static name scan; 11 resolved and 11 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| nocturnal-protocol / hard | 533/445, 166; 1076 / 1 | source CustardNote ×10 -> built 10; source No Animation ×5 -> built 5 | Add Camera Zoom ×431 [native; song.events]; BlackScreen ×30 [native; song.events]; CamSwing ×2 [partial-port; song.events] (Samples the stage's sine rotation at eight updates per second.); Change Character ×12 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Change Scroll Speed ×6 [native; song.events]; CharSwing ×2 [partial-port; song.events] (Tilts the stage in place of the separate characters and forest sprites.); Play Animation ×6 [native; song.events] (Playback requires a compatible animation on the selected character.); PopUp ×8 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A one-second underlay flash marks the fading sprite.); Screamers ×4 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. Dark pulses mark the beat changes between random images.); Tinky ×1 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A zoom pulse marks the growing sprite.); TinkyScreamer ×17 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A 50 ms underlay flash marks the image cue.) | custard (loader source reference), hideOpponent (no direct loader reference) | countdown=no pack-specific metadata; stage=Forest; layers=1; scene cues=95; media cues=90; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`: onCreate, onEvent.
- `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`: onUpdate, onEvent.
- `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`: onUpdate, onBeatHit, onEvent.
- `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`: onEvent, onTweenCompleted.
- `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`: onCreate, onBeatHit, onEvent.
- `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`: onEvent, onTweenCompleted.
- `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`: onCreate, onEvent, onTimerCompleted.
- `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`: onCreate, onCreatePost, onUpdate, onStepHit, goodNoteHit, onTimerCompleted.
- `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`: onUpdatePost, opponentNoteHit.
- `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`: onCreate, onCreatePost.
- `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`: onCreate, onCreatePost, onUpdate, onStepHit, onBeatHit, opponentNoteHit, onTweenCompleted.

### OtherfloorImport (Otherfloor)

Source: `otherfloor` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 6 difficulty charts.
Source scripts: 217 inventoried; 217 callback/stage review candidates by static name scan; 217 resolved and 217 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| bubble / swag | 156/131, 18; 1 / 228 | source No Animation ×10 -> built 10 | Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=buck 2; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| chickensandwich / buck | 0/329, 189; 1 / 336 | no non-default type observed | Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/chickensandwich/SkipCountdown.lua'}; stage=chickensandwich; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| kiwi / shuzakimix | 143/129, 105; 0 / 219 | source GF Sing ×77 -> built 77 | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=buck; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| n3ru / teto | 339/280, 152; 5 / 386 | no non-default type observed | Cam Zoom Tween ×2 [native; song.events]; Camera Switch ×2 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=buck 2; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| pepe / pepe | 100/103, 54; 0 / 199 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=buck 2; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| romitoaethos / old | 835/817, 353; 0 / 1353 | no non-default type observed | none reported | drain (loader source reference) | countdown=pack metadata, assets 7/7 present; stage=buck 2; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `bin/mods/otropiso april fools/custom_events/Alter Camera Bop.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Arrow flip.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/BG Flash.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/BeatBopNotes.lua`: onStepHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Bg change.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Black Flash.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Black Stuff.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Black screen.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/BlackBGSlide.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/BlackBars.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Blammed Lights.lua`: onCreate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/BlochyZoom.lua`: onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Bobsponge Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Bopping HUD.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Bounce Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cam Boom Speed.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cam Zoom Tween.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Cam_Zoom_Tween.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Camera Flash.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Camera Set Target.lua`: onEvent, goodNoteHit, opponentNoteHit.
- `bin/mods/otropiso april fools/custom_events/Camera Switch.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Camera360.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Cave 2 Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cave Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Center Camera.hscript`: stage/data path match.
- `bin/mods/otropiso april fools/custom_events/Change Scrolltype.lua`: onCreatePost, onUpdatePost, onEvent, onGameOver, onEndSong.
- `bin/mods/otropiso april fools/custom_events/ChangeBarSize.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/ChangeSecondaryCharacter.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Character Camera Zoom.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Chomatic Riser.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Chroma_Video.lua`: onUpdatePost, onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Cinema Bars.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinema_Bars.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics (No HUD).lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics (OverLap).lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics (Still Strum).lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics (UnderLap).lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics (With HUD).lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Cinematics.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/CreditsTitle.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/CustomVid.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/CutsceneFadeOut.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/CutsceneZoomIn.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Darken Stage.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Fade Screen.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Fade UI Complete.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Fade UI.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/FinalZoomRR.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Flash Camera Black.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Flash Camera.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Floating Arrows.lua`: onStepHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Fuck Your Health.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Funny Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Genesis.lua`: onCreatePost, onUpdate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Glitch Toggle.lua`: onUpdate, onUpdatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Goodbye Hud.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/HUDandNotesgoneSmoothly.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Health Drain.lua`: onEvent, opponentNoteHit.
- `bin/mods/otropiso april fools/custom_events/HideUI.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Hud Fade.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Image Appearance.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Image Appearance2.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Image Flash.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Kaboom.lua`: onStepHit, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/LeftScroll.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Light.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Lua_Spotlight.lua`: onCreatePost, onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/LuigiMove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Lyrics BF Side.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Lyrics Opp Side.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Majin spin.lua`: onUpdate, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/MarioMove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Middle.lua`: onCreate.
- `bin/mods/otropiso april fools/custom_events/Middlescroll.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Missingno Glitch.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Missingno.lua`: onUpdate, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/MoveArrowsToMiddle.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Moving Arrows.lua`: onStepHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Must Press Swap.lua`: onCreate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Note Scroll Type.lua`: onUpdate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/NoteBump.lua`: onUpdate, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Opponent Notes Right Side.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/OpponentMove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/PhillyGlowLua.lua`: onCreate, onCreatePost, onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Pico Glitch Event.lua`: onCreate, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Pixel Zoom.lua`: onCreatePost, onUpdate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Play Sound.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/PlayAsDad.lua`: onCreatePost, onUpdate, onStepHit, onEvent, goodNoteHit, opponentNoteHit, noteMiss, onTimerCompleted, onGameOver.
- `bin/mods/otropiso april fools/custom_events/PlaySoundEvent.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/PlayerMove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Reactor Beep.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Rebounced.lua`: onBeatHit, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Red Flash Camera.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Red Stuff.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/RedVG.lua`: onCreate, onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Replace stage layer.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/RestoreCamera.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/RobberyFliplol.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/ScreenPos.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/ScreenRot.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/ScreenRotCam.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Set Cam Zoom.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Set Camera Shader.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Set Camera Target.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Shader Glitch.lua`: onCreatePost, onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Slow Zoom.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/SonicJumpscare.lua`: onCreatePost, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Spatula Mechanic.lua`: onCreate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Spawn Dark BG.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Sprite Removal.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Sprite Shader.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/Squid Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Swap Strums.lua`: stage/data path match.
- `bin/mods/otropiso april fools/custom_events/Swap_Strums.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Toggle Eyesores.lua`: onUpdate, onUpdatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/Toggle Ring Mechanic.lua`: stage/data path match.
- `bin/mods/otropiso april fools/custom_events/Toggle Trail.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/Toggle_Eyesores.lua`: onUpdate, onUpdatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/TrayNotifier.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/UI Fade.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/UIbounce.lua`: onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/UIbounceBeat.lua`: onBeatHit, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/Video Player.lua`: onCreate, onStepHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Warning.lua`: onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/WindowMove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Wolfensponge Camera Notes.lua`: onUpdate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/Zoom Camera.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/Zoom.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/animatedbgchange.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/arrowswap.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/background change torrent.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/badapplelol.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/balls.lua`: stage/data path match.
- `bin/mods/otropiso april fools/custom_events/beattobeattheblock.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/bgremove.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/black bg.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/bluscreen.lua`: onCreate, onCreatePost, onEvent, onTimerCompleted, onGameOver, onEndSong.
- `bin/mods/otropiso april fools/custom_events/bopOnBeat.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/bopgame.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/bopgameCustom.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/bopgameslow.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/bump-bg.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/camFocus.lua`: onEvent, onMoveCamera.
- `bin/mods/otropiso april fools/custom_events/cambump.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/cameraFlash.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/cg_lights.lua`: onEvent, goodNoteHit, opponentNoteHit, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/change.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/changeCamShader.lua`: onCreate, onUpdatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/cutcut.lua`: stage/data path match.
- `bin/mods/otropiso april fools/custom_events/duet.lua`: onEvent, goodNoteHit, opponentNoteHit.
- `bin/mods/otropiso april fools/custom_events/duostuff.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/epicZoom.lua`: onCreate, onEvent, onTimerCompleted, onTweenCompleted.
- `bin/mods/otropiso april fools/custom_events/fade white.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/fade.lua`: onCreate, onStepHit.
- `bin/mods/otropiso april fools/custom_events/fadeout.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/fadeoutother.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/flash.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/focus.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/funny.lua`: onStepHit, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/glitchy.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/healthlmao.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/hud flip.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/imageFlash.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/lyrics.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/lyricsbigred.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/movewindow.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/msgWindow.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/noteHitCamMove.lua`: onUpdate, onEvent, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `bin/mods/otropiso april fools/custom_events/noteskinchange.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/noteskinchangeOPPT.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/onBeat.lua`: onCreatePost, onUpdatePost, onBeatHit, onEvent, goodNoteHit, opponentNoteHit, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/playCutscene.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/playVideoBG.lua`: onCreate, onUpdate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/playVideoGame.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/playVideoHUD.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/popup.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/pow.lua`: onCreate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/red flash camera yellow.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/screenRotBeat.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/screenRotBeatX0.5.lua`: onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/shakey arrows.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/smallercred.lua`: onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/sruare.lua`: onCreate, onBeatHit, onEvent.
- `bin/mods/otropiso april fools/custom_events/stage test.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/static-fatal.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/static.lua`: onCreate, onEvent, onTimerCompleted.
- `bin/mods/otropiso april fools/custom_events/staticshit.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/subtitles.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/sus.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/takethedead.lua`: onCreatePost, onEvent.
- `bin/mods/otropiso april fools/custom_events/takethedeadmanually.lua`: onEvent.
- `bin/mods/otropiso april fools/custom_events/updownupdownevent.lua`: onUpdate, onEvent.
- `bin/mods/otropiso april fools/custom_events/what.lua`: onCreate, onEvent.
- `bin/mods/otropiso april fools/custom_events/zCameraFix.lua`: onCreatePost, onUpdatePost.
- `bin/mods/otropiso april fools/custom_events/zoom out.lua`: onEvent.
- `bin/mods/otropiso april fools/data/chickensandwich/SkipCountdown.lua`: onCreate, onCreatePost.
- `bin/mods/otropiso april fools/data/chickensandwich/cutscene.lua`: onCreate, onStepHit.
- `bin/mods/otropiso april fools/data/romitoaethos/healthdrain.lua`: opponentNoteHit.
- `bin/mods/otropiso april fools/scripts/BotPlay Script.lua`: onCreate, onUpdate.
- `bin/mods/otropiso april fools/scripts/CamMove.lua`: onUpdatePost.
- `bin/mods/otropiso april fools/scripts/Camera Switch.lua`: onEvent.
- `bin/mods/otropiso april fools/scripts/FS.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/NoteBump.lua`: onUpdate, onEvent, onTweenCompleted.
- `bin/mods/otropiso april fools/scripts/PlayVideo.hx`: onEvent, onGameOver, onEndSong.
- `bin/mods/otropiso april fools/scripts/RPC.lua`: onCreate, onUpdate, onEndSong.
- `bin/mods/otropiso april fools/scripts/WindowColorMode.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/applicationname.lua`: onCreate, onUpdate.
- `bin/mods/otropiso april fools/scripts/camGameWhite.lua`: onCreate.
- `bin/mods/otropiso april fools/scripts/fps.lua`: onCreate, onUpdate.
- `bin/mods/otropiso april fools/scripts/framerate.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/hud.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/movecam.lua`: onUpdate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onMoveCamera.
- `bin/mods/otropiso april fools/scripts/pause.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/putmeinscriptsfolder.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/ui.lua`: onCreatePost.
- `bin/mods/otropiso april fools/scripts/zCameraFix.lua`: onCreate, onUpdate, onUpdatePost.
- `bin/mods/otropiso april fools/stages/buck 2.lua`: onCreate.

### PibbyImport (Pibby Rescripted)

Source: `Pibby Rescript (PC)` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 3 difficulty charts.
Source scripts: 16 inventoried; 16 callback/stage review candidates by static name scan; 16 resolved and 16 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| blueballed / normal | 981/818, 383; 481 / 60 | source Alt Animation ×189 -> built 189; source GF Sing ×2 -> built 2; source Hey! ×2 -> built 2; source alt2 ×92 -> built 92 | Camera zoom with tween ×111 [native; song.events]; Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); Play Animation ×6 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); camera_target ×37 [native; song.camEvents + coalesced]; flash ×11 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/blueballed/Intro.lua'}; stage=bfbg; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| blueballed / easy | 888/733, 357; 481 / 60 | source Alt Animation ×147 -> built 147; source GF Sing ×2 -> built 2; source Hey! ×1 -> built 1; source alt2 ×85 -> built 85 | Camera zoom with tween ×111 [native; song.events]; Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); Play Animation ×6 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); camera_target ×37 [native; song.camEvents + coalesced]; flash ×11 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/blueballed/Intro.lua'}; stage=bfbg; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| blueballed / hard | 1027/877, 393; 481 / 60 | source Alt Animation ×221 -> built 221; source GF Sing ×2 -> built 2; source Hey! ×2 -> built 2; source alt2 ×99 -> built 99 | Camera zoom with tween ×111 [native; song.events]; Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); Play Animation ×6 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); camera_target ×37 [native; song.camEvents + coalesced]; flash ×11 [native; song.events] | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/blueballed/Intro.lua'}; stage=bfbg; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `mods/Pibby Rescript/custom_events/Camera zoom with tween.lua`: onCreatePost, onUpdatePost, onEvent.
- `mods/Pibby Rescript/custom_events/camera tween.lua`: onCreatePost, onUpdatePost, onEvent.
- `mods/Pibby Rescript/custom_events/camera_target.lua`: onCreatePost, onUpdatePost, onEvent.
- `mods/Pibby Rescript/custom_events/flash.lua`: onCreatePost, onEvent.
- `mods/Pibby Rescript/custom_notetypes/alt2.lua`: opponentNoteHit.
- `mods/Pibby Rescript/data/LoadingScreen.hx`: onCreate, onUpdate.
- `mods/Pibby Rescript/data/blueballed/Intro.lua`: onCreate, onCreatePost, onTimerCompleted.
- `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`: onCreatePost, onTimerCompleted.
- `mods/Pibby Rescript/data/blueballed/events.lua`: onCreatePost, onUpdatePost, onStepHit, onBeatHit, onEvent.
- `mods/Pibby Rescript/data/blueballed/shader.lua`: onCreate, onCreatePost, onUpdatePost, onEvent, opponentNoteHit, onTimerCompleted.
- `mods/Pibby Rescript/data/blueballed/soundwave.lua`: onCreate, onCreatePost, onUpdatePost.
- `mods/Pibby Rescript/scripts/camthing.lua`: onUpdatePost, onEvent, goodNoteHit, opponentNoteHit, onMoveCamera.
- `mods/Pibby Rescript/scripts/discord.lua`: onCreatePost, onUpdatePost.
- `mods/Pibby Rescript/scripts/shaderfix.lua`: onEndSong.
- `mods/Pibby Rescript/scripts/songRe.lua`: onCreatePost, opponentNoteHit, onGameOver.
- `mods/Pibby Rescript/stages/bfbg.lua`: onCreate, onCreatePost, onBeatHit, onEvent.

### SimpgirlImport (Simpgirl Stahen Redmix)

Source: `simpgirl` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 5 difficulty charts.
Source scripts: 4 inventoried; 4 callback/stage review candidates by static name scan; 4 resolved and 4 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| bullshit / stx | 336/316, 180; 233 / 24 | no non-default type observed | Stahen0 ×199 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); cameraZoomIn ×10 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); gaz ×8 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); ortasikis ×8 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference), lightPulse (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=sex; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| deathstruck / stx | 545/567, 148; 289 / 47 | source Hey! ×2 -> built 2 | Stahen0 ×150 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); cameraZoomIn ×59 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); gaz ×28 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); ortasikis ×24 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference), lightPulse (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=sex; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| iwannahangmyslf / stx | 1344/1680, 462; 592 / 60 | no non-default type observed | Stahen0 ×500 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); gaz ×16 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference), lightPulse (no direct loader reference), spaceHeal (loader source reference) | countdown=pack metadata, assets 7/7 present; stage=sexALT; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| painless / stx | 531/519, 245; 306 / 23 | no non-default type observed | Stahen0 ×270 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); gaz ×10 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); ortasikis ×10 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference), lightPulse (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=sex; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| shrimpfatuated / stx | 815/795, 115; 430 / 44 | no non-default type observed | Stahen0 ×428 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); cameraZoomIn ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); gaz ×11 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); ortasikis ×30 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference), lightPulse (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=sex; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `SIMPGIRL STAHEN REDMIX V1/assets/data/script.lua`: onUpdate, onBeatHit, onEvent.
- `SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/scripts/stahenrule.stahen`: onCreate, onBeatHit, goodNoteHit, opponentNoteHit, onTimerCompleted, onTweenCompleted.
- `SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/stages/sex.stahen`: onCreate, onBeatHit, onTimerCompleted, onTweenCompleted.
- `SIMPGIRL STAHEN REDMIX V1/assets/stahenenginegames/sundaynightredemption/stages/sexALT.stahen`: onCreate, onBeatHit, opponentNoteHit, onTimerCompleted, onTweenCompleted.

### YenImport (17 Yen)

Source: `yen` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 25 difficulty charts.
Source scripts: 73 inventoried; 73 callback/stage review candidates by static name scan; 73 resolved and 73 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| 17-tax / buck | 498/519, 22; 39 / 28 | source Alt Animation ×348 -> built 348; source No Animation ×58 -> built 58 | Add Default Camera Zoom ×24 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Cinematics (With HUD) ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Play Animation ×4 [native; song.events] (Playback requires a compatible animation on the selected character.); hide hud ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | centered (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=repobg; layers=3; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| afro-demon / buck | 413/365, 92; 156 / 26 | source No Animation ×16 -> built 16 | <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Character ×5 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Play Animation ×21 [native; song.events] (Playback requires a compatible animation on the selected character.); Usefull Add Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| am2-00 / buck | 351/228, 69; 0 / 19 | source GF Sing ×60 -> built 60; source No Animation ×57 -> built 57 | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| asylum / buck | 1587/1384, 106; 602 / 83 | source GF Sing ×342 -> built 342; source GRIM Sing ×220 -> built 220; source Kokorate Sing ×355 -> built 355 | <blank> ×42 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Add Camera Zoom ×60 [native; song.events]; Asylum Chat ×7 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Scroll Speed ×1 [native; song.events]; Set Property ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | drain (loader source reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/asylum/scripts/ui.hx'}; stage=asylum; layers=3; scene cues=9; media cues=0; text-named events=Asylum Chat; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| deadair70l / buck | 0/582, 132; 179 / 1 | source Alt Animation ×82 -> built 82; source No Animation ×1 -> built 1 | Add Camera Zoom ×164 [native; song.events]; Black Screen ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Scroll Speed ×3 [native; song.events]; Play Animation ×4 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Property ×1 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); WARNING ×12 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/deadair70L/script.lua'}; stage=black; layers=0; scene cues=6; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| dekkai / buck | 263/254, 20; 0 / 26 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| dekkai / old | 263/254, 20; 0 / 26 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| friedrice / buck | 606/604, 64; 80 / 34 | source Alt Animation ×278 -> built 278; source Hey! ×1 -> built 1 | Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); Play Animation ×2 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); camera angle bro ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); hide hud ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| friedrice / old | 585/548, 320; 2 / 34 | no non-default type observed | Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); Play Animation ×2 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| furdevil / buck | 461/538, 133; 161 / 27 | source No Animation ×10 -> built 10 | <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Add Default Camera Zoom ×28 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Play Animation ×8 [native; song.events] (Playback requires a compatible animation on the selected character.) | centered (no direct loader reference), drain (loader source reference), gainLimit (loader source reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/furdevil/Middle.hx'}; stage=17zak; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| j-crisis / buck | 427/407, 15; 11 / 22 | no non-default type observed | sub ×11 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| mens-finale / buck-2 | 491/529, 198; 25 / 38 | source No Animation ×6 -> built 6 | <blank> ×21 [partial-port; song.events + ignored] (Uses a reviewed adaptation of the source handler.); Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/mens-finale/script.hx'}; stage=mens_place; layers=6; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| mens-finale / buck | 554/570, 189; 54 / 38 | source No Animation ×68 -> built 68 | <blank> ×23 [partial-port; song.events + ignored] (Uses a reviewed adaptation of the source handler.); Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); Play Animation ×2 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/mens-finale/script.hx'}; stage=mens_place; layers=6; scene cues=2; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| pao-de-queijo / buck | 269/261, 9; 4 / 17 | no non-default type observed | Add Default Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=laranjoBG; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| pao-de-queijo / old | 206/169, 43; 2 / 13 | no non-default type observed | Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| raevejagt / buck | 468/466, 123; 203 / 28 | no non-default type observed | Add Camera Zoom ×137 [native; song.events]; Add Default Camera Zoom ×17 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Black Screen ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Cinematics (With HUD) ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Set Property ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); camera angle bro ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); hide hud ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/raevejagt/script.lua'}; stage=ravejagt; layers=5; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| raevejagt / remix | 445/475, 120; 119 / 24 | no non-default type observed | <blank> ×10 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/raevejagt/script.lua'}; stage=17buck; layers=0; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| real-gold / buck | 290/303, 3; 102 / 22 | no non-default type observed | Add Default Camera Zoom ×14 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Black Screen ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Cinematics (With HUD) ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); camera angle bro ×9 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| real-gold / null | 246/279, 20; 0 / 10 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| revolution / buck | 283/328, 15; 0 / 27 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| sebone-conditioning / buck | 536/561, 207; 276 / 32 | no non-default type observed | Add Camera Zoom ×73 [native; song.events]; Add Default Camera Zoom ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Tilt Camera ×19 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); hide hud ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | centered (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/sebone-conditioning/scripts/scream.lua'}; stage=sebone; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| sebone-conditioning / old | 590/566, 170; 1 / 35 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/sebone-conditioning/scripts/scream.lua'}; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| sweet-business / buck | 528/448, 64; 188 / 13 | source Alt Animation ×3 -> built 3 | Add Camera Zoom ×6 [native; song.events]; Add Default Camera Zoom ×32 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); Black Screen ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Camera Zooming Mult ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Scroll Speed ×1 [native; song.events]; Cinematics (With HUD) ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Flash Camera ×1 [native; song.events]; Hey! ×1 [native; song.events]; Play Animation ×4 [native; song.events] (Playback requires a compatible animation on the selected character.); Set Camera Target ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Set Property ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Toggle Trail ×1 [partial-port; local-runtime] (Five tinted 3D afterimages sampled every 50 ms approximate the source sprite trail; additive blending is unavailable.); Usefull Add Camera Zoom ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); camera angle bro ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); uwu ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=NullBG; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| sweet-business / old | 336/343, 58; 6 / 24 | no non-default type observed | Add Camera Zoom ×4 [native; song.events]; Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); Change Scroll Speed ×1 [native; song.events]; Play Animation ×1 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| weaker-yen / buck | 185/189, 57; 6 / 11 | source No Animation ×8 -> built 8 | Play Animation ×6 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=17buck; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `assets/shared/characters/dancing guy.lua`: onCreatePost.
- `assets/shared/characters/robe.hx`: onUpdatePost.
- `assets/shared/custom_events/Add Default Camera Zoom.hx`: onEvent.
- `assets/shared/custom_events/Black Screen.lua`: onEvent.
- `assets/shared/custom_events/Cinematics (With HUD).lua`: onCreatePost, onEvent.
- `assets/shared/custom_events/Flash Camera.lua`: onEvent.
- `assets/shared/custom_events/Lyrics.lua`: onCreate, onEvent.
- `assets/shared/custom_events/Set Camera Target.lua`: onCreatePost, onEvent.
- `assets/shared/custom_events/Set Camera Zoom.lua`: onCreate, onUpdatePost, onBeatHit, onEvent.
- `assets/shared/custom_events/Tilt Camera.lua`: onEvent.
- `assets/shared/custom_events/Toggle Trail.lua`: onEvent, onTimerCompleted.
- `assets/shared/custom_events/WARNING.lua`: onEvent.
- `assets/shared/custom_events/camera angle bro.lua`: onCreatePost, onUpdate, onUpdatePost, onEvent.
- `assets/shared/custom_events/hide hud.hx`: onEvent.
- `assets/shared/custom_events/uwu.lua`: onEvent.
- `assets/shared/data/17-tax/Middle.hx`: onCreate.
- `assets/shared/data/17-tax/RepoIntro.hx`: onCreate, onStepHit, onBeatHit.
- `assets/shared/data/17-tax/script.hx`: onCreate, onUpdate, onUpdatePost.
- `assets/shared/data/17-tax/script.lua`: onCreatePost, onStepHit.
- `assets/shared/data/afro-demon/script.lua`: onCreate, onBeatHit.
- `assets/shared/data/am2-00/script.lua`: onCreate, onCreatePost, onUpdate, onUpdatePost, onStepHit, opponentNoteHit, onTimerCompleted.
- `assets/shared/data/asylum/cutscene.lua`: onCreate, onStepHit.
- `assets/shared/data/asylum/script copy.lua`: onCreatePost.
- `assets/shared/data/asylum/script.hx`: onCreatePost, onUpdatePost, onStepHit, onBeatHit.
- `assets/shared/data/asylum/script.lua`: onCreate, onStepHit, opponentNoteHit.
- `assets/shared/data/asylum/scripts/intro.hx`: onCreate, onUpdate, onBeatHit.
- `assets/shared/data/asylum/scripts/ui.hx`: onCreate, onCreatePost, onUpdatePost, onBeatHit, onEvent, goodNoteHit, opponentNoteHit, noteMiss.
- `assets/shared/data/deadair70L/barrasyshader.lua`: onCreatePost, onUpdatePost, onEndSong.
- `assets/shared/data/deadair70L/notes script.lua`: onUpdatePost, opponentNoteHit.
- `assets/shared/data/deadair70L/script.lua`: onUpdate, onUpdatePost, onStepHit.
- `assets/shared/data/dekkai/script.lua`: onCreate.
- `assets/shared/data/end-joy/script.lua`: onCreate.
- `assets/shared/data/friedrice-old/script.lua`: onCreate.
- `assets/shared/data/friedrice/script-windows title.lua`: stage/data path match.
- `assets/shared/data/friedrice/script.hx`: onBeatHit.
- `assets/shared/data/friedrice/script.lua`: onCreate, onCreatePost, onUpdate, onStepHit, opponentNoteHit, onTimerCompleted, onTweenCompleted.
- `assets/shared/data/furdevil/Middle.hx`: onCreate, onCreatePost, onUpdatePost, onBeatHit.
- `assets/shared/data/furdevil/script.lua`: onCreate, onUpdate, onStepHit, opponentNoteHit.
- `assets/shared/data/j-crisis/gameover.lua`: onCreatePost, onUpdate, onStepHit, onTimerCompleted, onGameOver.
- `assets/shared/data/j-crisis/script.lua`: onCreate, onUpdate, onEvent, noteMiss, onTimerCompleted, onGameOver.
- `assets/shared/data/mens-finale/script.hx`: onCreate, onCreatePost, onUpdatePost, onStepHit, onBeatHit, onEvent.
- `assets/shared/data/mens-finale/script.lua`: onCreatePost.
- `assets/shared/data/pao-de-queijo-old/oldpao.lua`: onCreate, onUpdate, onBeatHit.
- `assets/shared/data/pao-de-queijo/pao.lua`: onCreate, onUpdate, onBeatHit.
- `assets/shared/data/raevejagt-remix/script.lua`: onCreate, onCreatePost, onStepHit.
- `assets/shared/data/raevejagt/script.lua`: onCreate, onCreatePost, onStepHit.
- `assets/shared/data/real-gold/script.lua`: onCreate.
- `assets/shared/data/revolution/oiiing.lua`: onCreate, onUpdate.
- `assets/shared/data/revolution/script.lua`: onCreate.
- `assets/shared/data/sebone-conditioning-old/script.lua`: onCreatePost, onStepHit, onBeatHit.
- `assets/shared/data/sebone-conditioning/script.lua`: onCreate.
- `assets/shared/data/sebone-conditioning/scripts/Middle.hx`: onCreate.
- `assets/shared/data/sebone-conditioning/scripts/scream.lua`: onCreate, onCreatePost, onUpdate, onStepHit, opponentNoteHit.
- `assets/shared/data/sebone-conditioning/scripts/script.hx`: onCreatePost, onUpdatePost.
- `assets/shared/data/sweet-business-old/script.lua`: onCreate.
- `assets/shared/data/sweet-business/kawaii.lua`: onCreate, onCreatePost, onUpdatePost, onStepHit, onBeatHit.
- `assets/shared/data/sweet-business/script.lua`: onCreate, onUpdate, onStepHit.
- `assets/shared/data/sweet-business/scripts/script.hx`: onCreatePost, onStepHit.
- `assets/shared/data/weaker-yen/script.lua`: onCreate.
- `assets/shared/scripts/Events.hx`: onBeatHit, onEvent.
- `assets/shared/scripts/Mask.lua`: onCreatePost, onEvent.
- `assets/shared/scripts/NoteHitEffect.hx`: goodNoteHit.
- `assets/shared/scripts/StrumLineBackground.hx`: onCreate, onUpdatePost.
- `assets/shared/stages/17buck.lua`: onCreate.
- `assets/shared/stages/17zak.lua`: onCreate, onCreatePost, opponentNoteHit.
- `assets/shared/stages/NullBG.lua`: onCreate, onCreatePost, onUpdatePost, onBeatHit.
- `assets/shared/stages/asylum.lua`: onCreatePost, onUpdatePost.
- `assets/shared/stages/black.lua`: stage/data path match.
- `assets/shared/stages/laranjoBG.lua`: onCreate.
- `assets/shared/stages/mens_place.lua`: onCreate, onUpdate, onEvent.
- `assets/shared/stages/ravejagt.lua`: onCreate.
- `assets/shared/stages/repobg.lua`: onCreate, onCreatePost, onUpdate.
- `assets/shared/stages/sebone.lua`: onCreate.

### YermanImport (Yeah Man)

Source: `yerman` (PsychEngine); converter `codename_to_afn.py` 1.8.10; 33 difficulty charts.
Source scripts: 91 inventoried; 91 callback/stage review candidates by static name scan; 91 resolved and 91 source hashes match the manifest. All scripts remain marked not imported / not executed.

| Song / difficulty | Notes O/P, holds; native effects / camera cues | Note types (source count -> built count) | Event routes (name × count [converter status; destination]) | Gameplay rule keys | Countdown, stage/media, sprite, credits |
| --- | ---: | --- | --- | --- | --- |
| 12am / normal | 284/309, 74; 85 / 31 | no non-default type observed | Add Camera Zoom ×74 [native; song.events]; CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Set Property ×3 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/12am.hx'}; stage=12am; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| 1k / normal | 430/372, 67; 55 / 33 | no non-default type observed | Add Camera Zoom ×55 [native; song.events] | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=jcybg; layers=3; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| 50cents / normal | 382/304, 27; 0 / 38 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=fidybg; layers=5; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| adspace / normal | 232/262, 171; 117 / 23 | source No Animation ×1 -> built 1 | Add Camera Zoom ×54 [native; song.events]; Camera Flash ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×4 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Play Animation ×4 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×2 [native; song.events]; izzybgcamera ×25 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=izzybg; layers=7; scene cues=5; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| aura / normal | 263/265, 32; 0 / 48 | no non-default type observed | <blank> ×1 [ignored; report] (Blank source event.); zoom out ×3 [unsupported; pfnEvents] (No handler for this event was found in the supplied Yerman pack.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=olivbg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| biz4rr3 / normal | 270/203, 85; 0 / 24 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=spookybg; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| bl3h / normal | 313/312, 186; 4 / 28 | no non-default type observed | <blank> ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=josee; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| chromokopia / normal | 85/25, 21; 113 / 19 | no non-default type observed | Add Camera Zoom ×54 [native; song.events]; Camera Flash ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×4 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Play Animation ×4 [native; song.events] (Playback requires a compatible animation on the selected character.); Screen Shake ×2 [native; song.events]; izzybgcamera ×25 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=izzybg; layers=1; scene cues=6; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| contrast / normal | 307/319, 121; 585 / 40 | no non-default type observed | Add Camera Zoom ×72 [native; song.events]; CamZoom Change ×2 [unsupported; pfnEvents] (The song resets zoom on every update; the relative delta is transient, and an empty amount errors in the source. No sustained delta is emitted.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Play Animation ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/contrast/contrast.lua'}; stage=chromabg; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| croc64 / normal | 303/396, 163; 1 / 47 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=64; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| crypwalk / normal | 286/229, 218; 111 / 31 | no non-default type observed | Cam Boom Speed ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); angela ×1 [ignored; report] (Character sprite overlays are intentionally omitted; this pack uses 3D avatars. Aire Muerto is the only character-sprite exception.); unangela ×1 [ignored; report] (Character sprite overlays are intentionally omitted; this pack uses 3D avatars. Aire Muerto is the only character-sprite exception.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/crypbg3.lua'}; stage=crypbg3; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| deluxe / normal | 335/338, 188; 0 / 24 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=olivbg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| devilkid / normal | 362/371, 77; 141 / 38 | source GF Sing ×57 -> built 57 | Add Camera Zoom ×103 [native; song.events]; HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×3 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=dareibg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| dogshi / normal | 256/223, 44; 218 / 25 | no non-default type observed | Add Camera Zoom ×107 [native; song.events]; HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Play Animation ×79 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/secter0.lua'}; stage=secter0; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| faith / normal | 264/287, 214; 40 / 32 | no non-default type observed | Play Animation ×36 [native; song.events] (Playback requires a compatible animation on the selected character.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/faith/faith.lua'}; stage=speedz; layers=5; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| fuhgeddaboudit / normal | 182/224, 72; 0 / 26 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=fidybg; layers=5; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| hope / normal | 340/364, 148; 353 / 24 | no non-default type observed | <blank> ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Add Camera Zoom ×259 [native; song.events]; Play Animation ×89 [native; song.events] (Playback requires a compatible animation on the selected character.); ahha ×7 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. Source animation and retriggers use a centered overlay with the source stage zoom; stage-camera following is not reproduced.) | no manifest rules | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/hope/hope.lua'}; stage=speedz; layers=5; scene cues=8; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| interesting / normal | 281/229, 63; 28 / 28 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=wingzbg; layers=3; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| izzy-song / normal | 53/11, 9; 38 / 29 | no non-default type observed | Dame Tu Cosita ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=izzybg; layers=7; scene cues=5; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| kidnplay / normal | 257/297, 55; 5 / 29 | no non-default type observed | HUD bye bye ×2 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=yeahplaza; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |
| mono / normal | 339/374, 80; 661 / 29 | no non-default type observed | Add Camera Zoom ×71 [native; song.events]; HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/chromabg.lua'}; stage=chromabg; layers=4; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| morado / normal | 286/260, 27; 79 / 24 | no non-default type observed | Add Camera Zoom ×73 [native; song.events]; Set Property ×3 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=idiobg; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=3; credits=no song metadata, credit events=0 |
| neeb / normal | 53/11, 9; 3 / 29 | no non-default type observed | Dame Tu Cosita ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=junobg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=1; credits=no song metadata, credit events=0 |
| nova / normal | 140/144, 75; 32 / 34 | no non-default type observed | CamZoom Change ×21 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×4 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/novabg.hx'}; stage=novabg; layers=2; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| paint / normal | 164/168, 56; 94 / 17 | no non-default type observed | <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Add Camera Zoom ×80 [native; song.events]; Set Property ×8 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=white; layers=0; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| pizza-time / normal | 259/335, 88; 52 / 31 | no non-default type observed | Set Property ×1 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); Zoom Camera ×51 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=ckbg; layers=2; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| salesday / normal | 340/355, 205; 0 / 26 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/cgbg.hx'}; stage=cgbg; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| slitherman / normal | 232/230, 72; 44 / 42 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=slitherbg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| untitled / normal | 336/337, 188; 0 / 32 | no non-default type observed | none reported | no manifest rules | countdown=pack metadata, assets 7/7 present; stage=jaybg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| verbalase / normal | 201/214, 34; 30 / 28 | source Alt Animation ×11 -> built 11 | <blank> ×2 [ignored; report] (Blank source event.); Add Camera Zoom ×9 [native; song.events]; CamZoom Change ×13 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Camera Flash ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=verbbg; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| wingz / normal | 332/312, 138; 31 / 31 | no non-default type observed | none reported | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present; stage=wingzbg; layers=3; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| yuh / normal | 279/241, 169; 170 / 28 | no non-default type observed | <blank> ×37 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); Add Camera Zoom ×96 [native; song.events]; Change Scroll Speed ×2 [native; song.events]; Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.); Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'stages/fuegobg.lua'}; stage=fuegobg; layers=1; scene cues=1; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |
| yuno / normal | 323/230, 68; 71 / 26 | no non-default type observed | Add Camera Zoom ×67 [native; song.events]; CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); Health Bar Transition ×2 [source-noop; local-runtime] (The supplied Health Bar Transition.lua is empty; the source has no effect to play.) | hideOpponent (no direct loader reference) | countdown=pack metadata, assets 7/7 present, song override {'skip': True, 'source': 'data/yuno/yuno.lua'}; stage=yunopark; layers=1; scene cues=0; media cues=0; text-named events=none identified; presentation=- (0 sprites); audio=2; credits=no song metadata, credit events=0 |

Callback/stage script review candidates (static names only; not a statement that they execute):

- `mods/characters/auroliv.lua`: onUpdate.
- `mods/custom_events/CamZoom Change.lua`: onEvent.
- `mods/custom_events/Cam_Boom_Speed.lua`: onBeatHit, onEvent, onEndSong.
- `mods/custom_events/Cam_Both.lua`: onCreatePost, onEvent.
- `mods/custom_events/Camera Flash.lua`: onEvent.
- `mods/custom_events/Dame Tu Cosita.lua`: onEvent, onTweenCompleted.
- `mods/custom_events/Flash White.lua`: onEvent.
- `mods/custom_events/HUD bye bye.lua`: onEvent.
- `mods/custom_events/Health Bar Transition.lua`: stage/data path match.
- `mods/custom_events/Zoom Camera.lua`: onEvent.
- `mods/custom_events/ahha.lua`: onEvent.
- `mods/custom_events/angela.lua`: onEvent.
- `mods/custom_events/camera bounce.lua`: onCreate, onStepHit, onBeatHit, onEvent.
- `mods/custom_events/izzybgcamera.lua`: stage/data path match.
- `mods/custom_events/playVideo.lua`: onEvent.
- `mods/custom_events/unangela.lua`: onEvent.
- `mods/custom_events/zCameraFix.lua`: onCreate, onUpdate, onUpdatePost.
- `mods/data/12am/12am.lua`: onCreate, onCreatePost.
- `mods/data/1k/1k.lua`: onCreatePost.
- `mods/data/50cents/50cents.lua`: onCreatePost, onUpdate.
- `mods/data/Fuhgeddaboudit/fuhgeddaboudit.lua`: onCreatePost.
- `mods/data/KidNPlay/kidnplay.lua`: onCreatePost.
- `mods/data/aura/aura.lua`: onCreatePost.
- `mods/data/backwoods/backwoods.lua`: onCreatePost.
- `mods/data/biz4rr3/biz4rr3.lua`: onCreatePost.
- `mods/data/bl3h/bl3h.lua`: onCreatePost.
- `mods/data/chromokopia/script.hx`: onCreatePost, onStepHit.
- `mods/data/contrast/contrast.lua`: onCreate, onCreatePost, onUpdate, onStepHit.
- `mods/data/croc64/croc64.lua`: onCreatePost.
- `mods/data/crypwalk/crypwalk.lua`: onCreatePost.
- `mods/data/deluxe/deluxe.lua`: onCreate, onCreatePost.
- `mods/data/devilkid/devilkid.lua`: onCreate, onCreatePost, onUpdate.
- `mods/data/dogshi/dogshi.lua`: onCreate, onCreatePost, onStepHit.
- `mods/data/faith/faith.lua`: onCreate, onStepHit.
- `mods/data/faster/faster.lua`: onCreatePost.
- `mods/data/hope/hope.lua`: onCreate, onStepHit, onEvent.
- `mods/data/interesting/interesting.lua`: onCreatePost.
- `mods/data/mamacita/mamacita.lua`: onCreate, onCreatePost.
- `mods/data/mono/mono.lua`: onCreatePost.
- `mods/data/morado/cutscene.lua`: stage/data path match.
- `mods/data/morado/morado.lua`: onCreatePost.
- `mods/data/neeb/neeb.lua`: onCreatePost.
- `mods/data/nova/nova.lua`: onCreatePost.
- `mods/data/paint/paint.lua`: onCreate, onCreatePost, onEvent.
- `mods/data/paint/ui.hx`: onCreatePost, onUpdatePost, onBeatHit, onGameOver.
- `mods/data/pizza-time/pizza-time.lua`: onCreatePost.
- `mods/data/salesday/salesday.lua`: onCreatePost.
- `mods/data/slitherman/slitherman.lua`: onCreatePost.
- `mods/data/verbalase/verbalase.lua`: onCreatePost.
- `mods/data/wingz/wingz.lua`: onCreatePost.
- `mods/data/yuh/yuh.lua`: onCreatePost.
- `mods/data/yuno/yuno.lua`: onCreate, onCreatePost.
- `mods/scripts/camera.lua`: onUpdatePost, goodNoteHit, opponentNoteHit, onTimerCompleted.
- `mods/scripts/perspective.lua`: onCreatePost, onUpdatePost.
- `mods/scripts/ratings.hx`: onUpdate.
- `mods/stages/12am.hx`: onCreate, onCreatePost, onBeatHit, opponentNoteHit.
- `mods/stages/64.hx`: onCreate, onCreatePost, onUpdatePost, opponentNoteHit.
- `mods/stages/boebg.lua`: onCreate, onUpdate.
- `mods/stages/cell.lua`: onCreate.
- `mods/stages/cgbg.hx`: onCreate, onCreatePost.
- `mods/stages/cgbg.lua`: onCreate, onUpdate.
- `mods/stages/chromabg.lua`: onCreate, onCreatePost, onUpdate, onStepHit, onEvent.
- `mods/stages/ckbg.lua`: onCreate, onBeatHit, onTimerCompleted, onTweenCompleted, onGameOver.
- `mods/stages/crypbg3.hx`: onCreatePost.
- `mods/stages/crypbg3.lua`: onCreate, onCreatePost.
- `mods/stages/dareibg.lua`: onCreate.
- `mods/stages/fabsbg.lua`: onCreate, onCreatePost, onUpdate.
- `mods/stages/fidybg.hx`: onCreatePost, onUpdatePost.
- `mods/stages/fuegobg.lua`: onCreate, onCreatePost, onUpdate, onEvent.
- `mods/stages/idiobg.hx`: onCreate, onCreatePost, onBeatHit.
- `mods/stages/izzybg.lua`: onCreate, onCreatePost, onUpdate, onStepHit, onEvent, onTweenCompleted.
- `mods/stages/jaybg.lua`: onCreate, onUpdate.
- `mods/stages/jcybg.lua`: onCreate.
- `mods/stages/josee.hx`: onCreate, onCreatePost, onUpdate, onEvent.
- `mods/stages/junobg.lua`: onCreate, onUpdate.
- `mods/stages/kidplaceholder.lua`: onCreate, onUpdate.
- `mods/stages/novabg.hx`: onCreate, onCreatePost, onUpdatePost, onStepHit, onBeatHit, onEvent, opponentNoteHit.
- `mods/stages/novabg.lua`: stage/data path match.
- `mods/stages/olivbg.lua`: onCreate, onUpdate.
- `mods/stages/olivvbg.lua`: onCreate, onUpdate.
- `mods/stages/secter0.lua`: onCreate, onCreatePost, onUpdate.
- `mods/stages/slitherbg.hx`: onCreate, onCreatePost, onUpdatePost, onStepHit, onMoveCamera.
- `mods/stages/speedz.hx`: onCreatePost.
- `mods/stages/speedz.lua`: onCreate.
- `mods/stages/spookybg.lua`: onCreate, onUpdate.
- `mods/stages/verbbg.lua`: onCreate, onUpdate.
- `mods/stages/vibe.lua`: onCreate.
- `mods/stages/white.hx`: onCreate.
- `mods/stages/wingzbg.lua`: onCreate, onUpdate.
- `mods/stages/yeahplaza.lua`: onCreatePost, onUpdate, onStepHit, onBeatHit, onMoveCamera.
- `mods/stages/yunopark.lua`: onCreate, onUpdate, onBeatHit.

## Concrete fidelity gaps by song and difficulty

The rows below enumerate every event import-report entry marked unsupported, partial, ignored, preview-only or counted-noop. `Set Property` appears as an event with its original parameter samples in the JSON, including property names and values. A handler candidate is only a path-name correlation.

### AireMuertoImport

- **detras-del-palo / normal**
  - Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":48001.7126011885,"params":["camZoomingMult","0"]},{"time":56496.9506964266,"params":["camZoomingMult","0"]}]`.
- **se-busca / normal**
  - Alt Idle Animation ×15 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); source samples `[{"time":12000,"params":["BF","-alt"]},{"time":24000,"params":["BF",""]},{"time":28137.9310344828,"params":["BF","-alt"]},{"time":29517.2413793103,"params":["BF",""]}]`.

### FrenemyImport

- **shelixir / normal**
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":65600,"params":["Dad","balgimad"]},{"time":65600,"params":["BF","sheldonsmrik"]},{"time":65600,"params":["Dad","balgimad"]},{"time":65600,"params":["BF","sheldonsmrik"]}]`; source script candidate(s): `data/shelixir/script.lua`, `data/shelixirr/script.lua`.
  - Philly Glow ×1 [partial-port; song.events] (Uses Blammed Lights for the stage lighting effect.); source samples `[{"time":37600,"params":["1",""]},{"time":37600,"params":["1",""]}]`; source script candidate(s): `data/shelixir/script.lua`, `data/shelixirr/script.lua`.
- **sholyfuckimgonnashum / raffi**
  - Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":52500,"params":["Dad","mriodance"]},{"time":69000,"params":["Dad","mrio"]},{"time":76500,"params":["Dad","death"]},{"time":76500,"params":["GF","invisible"]}]`; source script candidate(s): `data/sholyfuckimgonnashum/JJ.lua`, `data/sholyfuckimgonnashum/cat.lua`, `data/sholyfuckimgonnashum/movecam.lua`, `data/sholyfuckimgonnashum/schmovingChar.lua`, `data/sholyfuckimgonnashum/video.lua`, `data/sholyfuckimgonnashumr/cat.lua`, `data/sholyfuckimgonnashumr/movecam.lua`, `data/sholyfuckimgonnashumr/schmovingChar.lua`, `data/sholyfuckimgonnashumr/video.lua`.
- **sholyfuckimgonnashumr / raffi**
  - Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":52500,"params":["Dad","mriodance"]},{"time":69000,"params":["Dad","mrio"]},{"time":76500,"params":["Dad","death"]},{"time":76500,"params":["GF","invisible"]}]`; source script candidate(s): `data/sholyfuckimgonnashumr/cat.lua`, `data/sholyfuckimgonnashumr/movecam.lua`, `data/sholyfuckimgonnashumr/schmovingChar.lua`, `data/sholyfuckimgonnashumr/video.lua`.
- **shungover / normal**
  - Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":45500,"params":["Dad","raffismallfrenemy"]},{"time":45500,"params":["Dad","raffismallfrenemy"]}]`; source script candidate(s): `data/Shungover/movecam.lua`, `data/Shungover/video.lua`, `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
- **shungover / raffi**
  - <blank> ×1 [ignored; report] (Blank source event.); source samples `[{"time":40000,"params":["",""]},{"time":40000,"params":["",""]}]`; source script candidate(s): `data/Shungover/movecam.lua`, `data/Shungover/video.lua`, `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":70966.5178571429,"params":["bf","raffismallfrenemyPLAY"]},{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":70966.5178571429,"params":["bf","raffismallfrenemyPLAY"]}]`; source script candidate(s): `data/Shungover/movecam.lua`, `data/Shungover/video.lua`, `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
- **shungoverr / normal**
  - <blank> ×1 [ignored; report] (Blank source event.); source samples `[{"time":40000,"params":["",""]},{"time":40000,"params":["",""]}]`; source script candidate(s): `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
  - Change Character ×3 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":71517.8571428571,"params":["bf","raffismallfrenemyPLAYER"]},{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":70966.5178571429,"params":["bf","raffismallfrenemyPLAY"]}]`; source script candidate(s): `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
- **shungoverr / raffi**
  - <blank> ×1 [ignored; report] (Blank source event.); source samples `[{"time":40000,"params":["",""]},{"time":40000,"params":["",""]}]`; source script candidate(s): `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":70966.5178571429,"params":["bf","raffismallfrenemyPLAY"]},{"time":40089.2857142857,"params":["Dad","daffidead"]},{"time":70966.5178571429,"params":["bf","raffismallfrenemyPLAY"]}]`; source script candidate(s): `data/Shungoverr/goldenraffi.lua`, `data/Shungoverr/movecam.lua`.

### GameoverseImport

- **game-guardians / normal**
  - Camera Follow Pos ×2 [partial-port; song.camEvents] (Forced stage coordinates hold the center camera until released.); source samples `[{"time":189600,"params":["900","280"]},{"time":189942.857142857,"params":["900","250"]}]`; source script candidate(s): `bin/mods/GameOverse/data/game-guardians/countdown.lua`, `bin/mods/GameOverse/data/game-guardians/dad.lua`, `bin/mods/GameOverse/data/game-guardians/effects.lua`, `bin/mods/GameOverse/data/game-guardians/fondo.lua`, `bin/mods/GameOverse/data/game-guardians/health drain.lua`, `bin/mods/GameOverse/data/game-guardians/personajes.lua`, `bin/mods/GameOverse/data/game-guardians/script.lua`.
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":104828.571428571,"params":["dad","kit3"]},{"time":76542.8571428571,"params":["dad","kit2"]}]`; source script candidate(s): `bin/mods/GameOverse/data/game-guardians/countdown.lua`, `bin/mods/GameOverse/data/game-guardians/dad.lua`, `bin/mods/GameOverse/data/game-guardians/effects.lua`, `bin/mods/GameOverse/data/game-guardians/fondo.lua`, `bin/mods/GameOverse/data/game-guardians/health drain.lua`, `bin/mods/GameOverse/data/game-guardians/personajes.lua`, `bin/mods/GameOverse/data/game-guardians/script.lua`.
  - Cinematics ×4 [partial-port; song.events] (Underlay bars and a HUD fade keep the note lanes visible.); source samples `[{"time":174857.142857143,"params":["1",""]},{"time":186000,"params":["","2"]},{"time":76971.4285714286,"params":["1",""]},{"time":107657.142857143,"params":["","2"]}]`; source script candidate(s): `bin/mods/GameOverse/custom_events/Cinematics.lua`, `bin/mods/GameOverse/data/game-guardians/countdown.lua`, `bin/mods/GameOverse/data/game-guardians/dad.lua`, `bin/mods/GameOverse/data/game-guardians/effects.lua`, `bin/mods/GameOverse/data/game-guardians/fondo.lua`, `bin/mods/GameOverse/data/game-guardians/health drain.lua`, `bin/mods/GameOverse/data/game-guardians/personajes.lua`, `bin/mods/GameOverse/data/game-guardians/script.lua`.
  - ModchartBounce ×2 [partial-port; song.events] (The HUD bounces on each beat. Separate icon motion depends on the active HUD.); source samples `[{"time":151542.857142857,"params":["on","on"]},{"time":173485.714285714,"params":["off","off"]}]`; source script candidate(s): `bin/mods/GameOverse/custom_events/ModchartBounce.lua`, `bin/mods/GameOverse/data/game-guardians/countdown.lua`, `bin/mods/GameOverse/data/game-guardians/dad.lua`, `bin/mods/GameOverse/data/game-guardians/effects.lua`, `bin/mods/GameOverse/data/game-guardians/fondo.lua`, `bin/mods/GameOverse/data/game-guardians/health drain.lua`, `bin/mods/GameOverse/data/game-guardians/personajes.lua`, `bin/mods/GameOverse/data/game-guardians/script.lua`.

### ImportedMod

- **firebrand / normal**
  - HScript Call ×11 [partial-port; local-runtime] (Reviewed crowd beat modes, burst art, gun sound and 3D opponent return; original tank-character animations require a matching rig.); source samples `[{"time":12700,"params":["beatSwitch","1"]},{"time":19100,"params":["beatSwitch","2"]},{"time":25500,"params":["beatSwitch","1"]},{"time":31900,"params":["beatSwitch","2"]}]`.

### MesmerizedImport

- **mesmerized / mesmerized**
  - CInematics (with HUD) ×5 [ignored; report] (The supplied handler compares the event name case-sensitively and ignores this spelling.); source samples `[{"time":0,"params":["1","90"]},{"time":70734.8684210526,"params":["1","60"]},{"time":82101.3157894736,"params":["1","120"]},{"time":92352.6315789473,"params":["15","0"]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - Camera Switch ×1 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); source samples `[{"time":125052.631578947,"params":["0.01","off"]},{"time":125052.631578947,"params":["0.01","off"]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - Change Character ×8 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":37815.7894736842,"params":["dad","miku-chous"]},{"time":37815.7894736842,"params":["bf","teto-chous"]},{"time":60552.6315789473,"params":["bf","teto"]},{"time":60552.6315789473,"params":["dad","miku"]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - Cinematics (With HUD) ×4 [partial-port; song.events] (Underlay bars follow the source height and duration. The original bar color is omitted.); source samples `[{"time":0,"params":["5","90"]},{"time":37184.2105263158,"params":["1","0"]},{"time":60631.5789473684,"params":["1","90"]},{"time":104842.105263158,"params":["1","0"]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - HUD Bounce ×4 [partial-port; song.events] (Samples the alternating back-out tilt. The HUD zoom follows the original beat strength.); source samples `[{"time":37894.7368421053,"params":["1","1"]},{"time":58105.2631578947,"params":["",""]},{"time":107368.421052631,"params":["1","2"]},{"time":125052.631578947,"params":["",""]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - Hide_HealthBar ×1 [partial-port; song.events] (Hides the HUD as a group.); source samples `[{"time":107368.421052631,"params":["",""]},{"time":107368.421052631,"params":["",""]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - NewBounceHUD ×4 [partial-port; song.events] (Samples the half-beat vertical tweens on both the note lanes and the HUD.); source samples `[{"time":37894.7368421053,"params":["1",""]},{"time":58105.2631578947,"params":["","2"]},{"time":107368.421052631,"params":["1",""]},{"time":125052.631578947,"params":["","2"]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.
  - onBeat ×3 [partial-port; local-runtime] (Restarts idle tracks on each beat while enabled; singing and action tracks keep playing.); source samples `[{"time":37894.7368421053,"params":["true",""]},{"time":58105.2631578947,"params":["",""]},{"time":107368.421052631,"params":["true",""]},{"time":37894.7368421053,"params":["true",""]}]`; source script candidate(s): `Mesmerized/custom_events/Alt Flash Camera.lua`, `Mesmerized/custom_events/Alter Visibility.lua`, `Mesmerized/custom_events/Blammed Lights.lua`, `Mesmerized/custom_events/BotPlay.lua`, `Mesmerized/custom_events/CInematics (with HUD).lua`, `Mesmerized/custom_events/CamBoomSpeed.lua`, `Mesmerized/custom_events/Camera Flash.lua`, `Mesmerized/custom_events/Camera Set Target.lua`, `Mesmerized/custom_events/Camera Switch.lua`, `Mesmerized/custom_events/Camera Twist.lua`, `Mesmerized/custom_events/CameraZoom V2.lua`, `Mesmerized/custom_events/CameraZoom.lua`.

### MikuImport

- **stalker-a-idol-miku-mix / hard**
  - Change Character ×9 [unsupported; local-runtime] (All characters use the same transparent health icon.); source samples `[{"time":48000,"params":["dad","miku-2"]},{"time":48000,"params":["bf","slender-2"]},{"time":48000,"params":["gf","jeff"]},{"time":71272.7272727273,"params":["dad","miku-1"]}]`; source script candidate(s): `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`.
  - Cam Boom Speed ×15 [partial-port; song.events] (Uses the beat pulses. The extra pulse conditional on live zoom is omitted.); source samples `[{"time":13090.9090909091,"params":["1","1"]},{"time":18909.0909090909,"params":["1","2"]},{"time":24000,"params":["0","0"]},{"time":24772.7272727273,"params":["1","1"]}]`; source script candidate(s): `custom_events/Cam Boom Speed.lua`, `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`, `stages/M.lua`.
  - Camera Switch ×1 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); source samples `[{"time":102000,"params":["4","off"]}]`; source script candidate(s): `custom_events/Camera Switch.lua`, `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`, `stages/M.lua`.
  - IntroMusic ×2 [partial-port; song.events] (Shows the credit text as a timed subtitle.); source samples `[{"time":14545.4545454545,"params":["Composer: Jaxxestapillado  OG song: sagadacasinhaa ",""]},{"time":18909.0909090909,"params":["Art, Animation, Chart and Code: The RedBlack",""]}]`; source script candidate(s): `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`, `stages/M.lua`.
  - Kaboom ×5 [partial-port; song.events] (Samples the alternating tilt and offsets on each beat and resets them on release.); source samples `[{"time":71272.7272727273,"params":["1","3"]},{"time":82909.090909091,"params":["1","1"]},{"time":87272.7272727273,"params":["0","0"]},{"time":88727.2727272728,"params":["2","2"]}]`; source script candidate(s): `custom_events/Kaboom.lua`, `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`, `stages/M.lua`.
  - TooSlowFlashinShit ×169 [partial-port; song.events] (A half-opacity dark pulse follows each static toggle. The pack supplies no buzz sound.); source samples `[{"time":24045.4545454545,"params":["","true"]},{"time":24090.9090909091,"params":["destroy","false"]},{"time":24136.3636363636,"params":["","true"]},{"time":24181.8181818182,"params":["destroy","false"]}]`; source script candidate(s): `custom_events/TooSlowFlashinShit.lua`, `data/Stalker-a-Idol-miku-mix/skipCountdown.lua`.

### NocturnalImport

- **nocturnal-protocol / hard**
  - CamSwing ×2 [partial-port; song.events] (Samples the stage's sine rotation at eight updates per second.); source samples `[{"time":10105.2631578947,"params":["on",""]},{"time":49894.7368421053,"params":["off",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - Change Character ×12 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":50526.3157894737,"params":["bf","gbt"]},{"time":51631.5789473684,"params":["bf","tinkyturn"]},{"time":53052.6315789474,"params":["bf","guardian"]},{"time":53052.6315789474,"params":["dad","tinkywinky"]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - CharSwing ×2 [partial-port; song.events] (Tilts the stage in place of the separate characters and forest sprites.); source samples `[{"time":136421.052631579,"params":["on",""]},{"time":156631.578947368,"params":["off",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - PopUp ×8 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A one-second underlay flash marks the fading sprite.); source samples `[{"time":137684.210526316,"params":["tinky",""]},{"time":140210.526315789,"params":["dipsy",""]},{"time":142736.842105263,"params":["lala",""]},{"time":144000,"params":["po",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - Screamers ×4 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. Dark pulses mark the beat changes between random images.); source samples `[{"time":96000,"params":["on",""]},{"time":116210.526315789,"params":["off",""]},{"time":176842.105263158,"params":["on",""]},{"time":196894.736842105,"params":["off",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - Tinky ×1 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A zoom pulse marks the growing sprite.); source samples `[{"time":176210.526315789,"params":["on",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.
  - TinkyScreamer ×17 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. A 50 ms underlay flash marks the image cue.); source samples `[{"time":75157.8947368421,"params":["on",""]},{"time":75315.7894736842,"params":["on",""]},{"time":75402.6315789474,"params":["on",""]},{"time":75473.6842105263,"params":["on",""]}]`; source script candidate(s): `Nocturnal Protocol (Fan Recreation)/custom_events/BlackScreen.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CamSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/CharSwing.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/PopUp.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Screamers.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/Tinky.lua`, `Nocturnal Protocol (Fan Recreation)/custom_events/TinkyScreamer.lua`, `Nocturnal Protocol (Fan Recreation)/custom_notetypes/CustardNote.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/icons.lua`, `Nocturnal Protocol (Fan Recreation)/scripts/letterbox.lua`, `Nocturnal Protocol (Fan Recreation)/stages/Forest.lua`.

### OtherfloorImport

- **n3ru / teto**
  - Camera Switch ×2 [partial-port; song.events] (The stage fades to black. The Miku version also fades the HUD.); source samples `[{"time":12000,"params":["0.1","off"]},{"time":14205.8823529412,"params":["0.1","on"]},{"time":12000,"params":["0.1","off"]},{"time":14205.8823529412,"params":["0.1","on"]}]`; source script candidate(s): `bin/mods/otropiso april fools/custom_events/Camera Switch.lua`, `bin/mods/otropiso april fools/scripts/Camera Switch.lua`.
  - Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":14205.8823529412,"params":["Dad","n3ru"]},{"time":14205.8823529412,"params":["Dad","n3ru"]}]`; source script candidate(s): `bin/mods/otropiso april fools/custom_events/change.lua`.

### PibbyImport

- **blueballed / normal**
  - Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":135953.757225434,"params":["dad","dad"]},{"time":135953.757225434,"params":["bf","bfnorm"]},{"time":147052.023121387,"params":["dad","mom"]},{"time":169248.554913295,"params":["dad","Pico"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); source samples `[{"time":13872.8323699422,"params":["0.1",""]},{"time":16647.3988439306,"params":["0.05",""]},{"time":19421.9653179191,"params":["0.05",""]},{"time":25924.8554913295,"params":["0.05",""]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":235838.150289018,"params":["camGame.alpha","0"]},{"time":236184.971098267,"params":["camGame.alpha","1"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); source samples `[{"time":13179.1907514451,"params":["bf","expoIn,0.7,10"]},{"time":58265.8959537572,"params":["dad","sineInOut,2"]},{"time":113757.225433526,"params":["dad","sineInOut,1.2,3"]},{"time":123468.208092485,"params":["600,580","sineInOut,0.7,3"]}]`; source script candidate(s): `mods/Pibby Rescript/custom_events/camera tween.lua`, `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
- **blueballed / easy**
  - Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":135953.757225434,"params":["dad","dad"]},{"time":135953.757225434,"params":["bf","bfnorm"]},{"time":147052.023121387,"params":["dad","mom"]},{"time":169248.554913295,"params":["dad","Pico"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); source samples `[{"time":13872.8323699422,"params":["0.1",""]},{"time":16647.3988439306,"params":["0.05",""]},{"time":19421.9653179191,"params":["0.05",""]},{"time":25924.8554913295,"params":["0.05",""]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":235838.150289018,"params":["camGame.alpha","0"]},{"time":236184.971098267,"params":["camGame.alpha","1"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); source samples `[{"time":13179.1907514451,"params":["bf","expoIn,0.7,10"]},{"time":58265.8959537572,"params":["dad","sineInOut,2"]},{"time":113757.225433526,"params":["dad","sineInOut,1.2,3"]},{"time":123468.208092485,"params":["600,580","sineInOut,0.7,3"]}]`; source script candidate(s): `mods/Pibby Rescript/custom_events/camera tween.lua`, `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
- **blueballed / hard**
  - Change Character ×10 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":135953.757225434,"params":["dad","dad"]},{"time":135953.757225434,"params":["bf","bfnorm"]},{"time":147052.023121387,"params":["dad","mom"]},{"time":169248.554913295,"params":["dad","Pico"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - NEW Add Camera Zoom ×27 [partial-port; song.events] (Game and HUD zoom pulses approximate the source shader.); source samples `[{"time":13872.8323699422,"params":["0.1",""]},{"time":16647.3988439306,"params":["0.05",""]},{"time":19421.9653179191,"params":["0.05",""]},{"time":25924.8554913295,"params":["0.05",""]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":235838.150289018,"params":["camGame.alpha","0"]},{"time":236184.971098267,"params":["camGame.alpha","1"]}]`; source script candidate(s): `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.
  - camera tween ×6 [partial-port; song.camEvents] (Absolute XY shots use center framing. Named targets retain their timing and easing.); source samples `[{"time":13179.1907514451,"params":["bf","expoIn,0.7,10"]},{"time":58265.8959537572,"params":["dad","sineInOut,2"]},{"time":113757.225433526,"params":["dad","sineInOut,1.2,3"]},{"time":123468.208092485,"params":["600,580","sineInOut,0.7,3"]}]`; source script candidate(s): `mods/Pibby Rescript/custom_events/camera tween.lua`, `mods/Pibby Rescript/data/blueballed/Intro.lua`, `mods/Pibby Rescript/data/blueballed/assetsOptmz.lua`, `mods/Pibby Rescript/data/blueballed/events.lua`, `mods/Pibby Rescript/data/blueballed/shader.lua`, `mods/Pibby Rescript/data/blueballed/soundwave.lua`.

### SimpgirlImport

- **bullshit / stx**
  - Stahen0 ×199 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["",""]},{"time":648.648648648649,"params":["",""]},{"time":1297.2972972973,"params":["",""]},{"time":1945.94594594595,"params":["",""]}]`.
  - cameraZoomIn ×10 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":10378.3783783784,"params":["1.3","3"]},{"time":18162.1621621622,"params":["0.6","1"]},{"time":31135.1351351351,"params":["1","1"]},{"time":37621.6216216216,"params":["1","1"]}]`.
  - gaz ×8 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["","acik"]},{"time":20756.7567567568,"params":["",""]},{"time":41513.5135135135,"params":["","acik"]},{"time":51891.8918918919,"params":["",""]}]`.
  - ortasikis ×8 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["",""]},{"time":35027.027027027,"params":["",""]},{"time":36324.3243243243,"params":["",""]},{"time":49297.2972972973,"params":["",""]}]`.
- **deathstruck / stx**
  - Stahen0 ×150 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":648.648648648649,"params":["0.05","0.05"]},{"time":1297.2972972973,"params":["0.05","0.05"]},{"time":1621.62162162162,"params":["0.05","0.05"]},{"time":1945.94594594595,"params":["0.05","0.05"]}]`.
  - cameraZoomIn ×59 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.8","1"]},{"time":2273.64864864865,"params":["0.5","1"]},{"time":2601.35135135135,"params":["0.7","1"]},{"time":11679.0540540541,"params":["0.6","1"]}]`.
  - gaz ×28 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":2594.59459459459,"params":["",""]},{"time":11675.6756756757,"params":["","acik"]},{"time":12972.972972973,"params":["acik",""]},{"time":22054.054054054,"params":["","acik"]}]`.
  - ortasikis ×24 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":2597.97297297297,"params":["",""]},{"time":44108.1081081081,"params":["",""]},{"time":46702.7027027027,"params":["",""]},{"time":49297.2972972973,"params":["",""]}]`.
- **iwannahangmyslf / stx**
  - Stahen0 ×500 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":7680,"params":["",""]},{"time":8040,"params":["",""]},{"time":8400,"params":["",""]},{"time":8760,"params":["",""]}]`.
  - gaz ×16 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["","acik"]},{"time":7680,"params":["",""]},{"time":15360,"params":["acik",""]},{"time":46080,"params":["","acik"]}]`.
- **painless / stx**
  - Stahen0 ×270 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":9600,"params":["",""]},{"time":10200,"params":["",""]},{"time":10800,"params":["",""]},{"time":11400,"params":["",""]}]`.
  - gaz ×10 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["","acik"]},{"time":9600,"params":["",""]},{"time":28800,"params":["acik",""]},{"time":48000,"params":["","acik"]}]`.
  - ortasikis ×10 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":9600,"params":["",""]},{"time":22800,"params":["",""]},{"time":24000,"params":["",""]},{"time":28800,"params":["",""]}]`.
- **shrimpfatuated / stx**
  - Stahen0 ×428 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.03","0.03"]},{"time":342.857142857143,"params":["0.03","0.03"]},{"time":685.714285714286,"params":["0.03","0.03"]},{"time":1028.57142857143,"params":["0.03","0.03"]}]`.
  - cameraZoomIn ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":21942.8571428571,"params":["1.3","3"]},{"time":32914.2857142857,"params":["0.6","1"]}]`.
  - gaz ×11 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["","acik"]},{"time":21942.8571428571,"params":["",""]},{"time":43885.7142857143,"params":["acik",""]},{"time":65828.5714285714,"params":["","acik"]}]`.
  - ortasikis ×30 [partial-port; song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["",""]},{"time":6171.42857142857,"params":["",""]},{"time":10971.4285714286,"params":["",""]},{"time":12171.4285714286,"params":["",""]}]`.

### YenImport

- **17-tax / buck**
  - Add Default Camera Zoom ×24 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":256.410256410256,"params":["0.55","true"]},{"time":19743.5897435897,"params":["0.75","true"]},{"time":20512.8205128205,"params":["0.55","true"]},{"time":36410.2564102564,"params":["0.75","true"]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/17-tax/Middle.hx`, `assets/shared/data/17-tax/RepoIntro.hx`, `assets/shared/data/17-tax/script.hx`, `assets/shared/data/17-tax/script.lua`.
  - Cinematics (With HUD) ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":128.205128205128,"params":["1","40"]},{"time":19743.5897435897,"params":["1","60"]},{"time":20512.8205128205,"params":["1","40"]}]`; source script candidate(s): `assets/shared/custom_events/Cinematics (With HUD).lua`, `assets/shared/data/17-tax/Middle.hx`, `assets/shared/data/17-tax/RepoIntro.hx`, `assets/shared/data/17-tax/script.hx`, `assets/shared/data/17-tax/script.lua`.
  - hide hud ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["1",""]},{"time":20512.8205128205,"params":["1",""]}]`; source script candidate(s): `assets/shared/custom_events/hide hud.hx`, `assets/shared/data/17-tax/Middle.hx`, `assets/shared/data/17-tax/RepoIntro.hx`, `assets/shared/data/17-tax/script.hx`, `assets/shared/data/17-tax/script.lua`.
- **afro-demon / buck**
  - <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":16666.6666666667,"params":["Usefull Add Camera Zoom","1"]},{"time":16770.8333333333,"params":["Change Camera Zooming Mult","1"]},{"time":30000,"params":["Usefull Add Camera Zoom","4"]},{"time":30104.1666666667,"params":["Change Camera Zooming Mult","1"]}]`; source script candidate(s): `assets/shared/data/afro-demon/script.lua`.
  - Change Character ×5 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":36250,"params":["Dad","afro2"]},{"time":36666.6666666667,"params":["Dad","afro"]},{"time":43333.3333333333,"params":["Dad","afro2"]},{"time":56354.1666666666,"params":["Dad","afro"]}]`; source script candidate(s): `assets/shared/data/afro-demon/script.lua`.
  - Usefull Add Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":83333.3333333333,"params":["4",""]}]`; source script candidate(s): `assets/shared/data/afro-demon/script.lua`.
- **asylum / buck**
  - <blank> ×42 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":30967.7419354839,"params":["Usefull Add Camera Zoom","2"]},{"time":36129.0322580645,"params":["Usefull Add Camera Zoom","4"]},{"time":38709.6774193548,"params":["Usefull Add Camera Zoom","2"]},{"time":50322.5806451613,"params":["Usefull Add Camera Zoom","4"]}]`; source script candidate(s): `assets/shared/data/asylum/cutscene.lua`, `assets/shared/data/asylum/script copy.lua`, `assets/shared/data/asylum/script.hx`, `assets/shared/data/asylum/script.lua`, `assets/shared/data/asylum/scripts/intro.hx`, `assets/shared/data/asylum/scripts/ui.hx`, `assets/shared/stages/asylum.lua`.
  - Asylum Chat ×7 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":42580.6451612903,"params":["{orange}[Cappa]:{orange} さてさて",""]},{"time":93548.3870967743,"params":["{orange}[Cappa]:{orange} ゼェゼェ...",""]},{"time":133548.387096774,"params":["{orange}[Cappa]:{orange} おお",""]},{"time":136129.032258065,"params":["{red}[Namasute]:{red} 死体は埋めてやるからな..",""]}]`; source script candidate(s): `assets/shared/data/asylum/cutscene.lua`, `assets/shared/data/asylum/script copy.lua`, `assets/shared/data/asylum/script.hx`, `assets/shared/data/asylum/script.lua`, `assets/shared/data/asylum/scripts/intro.hx`, `assets/shared/data/asylum/scripts/ui.hx`, `assets/shared/stages/asylum.lua`.
  - Set Property ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":132903.225806452,"params":["opponentCameraOffset[0]","550"]},{"time":132903.225806452,"params":["opponentCameraOffset[1]","100"]},{"time":135483.870967742,"params":["opponentCameraOffset[0]","0"]},{"time":135483.870967742,"params":["opponentCameraOffset[1]","0"]}]`; source script candidate(s): `assets/shared/data/asylum/cutscene.lua`, `assets/shared/data/asylum/script copy.lua`, `assets/shared/data/asylum/script.hx`, `assets/shared/data/asylum/script.lua`, `assets/shared/data/asylum/scripts/intro.hx`, `assets/shared/data/asylum/scripts/ui.hx`, `assets/shared/stages/asylum.lua`.
- **deadair70l / buck**
  - Black Screen ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["",""]},{"time":3428.57142857143,"params":["",""]},{"time":31071.4285714286,"params":["",""]},{"time":33988.0952380952,"params":["",""]}]`; source script candidate(s): `assets/shared/custom_events/Black Screen.lua`, `assets/shared/data/deadair70L/barrasyshader.lua`, `assets/shared/data/deadair70L/notes script.lua`, `assets/shared/data/deadair70L/script.lua`, `assets/shared/stages/black.lua`.
  - Set Property ×1 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":0,"params":["camZooming","true"]}]`; source script candidate(s): `assets/shared/data/deadair70L/barrasyshader.lua`, `assets/shared/data/deadair70L/notes script.lua`, `assets/shared/data/deadair70L/script.lua`.
  - WARNING ×12 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":33988.0952380952,"params":["",""]},{"time":34988.0952380952,"params":["",""]},{"time":35321.4285714286,"params":["",""]},{"time":37904.7619047619,"params":["",""]}]`; source script candidate(s): `assets/shared/custom_events/WARNING.lua`, `assets/shared/data/deadair70L/barrasyshader.lua`, `assets/shared/data/deadair70L/notes script.lua`, `assets/shared/data/deadair70L/script.lua`.
- **friedrice / buck**
  - Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); source samples `[{"time":60923.0769230769,"params":["dad","-alt"]}]`; source script candidate(s): `assets/shared/data/friedrice-old/script.lua`, `assets/shared/data/friedrice/script.hx`, `assets/shared/data/friedrice/script.lua`.
  - Set Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.7","70, cubeOut"]}]`; source script candidate(s): `assets/shared/custom_events/Set Camera Zoom.lua`, `assets/shared/data/friedrice-old/script.lua`, `assets/shared/data/friedrice/script.hx`, `assets/shared/data/friedrice/script.lua`.
  - camera angle bro ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["30","0.0001"]},{"time":115.384615384615,"params":["0","7"]}]`; source script candidate(s): `assets/shared/custom_events/camera angle bro.lua`, `assets/shared/data/friedrice-old/script.lua`, `assets/shared/data/friedrice/script.hx`, `assets/shared/data/friedrice/script.lua`.
  - hide hud ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.0001",""]},{"time":7153.84615384615,"params":["1",""]},{"time":105230.769230769,"params":["2",""]},{"time":114461.538461538,"params":["1",""]}]`; source script candidate(s): `assets/shared/custom_events/hide hud.hx`, `assets/shared/data/friedrice-old/script.lua`, `assets/shared/data/friedrice/script.hx`, `assets/shared/data/friedrice/script.lua`.
- **friedrice / old**
  - Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); source samples `[{"time":59769.2307692308,"params":["dad","-alt"]}]`; source script candidate(s): `assets/shared/data/friedrice-old/script.lua`, `assets/shared/data/friedrice/script.hx`, `assets/shared/data/friedrice/script.lua`.
- **furdevil / buck**
  - <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":78200,"params":["Change Camera Zooming Mult","0.5"]},{"time":78300,"params":["Usefull Add Camera Zoom","1"]},{"time":102400,"params":["Usefull Add Camera Zoom","4"]},{"time":161400,"params":["Change Camera Zooming Mult","0.5"]}]`; source script candidate(s): `assets/shared/data/furdevil/Middle.hx`, `assets/shared/data/furdevil/script.lua`.
  - Add Default Camera Zoom ×28 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":52800,"params":["0.1",""]},{"time":104004.166666667,"params":["-0.1",""]},{"time":129600,"params":["0.05",""]},{"time":130200,"params":["0.05",""]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/furdevil/Middle.hx`, `assets/shared/data/furdevil/script.lua`.
  - Change Character ×4 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":78400,"params":["bf","17hone-alt"]},{"time":104000,"params":["bf","17hone"]},{"time":161600,"params":["bf","17hone-alt"]},{"time":188400,"params":["bf","17hone"]}]`; source script candidate(s): `assets/shared/data/furdevil/Middle.hx`, `assets/shared/data/furdevil/script.lua`.
- **j-crisis / buck**
  - sub ×11 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["",""]},{"time":543.75,"params":["",""]},{"time":1928.57142857143,"params":["n",""]},{"time":84857.1428571429,"params":["",""]}]`; source script candidate(s): `assets/shared/data/j-crisis/gameover.lua`, `assets/shared/data/j-crisis/script.lua`.
- **mens-finale / buck-2**
  - <blank> ×21 [partial-port; song.events + ignored] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":335.195530726257,"params":["mens event","amakunai"]},{"time":1340.78212290503,"params":["mens event","amakunaicancel"]},{"time":1340.78212290503,"params":["change sinema offset","75"]},{"time":22793.2960893855,"params":["change sinema offset","150"]}]`; source script candidate(s): `assets/shared/data/mens-finale/script.hx`, `assets/shared/data/mens-finale/script.lua`.
  - Change Character ×1 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":24134.0782122905,"params":["dad","cursedJ"]},{"time":24134.0782122905,"params":["dad","cursedJ"]}]`; source script candidate(s): `assets/shared/data/mens-finale/script.hx`, `assets/shared/data/mens-finale/script.lua`.
- **mens-finale / buck**
  - <blank> ×23 [partial-port; song.events + ignored] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":335.195530726257,"params":["mens event","amakunai"]},{"time":1340.78212290503,"params":["mens event","amakunaicancel"]},{"time":1340.78212290503,"params":["change sinema offset","75"]},{"time":22793.2960893855,"params":["change sinema offset","150"]}]`; source script candidate(s): `assets/shared/data/mens-finale/script.hx`, `assets/shared/data/mens-finale/script.lua`.
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":22960.8938547486,"params":["dad","transJ"]},{"time":24134.0782122905,"params":["dad","cursedJ"]},{"time":24134.0782122905,"params":["dad","cursedJ"]}]`; source script candidate(s): `assets/shared/data/mens-finale/script.hx`, `assets/shared/data/mens-finale/script.lua`.
- **pao-de-queijo / buck**
  - Add Default Camera Zoom ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":15882.3529411765,"params":["-0.1",""]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/pao-de-queijo-old/oldpao.lua`, `assets/shared/data/pao-de-queijo/pao.lua`.
- **raevejagt / buck**
  - Add Default Camera Zoom ×17 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":11034.4827586207,"params":["0.7","true"]},{"time":27586.2068965517,"params":["0.7","true"]},{"time":54396.551724138,"params":["0.7","true"]},{"time":55172.4137931035,"params":["0.65","true"]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
  - Black Screen ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":132068.965517241,"params":["",""]}]`; source script candidate(s): `assets/shared/custom_events/Black Screen.lua`, `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`, `assets/shared/stages/black.lua`.
  - Cinematics (With HUD) ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["1","20"]},{"time":172.413793103448,"params":["1","50"]},{"time":517.241379310345,"params":["1","40"]},{"time":77241.3793103448,"params":["2","55"]}]`; source script candidate(s): `assets/shared/custom_events/Cinematics (With HUD).lua`, `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
  - Set Property ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":33103.4482758621,"params":["defaultCamZoom","0.5"]},{"time":66099.1379310345,"params":["cameraSpeed","5"]},{"time":66896.551724138,"params":["cameraSpeed","3"]},{"time":67500,"params":["cameraSpeed","1"]}]`; source script candidate(s): `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
  - camera angle bro ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":66120.6896551724,"params":["-10","2"]},{"time":66896.551724138,"params":["0","1.5"]}]`; source script candidate(s): `assets/shared/custom_events/camera angle bro.lua`, `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
  - hide hud ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":344.827586206897,"params":["1",""]},{"time":32758.6206896552,"params":["1",""]},{"time":132068.965517241,"params":["0.001",""]}]`; source script candidate(s): `assets/shared/custom_events/hide hud.hx`, `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
- **raevejagt / remix**
  - <blank> ×10 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["Change Camera Zooming Mult","2"]},{"time":78.9473684210527,"params":["Usefull Add Camera Zoom","4"]},{"time":60315.7894736842,"params":["Change Camera Zooming Mult","0.6"]},{"time":60552.6315789473,"params":["Usefull Add Camera Zoom","2"]}]`; source script candidate(s): `assets/shared/data/raevejagt-remix/script.lua`, `assets/shared/data/raevejagt/script.lua`.
- **real-gold / buck**
  - Add Default Camera Zoom ×14 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.9","true"]},{"time":8000,"params":["0.8","true"]},{"time":23500,"params":["0.9","true"]},{"time":24000,"params":["0.8","true"]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/real-gold/script.lua`.
  - Black Screen ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":106000,"params":["",""]}]`; source script candidate(s): `assets/shared/custom_events/Black Screen.lua`, `assets/shared/data/real-gold/script.lua`, `assets/shared/stages/black.lua`.
  - Cinematics (With HUD) ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":72000,"params":["0.5","90"]},{"time":88000,"params":["0.5","0"]},{"time":104000,"params":["0.5","150"]},{"time":104500,"params":["0.5","180"]}]`; source script candidate(s): `assets/shared/custom_events/Cinematics (With HUD).lua`, `assets/shared/data/real-gold/script.lua`.
  - camera angle bro ×9 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":72000,"params":["-3","1"]},{"time":74000,"params":["3","1"]},{"time":76000,"params":["-3","1"]},{"time":78000,"params":["3","1"]}]`; source script candidate(s): `assets/shared/custom_events/camera angle bro.lua`, `assets/shared/data/real-gold/script.lua`.
- **sebone-conditioning / buck**
  - Add Default Camera Zoom ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":22372.8813559322,"params":["0.3",""]},{"time":33220.3389830509,"params":["0.5","true"]},{"time":76610.1694915254,"params":["0.3",""]},{"time":130847.457627119,"params":["0.5","true"]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/sebone-conditioning-old/script.lua`, `assets/shared/data/sebone-conditioning/script.lua`, `assets/shared/data/sebone-conditioning/scripts/Middle.hx`, `assets/shared/data/sebone-conditioning/scripts/scream.lua`, `assets/shared/data/sebone-conditioning/scripts/script.hx`.
  - Tilt Camera ×19 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":55593.220338983,"params":["3","1"]},{"time":56949.1525423728,"params":["3","1"]},{"time":58305.0847457627,"params":["3","1"]},{"time":58813.5593220339,"params":["-5","1"]}]`; source script candidate(s): `assets/shared/custom_events/Tilt Camera.lua`, `assets/shared/data/sebone-conditioning-old/script.lua`, `assets/shared/data/sebone-conditioning/script.lua`, `assets/shared/data/sebone-conditioning/scripts/Middle.hx`, `assets/shared/data/sebone-conditioning/scripts/scream.lua`, `assets/shared/data/sebone-conditioning/scripts/script.hx`.
  - hide hud ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0.000001",""]},{"time":22376.4124293785,"params":["0.8",""]},{"time":76613.7005649717,"params":["1",""]},{"time":120000,"params":["1",""]}]`; source script candidate(s): `assets/shared/custom_events/hide hud.hx`, `assets/shared/data/sebone-conditioning-old/script.lua`, `assets/shared/data/sebone-conditioning/script.lua`, `assets/shared/data/sebone-conditioning/scripts/Middle.hx`, `assets/shared/data/sebone-conditioning/scripts/scream.lua`, `assets/shared/data/sebone-conditioning/scripts/script.hx`.
- **sweet-business / buck**
  - Add Default Camera Zoom ×32 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":21279.0697674419,"params":["0.7","true"]},{"time":21627.9069767442,"params":["0.8","true"]},{"time":21976.7441860465,"params":["0.9","true"]},{"time":22325.5813953488,"params":["0.5","true"]}]`; source script candidate(s): `assets/shared/custom_events/Add Default Camera Zoom.hx`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); source samples `[{"time":50656.146179402,"params":["dad","-alt"]}]`; source script candidate(s): `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Black Screen ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":81251.3842746402,"params":["",""]},{"time":81727.5747508306,"params":["",""]},{"time":104108.527131783,"params":["",""]},{"time":104584.717607974,"params":["",""]}]`; source script candidate(s): `assets/shared/custom_events/Black Screen.lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`, `assets/shared/stages/black.lua`.
  - Change Camera Zooming Mult ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":11162.7906976744,"params":["0.25",""]},{"time":16744.1860465116,"params":["0.5",""]},{"time":22325.5813953488,"params":["1",""]},{"time":116821.559713237,"params":["1.2",""]}]`; source script candidate(s): `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Cinematics (With HUD) ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":65537.0985603544,"params":["0.5","90"]},{"time":66489.4795127354,"params":["0.2","0"]},{"time":96965.6699889259,"params":["4","80"]},{"time":103632.336655593,"params":["0.1","40"]}]`; source script candidate(s): `assets/shared/custom_events/Cinematics (With HUD).lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Set Camera Target ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":33837.2093023256,"params":["dad",""]},{"time":116821.559713237,"params":["dad","0.9"]},{"time":117216.296555342,"params":["","1"]}]`; source script candidate(s): `assets/shared/custom_events/Set Camera Target.lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Set Property ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":47441.8604651163,"params":["opponentCameraOffset[0]","-75"]},{"time":47441.8604651163,"params":["opponentCameraOffset[1]","75"]},{"time":47441.8604651163,"params":["boyfriendCameraOffset[0]","75"]},{"time":47441.8604651163,"params":["boyfriendCameraOffset[1]","75"]},{"time":50537.0985603544,"params":["camZoomingDecay","2"]},{"time":51251.3842746401,"params":["camZoomingDecay","1"]}]`; source script candidate(s): `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Toggle Trail ×1 [partial-port; local-runtime] (Five tinted 3D afterimages sampled every 50 ms approximate the source sprite trail; additive blending is unavailable.); source samples `[{"time":116821.559713237,"params":["1",""]}]`; source script candidate(s): `assets/shared/custom_events/Toggle Trail.lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - Usefull Add Camera Zoom ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":11162.7906976744,"params":["1","0.5"]},{"time":20930.2325581395,"params":["4",""]},{"time":89346.6223698783,"params":["2",""]},{"time":96965.6699889259,"params":["4",""]}]`; source script candidate(s): `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - camera angle bro ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":33837.2093023256,"params":["0","1"]},{"time":65537.0985603544,"params":["10","2"]},{"time":66489.4795127354,"params":["0","1"]},{"time":116821.559713237,"params":["5","1"]}]`; source script candidate(s): `assets/shared/custom_events/camera angle bro.lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
  - uwu ×5 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":33837.2093023256,"params":["sb2","flash"]},{"time":35930.2325581395,"params":["sb2","black"]},{"time":36279.0697674419,"params":["sb2","black"]},{"time":36279.0697674419,"params":["sb2","flash"]}]`; source script candidate(s): `assets/shared/custom_events/uwu.lua`, `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.
- **sweet-business / old**
  - Alt Idle Animation ×1 [partial-port; local-runtime] (Source sprites select the requested idle; 3D avatars require a matching idle track.); source samples `[{"time":41004.6728971963,"params":["dad","-alt"]}]`; source script candidate(s): `assets/shared/data/sweet-business-old/script.lua`, `assets/shared/data/sweet-business/kawaii.lua`, `assets/shared/data/sweet-business/script.lua`, `assets/shared/data/sweet-business/scripts/script.hx`.

### YermanImport

- **12am / normal**
  - CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":78367.3469387754,"params":["add","0.1"]},{"time":97959.1836734693,"params":["sub",".1"]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/12am/12am.lua`, `mods/stages/12am.hx`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0",".0001"]},{"time":19591.8367346939,"params":["1","2"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/12am/12am.lua`, `mods/stages/12am.hx`.
  - Set Property ×3 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":19591.8367346939,"params":["camZooming","false"]},{"time":39183.6734693878,"params":["camZooming","true"]},{"time":78367.3469387754,"params":["camZooming","true"]}]`; source script candidate(s): `mods/data/12am/12am.lua`, `mods/stages/12am.hx`.
- **adspace / normal**
  - Camera Flash ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":13241.3793103448,"params":["FFFFFF","0.5"]},{"time":39724.1379310345,"params":["FFFFFF","0.5"]}]`; source script candidate(s): `mods/custom_events/Camera Flash.lua`, `mods/scripts/camera.lua`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":66206.8965517241,"params":["0","2"]},{"time":72827.5862068965,"params":["1","0.01"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`.
  - izzybgcamera ×25 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["1.2",""]},{"time":9931.03448275862,"params":["1.35",""]},{"time":13241.3793103448,"params":["0.8",""]},{"time":19862.0689655172,"params":["1",""]}]`; source script candidate(s): `mods/custom_events/izzybgcamera.lua`, `mods/scripts/camera.lua`, `mods/stages/izzybg.lua`.
- **aura / normal**
  - <blank> ×1 [ignored; report] (Blank source event.); source samples `[{"time":123478.260869565,"params":["",""]}]`; source script candidate(s): `mods/data/aura/aura.lua`.
  - zoom out ×3 [unsupported; pfnEvents] (No handler for this event was found in the supplied Yerman pack.); source samples `[{"time":69565.2173913043,"params":[".7",""]},{"time":73043.4782608696,"params":["1.1",""]},{"time":86847.8260869565,"params":[".9",""]}]`; source script candidate(s): `mods/data/aura/aura.lua`.
- **bl3h / normal**
  - <blank> ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":67718.4466019418,"params":["jump",""]}]`; source script candidate(s): `mods/data/bl3h/bl3h.lua`.
- **chromokopia / normal**
  - Camera Flash ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":13241.3793103448,"params":["FFFFFF","0.5"]},{"time":39724.1379310345,"params":["FFFFFF","0.5"]}]`; source script candidate(s): `mods/custom_events/Camera Flash.lua`, `mods/data/chromokopia/script.hx`, `mods/scripts/camera.lua`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":66206.8965517241,"params":["0","2"]},{"time":72827.5862068965,"params":["1","0.01"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/chromokopia/script.hx`.
  - izzybgcamera ×25 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["1.2",""]},{"time":9931.03448275862,"params":["1.35",""]},{"time":13241.3793103448,"params":["0.8",""]},{"time":19862.0689655172,"params":["1",""]}]`; source script candidate(s): `mods/custom_events/izzybgcamera.lua`, `mods/data/chromokopia/script.hx`, `mods/scripts/camera.lua`, `mods/stages/izzybg.lua`.
- **contrast / normal**
  - CamZoom Change ×2 [unsupported; pfnEvents] (The song resets zoom on every update; the relative delta is transient, and an empty amount errors in the source. No sustained delta is emitted.); source samples `[{"time":78818.1818181818,"params":["sub","0.25"]},{"time":95590.9090909091,"params":["add",""]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/contrast/contrast.lua`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0","0.00001"]},{"time":9272.72727272727,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/contrast/contrast.lua`.
  - Play Animation ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":5045.45454545455,"params":["bluetooth","dad"]},{"time":8181.81818181818,"params":["bump","dad"]},{"time":8454.54545454545,"params":["bump","dad"]}]`; source script candidate(s): `mods/data/contrast/contrast.lua`.
- **crypwalk / normal**
  - angela ×1 [ignored; report] (Character sprite overlays are intentionally omitted; this pack uses 3D avatars. Aire Muerto is the only character-sprite exception.); source samples `[{"time":85970.1492537314,"params":["",""]}]`; source script candidate(s): `mods/custom_events/angela.lua`, `mods/custom_events/unangela.lua`, `mods/data/crypwalk/crypwalk.lua`.
  - unangela ×1 [ignored; report] (Character sprite overlays are intentionally omitted; this pack uses 3D avatars. Aire Muerto is the only character-sprite exception.); source samples `[{"time":87761.1940298508,"params":["",""]}]`; source script candidate(s): `mods/custom_events/angela.lua`, `mods/custom_events/unangela.lua`, `mods/data/crypwalk/crypwalk.lua`.
  - Cam Boom Speed ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0","1"]},{"time":57313.4328358209,"params":["1","1"]},{"time":71641.7910447761,"params":["2","1"]},{"time":78805.9701492537,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/Cam_Boom_Speed.lua`, `mods/data/crypwalk/crypwalk.lua`.
  - CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":78805.9701492537,"params":["add",".25"]},{"time":87761.1940298508,"params":["sub",".25"]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/crypwalk/crypwalk.lua`.
  - Change Character ×2 [partial-port; local-runtime] (Health icon only, subject to available character and icon assets.); source samples `[{"time":75223.8805970149,"params":["Dad","crypanim"]},{"time":78805.9701492537,"params":["Dad","yeahcryp2"]}]`; source script candidate(s): `mods/data/crypwalk/crypwalk.lua`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":78805.9701492537,"params":["0","1"]},{"time":87761.1940298508,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/crypwalk/crypwalk.lua`.
- **devilkid / normal**
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":66387.0967741936,"params":["0","1"]},{"time":78290.3225806453,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/devilkid/devilkid.lua`.
- **dogshi / normal**
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0","0.01"]},{"time":12387.0967741935,"params":["1","2"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/dogshi/dogshi.lua`.
- **hope / normal**
  - <blank> ×1 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":132068.965517241,"params":["weener",""]}]`; source script candidate(s): `mods/data/hope/hope.lua`.
  - ahha ×7 [partial-port; local-runtime] (Source media is staged on the song clock; runtime playback still requires verification. Source animation and retriggers use a centered overlay with the source stage zoom; stage-camera following is not reproduced.); source samples `[{"time":17413.7931034483,"params":["",""]},{"time":54482.7586206897,"params":["",""]},{"time":54482.7586206897,"params":["",""]},{"time":113103.448275862,"params":["",""]}]`; source script candidate(s): `mods/custom_events/ahha.lua`, `mods/data/hope/hope.lua`.
- **izzy-song / normal**
  - Dame Tu Cosita ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":8181.81818181818,"params":["dad","Dame"]},{"time":12545.4545454545,"params":["dad","Dame"]},{"time":16909.0909090909,"params":["dad","Dame"]}]`; source script candidate(s): `mods/custom_events/Dame Tu Cosita.lua`.
- **kidnplay / normal**
  - HUD bye bye ×2 [partial-port; song.camEvents + song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0","2"]},{"time":8888.88888888889,"params":["1","2"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/KidNPlay/kidnplay.lua`.
- **mono / normal**
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0",".0001"]},{"time":13617.0212765957,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/mono/mono.lua`.
- **morado / normal**
  - Set Property ×3 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":9000,"params":["beatsPerZoom","111111"]},{"time":9000,"params":["camZooming","true"]},{"time":57600,"params":["beatsPerZoom","4"]}]`; source script candidate(s): `mods/data/morado/morado.lua`.
- **neeb / normal**
  - Dame Tu Cosita ×3 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":8181.81818181818,"params":["dad","Dame"]},{"time":12545.4545454545,"params":["dad","Dame"]},{"time":16909.0909090909,"params":["dad","Dame"]}]`; source script candidate(s): `mods/custom_events/Dame Tu Cosita.lua`, `mods/data/neeb/neeb.lua`.
- **nova / normal**
  - CamZoom Change ×21 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":44486.4588656106,"params":["add","0.05"]},{"time":49146.6530403679,"params":["add","0.05"]},{"time":53806.8472151252,"params":["add","0.05"]},{"time":63127.2355646398,"params":["sub","0.15"]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/nova/nova.lua`, `mods/stages/novabg.hx`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["0","0.00001"]},{"time":13421.0526315789,"params":["1","13"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/nova/nova.lua`, `mods/stages/novabg.hx`.
- **paint / normal**
  - <blank> ×6 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":60895.5223880597,"params":["setQ","0.6"]},{"time":61343.2835820895,"params":["setQ","0.5"]},{"time":61791.0447761194,"params":["setQ","0.4"]},{"time":62238.8059701492,"params":["setQ","0.3"]}]`; source script candidate(s): `mods/data/paint/paint.lua`, `mods/data/paint/ui.hx`.
  - Set Property ×8 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":0,"params":["beatsPerZoom","123123"]},{"time":46567.1641791045,"params":["defaultCamZoom","0.7"]},{"time":60895.5223880597,"params":["black_.alpha","0.25"]},{"time":61343.2835820895,"params":["black_.alpha","0.5"]},{"time":61791.0447761194,"params":["black_.alpha","0.75"]},{"time":62238.8059701492,"params":["black_.alpha","1"]},{"time":91343.2835820896,"params":["camGame.visible","false"]},{"time":91343.2835820896,"params":["camHUD.visible","false"]}]`; source script candidate(s): `mods/data/paint/paint.lua`, `mods/data/paint/ui.hx`.
- **pizza-time / normal**
  - Set Property ×1 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":0,"params":["camZooming","true"]}]`; source script candidate(s): `mods/data/pizza-time/pizza-time.lua`.
  - Zoom Camera ×51 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":9142.85714285714,"params":[".80",""]},{"time":18285.7142857143,"params":["0.65",""]},{"time":26714.2857142857,"params":["0.80",""]},{"time":27428.5714285714,"params":["0.65",""]}]`; source script candidate(s): `mods/custom_events/Zoom Camera.lua`, `mods/data/pizza-time/pizza-time.lua`, `mods/scripts/camera.lua`.
- **verbalase / normal**
  - <blank> ×2 [ignored; report] (Blank source event.); source samples `[{"time":76000,"params":["sub","0.05"]},{"time":76800,"params":["sub","0.05"]}]`; source script candidate(s): `mods/data/verbalase/verbalase.lua`.
  - CamZoom Change ×13 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":16000,"params":["add","0.035"]},{"time":17400,"params":["add","0.035"]},{"time":19200,"params":["sub","0.035"]},{"time":22400,"params":["sub","0.035"]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/verbalase/verbalase.lua`.
  - Camera Flash ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":12800,"params":["ffffff","1"]},{"time":28800,"params":["FFFFFF","1"]},{"time":64000,"params":["FFFFFF","1"]},{"time":76800,"params":["ffffff","1"]}]`; source script candidate(s): `mods/custom_events/Camera Flash.lua`, `mods/data/verbalase/verbalase.lua`, `mods/scripts/camera.lua`.
  - HUD bye bye ×4 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":27600,"params":["0","0.1"]},{"time":28400,"params":["1","0.4"]},{"time":64000,"params":["0.3","0.3"]},{"time":66800,"params":["1","0.4"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/verbalase/verbalase.lua`.
- **yuh / normal**
  - <blank> ×37 [partial-port; song.events + song.camEvents] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":8333.33333333333,"params":["fadeHUD",""]},{"time":28000,"params":["zoomIn",""]},{"time":56888.8888888889,"params":["testZoom",""]},{"time":57333.3333333334,"params":["testZoom",""]}]`; source script candidate(s): `mods/data/yuh/yuh.lua`.
  - Set Property ×2 [partial-port; song.events] (Reviewed properties control stage alpha, beat pulses and decay. Source camera offsets are adapted to native 3D camera anchors at 100 pixels per stud.); source samples `[{"time":28444.4444444444,"params":["beatsPerZoom","1111111"]},{"time":42666.6666666667,"params":["beatsPerZoom","111111"]}]`; source script candidate(s): `mods/data/yuh/yuh.lua`.
- **yuno / normal**
  - CamZoom Change ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":45333.3333333333,"params":["add",".25"]},{"time":48000,"params":["sub",".25"]}]`; source script candidate(s): `mods/custom_events/CamZoom Change.lua`, `mods/data/yuno/yuno.lua`, `mods/stages/yunopark.lua`.
  - HUD bye bye ×2 [partial-port; song.events] (Uses a reviewed adaptation of the source handler.); source samples `[{"time":45166.6666666667,"params":["0","0.5"]},{"time":48000,"params":["1","1"]}]`; source script candidate(s): `mods/custom_events/HUD bye bye.lua`, `mods/data/yuno/yuno.lua`, `mods/stages/yunopark.lua`.

## Source note types and route limitations

The JSON lists each source chart's `noteTypes` definitions, observed non-default note types in the original chart, the type values retained in the built chart, source hash resolution, and the converter warning. The table shows `source type × count -> built count`; this verifies conversion data only, not that the target runtime invokes a custom note-type script or reproduces its behavior. Codename import rejects custom numeric note types without an explicit gameplay port; Psych import can retain note type labels while the associated custom note-type callback still has no imported script. A declared type is not proof it appears in the chart. A missing source chart is marked unresolved, not assumed to have no custom types.

For note-type fidelity, source and built chart counts establish whether labels survive conversion. Imported source note-type scripts are not executed, so note-specific health changes, visibility, animations or miss rules need an explicit local port and live test. Nocturnal Protocol's `CustardNote` has local runtime handling; both ending thresholds and replay remain in the live verification queue.

Gameplay rules are listed per difficulty with their serialized values and loader references. A manifest key or code reference does not establish that the rule ran. See `HANDOFF.md` for the deployed loader version and named live checks, and `TODO.md` for the remaining gameplay matrix. This audit does not promote gameplay keys to live-verified.

## Live verification ledger

The generator does not run playback checks. Read `HANDOFF.md` for the version, song, difficulty and limits of each recorded observation:

- **Rehearsal Studio, not the live client:** 113/113 chart starts, 62/62 stage swaps in both directions, 12 natural endings, and 29/29 video cues were verified for the Studio player. These checks establish chart loading and the recorded stage/media cases in that Studio artifact, not full gameplay-event parity or live Afternight behavior.
- **Live Afternight:** the handoff records individual checks of sprite presentation, custom/native countdowns, cutscene audio, credits, 3D rooms and stage glow. Loader 1.5.7 records include Firebrand crowd/burst/movement, Mesmerized's natural end and beat-idle disable/re-enable, and Reflejo's actual-label intro preload. The camera checks use `build/event-ports-*-1.5.7-final-verification.json`; later Yuh/Bl3h intervals use `build/event-ports-*-1.5.7-1.8.7-final-verification.json`. File existence and converter status alone do not establish a playback result; inspect the corresponding record.
- **Camera evidence correction:** Afternight replaces its camera tables between songs. Earlier multi-song observers that retained `globals.camGame` produced stale values after Stop. Their camera fields are superseded by the final runs using `globals.getCamera`. The old records remain available for their independent sound, media, event and cleanup observations. Converter 1.8.6 corrected cubic easing to native `cube*` names; 1.8.7 corrected Yuh/Bl3h circular easing to `circInOut`.
- **Yuh completion correction:** the 1.5.7 / 1.8.7 run exposed a race between its scheduled default reset and the native tween's final write. That record is not a passing reset result. Converter 1.8.8 with loader 1.5.8 applies the source default from tween completion; see `build/event-ports-yuh-1.5.8-*-verification.json` and the handoff for final and replay observations.
- **Friedrice fade correction:** the earlier camera checks did not measure fade visibility. A focused trace found native equal-time sorting dispatching its eight-second reveal before the instant blackout, which canceled the reveal. Converter 1.8.9 puts the blackout at song start and the reveal at step 1, matching the source lifecycle. Loader 1.5.9 changes only the version. The final natural-end, replay and interrupted-fade checks passed; `build/friedrice-fade-1.5.9-summary.json` links their observations and the earlier observer limitation. The native easing remains an approximation of the source `cubeOut`.
- **Bullshit note visibility:** converter 1.8.10 removes three incorrect Game Fade cues. The reviewed section callbacks change character tint and a stage backdrop; notes and HUD stay visible in normal play. `build/note-visibility-1.5.10-summary.json` checks the natural ending, replay, normal-speed opacity samples, Verbalase's retained 30% receptor opacity and cleanup against the archived deployed loader hash. No Bullshit screenshot was saved. The remaining silhouette/backdrop/bloom gap emits `stage-silhouette-unported`. `build/note-visibility-route-audit-1.5.10.json` records the other explicit note-opacity routes and partial HUD/player-only mappings. The user is editing working files separately; deployment/reloads remain paused and the observations apply to the archived source.
- **Layout and lighting observations:** `build/presentation-lighting-1.5.8-summary.json` links the measured Lágrimas sprite/video-container resize checks at 1280x720, 800x800 and 800x1000 and Izzy Song's night/day/Stop restoration. The portrait desktop capture shows the rendered sprite/notes/HUD; Frost's native portrait capture returned white. These checks do not establish every subtitle/credit layout, every room's source lighting or failure/natural-end coverage.
- **Media evidence limits:** Reflejo's final opening check observed all 24 intro pages and 85 distinct frame offsets with no unloaded visible page/image. Its zero loudness matches the silent source. Yuh's source-muted storyboard uses volume 0 even when `PlaybackLoudness` reports a nonzero decoded signal. These measures and the offline FFmpeg audit do not establish speaker-output recording or every-frame coverage.
- **Aire Muerto sprite checks:** loader 1.5.6 observations are recorded by song under `build/aire-*-1.5.6-verification.json`, with event names/times, changing frames, sheet readiness and Stop cleanup. Read the handoff for the observed intervals and media checks. These records do not establish full-song, every-frame or every-resolution fidelity. The earlier Reflejo 1.5.5 record retains a failed sheet-readiness observation; it is not a passing result.
- **Open live checks:** full playthroughs of all difficulty charts, both Nocturnal endings, gameplay rules and custom note types, every converted clip, and the late Game Guardians room transition remain separate tasks in `TODO.md`. Runtime unit tests cover seek/pause/loop and cleanup cases but do not establish live rendering or audio for every asset.
- No live claim is made here for event totals, note-type behavior, gameplay rule application, subtitles, credits coverage, or per-difficulty completeness unless the handoff explicitly names that observation. Asset/path presence and matching hashes prove source/build evidence only, not in-game rendering or sound output.

## Highest-value remaining work

1. Resolve the remaining unsupported routes listed above, using the original event parameters and handler evidence in the JSON. Keep empty source handlers separate from runtime omissions, and keep transient source camera changes separate from sustained zoom ports.
2. Validate custom note-type behavior in each of the 36 charts with non-default note labels. The chart rows preserve source/built counts, while source callback implementations remain unimported. Begin with Nocturnal Protocol's `CustardNote` and any label whose source chart sample changes gameplay or animation.
3. Check the visible limits of partial ports: character swaps may change only health icons; Sweet Business's selected avatar lacks its alternate idle; trails use 3D afterimages; Firebrand lacks the original tank rig clips even though crowd/burst/movement run; camera, screamer and flash effects can approximate the source. Image/video/subtitle events still need per-asset output checks. The event table includes each per-song instance and converter reason.
4. Compare callback-bearing source scripts against actual imported routes, beginning with song-specific `data/`/`stages/` callbacks and custom event files named beside unresolved events. The static inventory intentionally avoids interpreting or executing scripts; review semantics and port each needed behavior explicitly.
5. Run the remaining live matrix for gameplay rules, sprite-note animation, countdown, credits, pre-roll/video audio, subtitles, stage changes, and end/cleanup. Keep each observation tied to the exact pack, song, difficulty, loader hash and client build.
