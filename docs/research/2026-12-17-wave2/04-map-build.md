# Wave 2: map build, saved source and serialization

Research date: 2026-12-17. Scope: static source/data inspection, with standard-library Python readers printing to stdout. Only this report was written. No map generation, exporter invocation, tests, external programs, Studio or Frost were run. The parent is changing preservation guards concurrently; line references below identify the inspected snapshots, not a claim about the parent's final candidate.

The polished 3D library remains authoritative. Source sprite layout, different geometry and redesigned palettes are intentional adaptation surfaces. None is treated as a defect here. STAGE-07's legacy-output overwrite diagnosis is owned by the parent and is not counted again.

## Evidence identity

All paths are relative to the workspace. SHA-256 values identify bytes read during this investigation.

| File | SHA-256 |
| --- | --- |
| `tools/stage_rooms.py`, before the parent's new guards | `a5a0ab9819d9bf7615d2869d57b830a442c797cde2ef5e663a36e7c9a3aadee0` |
| `tools/stage_rehearsal.py`, before the parent's new guards | `95ba59b3519a69e45d10cac15d6d73b948b56ed16c7da4e1239a9a6292da1abe` |
| `tools/export_studio_maps.py` | `4bccbcbbb9763246a2d9e6003d74c2a00ce55d27cbef75661eeead1e00abd794` |
| `tools/deploy_stage_maps.py` | `4af05bffa6fbf74ce2c6b9c9fee32806c8193610803bcf31a1a86b5f800569bd` |
| `runtime/StageRehearsal.client.luau`, inspected working snapshot | `a9574b33d8f3f2a67a34ac07906d4fd7638ea6cfbefb414aba1606e4fd68446d` |
| `runtime/fnfmodtest_loader.luau`, first inspected working snapshot | `2a9ccd07b274fc8d26ec25a4295f2f9bc038443f3167f7338ed7a6829a8cc90c` |
| `build/StageRehearsalFull.rbxlx` | `3518cbc0322391958fe26d15f169ebf0fbc7301b711168747f0107b1c81010c3` |
| `build/StageMaps/index.json` | `f1b1c32df8f0423803acd3ca3610a13be6e5866350710001bf75f03f60167ba1` |
| `build/map-upgrade-1.6.0/StageMaps/export-report.json` | `2a145f16a527c488a2fb64d5856caeaef57d474b19f46e8b0baf01fea9503425` |
| `build/PFNStagePlayer.luau` | `cbbe5f2b6711961a5faca1af3892184a58ef9bfb17601115d3bf50a4f38f8ff4` |
| `build/PFNStagePlayer.rbxmx` | `e17781a23f348ca6374479b88b9e60bd49c8300b85b265f47b60d1e62431c959` |
| `build/StageRehearsal.rbxlx` | `391d29fbbf7dd49b858ce50f699a4866b4497394a6886439212d81a768c302d5` |

The saved Full place's decoded PFNStagePlayer source has UTF-8 SHA-256 `4f9ffaf23cc1462d3d44d65da19f459ef07a56fd0c5bf39c363252d04c2974a0`, 1,007 lines. Embedded source citations below refer to those decoded lines. Its StageLook source has normalized UTF-8 SHA-256 `a18447ce53abf21bf02430a0ba86a362a795e5ea9241bfc9ea8bbac02fc25156`, 170 lines, and exactly equals `build/map-upgrade-1.6.0/StageMaps/StageLook.studio.luau` after normal text newline decoding. The latter file's byte hash differs because of newline encoding, as recorded by prior worker 12.

Prior reports read: `docs/research/2026-12-17/12-stages-lighting.md` and consolidated `docs/PARITY_RESEARCH.md`. Existing STAGE-01 through STAGE-06 remain separate source-semantic/render-adapter work, not new findings in this report.

## MAPBUILD-01 | Medium | Standalone serializer cannot represent the authored model contract

**Affected:** prospective standalone output produced from the authoritative 93 models. This is distinct from overwriting the map files: even a new output pathname would produce a lossy alternate representation.

**Trigger and evidence:** pre-guard `tools/stage_rehearsal.py:322-355` serializes only direct Part children of Scenery and Anchors; it emits a fixed list of properties and at most one decal/light. ADAPTER at `:373-419` rebuilds only those two folders and parts, with no model or part attributes, and unconditionally sets CastShadow false at `:394`. `emit_luau` at `:445-463` publishes that representation.

An independent XML walk of the saved Full library found:

