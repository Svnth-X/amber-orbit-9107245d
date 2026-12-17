# Gameplay notes in 1.7.0

Nocturnal Protocol has ten collectible player taps. All four lanes use the same pink bowl. Mesmerized changes the approach of 185 heads, including nine with holds. The other named types primarily select singers or animations. Only the Custard needs a separate head image.

## Converter and player contract

[`gimmick_notes.py`](../../converters/gimmick_notes.py) accepts a converted chart with section-relative lanes. In `_convert_psych_pack`, call it after `convert_psych_chart` and before storing the difficulty. `source_path` is the mod folder containing `data` and `images`. The digest belongs to the original chart file.

```python
rules = gimmick_notes.stage_gimmicks(
    source_path, chart, sources.files[relative_chart]["sha256"],
    sources, artifacts, report["warnings"],
)
if rules:
    report["gameplay"]["gimmicks"] = rules
```

`note_inventory(chart)` also works on converted Codename charts. It returns one entry per fourth-field value in first-seen order. `type` is `null` for a missing field and `""` for an explicit empty value. `heads`, `playerHeads`, `opponentHeads` and `holds` count chart rows. The importer stores this list in `noteInventory` in its per-chart report.

`stage_gimmicks` returns a dictionary keyed by the exact type, including spaces, capitalization and the spelling of `SwicthYtrolled`. Each rule includes its inventory fields, `kind`, `side` (`player`, `opponent` or `both`) and the handler's `sourceSha256`. A match requires the song ID, source chart digest, actual typed rows, handler path and handler digest. The module registers inputs with `sources.add` and hashes the bytes again before use. A changed chart or handler skips the affected rules with a warning. Unknown songs return `{}`. The helper leaves the chart intact.

The nine reviewed difficulties yield 13 rules covering 1,522 heads. These counts describe converter output. Resolve the rule from the difficulty and the raw row type before assigning a singer or drawing a note. Keep the row's lane, time, duration and type through judgment. For the converted chart, a lane below four belongs to the section owner, the other bank belongs to the opposite side, and `lane % 4` gives left, down, up or right.

### Local playback

[`NoteVisuals` in the loader](../../runtime/fnfmodtest_loader.luau) checks the difficulty's chart digest, the rule's handler digest, type, kind and side before preparing a song. The existing `onUpdatePost` callback reads active notes from `globals.Notes`. The `onUpdate` callback still runs `SongHealth.update`. Presentation uses separate offsets for each run and leaves the raw row, scoring fields, native `texture`, hit window and hold timing alone.

`preloadPlayIcons` resolves the Custard PNG through `loadLocalContent` once. The loader checks the expected path, dimensions and preload readiness. The converter and offline tests check the bytes. If the preload fails, `rep.noteVisualError` records the failure and the native head remains visible. Matching pickups still suppress singing. The loader compares `rawData[1]` and `rawData[2] % 4` with `targets` and requires a player tap. It substitutes a private animation frame with the full 152×152 image, white tint and zero sprite-sheet offsets. The normal four-key strum scale already supplies the source's 0.7 factor.

When a player hits a Custard, the loader keeps `playAnim` off through ordinary singing and restores it in `onPlayerNoteHitPost`. A miss or the disappearance of a note also releases its frame. The loader tracks which note owns each pooled label. Before restoring the label it checks that the same pickup still owns the image. Stop retries failed cleanup independently of health and lane cleanup. An early engine exit and natural completion both release the visual state.

Mesmerized uses the rehearsal's exponential return curve. The loader samples the song clock and `globals.getSpeed()` with chart speed as the fallback. It reverses the vertical displacement on downscroll, keeps the angle direction, and gives each sustain segment the head's displacement without spinning the tail. The curve reaches zero at the receptor, including after a seek. This approximates the source's frame-by-frame rounding. Reduced motion disables both the displacement and spin. AM2:00 and Deadair70L apply the exported opacity as a multiplier so a native fade or hidden lane still takes effect. Deadair70L's value of one preserves the current native opacity.

Singer playback requires the requested directional clip on an existing actor. Blueballed checks for `singLEFT-alt2` and its three counterparts. Coppa uses the GF actor. Grim, Kokorate, Yellow and JJ require the matching model. Asylum can reuse a playing hold clip. If the model or clip is absent, normal animation handling continues and the loader records the missing role in `rep.noteVisuals.unavailableSingers`. These checks do not create actors, reproduce Asylum's camera choreography, change miss animations or schedule Yellow's idle timer.

