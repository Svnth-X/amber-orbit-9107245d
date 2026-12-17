# Wave 2 converter research

Research date: 2026-12-17. Worker owns only this report. No code, tests, builds, configuration, git state, imported files, live client or Studio state were changed. Read-only Python scans used `python -B`; one extracted pure converter function was evaluated in memory with asset staging replaced by a constant-returning stub. No suite or media conversion was run.

The strongest new finding is **CONV-01: Sebone Conditioning / Old inherits Buck's countdown skip despite resolving to another source resource directory**. Two additional confirmed losses concern declared note skins and composer metadata. No new critical defect or additional wrong instrumental binding was established. Missing native observations remain separate below.

## Review basis and concurrent state

Reviewed the consolidated `docs/PARITY_RESEARCH.md` and the existing 15-report finding register and targeted evidence, especially NOTE-01 through NOTE-07, EVENT-08 through EVENT-11, YEN-06, YERMAN-13, AIRE-04, MEDIA-05 through MEDIA-10 and LIFE-07. The findings below do not recount their existing BPM/hold problems, camera interval/order problems, Friedrice callback omissions, Yerman icon gaps, Aire skins, media rate/mute/composition gaps or same-path runtime cache uncertainty as new discoveries.

Paths beginning `EXT/` mean `C:/Users/Administrator/Desktop/Referencesandmods/(Zipped) Mods/extracted/`. `W/` means this workspace. Chart locators use the manifest's exact `difficulty.source` and `difficulty.chart`; minified JSON is line 1. Line numbers refer to the inspected snapshots, not a promised final merged candidate.

This is a concurrently edited checkout. At initial inspection, `codename_to_afn.py`, `yen_effects.py`, `yerman_effects.py`, both runtime players and `tools/stage_rehearsal.py` were already modified. `stage_scenes.py` became modified during research. The source identities recorded by the read-only probe were:

| Inspected file | SHA-256 | Worktree status when inspected |
| --- | --- | --- |
| `converters/codename_to_afn.py` | `3c999b69ac824019a33bf44b4611c7c8d1464a14cd8b672210b87d3f342c11a8` | Modified by another worker |
| `converters/stage_scenes.py` | `858292ef302accf7f58561e1631ede9dfdb2f08adb5cd739285caf0aba3aada4` | Modified by another worker |
| `converters/yen_effects.py` | `d6eb54b64b1d7199d92cde33b7f84a30bf4056aea2e4ba48eb379d3381ba1592` | Modified by another worker |
| `converters/yerman_effects.py` | `bd474d197d2098ff2069f927273d7d5e701bc7f99eedd683e21fa58dbd01a6d8` | Modified by another worker |
| `runtime/fnfmodtest_loader.luau` | `e07d597e8c28697fa9c96754379fd77ce49c93fbcdc053a8e2429aaaa362ef4c` | Modified by another worker |
| `runtime/StageRehearsal.client.luau` | `a9574b33d8f3f2a67a34ac07906d4fd7638ea6cfbefb414aba1606e4fd68446d` | Modified by another worker |
| `tools/stage_rehearsal.py` | `f25376533a5d92b55380216d47ae4600f425fb6b75a446a278276222b5b63864` | Modified by another worker |
| `tools/preview_cameras.py` | `bbacc26f6f3de844f15a7f608f50c64e26816c55abcf1ef769498d5ac9425948` | No listed modification |
| `build/rehearsal-packs/YenImport/manifest.json` | `564c023e68f75eabfa190cbd1aaa690f55c52fb925f5ca67480da6c71e9d5468` | Existing build, not regenerated here |
| `build/rehearsal-packs/YermanImport/manifest.json` | `8d0a4116457fd632e9ec5d22b2c08eb89acaa42d4e8d67f113249c898225184a` | Existing build, not regenerated here |

The scans independently resolved and SHA-256-verified all **113 selected original charts and 113 built charts** against their existing manifest entries. This verifies file identity for the comparisons, not converter behavior or playback parity. Other workers' subsequent edits can supersede the implementation hashes above.

## CONV-01: song-level skip metadata applies Buck's countdown rule to Sebone Old

