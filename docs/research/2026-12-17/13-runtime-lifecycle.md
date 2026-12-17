# Worker 13: runtime lifecycle audit

Scope: `runtime/fnfmodtest_loader.luau`, loader 1.6.0 / converter 1.8.10, requested revision ff46c7b. Reviewed working loader SHA-256: `3cec66a3d3bc39c8f37f0c1eea8943cf9c219e77ed05d1dc6754ec192db6f3a0` (8,028 lines). This matches the deployed 1.6.0 hash in `HANDOFF.md:11`. The revision label is supplied by the parent task; no checkout or Git mutation was performed.

Reviewed HANDOFF/TODO, retained native decompilation, loader source, current converted chart JSON, and existing test source. No live client, Frost, Studio, imported script, or target binary was executed. The only file written by this worker is this report. Eight small Python control-flow models ran from standard input with `python -B -`, read loader text, asserted relevant source fragments, and retained results in tool output. They are branch/interleaving demonstrations, not execution of the actual Luau or an engine simulation. Existing tests were inspected, not rerun: their harness writes temporary Luau files and invokes the Luau executable (`tests/test_loader_runtime.py:14`, `tests/test_stage_upgrade.py:37`), outside this worker's write/execution restriction.

Severity: High means loss of the local-only protection or loader/run ownership; Medium means lost events/state, incorrect completion, or startup that cannot be cancelled. All eight findings below follow current source paths. Live incidence and affected shipped songs are stated separately from deterministic fixture triggers.

## LIFE-01, High: removing an unrelated pack disables the active song's namecall guard

**Locations:** `runtime/fnfmodtest_loader.luau:7730`, `:7808`, `:7816`; guard removal implementation `:1875` and `:1892`.

**Trigger and failure:** Install packs A and B. Start a local song from A, then call `uninstall("B")`. The active-run stop condition only stops a song belonging to the target pack, so A keeps playing. The uninstall `namecall-guard` step nevertheless calls `restoreGuard()` whenever the shared guard is installed. Successful restoration sets `guard.active=false` and removes the namecall wrapper. The unrelated song remains active with its raw remote-call protection absent.

The `fireServer` wrapper is retained while packs remain, so this does **not** mean every wrapper-mediated call escapes. Direct `RemoteEvent:FireServer` / `RemoteFunction:InvokeServer` namecalls are the exposed path. The loader deliberately keeps the real `stageRemote` during playback (`runtime/fnfmodtest_loader.luau:7383`), relying on the namecall guard to block these sends. Native `Events.fireStageRemote` calls its captured remote directly (`evidence/decompiled/Events.lua:120`).

**Contract and scope:** `runtime/README.md:150` documents independent pack removal; `:162` says the guard remains until teardown finishes. Any multi-pack local run can enter this path, including preparation/results if the unrelated uninstall is invoked then. No network send was attempted in this audit.

**Verification:** Model LIFE-01 evaluates `active=A`, `target=B`: stop is skipped, unconditional uninstall guard removal still runs. Existing tests inspected do not exercise this multi-pack lifecycle combination.

**Fix:** Make the shared guard's lifetime belong to the active context. Removing an unrelated pack must retain that guard. Release it only after the owning run has safely finished or when no active context exists. Preserve the existing network isolation and native menu routing.

**Regression / end-to-end verification:** With two installed categories, play A, remove B, and assert A's context, native song state, installed/active guard, media and event delivery remain intact. Use an in-memory remote spy/stub to prove direct namecalls are still swallowed. Then stop A and verify a single guard restoration and native selector reopen. Repeat during A's preparation and results grace.

## LIFE-02, High: failed re-execution cleanup still replaces the only public loader owner

**Locations:** `runtime/fnfmodtest_loader.luau:8016`, `:8018`, `:8023`; rejected startup Stop `:5915`.

**Trigger and failure:** Re-execute the loader while its previous instance is preparing, or while its uninstall otherwise returns `ok=false`. The new instance records `_reexecCleanup.ok=false`, but always assigns itself to `executor[GLOBAL_KEY]`. The old instance can remain active, with its private `activeCtx`, wrappers, categories and pending startup coroutine; callers fetching the documented global now obtain a fresh instance which cannot stop that old private context. Its empty mod registry also does not represent the old installed categories.