`rep.noteVisuals` records `bound` for bindings, `active` for currently owned objects, `custardHeads` for image substitutions and `singerPlays` for accepted play requests. Rebinding a recycled object can increment a counter again. Use the pickup counter for collections. A failed visual update goes to `rep.noteVisualError`, and a failed end-of-song release goes to `rep.noteVisualCleanupError`.

### Nocturnal Protocol Hard

The source is `nocturnal_protocol_fan_recreation_1_/Nocturnal Protocol (Fan Recreation)`. `custom_notetypes/CustardNote.lua` lines 33 to 45 select texture `custard`, set both scales to `0.7`, clear `isSustainNote` and set `noAnimation`. Lines 48 to 60 add `0.23` health, increment the counter and restart a two-second message on a successful `goodNoteHit`. The handler defines no miss bonus, extra penalty, ignore flag or override of the ordinary note gain. The engine's exact gain order and cap remain unverified.

`gameplay.gimmicks.CustardNote` has `kind="collect"`, `side="player"`, `headsOnly=true`, `isSustainNote=false`, `noAnimation=true`, `scale=0.7` and `feedbackMs=2000`. `targets` contains the following sorted `[timeMs, lane]` pairs at chart precision.

| Pickup | Time (ms) | Lane |
| --- | ---: | ---: |
| 1 | 48000 | 0 |
| 2 | 72000 | 3 |
| 3 | 93473.6842105263 | 3 |
| 4 | 110842.105263158 | 2 |
| 5 | 115421.052631579 | 2 |
| 6 | 132473.684210526 | 3 |
| 7 | 146368.421052631 | 1 |
| 8 | 174315.789473684 | 0 |
| 9 | 191684.210526316 | 3 |
| 10 | 196736.842105263 | 0 |

Use `headImage` (`Assets/Notes/CustardNote.png`) relative to the pack. Verify `headSha256` against the PNG bytes. `headWidth` and `headHeight` are both 152. Draw the whole image without a sheet rect, lane tint or directional rotation. The source scale applies once to the original frame. A renderer using a pre-scaled normal head should account for that existing scale. The rehearsal packager can resolve this file like its other images and replace the path in a copy of the rule for rehearsal. The old `custardSkin` uses a separate 384×192 sheet layout.

The real note atlas is `images/custard.png` (1057×838). The XML's `imagePath` names `custardnote.png`, which the mod does not supply. `images/dayforest/custard.png` belongs to the scenery. `images/custard.xml` lines 45 to 48 point `purple0000`, `blue0000`, `green0000` and `red0000` at the same 153×93 rectangle at (452, 684). The converter places this crop at (-1, 40) on its original transparent 152×152 canvas. The overhanging column is transparent. All visible pixels fit inside bounds (1, 42, 150, 131), with exclusive right and bottom edges. Press, confirm and sustain frames stay out of the output.

| Input or pixel buffer | SHA-256 |
| --- | --- |
| `data/nocturnal-protocol/nocturnal-protocol-hard.json` | `505a5a383c938c827e7766b9f88abf070b537a702e25c599049ca2503d85b43a` |
| `custom_notetypes/CustardNote.lua` | `f1908b5994ad38c5b3ff522ac29a0cbc6395d45a34a5946e30de8236e91bb240` |
| `images/custard.png` | `4a81dc511ddb8661d8b017fc1fcbae3cc534e6973bd2b0d8b0bcf5682152ab72` |
| `images/custard.xml` | `65ab80a08b80aeb1325e2b447d3ebb1e14b00399e848e261f09c7ddb85dd0b84` |
| Decoded output RGBA, row-major | `cfa20a973aef2a062193281fb6330641dac6d6302e31fe9c0b25fec9bf1c5ea0` |

The helper adds one PNG byte string to `artifacts` for the pack writer and its ownership record. Missing or changed atlas files and invalid target sets produce a warning and no Custard rule or asset. The existing `stage_scenes` handler independently supplies `gameplay.custard` and the ending cues. For a new build, check that a difficulty with this mechanic has both the pickup rule and its image before starting playback. Otherwise a missing visual or callback can force an unintended result.