| Contract data | Present in authoritative models | Represented by the old standalone adapter |
| --- | ---: | --- |
| Parts | 26,805 | 26,799 |
| Nested light-holder Parts | 6 | 0 |
| PointLights | 136 | 130 |
| Parts with AttributesSerialize | 946 | 0 retain their attributes |
| Parts with CastShadow true | 14,540 | 0 retain true |
| ProfileVersion 3 models | 89 | 0 retain the profile |

The missing nested nodes are Backrooms/Scenery/PolishLighting/CorridorSpill (one PointLight, brightness .25, range 10), and Ena/Scenery/PolishLighting/{CrystalFillGreen, CrystalFillBlue, CrystalFillAmber, CrystalFillLime, CrystalFillViolet} (five PointLights, ranges 7, brightness .7/.8/.75/.7/.8). Their holders are not merely empty organizational folders.

Affected chart IDs include `fnfmodtest/backrooms/normal`, `fnfmodtest/ena/normal`, all three `pibby-rescripted/blueballed/{easy,normal,hard}` routes for Fracture attributes, and `gameoverse/game-guardians/normal` for GuardianRed Phase attributes. Fourteen models contain attributed Parts: Mustard, TaxVault, WhiteGallery, NightTrain, PizzaTime, Yuh, Ena, SingleBulb, OpenField, Fracture1/2/3/4 and GuardianRed. Backrooms adds the separate nested-only loss. Counts concern serialized data, not 946 independently proven animation failures.

**Consequence:** even pairing the old serialized geometry with the saved renderer would remove ProfileVersion/Grade and animation pivots/phases; pairing it with the current disk renderer also loses StageLook behavior as described below. This is not a request to reconstruct the accepted art from source PNGs.

**Fix:** the parent's intended refusal to publish authored models through this adapter is an appropriate bounded correction. Any future faithful serializer must preserve hierarchy, typed attributes, properties, internal references and renderer dependencies together. A refusal is preferable to claiming equivalence for this fixed tuple schema.

**Test plan:** guard regression with the real saved-library contract or a minimal nested light plus typed pivot/profile fixture; assert refusal before any output bytes change. A later serializer implementation needs structural comparison of all descendants/attributes/properties and explicit permitted differences. Render checks would still be needed for shadow appearance and light contribution.

**Unknown:** actual visual severity of losing each fill light or shadow is unmeasured. The finished `.rbxmx` library itself retains these data.

## MAPBUILD-02 | Medium | No-decal light slots become a literal `nil` texture

**Affected:** any direct Part having a PointLight and no Decal passed through the standalone serializer; 130 such Parts exist in the saved authored models. Existing `build/PFNStagePlayer.luau` already contains 24 occurrences of the serialized `"nil",{` slot pattern.

**Trigger and evidence:** pre-guard `tools/stage_rehearsal.py:347-353` appends the Python string `"nil"` as a placeholder. `_lua` at `:358-365` JSON-quotes every string. ADAPTER at `:398-403` tests `if d[14]` and creates StageArt with `Texture=d[14]`. The generated value is the truthy string `"nil"`, so this path requests a texture whose value is literally `nil`. It is not an absent Luau slot. This conclusion follows the local serializer and conditional; no library documentation or runtime call was needed.

**Consequence:** standalone emission invents StageArt decal children on light-only geometry. This changes the instance tree and supplies an invalid-looking texture identifier; actual asset resolution/error output has not been observed. SingleBulb is one affected map, routed by `frenemy/shatan/normal`, `frenemy/shatan/raffi` and `frenemy/shatanr/raffi`.

**Fix:** the authored-output guard will block the current risky use. If the legacy adapter remains supported for legacy rooms, use an actual optional value encoded explicitly, or a keyed record with separate `decal` and `light` fields; never a string sentinel interpreted by a truthiness test.

**Test plan:** serialize a Part with a light and no decal, decode/execute only the adapter fixture in a separately authorized test task, and assert one light and zero decals. Include both light-plus-decal and neither-child cases. No new test file was written here.

## MAPBUILD-03 | Medium | Disk rehearsal source is behind the saved renderer, independently of model preservation

**Affected:** replacement rehearsal/standalone player creation from the inspected disk source while retaining the authoritative geometry. This finding does not claim that the saved Full player or live loader lacks these implementations.

**Evidence:** saved Full player source `:14` requires its StageLook ModuleScript. Its `:358-368` consumes ViewportAmbient/LightColor/LightDirection/SkyColor, establishes Grade void visibility and mounts StageLook; `:380-386` collects Rift Phase attributes; `:808-815` updates rifts and StageLook every draw; `:825-828` updates kiln lamps. The inspected `runtime/StageRehearsal.client.luau:343-362` showRoom only clones/pivots, collects BeatLight parts and parents the room. It has no StageLook reference anywhere.