The preparation case is directly available: old `uninstall()` calls old `stop()`, which returns `busy` for phase `preparing`; uninstall returns `cleanup-incomplete` without removing that run (`:7730`). The replacement occurs anyway. This does not establish that the old table becomes unreachable through every closure or a previously retained local variable; it establishes loss of the public owner and possible overlapping instances on subsequent use.

**Contract and scope:** `runtime/README.md:157` promises old-instance cleanup before new-instance use. Applies to reloading during startup, failed teardown, and a superseded hook that prevents uninstall. Successful idle reloads do not demonstrate this failure path is safe.

**Verification:** Model LIFE-02 keeps the old context in `preparing`, sets old cleanup result false, then follows the unconditional assignment. The public slot changes despite failure.

**Fix:** Publish the replacement only after confirmed previous-instance cleanup. On failure preserve and return the previous owner, or return a clear failure without changing the slot. Do not install a second set of hooks/categories over the first.

**Regression / end-to-end verification:** Stub old uninstall to return false and separately throw; assert global identity and old Stop access remain intact. Repeat with an actual preparation coroutine held at a controlled readiness barrier. Release/cancel it, clean successfully, then reload and verify exactly one loader owner, one wrapper and the expected categories.

## LIFE-03, High: Stop admits concurrent teardown and an old continuation can clear a new run

**Locations:** `runtime/fnfmodtest_loader.luau:5914`, `:5921`, `:5960`; yielding teardown `:5773`, `:5787`.

**Trigger and failure:** Call `stop()` twice from separate coroutines less than 1.15 seconds apart. The first sets phase `cleaning` and yields in teardown. The second rejects only `preparing` and `finishing`, so `cleaning` is admitted and the same context enters a second teardown. `cleanupDone` marks a step only **after** its function returns (`:5698`); it therefore does not serialize a step that is already yielding.

One concrete interleaving is:

1. Stop A1 enters the delayed-unload wait.
2. Stop A2 enters the same wait before A1 completes it.
3. A1 finishes, assigns `activeCtx=nil`, and reopens the selector.
4. A new run B starts while A2 is still suspended.
5. A2 resumes, returns success using A's completed steps, and unconditionally assigns `activeCtx=nil` / `M.playing=false` again.

B's scheduler/watcher require `activeCtx==ctx`; they exit or never continue, while B's native engine can remain running. A2 can also reopen A's selector over B. Even without B, duplicate native teardown is possible if both calls enter an unfinished native cleanup step.

**Native evidence and scope:** Native cleanup itself yields while destroying notes (`evidence/decompiled/Client.lua:8221`, `:8231`, `:8237`, `:8247`), and schedules audio unload (`:8185`). The loader also has an unconditional 1.15-second yield. Any two simultaneous Stop sources can overlap, including manual Stop and delayed natural-end auto-Stop. This is a coroutine ownership error, not a thread-parallelism assumption.

**Verification:** Model LIFE-03 confirms `cleaning` passes the admission condition and demonstrates A1-clear, B-start, A2-clear. It does not execute native teardown.

**Fix:** Allow only one teardown owner per context. A concurrent caller should join/return the in-progress cleanup. A completed failure may still be retried. Before clearing global context or reopening the selector, verify `activeCtx==ctx`; never clear or present over another context.

**Regression / end-to-end verification:** Use a controllable wait barrier in delayed unload and issue two Stops. Assert one native abort, one successful cleanup, and one selector reopen. Start B immediately after the first caller returns; resume the second and assert B retains ownership, scheduler, guard and media. Repeat with natural-end auto-Stop racing manual Stop and with a failed cleanup followed by a legitimate retry.

## LIFE-04, Medium: an early startup abort destroys installed preview audio without having overridden it

**Locations:** `runtime/fnfmodtest_loader.luau:6939`, `:7024`, `:5827`, `:5836`; actual audio snapshot `:7187` and installed preview population `:7577`.

**Trigger and failure:** Select a song whose registry entry already has local preview `Audio`, then fail startup before the registry-audio substitution block. For example, native countdown preparation fails and `abort("countdown-unavailable", ...)` runs at `:7029`. The context's `prevAudio` is still its initializer `nil`. Teardown unconditionally finds the song registry entry and writes `Audio=nil`. The installed pack remains in the selector, but that difficulty no longer has its prepared local preview audio.

