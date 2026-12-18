# Running tests

From the repository root, run:

```powershell
python -B -m unittest discover -s tests
```

Python tests use Pillow and Mutagen. Media conversion tests also need FFmpeg
and FFprobe on `PATH`. Tests that execute Luau need the `luau` CLI on `PATH`;
they report a skip when the CLI is absent.

Some integration tests use the supplied original mods, generated rehearsal
packs or local investigation captures. These inputs are outside Git. A fresh
checkout runs the portable checks and reports skips for integration checks
whose inputs are absent. Restore the required local inputs to run those checks.

The portable tempo tests in `test_native_tempo_parity.py` compile the full
loader and exercise its tempo wrapper with authored native output tables.
These tests run without game captures or generated packs. They check timing
correction, argument and return preservation, replay, failure cleanup and
ownership across coroutines.

The native tempo integration tests additionally use three local captures in
`evidence/parity-wave2/pfn-v1028-20261217/`. Their filenames contain the
SHA-256 values listed in `CAPTURE_HASHES` in the test. Restore those exact
Conductor, client and TimeFunctions captures from the investigation archive.
The 15-chart integration test also needs `build/rehearsal-packs/`, generated
from the supplied mod collection using `tools/stage_rehearsal.py --convert`
as described in the project README.

Absent native captures or an absent rehearsal-pack directory cause explicit
integration skips. Changed captures, malformed manifests and incomplete packs
still fail. The captured game source and supplied mod media stay outside Git.

The countdown compatibility check also reads the previous manifests in
`build/rehearsal-packs/` and checks their script bindings against the supplied
mod collection. An absent pack directory skips this check; an existing empty
or incomplete directory fails its expected coverage check.

`tools/build_candidate.py` requires the complete suite to pass without skips
before it writes a test verification receipt. A portable test run with optional
integration skips does not verify a release candidate. Restore all local
prerequisites before following the rebuild commands in `docs/1.7/README.md`.
