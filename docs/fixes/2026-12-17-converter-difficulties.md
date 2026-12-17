# Difficulty countdown and composer binding

Implementation worker 3, 2026-12-17. Addresses CONV-01 and CONV-03 from [the wave 2 converter review](../research/2026-12-17-wave2/03-converter.md). Changes are limited to Psych countdown/metadata conversion, loader countdown registry/Play resolution, selected difficulty display, a new focused test file and this report. No generated pack, version, map, original asset or existing test was edited by this worker.

## Countdown decisions

Psych conversion now retains its resolved resource key and applicable script hashes through countdown assignment. Each exported difficulty receives a decision. A reviewed skip requires both the expected hash at the attributed source path and that hash in the difficulty's applicable script set. Missing, changed or inapplicable reviewed scripts produce `countdown-source-unreviewed` instead of silently authorizing skip. Imported scripts remain inert text/data.

Sebone Buck additionally requires its exact reviewed chart hash, difficulty ID `buck`, and the dispatcher hash `73dbfe2784163f547cec037d74408d25fb611e469866fa1417811f9f15c4cfc1`. The supplied `data/sebone-conditioning/script.lua:1-7` loads scream only for Buck. Its scream hash is `e2935c23017ffea76115bbdb29d607f366f8f659e5d6a05fd1a5c21616ab6de1`. Old's declared-song resource resolves to `sebone-conditioning-old`, which has no reviewed skip. Old therefore exports `countdown={skip:false,source:"source-default"}` and selects the existing pack countdown.

Raevejagt Remix retains skip with its own `data/raevejagt-remix/script.lua:1-3`, SHA-256 `bc0f12bf6225a4cf09e9b4cbb58d8eea41094d940c021c8c8dce583d0021530b`. Its source provenance no longer incorrectly names the base recording's script. The reviewed hash table also covers every previously attributed skip script; the focused test resolves and independently hashes all 29 baseline song-level skip references against supplied source files, then verifies the actual assignment helper still authorizes those scripts with applicable bindings.

Loader precedence is now **difficulty override, song override, pack countdown, native countdown**. An explicit difficulty `skip=false` replaces an inherited song skip and falls through to pack/native assets. This also permits corrected difficulty metadata to coexist with older song metadata. Legacy manifests without difficulty overrides still resolve as before. The actual registry builder resolves every difficulty separately, and Play passes the selected difficulty to the same resolver. Step-only custom countdown objects are accepted consistently at pack and override levels.

Source-backed pair checks using the actual in-memory Psych pack converter:

| Song | Difficulty decisions |
| --- | --- |
| Sebone Conditioning | Buck skip, Old pack default |
| Raevejagt | Buck skip, Remix skip with Remix provenance |
| Friedrice | Buck and Old pack default |
| Sweet Business | Buck and Old pack default |
| Real Gold | Buck and Null pack default |
| Frenemy base/Raffi resource routes | Only Shatan/Shatanr and Shelixir/Shelixirr retain their reviewed skips; other routes retain default |

## Composer and display metadata

Psych charts retain their exact nonempty source `composer` string. Each manifest difficulty also records its converted `title`, effective `artist`, and original `composer` when supplied. Pack authorship remains separate. A catalog song receives a shared composer credit only when every difficulty's effective artist agrees; mixed credits retain the pack artist at catalog level. This avoids copying the first recording's credit over other variants.

All **23 supplied Yen composer routes** are checked against their original source strings. Raevejagt Buck remains `Cassu, Honebana`, Remix remains `Remix By Honebana`; Sweet Business Buck remains `Honebana, Cassu`, Old remains `Honebana`. Those mixed catalog entries retain `Unknown artist` because the source pack has no author credit to substitute. Sebone's common `Honebana` credit can safely appear at song level.

Play uses the selected difficulty title for the loading/report/song-folder display name and selected artist for `ctx.songArtist`. Registry entries include the difficulty-specific display title alias alongside existing song ID/title/source-name aliases. The selector retains one catalog row per song. Actual native display pixels and playback remain unobserved; the tests establish metadata delivery, not a live attribution claim.

CONV-02 remains open: no source arrow-skin/RGB retention or native adapter was added in this correction. Source art/preferences were not changed.

## Validation and parent integration

`python -B -m unittest discover -s tests -p test_converter_difficulty_parity.py -v`: **7 passed**. Tests execute the actual Yen and Frenemy pack conversion paths with output writing, audio staging, icon staging, video conversion and scenery generation replaced by inert test dependencies. Countdown asset selection/staging remains real but stays in memory; the temporary output directories remain empty. Tests inspect all Yen difficulty composers, named alternate-resource pairs, 29 prior skip source hashes, malformed/inapplicable activation bindings, original-input preservation, actual extracted registry construction and the actual selected-difficulty resolver/display statements from Play. The complete current loader compiles without execution.

`python -B -m unittest discover -s tests -p test_media_parity.py -q`: **7 passed**, covering this worker's earlier media/post-roll changes. Scoped `git diff --check` passes. No full suite or other workers' focused tests were run for this correction.

The parent updated `tests/test_presentation_assets.py::test_source_skip_is_per_song_even_when_the_pack_has_assets` to include difficulty resource and script bindings. The rebuilt candidate manifests carry per-difficulty countdown metadata and all 23 composer strings. The offline tests cover the loader's credit selection. The Studio title shows the pack, song and difficulty. The [short Friedrice run](../PARITY_WAVE2.md#frost-playback) used the older chart, so it did not verify the new `Honebana` credit in the live display.

Scoped delivery checks: PASS. Source-backed metadata and exact strings supply the display direction; no new styling, UI assets or native skin behavior was introduced. R-17/R-36/R-38: counts and behavior claims cite source data or the named tests, with native rendering left unverified. R-31/comment checklist: the changed comments explain per-difficulty activation and override semantics. R-35: actual converter and extracted loader functions execute headlessly; no live/UI click-through is claimed. Untouched surfaces: layout, colors, fonts, controls, themes, health export, alpha behavior and map geometry.
