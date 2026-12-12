# Project handoff

Initial investigation completed on 2026-12-12. User request: inspect Frost,
the game, code and remotes, then establish Git for this custom FNF song
project. User confirmed that **Project: Afternight** is the intended target
and explicitly allowed subagents.

The working directory started empty:
`C:\Users\Administrator\Desktop\PFN Custom FNF songs`.
The reference repository at
`C:\Users\Administrator\Desktop\Referencesandmods\AfternightCustomSongs`
was read-only throughout. Its HEAD is `8e90f9c`, current player v2.4.1;
its README version is stale. Its old session approval rules and live claims
do not establish this project's authorization or current Frost behavior.

Completed:

- Confirmed attached Frost 3.7.10 / proxy 0.3.0; place 13042495892,
  universe 4557322431, place version 1028.
- Captured complete main client and selected supporting decompiles using
  full result transport after detecting the normal tool's 60KB truncation.
- Located named gameplay functions and engine table shapes; measured idle
  state and empty note/strum pools without loading a song.
- Enumerated 159 client-visible remotes and mapped relevant dispatcher and
  side-effect call sites. Idle spy recorded zero calls and was stopped.
- Verified owned-resource capabilities (28 verified / 0 failed / 24 unverified),
  temporary identity switch and restoration, Source limit, and local WAV
  Content loading. Source/audio test objects and generated WAV were removed.
- Ran existing ChartFixing on small synthetic tables, revealing format-specific
  lane/sustain changes and removal of legacy section length fields.
- Added the investigation, implementation milestones, local evidence archive,
  tracked evidence summaries, and a diagnostic preflight probe. The saved
  probe passed live on version 1028; its temporary Frost workspace copy was
  deleted. StyLua formatting check passed and source archive hashes matched.
- User input paths appeared during work: `FNFModTest (Uses Codename Engine)/`
  and `CodenameEngine-main.zip`. Preserved them and added exact Git ignore
  entries. Structurally inspected eight Codename charts, their meta.json,
  audio names, and three focused source members from the ZIP. Captured the
  current Afternight Codename fixer. No Haxe script/engine code was run.

Critical facts for the next implementation:

- The reference's hardcoded loadSong line 8058 is now 8097. Use named
  getsenv functions and shape checks; debug line numbers are not APIs.
- Both FNF sides must survive validation. mustHitSection changes which side
  lanes 0-3 and 4-7 belong to; the reference retains only mania player lanes.
- Normalize sectionBeats before CameraFixing deletes lengthInSteps.
- Modern `psych_v1` is a separate adapter; its fixer swaps lanes and shortens
  long sustains. A synthetic 500ms hold became 312.5ms at 120 BPM.
- Source must be strictly less than 200,000 characters after escaping.
- Local Content audio works in an AudioPlayer. Inst/Voices support exists
  in SongPlayer, but combined playback and real OGGs have not been tested.
- Current MedalAutoclip=true can trigger a recording clip at endSong; current
  FakeOpponentInput=true, DieOnHealthLoss=false, AutomaticBotplay=false.
- clearUp can defer audio unload by one second; wait for actual cleanup
  before permitting replay.
- StageRemote=nil suppresses stage helpers, not all engine networking.
  Capture a future custom play before making network claims.
- Frost spy stop left an additional anonymous signal callback visible.
  Ownership was not independently established; do not remove it blindly or
  count it as game code. Recording itself reported stopped.

No custom gameplay, importer, UI, published artifact, or remote repository
exists from this work. No Play/LoadSong/Start/Clear handler was called and no
remote was replayed or blocked. A new live preflight is required on reconnect
because target version/PID/settings can change.

Local Git was initialized on branch `main`; the initial commit contains only
the research baseline, retained summaries, and diagnostic/archive tooling.
No Git remote was configured or push performed. The initial commit identity
comes from the existing Git user configuration. Frost game notes were saved
for future sessions.

Next: implement milestone 1 in `docs/IMPLEMENTATION_PLAN.md` using synthetic
FNF fixtures and the supplied Codename **paco** chart. It has 320 opponent
notes, 225 player notes, 150 BPM from sibling meta.json, Inst.ogg and
Voices.ogg, and only Camera Movement events. Three other supplied songs have
split voices; some use HScript/BPM/scroll events. Report unsupported behavior
explicitly. Then adapt and live-test the small loader.

Evidence is indexed in `evidence/manifest.json`. Raw captures and decompiled
third-party source are ignored local artifacts; they are not needed in Git.