Keep `gameplay.custard` as the single source of `goal`, `heal` and `ending`. Suppress singing for each pickup and award its extra health and message once per successful player head. A miss, opponent callback, hold tick or untyped chord partner earns nothing. Keep normal scoring and ordinary health handling. `scripts/icons.lua` lines 9 to 15 independently subtract `0.019` on opponent heads when health starts above `0.25`.

At step 1248 (197052.632 ms in the export), lines 63 to 94 select the good image for exactly ten pickups and hide P2's icon. At nine, the bad branch hides P1's icon and assigns health `0.01`. A successful callback after the decision still updates collection, healing and feedback in the source. It cannot replace the chosen image. Step 1272 checks the current count again for the guardian's walk. The last pickup precedes the decision by about 315.79 ms. Whether a live judgment can arrive late enough to cross that boundary remains unknown. Clear pickup IDs, timers, icon state and the selected ending on Stop and replay. See the [Nocturnal source audit](../research/2026-12-17/10-nocturnal.md) for the original script locations and branch timing.

### Mesmerized

The two `kind="motion"` rules apply on either side. `offsetY` uses source pixels for upscroll. Reverse its sign for downscroll and keep `angle` in degrees. The source checks `strumTime - songPos < returnMs / scrollSpeed`. Its per-frame interpolation uses `floor(a + clamp(elapsedSeconds * rate, 0, maxRatio) * (b - a))` toward the original Y offset. `SwicthYtrolled` also interpolates its angle toward that same offset. The chart starts at speed 2.8 and requests scroll multipliers 0.5 at 106105.263 ms and 1.3 at 107368.421 ms, each over 0.01 seconds. Use the current scroll speed for the threshold.

| Handler in `Mesmerized/custom_notetypes` | `offsetY` | `angle` | `returnMs` | `rate` | `maxRatio` | `holdReturnMs` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `SwicthYtrolled.lua` | -360 | -360 | 950 | 6 | 1 | 850 |
| `GoFasttrolled.lua` | 4160 | 0 | 900 | 10 | 4 | 1000 |

Both scripts add a cosine wobble to sustain segments. Their return expressions multiply by the function `math.cos` without calling it (`SwicthYtrolled.lua` line 46 and `GoFasttrolled.lua` line 43). The converter reports `gimmick-hold-motion` and records `holdPolicy="followHead"` for a connected tail. `holdReturnMs` documents the source threshold. This adaptation preserves all nine opponent holds, their lengths and their judgment times. The handlers specify no custom hit, miss, damage or healing behavior. The similarly named `GoFast`, `SwicthY`, `MissNote` and `mimi` scripts have no matching rows.

### Singer and opacity rules

| Chart | Source behavior passed to the player |
| --- | --- |
| Blueballed Normal, Easy and Hard | `custom_notetypes/alt2.lua` forces the opponent's directional animation with suffix `-alt2`, including sustain callbacks. The three charts have 92, 85 and 99 such heads respectively, each with 14 holds. |
| Asylum Buck | `data/asylum/script.hx` lines 72 to 78 and 332 to 380 suppress ordinary miss and sing animation for `GF Sing`, `GRIM Sing` and `Kokorate Sing`. The intended roles are Coppa (GF), Grim and Kokorate. `cameraOffset` records [150, -150], [-400, 0] and [-350, 0] respectively. `preferHoldAnimation` selects an available `-hold` animation without restarting an active hold or loop. The source miss callback reads `note.noteType` before requiring `note == null` to play a miss animation. |
| AM2:00 Buck | `data/am2-00/script.lua` lines 1 to 9 apply `alpha=0.3` to `GF Sing` and `No Animation`. Lines 63 to 72 route the latter to Yellow and restart a 500 ms idle timer. Some heads share a lane and time with another type. Preserve both rows. |
| Deadair70L Buck | `data/deadair70L/notes script.lua` forces `alpha=1` on `No Animation`. Its one matching head is on the player side, so the separate opponent receptor callback does not apply. |
| Sholyfuckimgonnashum Normal | `data/sholyfuckimgonnashum/JJ.lua` lines 50, 56 and 131 to 150 route `No Animation` to JJ on opponent callbacks. The Raffi charts have no such rows. |