The same issue applies to guard setup, selector hide, pre-flip, or chart-source setup failures before `:7187`. It is not the normal successful-stop restoration path: that path does take the snapshot first.

**Native contract and scope:** `runtime/README.md:185` / `:196` describe local audio and restoration. Selector previews use that same registry entry (`runtime/fnfmodtest_loader.luau:7554`). All installed difficulties with preview audio are susceptible to an early abort. A subsequent successful play can temporarily supply playback audio; that does not recover the original preview snapshot that was erased.

**Verification:** Model LIFE-04 begins with `entry.Audio=preview`, leaves `ctx.prevAudio=nil` because the mutation block was never reached, then applies the current cleanup assignment. Existing countdown-failure tests call the helper in isolation (`tests/test_loader_runtime.py:41`) and do not run the surrounding abort/registry restoration.

**Fix:** Record the exact registry entry plus an `audioOverridden` flag immediately around the actual mutation; restore only if that mutation happened and ownership remains valid. Preserve a genuinely nil previous value when a substitution did occur. Apply the same ownership discipline to restoration without broad registry resets.

**Regression / end-to-end verification:** Fail native preparation, selector hiding and chart source setup in separate fixtures. Assert registry preview `Audio` remains object-identical to its installed value. Then test successful play/Stop, failed load after substitution, and original-nil entries. In the native selector, verify failed startup returns to a selectable song with audible local preview and a subsequent replay works.

## LIFE-05, Medium: natural completion can cut off the last 250 ms and bypass native end callbacks

**Locations:** `runtime/fnfmodtest_loader.luau:6015`, `:6020`, `:6025`, `:6033`; scheduler `:5630`.

**Trigger and failure:** Let a watcher sample occur with 200 ms of source audio left. Its `(tl-tp)<=0.25` condition succeeds immediately, destroys custom stage/media, and invokes native `endSong(true)`. A local event or note at 100 ms before the end has not become due, but native results and cleanup start before it can run. This can also prevent the native `onSongEnded` notification: the native threshold is 50 ms, not 250 ms.

For a deterministic example, take `timeLength=100`, `timePosition=99.8`, and a final cue at 99.9 seconds. The loader ends at the first sample; the native end callback and final cue are still pending. The 500 ms wall-clock polling period does not make every run early; some poll phases instead finish after the audio. The defect is that early completion is explicitly permitted. At 0.5x, 250 ms of song time is up to 500 ms of wall time; at 2x it is 125 ms.

**Native evidence and scope:** `evidence/decompiled/Client.lua:8114` calls `onSongEnded` only within 50 ms while unpaused. Native `endSong` creates results and calls `clearUp(true)` (`:11130`, `:11151`); it does not emit that callback itself. The native SongPlayer exposes `ended` (`evidence/decompiled/SongPlayer.lua:46`, `:973`). Applies when a watcher poll lands in the early window. This review does not establish which current shipped charts have actionable final notes/cues in that window.

**Verification:** Model LIFE-05 verifies the loader condition is true, native callback condition false, and final cue still in the future. Historical natural-end observations prove the named runs cleaned up; they do not establish final-cue delivery or callback ordering for this boundary.

**Fix:** Finish on the owned native/audio completion signal or a non-early, validated fallback. Flush due local events against the final song clock before teardown, preserving native callback order and ensuring completion runs only once. Keep paused songs from ending and retain the existing results/selector flow.

**Regression / end-to-end verification:** Place observable notes, local events and native events at end-minus-240, -100, -40 and 0 ms. Vary watcher poll phase at 0.5x, 1x and 2x; assert no early stage/media removal, exactly one end notification, expected final hits/cues, and stable results. Test pause near the end, unknown/zero audio length, Stop near the boundary, and replay.

## LIFE-06, Medium: readiness deadlines exclude the yielding preload, while preparation cannot be stopped

**Locations:** `runtime/fnfmodtest_loader.luau:3337` / `:3340`, `:3863` / `:3870`, `:4832` / `:4833`, `:6594` / `:6597`, `:1203` / `:1206`, `:1773`; Stop rejection `:5915`.