Priority: **P2, confirmed current-corpus difficulty-binding defect**. Exactly affected: `YenImport / sebone-conditioning / old`. Buck is the control that should retain its source skip.

The source chart `EXT/yen/assets/shared/data/sebone-conditioning/sebone-conditioning-old.json:2273-2274` declares `song="SEbone Conditioning Old"` and `stage="17buck"`. Its SHA-256 is `3771923c0c809ed3472051af2e87ac865d1f568a2203b901460bc29a872243f5`. The built chart is `W/build/rehearsal-packs/YenImport/Charts/sebone-conditioning.old.json`, SHA-256 `e31e79971879b45c76eea611e85c4e505d86a47efe2bb0555c0978bada8ca0bf`.

The importer correctly distinguishes the recording and script resource directory: `codename_to_afn.py:2611-2643` resolves declared-song resources. Old's instrumental is `Audio/sebone-conditioning-old/Inst.ogg`, while Buck uses `Audio/sebone-conditioning/Inst.ogg`. Old has no `centered` gameplay rule; Buck has `centered=true`. This is not a claim that Old has the wrong recording or Buck's entire gameplay profile.

The countdown then ignores that distinction:

1. `COUNTDOWN_SKIP_SCRIPTS["yen"]["sebone-conditioning"]` points to `data/sebone-conditioning/scripts/scream.lua` (`codename_to_afn.py:1738`).
2. `_apply_countdown_metadata` assigns that rule to the catalog **song**, with no difficulty or resource check (`:1859-1868`). The source script is not opened or hash-checked there.
3. The existing manifest consequently has `songs[id=sebone-conditioning].countdown={"skip":true,"source":"data/sebone-conditioning/scripts/scream.lua"}`. Neither difficulty has its own override.
4. Loader `resolveCountdownChoice(song,manifest)` accepts only song/manifest metadata (`fnfmodtest_loader.luau:539-558`). `buildRegistryEntry` resolves once per song and copies the resulting skip into every difficulty (`:580-584`, `:612-620`). Therefore Old deterministically receives the same skip as Buck.

Original source makes the scope visible. `EXT/yen/assets/shared/data/sebone-conditioning/script.lua:1-7`, SHA-256 `73dbfe2784163f547cec037d74408d25fb611e469866fa1417811f9f15c4cfc1`, explicitly loads `scripts/scream` only for `difficultyName == 'Buck'`. Its `scream.lua:15-17`, SHA-256 `e2935c23017ffea76115bbdb29d607f366f8f659e5d6a05fd1a5c21616ab6de1`, sets `skipCountdown=true`.

Old resolves to `data/sebone-conditioning-old/script.lua:1-43`, SHA-256 `4495a8c5683b17d5818aea158664f5c8428638b9ba05803a01e41c8a21157a16`. That file neither loads scream nor sets countdown skip. Old's stage `stages/17buck.lua:1-14`, SHA-256 `62693f81ea0b0a6bb90f58f56824c8c146123b1ba8a72c9cef6edc4fd4cfcc08`, also does neither. Searches of the supplied shared global scripts found no other `skipCountdown` or `onStartCountdown` route applicable to Old. The release contains a staged custom pack countdown, so falling through to that default is a concrete available alternative.

**Reproduction performed:** extracted the actual `COUNTDOWN_SKIP_SCRIPTS` assignment and `_apply_countdown_metadata` function with Python AST, supplied the actual manifest song, replaced only `_stage_static_countdown` with a constant-returning stub, and evaluated it in memory. Output remained `{'skip': True, 'source': 'data/sebone-conditioning/scripts/scream.lua'}` for the enclosing song, with difficulties `buck` and `old`. No source or output file was written. The manifest and actual loader path separately establish the observed data and its consumer.

**Regression proposal:** resolve countdown overrides using each difficulty's reviewed source binding, carry that override to the loader, and test Buck versus Old through the actual registry builder. Assert Buck remains skipped and Old selects the pack countdown, including installation and Play-time resolution. Check the other alternate resource pairs: Friedrice Buck/Old, Sweet Business Buck/Old, Raevejagt Buck/Remix, Real Gold Buck/Null, and the Frenemy base/Raffi variants. Raevejagt Remix explicitly sets skip in its own `data/raevejagt-remix/script.lua:1-3`; its current skip is correct even though its song-level provenance points at the base script. Preserve audio, notes, timestamps, maps and the existing Friedrice/Yuh fixes.