`kind="singer"` carries a role or suffix. `kind="appearance"` only supplies the visual property. `headsOnly=false` includes sustain callbacks. Keep `noAnimation` specific to the ordinary singer. A separate role still needs compatible animations. These rules supply no new character art.

Other source effects need independent support. Blueballed's `data/blueballed/shader.lua` lines 148 to 170 request a 100 ms randomized glitch on `Alt Animation` or `alt2` when shaders are enabled and conditionally override the former's singing. Miku's `scripts/doublenoteghost.lua` checks simultaneous heads for GF ghosts. Frenemy's `schmovingChar.lua` checks rightward `GF Sing` hits for Ligi, and `scripts/basegamenoteanim.lua` suppresses repeated sustain singing across types. Shatan checks `No Animation` in its drain callback with an undefined index and has no such rows. None of those effects follows solely from a named type. The [native contract audit](../research/2026-12-17/14-native-contracts.md) records direct handling for `No Animation` and `Alt Animation`. Matching clips for every singer and the eight `Hey!` reactions remain unverified.

## Inventory of all 113 charts

The comparison used `build/parity-wave2-1.6.1/packs/*/manifest.json`, each referenced chart and the supplied extracted sources. ImportedMod uses the workspace's `FNFModTest (Uses Codename Engine)` and Kora uses `Vs Kora/assets`. All 113 source chart digests and 725 script digests matched their manifest entries. The audit read the scripts as data. The 87,606 heads matched by timestamp, physical side, lane, duration and type, retaining duplicate multiplicity.

Of the 101 Psych charts, 36 have a nonempty note type. The 12 Codename charts use numeric type 0 throughout, exported as `""`. Psych contributes a further 4,090 explicit empty strings in Blueballed. The 4,759 named heads include 615 positive durations. All 13,700 positive durations in the table count once per head, before the player creates sustain segments.

| Converted type | Charts | Player heads | Opponent heads | Holds | Total heads |
| --- | ---: | ---: | ---: | ---: | ---: |
| Missing fourth field | 101 | 34,982 | 30,892 | 9,997 | 65,874 |
| `""` | 15 | 8,705 | 8,268 | 3,088 | 16,973 |
| `Alt Animation` | 13 | 226 | 1,288 | 214 | 1,514 |
| `GF Sing` | 19 | 536 | 935 | 312 | 1,471 |
| `No Animation` | 14 | 476 | 244 | 23 | 720 |
| `Kokorate Sing` | 1 | 355 | 0 | 4 | 355 |
| `alt2` | 3 | 0 | 276 | 42 | 276 |
| `GRIM Sing` | 1 | 220 | 0 | 11 | 220 |
| `GoFasttrolled` | 1 | 0 | 144 | 1 | 144 |
| `SwicthYtrolled` | 1 | 2 | 39 | 8 | 41 |
| `CustardNote` | 1 | 10 | 0 | 0 | 10 |
| `Hey!` | 5 | 8 | 0 | 0 | 8 |

### Charts with named types

Each row uses the chart filename without `Charts/` and `.json`. Counts apply to each listed chart. `Alt`, `GF` and `No Anim` abbreviate `Alt Animation`, `GF Sing` and `No Animation`.