**Trigger and failure:** An image/audio/rig preload takes longer than its advertised readiness budget, or does not return promptly. Each named media path calls `PreloadAsync` synchronously inside `pcall`, then creates the readiness deadline **after the call returns**. For instance a 30-second stage-cue preload can be followed by another six seconds of polling, rather than being bounded to six seconds total. The avatar timeout similarly covers appearance polling, then performs a separate synchronous preload without a deadline.

The context remains `preparing` throughout these calls and the intro. Public `stop()` returns `busy` without changing `ctx.alive`. Thus the existing `not ctx.alive` cancellation checks in readiness loops cannot be activated by the public Stop route. Neither the playback scheduler nor watcher has started yet (`:7437`); neither can recover startup. A slow preload therefore leaves the selector/loading state unavailable for the API's duration, even after the user requests Stop. This report does not assert that a real API call hangs indefinitely; the missing bound and unavailable cancellation are evident without that assumption.

**Contract and scope:** `HANDOFF.md:89` describes an existing readiness deadline; `TODO.md:23` explicitly leaves timeout/failure verification open. Native preparation's separate five-second poll at `:6408` is not proof that other preloads are bounded. Applies to icons, custom countdown, stage/cue media, callback images, pilot/pre-roll media and avatar rig assets. Preloading the actual playback labels is a resolved correction and should be preserved.

**Verification:** Model LIFE-06 checks the stage preload appears before its deadline and demonstrates 30+6 seconds. Existing readiness tests stub `PreloadAsync` to return immediately (`tests/test_event_runtime_ports.py:555`) and then delay image readiness; their timeout assertions (`:603`) do not cover a yielding preload call. Existing native-countdown cancellation coverage changes `ctx.alive` directly (`tests/test_loader_runtime.py:76`), rather than invoking `M.stop()`.

**Fix:** Establish one deadline before initiating preparation and wait for preload completion from an owned worker under that deadline. Make public Stop request cancellation during preparation and have all continuations check the context/generation before mutating restored or destroyed objects or calling native Start. Late completion must not revive a cancelled song. Keep native assets cached and retain actual-label warmup.

**Regression / end-to-end verification:** Hold preload completion past the deadline; assert a bounded return, useful readiness diagnostics and safe fallback/abort. Request Stop while native countdown preparation, each media preload, avatar preparation and an intro are suspended. Release each late worker and assert no subsequent Start, object recreation, registry mutation or events; verify replay and native menu interaction afterward.

## LIFE-07, Medium, conditional on seeking: backward song seeks leave one-shot events and gameplay in future state

**Locations:** `runtime/fnfmodtest_loader.luau:5628`, `:5634`, `:4384`, `:4391`; nowMs seek support `:2250`.

**Trigger and failure:** Deliver local events at 1,000 ms (enable) and 2,000 ms (disable), then move the native song clock back to 500 ms and advance through 1,000 ms. `nowMs` returns the earlier time, but the scheduler's sole `idx` remains past both events. It neither reconstructs the state before the seek nor re-delivers the enable event when crossing it again. Future `beatIdle`, trail, alternate idle or sprite-event state can persist at the earlier song position.

Gameplay state has the same one-way behavior: consumed `healthResets` entries are not reset, and an already selected `ctx.ending` is not reconsidered when moving before its decision boundary. This is distinct from a full replay through Stop/new `play()`, which creates a fresh context and can work correctly.

**Native evidence and affected scope:** `evidence/decompiled/SongPlayer.lua:901` supports setting the song position. The loader's own clock test explicitly tests backward seek (`tests/test_loader_runtime.py:395`, `:414`), and media tests verify sound rewind (`tests/test_event_runtime_ports.py:656`). Stage-map/scenery tests cover backward selection (`tests/test_stage_upgrade.py:48`). None establishes one-shot scheduler rewind. Native events are themselves destructively consumed (`evidence/decompiled/Client.lua:7187`); fixing only the local index would not provide complete native-event seek parity. No public `M.seek()` or normal live backward-seek control was found; this affects programmatic clock seeks and any future seek UI, rather than proving an ordinary unmodified playback failure.

**Verification:** Model LIFE-07 samples `[1000,2000,500,1000]`: only `on,off` fire, and state stays `off`. This is a direct model of the persistent cursor. Current chart JSON scan found Firebrand's shipped local callbacks at 12,700 through 92,409.756 ms, illustrating a real local stateful stream; this audit did not seek it live.