**Evidence boundary:** no original-engine or PFN countdown was played here. The confirmed failure is the source-incompatible exported/selected skip, not a measured note timing offset. This is more specific than MEDIA-05 readiness or MEDIA-07's six-phase Codename countdown approximation.

## CONV-02: 32 Yerman source skin declarations and their atlases are omitted

Priority: **P2 for missing source presentation; confirmed current-corpus converter omission, native rendered appearance unobserved**. This extends beyond the already reported four Aire skins and Nocturnal Custard construction. It does not require character sprites and does not alter the Aire-only character policy.

Exactly **32 Yerman Normal charts** declare a nonempty custom `arrowSkin`: 31 use `noteSkins/NOTE_assets-yeaharrows`, and Paint uses `noteSkins/paintNotes`. Croc64 is excluded because it does not declare one. Of these 32 charts, 31 also declare `disableNoteRGB=true`; Salesday's value is absent. No custom source skin or RGB-preservation profile is emitted for these declarations.

The 32 affected song IDs, all difficulty `normal`, are:

`12am`, `1k`, `50cents`, `adspace`, `aura`, `biz4rr3`, `bl3h`, `chromokopia`, `contrast`, `crypwalk`, `deluxe`, `devilkid`, `dogshi`, `faith`, `fuhgeddaboudit`, `hope`, `interesting`, `izzy-song`, `kidnplay`, `mono`, `morado`, `neeb`, `nova`, `paint`, `pizza-time`, `salesday`, `slitherman`, `untitled`, `verbalase`, `wingz`, `yuh`, `yuno`.

Exact source paths/hashes for every row are the already-verified `YermanImport/manifest.json` `songs[id].difficulties[id=normal].source` and `sourceSha256` entries under `EXT/yerman/`. Examples:

| Chart | Source path, line 1 | Source SHA-256 |
| --- | --- | --- |
| 12am Normal | `mods/data/12am/12am.json` | `afb01488c574644b38f080231ab8f4240f2766205548987db3e5113da9f9bba5` |
| Paint Normal | `mods/data/paint/paint.json` | `46898079ceff83b328a195a7f846c320334aa9143dedb038e260af59a3f8595c` |
| Yuh Normal | `mods/data/yuh/yuh.json` | `7d322deb0381541b0973b70594c584e72db34dac10987a1a175bbbca07ef4acf` |

The declarations resolve to actual supplied assets, not speculative names:

| Source asset under `EXT/yerman/mods/images/noteSkins/` | SHA-256 | Structural observation |
| --- | --- | --- |
| `NOTE_assets-yeaharrows.png` | `d7899e84bc8721e53b7d6e067887e42c70f7701da0f3ed03f9a8cff4aac12f6f` | PNG dimensions 1989 by 1077 |
| `NOTE_assets-yeaharrows.xml` | `4e394989a5838e8a2c5b195520c6efe7938df253466bec25570ebef29392a6a5` | 92 frames, including `altArrowDOWN0000` and following animation frames |
| `paintNotes.png` | `5261dd17dfc7a98ae39f9f1471ba5bc54a6feb9b8a25fc92ddb9d642343a3a3c` | PNG dimensions 1024 by 1024 |
| `paintNotes.xml` | `f2beac676f96de2e51a7bc3699b042e663abc15667eabf0b405862744946a306` | 53 frames, including the four `arrow*0000` directions |

`convert_psych_chart` reconstructs `chart.song` using an explicit key list at `codename_to_afn.py:2310-2316`; neither key is retained. The difficulty manifest at `:2732-2742` also has no skin declaration. No Yerman skin atlas appears in the complete source provenance inventory, and the runtime loader has no `arrowSkin`, `NoteSkin`, `noteSkin` or `Noteskin` route. The rehearsal export has an explicit selector for Aire's four skins followed by a generic `NOTE_assets` default (`tools/stage_rehearsal.py:544-547`), so it also cannot select either Yerman atlas.