| Pack | Chart | Named heads |
| --- | --- | --- |
| AireMuerto | `reflejo.normal` | No Anim 445 |
| Bweswees | `scream.hard` | Alt 197 |
| Frenemy | `shh.normal` | GF 52 |
| Frenemy | `shh.raffi`, `shhr.raffi` | GF 156 |
| Frenemy | `shlanshlan.normal` | GF 47 |
| Frenemy | `sholyfuckimgonnashum.normal` | GF 109, No Anim 16, Alt 17 |
| Frenemy | `sholyfuckimgonnashum.raffi`, `sholyfuckimgonnashumr.raffi` | GF 74, Alt 6 |
| Frenemy | `shungover.raffi`, `shungoverr.normal`, `shungoverr.raffi` | GF 37 |
| Gameoverse | `game-guardians.normal` | Alt 9 |
| Mesmerized | `mesmerized.mesmerized` | No Anim 19, GF 3, SwicthYtrolled 41, GoFasttrolled 144 |
| Miku | `stalker-a-idol-miku-mix.hard` | GF 147 |
| Nocturnal | `nocturnal-protocol.hard` | CustardNote 10, No Anim 5 |
| Otherfloor | `bubble.swag` | No Anim 10 |
| Otherfloor | `kiwi.shuzakimix` | GF 77 |
| Pibby | `blueballed.normal` | Alt 189, alt2 92, Hey! 2, GF 2 |
| Pibby | `blueballed.easy` | Alt 147, alt2 85, Hey! 1, GF 2 |
| Pibby | `blueballed.hard` | Alt 221, alt2 99, Hey! 2, GF 2 |
| Simpgirl | `deathstruck.stx` | Hey! 2 |
| Yen | `17-tax.buck` | Alt 348, No Anim 58 |
| Yen | `afro-demon.buck` | No Anim 16 |
| Yen | `am2-00.buck` | GF 60, No Anim 57 |
| Yen | `asylum.buck` | GF 342, GRIM Sing 220, Kokorate Sing 355 |
| Yen | `deadair70l.buck` | No Anim 1, Alt 82 |
| Yen | `friedrice.buck` | Alt 278, Hey! 1 |
| Yen | `furdevil.buck` | No Anim 10 |
| Yen | `mens-finale.buck-2` | No Anim 6 |
| Yen | `mens-finale.buck` | No Anim 68 |
| Yen | `sweet-business.buck` | Alt 3 |
| Yen | `weaker-yen.buck` | No Anim 8 |
| Yerman | `adspace.normal` | No Anim 1 |
| Yerman | `devilkid.normal` | GF 57 |
| Yerman | `verbalase.normal` | Alt 11 |

### Charts without named types

| Pack | Count | Chart names and difficulties |
| --- | ---: | --- |
| AireMuerto | 3 | Normal for detras-del-palo, lagrimas-de-sangre and se-busca |
| Frenemy | 10 | shatan.normal, shatan.raffi, shatanr.raffi, shaubergine.normal, shelixir.normal, shelixir.raffi, shelixirr.raffi, shlasher.normal, shungover.normal, shwardance.normal |
| ImportedMod | 8 | Normal for backrooms, ena, firebrand, funk101, memory-card, oh-brother, paco and snowed-in |
| Kora | 4 | Hard for da-pulse-fox, love-flower, not-triple-times and sum-dubstep-with-beep |
| Otherfloor | 4 | chickensandwich.buck, n3ru.teto, pepe.pepe, romitoaethos.old |
| Simpgirl | 4 | STX for bullshit, iwannahangmyslf, painless and shrimpfatuated |
| Yen | 14 | dekkai.buck, dekkai.old, friedrice.old, j-crisis.buck, pao-de-queijo.buck, pao-de-queijo.old, raevejagt.buck, raevejagt.remix, real-gold.buck, real-gold.null, revolution.buck, sebone-conditioning.buck, sebone-conditioning.old, sweet-business.old |
| Yerman | 30 | Normal for 12am, 1k, 50cents, aura, biz4rr3, bl3h, chromokopia, contrast, croc64, crypwalk, deluxe, dogshi, faith, fuhgeddaboudit, hope, interesting, izzy-song, kidnplay, mono, morado, neeb, nova, paint, pizza-time, salesday, slitherman, untitled, wingz, yuh and yuno |

The 32 cosmetic Yerman `arrowSkin` bindings fall outside this inventory of note behavior.

## Offline verification

Run both commands at the repository root.

```powershell
python -B -m unittest discover -s tests -p test_gimmick_notes.py -v
python -B -m unittest discover -s tests -p test_loader_gimmicks.py -v
```

The [converter tests](../../tests/test_gimmick_notes.py) use temporary directories for output, check the original atlas crop and pack ownership, reject changed sources and invalid targets, and compare the wave 2 charts to the originals. The [loader tests](../../tests/test_loader_gimmicks.py) compile the full loader and exercise its callbacks with local Luau fixtures. The four source charts exercise 10 Custard substitutions, 185 motion heads and 118 opacity heads. Other fixtures cover failed preload, hit and miss cleanup, same-frame label reuse, replacement owners, retry, replay, downscroll, reduced motion, changing speed and conditional singer playback.

Source-dependent checks skip when the local collection is unavailable. The Luau fixtures simulate rendering and actor availability. Actual image decoding on the playback device, avatar clips, live hit windows and both uninterrupted endings still need observation.