Pre-guard `make_place` at `tools/stage_rehearsal.py:297-314` installs disk source and room models but no StageLook ModuleScript. Refresh at `:488-499` replaces the embedded source from disk, and standalone emission at `:462` appends that same disk source. The saved Full source is therefore a functional renderer revision, not merely an equivalent differently formatted copy.

Existing artifacts also differ: `build/PFNStagePlayer.rbxmx` contains a 967-line PFNStagePlayer and zero StageLook modules; `build/StageRehearsal.rbxlx` contains a 562-line LocalScript named StageRehearsal and zero StageLook modules. Those artifacts are not aliases of the 1,007-line saved Full player. Their different byte hashes are recorded above; no whole-song behavior claim follows from their existence.

**Consequences:** substituting the inspected disk source for the saved renderer removes that player's authored viewport grade/lighting setup, void hiding, StageLook grading/fog/motion/emitter response, GuardianRed rift motion and kiln lamp response. A retained StageLook child alone cannot repair a caller that no longer requires or invokes it. These are removed consumer paths, not a demand for literal 2D staging.

**Fix:** the parent's intended guard against replacing authored saved players with stale source addresses the immediate publication hazard. Longer term, make the saved player's source plus StageLook a versioned renderer unit with one declared authoritative source. Identify each delivered artifact's source hash and renderer version.

**Test plan:** guard against both a saved authored player with StageLook and an authored profile-only fixture. Verify the old output remains byte-identical after refusal. Any future synchronization needs the saved renderer's actual calls and dependencies, then targeted viewport/runtime comparisons; a map-only hash comparison cannot cover it.

**Unknown:** this report does not rerun or revise earlier live 1.6.0 captures. The current working disk source and parent guards may change after the snapshot.

## MAPBUILD-04 | Medium | Export validation accepts missing and duplicate chart routes

**Affected:** future `export_studio_maps.export_maps` calls with an incomplete or duplicate index. Current authoritative routing is complete.

**Evidence:** `tools/export_studio_maps.py:65-66` builds a dictionary of saved tracks, silently coalescing duplicate track IDs. `:72-78` validates only rows supplied by the index; there is no equality check between all saved track IDs and all supplied row IDs, nor an index-ID uniqueness assertion. `:118` copies the supplied index and `:125` reports its length.

A stdout-only in-memory reproduction of exactly the existing row-routing/missing-map predicates, using the actual saved tracks/models, returned:

| Input index | Rows | Existing predicates accept |
| --- | ---: | --- |
| Current full index | 113 | true |
| Current index minus last chart | 112 | true |
| Current index plus a duplicate first row | 114 | true |
| Empty index | 0 | true |

The omitted last chart in that probe is `mesmerized/mesmerized/mesmerized`. No exporter or writer was invoked. This shows an incomplete gate, not an observed truncated shipped index.

**Fix:** validate unique IDs on both sides before constructing dictionaries, require exact track-ID equality for a full-library export, and validate every row's ordered finite nonnegative change times. If partial exports are needed, make partial scope explicit and record both expected and exported chart-ID sets. Include an index SHA-256 in the export report; map hashes alone do not bind routing.

**Test plan:** reject the three mutated cases above before creating/writing output, and reject duplicate saved track IDs. Test one missing transition target, equal-time conflicting changes and non-finite times. Retain the current full-corpus success case.

**Current corpus proof:** all 113 IDs from all 14 rehearsal-pack manifests equal the index ID set and saved Full track ID set. There are zero duplicate current index IDs or saved track IDs, zero route/transition mismatches between index and saved tracks, and 62 changes. Every one of the 93 model names is used by a route or transition. This verifies the complete declared corpus, not all original source callback semantics.

## MAPBUILD-05 | Low | Same-path loader caches have no library revision identity

**Affected:** replacing map/index bytes at the same workspace paths while the same loader instance stays installed. This is a conditional update/replay issue; no current stale-client observation is claimed.

**Evidence:** inspected loader `:678-690` loadStageIndex returns cached data solely on path equality. `:1066-1071` loadStageTemplate returns a cached model before reading current file bytes. `:1120-1128` clears the template cache wholesale only when loading a thirteenth distinct cached path. There is no content hash or revision key in either lookup. The 12-template bound limits retained count but does not establish freshness. Line numbers moved by two during concurrent parent edits; the full inspected loader hash above identifies the first snapshot.