Saved native evidence added concurrently by the parent, `W/evidence/parity-wave2/pfn-v1028-20261217/client-c60756c6d557221574f689ab5659b0ee95181cd2bb40def3c09ed92566e1665a.lua:9611-9643`, selects skins through the player's/opponent's settings. The inspected loader supplies no imported override there. This is evidence of the selection path, not proof of the final pixels on an attached client or a complete recipe for importing a source atlas.

**Regression proposal:** at minimum, retain the source declaration and record its omitted/partial status. A source-skin option would first need a reviewed native atlas/frame contract and a policy for composing source art with user skin/RGB preferences. Verify that Paint resolves to Paint's atlas and another Yerman song to the shared atlas; check receptor idle/pressed/confirm frames, heads/tails, antialiasing/color behavior, and replay restoration. Preserve actual notes, hit windows, actor policy, Yerman sprite omissions and Yuh's corrected visibility timeline. Do not infer a working skin adapter from the mere existence of `applyNoteSkin`.

## CONV-03: source composer values become Unknown artist on 23 Yen routes

Priority: **P3, confirmed current-corpus metadata loss**. This does not change notes or music. The original chart has a nonempty `composer` field on 23 Yen difficulties, but every corresponding exported song has `artist="Unknown artist"`.

`codename_to_afn.py:2475` starts with the default author, and `:2857-2860` assigns that pack author to every Psych song. Unlike Codename metadata's `artist` handling at `:3066`, the Psych path never reads `composer`. The loader then forwards that exported song value as `songArtist` (`fnfmodtest_loader.luau:6935` at the inspected hash).

Exact affected source routes, with original composer strings:

| Route under `YenImport` | Original composer |
| --- | --- |
| `17-tax/buck` | `Cassu` |
| `afro-demon/buck` | `Honebana` |
| `am2-00/buck` | `K_MoNo70L` |
| `asylum/buck` | `Honebana, Cassu` |
| `deadair70l/buck` | `Honebana` |
| `dekkai/buck`, `dekkai/old` | `K_MoNo70L` |
| `friedrice/buck`, `friedrice/old`, `furdevil/buck`, `j-crisis/buck` | `Honebana` |
| `pao-de-queijo/buck`, `pao-de-queijo/old` | `Honebana` |
| `raevejagt/buck` | `Cassu, Honebana` |
| `raevejagt/remix` | `Remix By Honebana` |
| `real-gold/buck` | `Honebana, Teva` |
| `real-gold/null` | `honebana Ft teva` |
| `revolution/buck`, `sebone-conditioning/buck`, `sebone-conditioning/old` | `Honebana` |
| `sweet-business/buck` | `Honebana, Cassu` |
| `sweet-business/old`, `weaker-yen/buck` | `Honebana` |

The exact source file and SHA-256 for each table route are the verified manifest `source` and `sourceSha256` entries. For example Sebone's two source hashes are given in CONV-01. Dekkai's exported Buck/Old titles and source resources remain distinct chart inputs even when grouped under one catalog song.

**Regression proposal:** preserve the original composer string per difficulty, and choose a documented song-level display policy when alternate recordings have different credits. Raevejagt/Remix and Sweet Business Buck/Old are controls for avoiding a first-difficulty credit copied over every variant. Keep pack authorship distinct from the composer. No attribution should be invented where the source field is absent. Native display of difficulty-specific credits was not captured here.

## Validation and cache boundaries, not additional shipped failures