**Fix:** Either explicitly reject unsupported backward seek and restart cleanly, or implement a common seek transaction that reconstructs idempotent state, resets relevant gameplay decisions, rebuilds native/local event streams and handles transient effects without replaying historical damage indiscriminately. Preserve chart timing and native notes.

**Regression / end-to-end verification:** Seek before and after enable/disable, special animation, health reset and Nocturnal ending boundaries; sample immediately and after recrossing. Verify native and local events together, paused seek, forward seek, 0.5x/2x, and full Stop/replay. Keep successful-hit collection semantics separate from resetting presentation state.

## LIFE-08, High: incomplete teardown still releases the guard while native gameplay may remain active

**Locations:** `runtime/fnfmodtest_loader.luau:5745`, `:5773`, `:5888`, `:5894`, `:5970`.

**Trigger and failure:** Cause native `abruptGameEnd` to fail, or leave native `inSong` / `loadedSong` true through the five-second clearup wait. The corresponding cleanup steps record `FAIL`, but teardown continues through the `namecall-guard` step unconditionally. If guard restoration succeeds, it removes the outgoing-call protection before `allOk` is computed. Stop then reports `cleanup-incomplete` and keeps an active context in `cleaning`, potentially with the native engine still running and its real remote available.

The surviving `NetworkFunctions.fireServer` wrapper still blocks its own calls while the context exists. As in LIFE-01, that is not equivalent to blocking raw namecalls. `scheduler-off` prevents local scheduler work but does not terminate native gameplay. The guard comment at `:5887` states it remains active for teardown; the current failure path treats reaching the last step as if the preceding cleanup had succeeded.

**Contract and scope:** Same local-only boundary as LIFE-01, reached by a failed Stop/abort rather than unrelated pack removal. Applies to any run whose native termination is incomplete. Native `clearUp` sets idle flags at entry (`evidence/decompiled/Client.lua:8166`), so even false flags alone are not proof that all native cleanup has returned; guard release must follow an owned, completed cleanup operation.

**Verification:** Model LIFE-08 follows failing abrupt/wait steps into successful guard removal, leaving `native_inSong=true` with guard inactive. Existing successful Stop/natural-end receipts do not exercise this injected failure.

**Fix:** Make guard release conditional on proving the native run is quiescent and the required teardown operations have completed. Preserve the guard and old context for a retry when termination is incomplete. Do not weaken the guard to make cleanup appear successful. Coordinate this with LIFE-03's single teardown owner.

**Regression / end-to-end verification:** Inject abort exceptions, stuck native flags and delayed native cleanup. Assert `cleanup-incomplete`, retained guard ownership and no forwarded direct namecalls. Repair the injected failure, retry Stop, and verify exact restoration, unloaded audio, removed temporary objects and a usable native selector. Also verify that a failure confined to optional presentation cleanup is classified explicitly without masking native-run status.

## Existing coverage and resolved history

- The reviewed source matches loader 1.6.0's deployed hash. The 174-test and named playback observations in `HANDOFF.md:12` apply to that snapshot, but this worker did not reproduce them.
- Native equal-time event insertion is timestamp-only (`evidence/decompiled/Client.lua:5640`). The local extracted timeline explicitly sorts by time then sequence (`runtime/fnfmodtest_loader.luau:2213`). These are different delivery paths; stable local ordering does not prove native ordering. Friedrice's specific blackout/reveal conflict was corrected by converter 1.8.9 (`HANDOFF.md:45`), with retained natural/replay/Stop evidence. It is not reopened here.
- Native aliases are resolved to function values once (`evidence/decompiled/Events.lua:907`). The underlay fade alias at `:500` therefore needs direct tracing; changing/tracing only the canonical handler does not prove alias delivery. No new unsupported alias-dispatch defect was demonstrated in the two currently owned handlers: no static aliases to `Blammed Lights` or `Codename Camera Zoom` were found in the reviewed registry.
- Zoom-completion restoration already checks handler identity, context identity, replacement camera tables and newer tokens (`runtime/fnfmodtest_loader.luau:2431`). The corresponding tests cover those cases (`tests/test_event_runtime_ports.py:196`). The historic timestamp-reset race is resolved; it is not LIFE-05 or LIFE-07.
- Glow teardown already invalidates delayed callbacks, preserves later handler replacements and removes owned highlights before checking the stage folder (`runtime/fnfmodtest_loader.luau:2420`, `:5736`). Historic native BlammedLights replay failure and the empty-folder cleanup issue are documented as fixed in `HANDOFF.md:149`.
- Actual cue/callback labels are warmed and restored, and sound/cutscene synchronization uses the song clock with pause handling (`runtime/fnfmodtest_loader.luau:3005`, `:3055`). LIFE-06 concerns the enclosing operation's deadline/cancellation, not the resolved cloned-label readiness bug.
- Native countdown cache reuse and preparation before the guard remain required (`runtime/fnfmodtest_loader.luau:6377`, `:7023`). No recommendation here clears native caches, evaluates imported source, replaces native menus, changes note rows/timing, or alters Aire-only sprite / 3D avatar policy.