**Trigger/consequence:** load a chart/map, replace that library at the same paths, then play again through the same loader. Existing cached paths keep old routes/templates; a not-yet-cached map can load new bytes, permitting a mixed library revision. No arbitrary parent folder ownership or cache-eviction clone destruction bug was established: active stage rooms are independent clones (`buildStageModel` at `:2859`).

**Fix:** either explicitly require loader reinstall/restart after library deployment or use an immutable library revision in paths/cache keys and invalidate index/templates as one unit. A manual invalidation API should destroy owned templates only after pending consumers finish.

**Test plan:** controlled same-path index/model replacement with a loader stub or future authorized client test; assert declared restart requirement or coherent revision adoption. Include the thirteenth path and replay of an earlier chart. Do not infer freshness from map-name success alone.

## Geometry, references and lighting checks that did not establish new defects

- All 93 `build/StageMaps/*.rbxmx` hashes equal the existing export report. The saved source hash equals its report declaration. Existing prior worker 12 also established normalized subtree equality; this wave independently rechecked hashes and the saved-data corpus.
- The saved library contains 26,805 Parts, 136 PointLights, 189 Folders and 93 Models. All Parts are anchored and CanTouch false; 93 have CanCollide/CanQuery true (the floors), 26,712 false. The live adapter explicitly disables collision/query/touch on its clones. These facts do not prove walking routes or camera clearance.
- Across all models: zero duplicate referents within any model, zero cross-model referent collisions and zero external non-null Ref targets. The exporter deep-copies referents and Ref text together (`tools/export_studio_maps.py:88-96`), so no current XML reference-remap failure was found. For future inputs it should reject missing/duplicate referents as well as external targets; current use of a set does not check uniqueness. Remapping uniquely preserved internal IDs is not required merely because a model is exported separately.
- Zero Parts lack the eight fields required by the old room_data reader: size, CFrame, Color3uint8, Material, shape, Anchored, CanCollide and CanQuery. Missing-field crashes are not a current-corpus finding, though the reader is narrow and the exporter class whitelist intentionally rejects unsupported types instead of silently preserving them.
- All Part dimensions are positive; all dimensions/CFrame components are finite. No rotation exceeded an orthogonality error of 1e-4; maximum observed error was about `5.6462e-7`. Static matrix validity does not prove animated pose, obstruction or native-stage alignment.
- PointLight ranges are 5.8 through 14 in the saved models; 89 of the 136 lights use range 12. No oversized range or negative range/brightness defect was established. Workspace ScaleTo light behavior and the actual illuminated bounds require a runtime/render check; this report does not infer them from geometry.
- Negative ExposureCompensation and Saturation values are authored profile data, not malformed dimensions or automatically invalid values. Black/DeadLight retain Grade void and black color data. Their presentation mismatch is already STAGE-05; no new claim that black materials themselves are defective is made.
- `tools/stage_rooms.py:73-80` checks one central volume only while the old builder creates Parts. Those assertions are not a validation pass over the accepted authored models. Full native camera envelopes, occlusion and playability remain unknown.

## Follow-up boundary

The parent was informed early about the serializer losses and the missing full-corpus export gate. The findings, hashes, counts and probes above describe the inspected pre-fix snapshots. The following concurrent mitigation update is parent-reported; this worker did not inspect the final implementation or rerun its tests.

- **MAPBUILD-01/03, guarded:** bounded publication guards now refuse unsupported authored serialization and stale renderer replacement. Attribute/nesting preservation remains unsupported by the alternate serializer; these guards do not implement a faithful serializer.
- **MAPBUILD-02, fixed offline per parent:** room_data uses a `None` light placeholder and `_lua(None)` emits actual Luau `nil`. Lamp and transparency fields remain numeric. A test executing the extracted buildRoom adapter asserts one lamp and zero decals.
- **MAPBUILD-04, fixed offline for the reported completeness gate:** the exporter now requires nonempty, unique track/index IDs and exact chart-ID equality. It validates StageLook and prepares all model bytes before result writes. This update does not establish that every additional proposed time/schema/export-identity check above was implemented.
- **Parent verification:** all 13 map-build preservation tests pass. This is a parent-reported offline result, not fresh rendered or live-client evidence from this worker.

A faithful alternate serializer remains a larger optional project. The conditional cache-revision issue and any additional export-identity/time-schema checks not covered by the parent update remain follow-up candidates. Fresh render, shadow, fog, camera and motion observations remain separate authorized work; none was fabricated from these static scans.