- **Strict boolean schema risk, future malformed inputs:** `convert_psych_chart` uses `is True` for `mustHitSection`, `changeBPM` and `gfSection` (`:2233`, `:2241-2242`) without rejecting another JSON type. A nonempty string such as `"true"` is consequently treated as false, which can change ownership or tempo. Every present instance of those fields and `altAnim` in the selected original Psych charts was an actual boolean, so this is not a current-corpus note-loss finding. A future schema-validation regression should reject malformed flags before conversion.
- **Extra row-field risk, future formats:** the converter validates a Psych row's first three values, optionally carries value 4, and ignores later values (`:2245-2266`). Every selected current source note row has at most four values. There were also no non-string, non-null note-type values in those rows. A format that assigns meaning to later slots needs explicit handling or a rejection; no unsupported slot semantics are inferred here.
- **Hash gating of countdown metadata, future source changes:** CONV-01's skip table is keyed by pack/song and does not check its attributed source file at application time. The current Buck source does set the skip, so no changed-source failure is claimed. A reviewed per-difficulty rule should bind to the script actually applicable to that difficulty and diagnose a changed/missing source. Do not evaluate the imported script to discover its behavior.
- **Source preview-window metadata is omitted:** selected Yen charts carry `previewStartTime`/`previewEndTime`, and one carries `previewStartSec`/`previewEndSec`. Neither is retained by the Psych conversion. No complete native SongSelect preview-range contract was inspected, so this report does not claim a proven wrong seek or recommend speculative field names. It is a retention/coverage boundary.
- **Preview audio cache:** `preview_cameras.py:64-66` names the mix by pack folder plus chart stem and uses asset/manifest modification times for freshness. It does not hash source identities or include converter/mixer settings. An in-place replacement preserving timestamps could therefore remain stale, but no current stale mix was demonstrated. Ordinary rebuilt manifests change their timestamps; that path is covered by the check. Do not report a current wrong recording merely because the key is not content-addressed.
- **Studio clip cache:** `stage_rehearsal.py:236-251` keys transcoded clips by the source digest; the key omits the transcode recipe. This is a future recipe-version invalidation risk. No current incorrect cached clip was established, and this worker did not regenerate any clips or maps.
- **Output safety reviewed:** `_Sources.add` checks resolved containment (`codename_to_afn.py:1325-1334`); output replacement checks importer ownership and exact existing file bytes (`:1979-2013`), and copied artifacts are checked against their provenance (`:2035-2038`). No selected current asset escape or destructive replacement defect was established. No write-based fault injection was authorized or performed by this worker.

## Other negative results and preserved decisions

The full selected-chart scan found no extra row slots, numeric note types or malformed section booleans to promote from schema risks into current failures. The source `needsVoices=false` routes did not have additional exported vocal stems. The only selected Psych audio directory with multiple instrumental encodings was Frenemy Shaubergine (`Inst.ogg` and `Inst.mp3`); the importer deliberately prefers OGG and emits `unselected-audio`, so this is a disclosed selection policy rather than silent difficulty confusion.

No case-insensitive song ID/title/source-name collision or cross-song registry alias collision was found across the current manifests. The scan did not establish a new recording mismatch beyond the already documented Memory Card source defect. The Frenemy and Yerman `psych-no-audio` omissions were checked for matching omitted-song audio elsewhere in those supplied releases; no such OGG/MP3/WAV/FLAC file was found by that folder-based search. That limited result does not establish the absence of differently named or externally supplied recordings.

The source `17buck`/Sebone Old scripts and the commented-out `skipCountdown` in `stages/repobg.lua:5` were inspected as text. The latter is not an active missing 17-tax skip. Raevejagt Remix's active skip is a separate explicit source route. These checks avoid treating literal callback text or file presence as activation proof.

The report proposes no imported Lua/HScript execution, source-timing changes, arbitrary native property forwarding, speculative native ports, forced character sprites, replacement 2D stages, or changes to the completed Studio map library. Aire remains the sole character-sprite exception; Yerman's Angela/Sofia omissions, Bullshit's visible ordinary-play notes, Friedrice's separated opening fades and Yuh's corrected reveal remain preserved constraints.

Final verification for this report is source/data inspection and the one pure countdown-application probe. No full-suite, playback, visual-parity or acoustic claim is made. A final hash reread confirmed concurrent changes after the evidence snapshot: converter `c4f1d37f5c779c116594418eb01f25b594494df161cf938edc8f9bcf4993f806`, loader `20ab6ea8ff9e8a53aaaf142ad43cee9c8a45ae3da002d6c07ed6340e1bc769b2`, and stage scenes `a1aadde02b4f1000c2b6af4d47d55fda2548ae2a8ba8663c147fd29f0f43c3e3`. A targeted reread still found the same song-only countdown application and explicit song key list; no `arrowSkin` or `composer` consumer had appeared in the converter. Parent should recheck the named functions against its final merged hash before assigning implementation work.