## Unknowns and follow-up evidence needed

- No live runtime was used. Actual failure frequency, supported executor scheduling details and backend preload latency are unmeasured. Control-flow models demonstrate branches/interleavings; they are not engine-level regression passes.
- Which shipped audio endings contain actionable notes/cues in LIFE-05's early window was not established. A final-window fixture and full-song observations are required. Native decompiled line references are retained evidence, not a fresh capture from an independently verified current game version.
- Cross-stream order for native events versus local `pfnEvents` at the same timestamp is not centrally serialized. The scheduler's 50 ms poll can execute local items after native frame delivery. A source-specific conflicting same-target pair is needed before calling that a separate current bug. Other equal-time fade candidates remain the explicit TODO item (`TODO.md:37`), not newly observed black screens.
- A local dispatcher or `syncGameplay` exception can terminate the unprotected scheduler loop (`runtime/fnfmodtest_loader.luau:5633`), but no current valid shipped event that provably throws there was established. Keep malformed-input hardening separate from demonstrated gameplay failures.
- Native zoom tween cancellation/completion status, cancellation caused by a different event family, and completion listener accumulation were not verified against the actual VarTweener implementation. The inspected stub only models successful completion. Do not claim the existing Yuh fix is broken without that evidence.
- Registry/manifest/index/template caches were inspected. Manifest/index entries are path keyed; map templates use full paths and destroy cached templates on eviction (`runtime/fnfmodtest_loader.luau:1063`, `:1118`). No current cross-path collision was demonstrated. Hot replacement of a file at the same path has no explicit invalidation, but support for in-place hot asset updates was not established and is not promoted to a gameplay finding.
- Preferences such as opponent strums and SV changes are deliberately overridden only for the native load clone, then restored (`runtime/fnfmodtest_loader.luau:7044`, `:7299`; native clone `evidence/decompiled/Client.lua:9190`). No new saved-preference persistence loss was demonstrated. LIFE-04 concerns preview registry state, not persisted user configuration.
- Full successful-hit collection/Nocturnal ending fidelity, arbitrary note layouts and per-song presentation remain separately tracked in TODO. They are not inferred from scheduler or media readiness checks. Likewise, historical natural/replay receipts remain valid for their named versions and measured properties.

## Check record

The standard-input model run completed eight assertions with the following output labels, each reported as `PASS (defect reproduced in source-anchored control-flow model)`:

| Model | Observed trace |
| --- | --- |
| LIFE-01 | Remove B, retain run A, remove shared namecall guard. |
| LIFE-02 | Old cleanup false, new instance still occupies global slot. |
| LIFE-03 | Second Stop admitted in cleaning; A1 clears, B starts, A2 clears B's slot. |
| LIFE-04 | Installed preview value is replaced by unsnapshotted nil on early abort. |
| LIFE-05 | At 100−99.8 seconds, loader end is due, native end notification and 99.9-second cue are not. |
| LIFE-06 | 30-second synchronous preload precedes a fresh six-second readiness deadline. |
| LIFE-07 | Clock 1000→2000→500→1000 fires on/off once and retains off. |
| LIFE-08 | Failed native abort/wait still reaches successful guard removal. |

These checks used only basic Python, text reads and in-memory values. No Luau execution, target program execution, network request, test/source/config change, deployment, native menu action or git write occurred.
