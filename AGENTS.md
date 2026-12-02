# AGENTS.md

Guidance for contributors and coding agents working in this repository: the build/test/CLI contract,
the seeded config defaults, and the non-negotiable safety rules. The specs in `spec/` remain the
behavioral source of truth.

## What this repo is

The ingestion pipeline for a high-quality photo library managed in **digiKam**: a safe
plan/validate/execute pipeline that ingests media and performs automatic GPS/time calibration.
Top-level layout (the package lives at the repo root):

- **`cartographer/`** — the pipeline package: prep / geotag / merge phases + the decision editor.
- **`tests/`** — the test suite. **`spec/`** — the authoritative workflow specs (with their own
  `README.md`).
- **`docs/`** — user-facing guides (`who-is-this-for.md` — fit, naming the seven roots; their rationale is `spec/rationale/philosophy.md`,
  `walkthrough.md` — the screenshot tour, `quickstart.md`, `concepts.md`, `editor.md`) plus
  `screenshots/`, linked from `README.md`.
  These are user docs; `spec/` remains the behavioral source of truth.
- **`tools/`** — build + test helpers (`build-pyz`, `coverage`, `jstest`, `plan-differential`, `spec-build`).
- **`.githooks/`** — local pre-commit / pre-push hooks. `.github/workflows/` — CI.

See `README.md` for the overview.

The headline capability of the pipeline is **automatic camera-clock correction**: it infers a camera's
clock offset by matching its already-geotagged frames against GPX tracks, then geotags the un-tagged
majority by interpolating along the track. See `spec/README.md`.

## Commands

The active pipeline is the **`cartographer` package** at `cartographer/`:
`photos_utils.py` (shared lib) + `photos_1_prep.py` / `photos_2_geotag.py` / `photos_3_merge.py`
(the three phases) + `cli.py`/`__main__.py` (the combined entry) + `editor/` (the decision editor).
From a checkout, run via `python3 -m cartographer <phase> <subcommand>` (with the repo root on
`PYTHONPATH`, or from the repo root). It is **shipped detached** as ONE self-contained executable
`dist/photos-cartographer` — a shebang'd zipapp of the whole package — built deterministically by
`tools/build-pyz` (+ an editable `photos-config-defaults.json` sibling); launched `./photos-cartographer
prep plan` exactly like a plain script (needs a `python3` on the host; zipapp doesn't embed Python).
`tools/build-pyz --check` (CI + pre-push) builds it to a temp dir and smoke-runs it; `dist/` is gitignored (build output, not committed).

**Config seed source:** a new workspace's `photos-00-config.json` is seeded by
`photos_utils.default_config()` — an external `photos-config-defaults.json` beside the executable (or
`$PHOTOS_CARTOGRAPHER_CONFIG`) wins over the built-in `DEFAULT_CONFIG`, so a detached deploy retunes
defaults by editing that sibling, never the zip. The built-in (with its documented tunables) stays in
`photos_utils.py`.

Tests **MUST be run from the repo root** — `conftest.py` puts the repo root on `sys.path` so
`import cartographer` resolves, and some tests reference repo-root paths like
`cartographer/photos_1_prep.py`. `pytest.ini` sets
`testpaths=tests cartographer/editor/tests`.

```bash
# Whole suite
python3 -m pytest -q

# A single test file / test
python3 -m pytest tests/test_workspace_prep.py -q
python3 -m pytest tests/test_workspace_prep.py::test_name -q

# Per-script test coverage (branch coverage; report scoped to the production scripts).
# tools/coverage bootstraps a local .venv (--system-site-packages) with dev-requirements.txt,
# runs `coverage run -m pytest` against .coveragerc, and writes htmlcov/. Args pass through:
tools/coverage                 # whole suite + per-script report + htmlcov/
tools/coverage -k merge        # subset (report % will be partial)

# Decision-editor front-end unit tests (web/app.js pure logic) — Node's built-in runner, no deps.
tools/jstest                   # node --test over cartographer/editor/tests/*.test.mjs

# The spec corpus (spec/ as one Sphinx project, sphinx-needs items: intent / rationale / build, and the tests
# as items from their marks). THE GATE: fails on any warning — a dangling link, a mark naming no item, a mark with no
# test id, an item whose `verify` is `required` that no test verifies — and on success rewrites spec/needs.json -- commit it.
python3 -m venv spec/.venv && spec/.venv/bin/pip install -r spec/requirements.txt   # first time
tools/spec-build
```

A test names what it verifies with `@pytest.mark.spec(<ids>..., test="TST-<module>-<name>")`: the ids are corpus
items, and `test=` is the test's own stable id, which makes it an item of the corpus. Keep the id when a test is
renamed. The original specs the corpus was converted from, its conversion ledgers and the clause index that bridged
the old test marks are in the repository's history, as they stood at the release `v2.0.0`.

Current coverage figures (line/branch, and the corpus's items and tests) live in `COVERAGE.md` at the repo root; the
commands above regenerate them.

`tests/conftest.py` imports the package modules once and **aliases them under their historical
short names** in `sys.modules` (`photos_1_prep` → `cartographer.photos_1_prep`, likewise
`photos_utils` / `photos_2_geotag` / `photos_3_merge`), then restores the global `CONFIG` between
tests. So test files keep `import photos_1_prep` and `@patch("photos_1_prep....")` unchanged — the
alias is the *same module object* as the package module, so every import and patch resolves
identically. (This replaced the old `SourceFileLoader` hack once the scripts became package modules.)

A root `conftest.py` gives every test a time limit (120 s; 600 s for a `slow` test) through `signal.alarm`, so a
broken lock or seal check fails instead of hanging the suite.

Every phase command first checks the workspace against the state the last execute left (`BLD-workspace_check`). So a
test that builds a workspace by hand is recorded as that state by conftest's autouse fixture
`_hand_built_workspace_recorded` (opt out with the `no_hand_built_record` marker); `tests/_handoff.recorded` does the
same for a workspace a test has changed, and `match_disk` calls it. A test that means to meet a later check with a
hand change records the change as the workspace's state first.

There is no build step and no linter config; runtime deps are system tools (`exiftool`, `magick`,
`ffmpeg`). The only manifest is
`dev-requirements.txt` — `pytest` + `coverage` for running the suite / measuring coverage (used by
`tools/coverage` and CI); the pipeline itself needs no pip install.

### Continuous integration

- **GitHub Actions** (`.github/workflows/tests.yml`), on every push to `main` and on every pull request: the
  suite under coverage (failing below 80%), the editor's front-end tests and `tools/build-pyz --check`; and, in a
  job of its own, the spec corpus — `tools/spec-build` and a check that the committed `spec/needs.json` is what it
  writes.
- **Local `pre-push` hook** (`.githooks/pre-push`) runs a static guard
  (`.githooks/check_test_only_functions.py` — fails if any production function is referenced only by
  tests), then the suite without its slow tests, the editor's front-end tests, the spec corpus (when
  `spec/.venv` exists) and `tools/build-pyz --check` before a push, aborting on any failure. Enable it per clone with
  `git config core.hooksPath .githooks`; bypass once with `git push --no-verify`. The guard's
  `SRC_FILES` covers the three phase modules, `photos_utils`, `_geotag_calc`, `_prep_models`, `cli` and both
  web servers.
- **Private words** (`.githooks/check_private_words.py`): a contributor's real name or personal address must never
  enter the repository — its files, its commit messages, a ref's name. The words are kept outside it, one to a line
  in `.git/private-words` of the clone (never tracked), and for CI in the repository secret `PRIVATE_WORDS`; the check
  itself names none. `pre-commit` checks what is staged, `commit-msg` the message, `pre-push` every commit about to
  be pushed, CI every tracked file. With no word set it checks nothing and says so. People are named by role
  ("the owner").
- **Local `pre-commit` hook** (`.githooks/pre-commit`) rebuilds `dist/photos-cartographer` on every
  commit so the local executable is never stale. `dist/` is gitignored — this is a LOCAL build
  only; nothing is committed or pushed. It blocks a commit only if the build itself breaks.
- **Releases** (`.github/workflows/release.yml`): push a version tag (`git tag v1.2.0 && git push
  origin v1.2.0`) and CI builds `photos-cartographer` with `__version__` set to the tag (via
  `tools/build-pyz --version`) and attaches it + `photos-config-defaults.json` to a GitHub Release.
  The executable is distributed via releases, never committed to the repo.

### Release history

Each release's what and why is in [`HISTORY.md`](HISTORY.md), newest first; open work is in
[`BACKLOG.md`](BACKLOG.md).

### CLI contract

One combined entry point — `cartographer.cli:main` — dispatched git-style as
`photos-cartographer <phase> <subcommand>` (shipped as the single `photos-cartographer` zipapp executable; from a
checkout, `python -m cartographer <phase> <subcommand>`). The CLI is **self-documenting**: bare
`photos-cartographer` prints the overall role + phase list; bare `photos-cartographer <phase>` prints that phase's
role blurb + its subcommands (the tool is used a few times a year). Each phase still has a standalone
entry (`python -m cartographer.photos_1_prep …`) sharing the same `add_arguments`/`run` — tests use it.

- `photos-cartographer prep` — subcommands `plan` / `dry-run` / `execute` (+ `prune-quarantine`).
- `photos-cartographer geotag` — `plan` / `execute` / `finalize` (was the `photos-2-geotag` phase, formerly
  named "calibrate"; its `run` subcommand was **renamed to `plan`** so all phases start with `plan`).
- `photos-cartographer merge` — `init-library` / `plan` / `dry-run` / `execute`.
- Every phase command but `prune-quarantine` and `init-library` takes `--accept-changes <code>`: a run that finds the
  workspace changed in a way no hand action allows stops (exit 2), lists the changes and prints the code that
  accepts exactly that list (`BLD-accept_changes`).
- `photos-cartographer edit` — the decision editor (a local web server; folded into the package at `cartographer/editor/`, web assets served as package data via importlib.resources, no bundler).
  Like every phase it operates on the **cwd workspace** (no workspace-naming argument) and refuses to
  run if the cwd is not an initialized workspace or is a sealed one (a save takes the workspace lock);
  `--demo` is the only no-workspace mode (read-only
  fixtures tour). Phases share the plan/validate/execute contract; workspace = cwd. The original `prep` / `geotag` /
  `refresh-library` / `merge` monolith they were split from has been removed; `refresh-library` was
  deliberately dropped in favor of on-demand fingerprinting in merge (see its workflow spec).
- `photos-cartographer console` — the operational console (a local web server at `cartographer/console/`):
  run **and monitor** phases from a browser over the **cwd workspace**. It only *triggers* phase
  `run()`s (in-process, single-slot) and *observes* their status via the reporting seam streamed over
  SSE — one mutation path, never re-implemented in the web layer. Bound to `127.0.0.1` by default
  (on loopback startup it prints a copy-paste `ssh -L` tunnel command — `photos_utils.ssh_tunnel_hint`;
  see `docs/design/web-console.md`). Built incrementally: prep `plan` /
  `dry-run` monitoring (v2.1) + prep `execute` behind a **2-step confirm gate** (v2.2 — Execute is
  enabled only when a clean, blocker-free saved plan exists, and the server re-checks
  confirmation + no-blockers + plan_id before running; the gate summarizes the *real* plan artifact,
  not a simulation), the **geotag/merge tabs** with planning/monitoring (v2.3), and **execute behind a
  per-phase confirm gate for all three phases** (v2.3.1 — each gate summarizes that phase's own plan
  artifact: prep photos-10, geotag photos-24, merge photos-30), and **precondition + staleness-aware
  action enablement** (v2.3.2 — buttons reflect visible `.photos-ingest` state: pipeline order,
  plan-exists, blockers, sealed/lock, and cross-phase staleness via the shared
  `photos_utils.plan_dependencies_fresh` helper; idle + window-focus polling keeps it current).
  Affordance only — the core still validates in depth and refuses; the helper is the cheap shared
  subset of the per-phase stale checks (quick ⊆ deep, same authoritative hash), and the **decision
  editor folded in as the 4th tab** (v2.4 — served through the console origin at `/edit/` as an
  iframe, with the editor's `/api/*` delegated to its own functions on the cwd workspace; one origin
  so the single SSH tunnel still suffices, and **zero editor changes**), and merge **`init-library`**
  with an optional-path prompt (blank → bless the configured `library_root`; given → bless + record),
  and **full CLI parity** (v2.5 — geotag **`finalize`** as a plain run, enabled only after a successful
  geotag execute and before finalize; prep **`prune-quarantine`** with a dry-run/delete dialog, the
  destructive delete gated by `_prune_guard` and the action kept enabled even on a sealed workspace as
  the sole sealed-allowed op). **All eleven phase commands are now driveable from the console.** A run that stops on unexpected workspace changes shows them in a dialog whose
  **Accept these** sends the same command again with its `--accept-changes` code. Built
  on the shared event/sink seam (`cartographer/reporting.py`) and design tokens
  (`cartographer/editor/web/tokens.css`).
- **Canonical plan persistence (all phases):** each phase's plan/decision artifact lives at a fixed
  control-dir path (`photos-10-prep-plan.json`, geotag's decisions `photos-21`/`22`/`23` and plan `photos-24`,
  `photos-30-merge-plan.json`).
  The planning command writes it there and prints the location; the validate/apply commands read it from
  there — there are **no** `--output`/`--plan` path flags. Re-planning backs up the prior artifact under
  the shared incremental `-NNN` suffix (never clobbered). See `BLD-canonical_plan_paths` ("Canonical plan
  persistence") and `photos_utils.write_versioned_json`.

### Seeded config defaults

The in-code `photos_utils.CONFIG` template is the source of these defaults; it is seeded into each
workspace's `photos-00-config.json` on first prep run, then hand-edited and authoritative thereafter
(the workflow specs deliberately do **not** pin default *values* — they are a deployment choice, not
part of the behavioral contract). Current defaults worth knowing:

- **`gpx_root`**: `/srv/pictures/gpslogs/gpx` — where geotag looks for GPX tracks.
- **`merge.library_root`**: `/srv/pictures/5-finished` — the permanent digiKam library merge writes into.
- **GPX placement is tuned for narrow destinations** (museum/castle/park, where you move slowly and GPS
  goes sparse/indoors): interpolation gap `1800s`, extrapolation `300s`, anchor-match distance `50m`.
  The interpolation **distance** (`1000m`) and **speed** (`150 km/h`) caps are the safety net and are
  left tight, so a long time-gap only interpolates when net movement is small.

## Architecture & non-negotiable rules

The whole design exists to safely mutate **irreplaceable originals**. These rules are specified in
`spec/` and override convenience:

- **No mutation outside a plan.** Every move/rename/quarantine/metadata-write/DB-mutation is a planned
  operation with a plan ID, op ID, explicit preconditions, expected result, and journal entry. Planning
  mutates nothing but the fingerprints it keeps for later runs (prep's plan memo, geotag's track
  catalogue and the track points of its window in `photos-00-ingest.db`, merge's library cache) and, given
  `--accept-changes`, the record of what was accepted (`photos-01-accepted-changes.json`), and, on a host whose
  zone database has no `zone.tab`, the user's answer to whether to download the table of countries with the copy
  downloaded (`photos-02-zone-table.json`, `BLD-zone_table_question`) — the tool's one network access, made only on
  that answer.
- **Dry-run is not simulation.** Dry-run validates the *real* serialized plan that execution would
  consume (the persisted canonical plan artifact) and reports a **summary** of it — never a separate
  virtual-filesystem code path. It does not dump every operation: the full exact plan is the saved
  artifact on disk, so dry-run summarizes the real plan rather than flooding the terminal.
- **Instruction fingerprint.** Execution recomputes the SHA-256 of each human-edited decision file
  (geotag's `photos-21`/`22`/`23`) and aborts if it differs from what the plan was built against.
- **No clobber.** No operation ever overwrites existing media. Destinations are reserved/validated first.
- **Quarantine, not delete.** Duplicates are moved to a recoverable quarantine; permanent purge would be
  a separate explicit command.
- **No destructive in-place mutation model.** The active scripts work strictly on the plan/validate/execute
  path; never reintroduce the original monolith's destructive in-place mutation approach.
- **The workspace is local.** Every run refuses a workspace not on a filesystem known to be local — no setting overrides
  it — and first tries what it needs of the filesystem on scratch files (`RUL-workspace_local_filesystem`).
- **Idempotent & resumable.** Reruns act on the diff; a crash mid-run is recoverable (prep re-plans from
  the filesystem as truth; geotag resumes its plan and skips applied ops).
- **The workspace is as the last run left it.** Every execute records the state it leaves (`workspace_record` in
  `photos-00-ingest.db`); every phase command first compares the workspace with it. Sorting into photos by
  destination, culling, a new dump in the inbox and the other hand actions `BLD-workspace_check` lists pass, the
  logged ones named in the run's log; anything else stops until accepted by its code.

### Pipeline layout (shared contract)

Defined in the shared contract (`spec/intent/shared.md`, `spec/build/shared.md`):

- The pipeline is three phases: **prep** (`photos-1-prep`) → **geotag**
  (`photos-2-geotag`) → **merge** (`photos-3-merge`), all implemented.
- A transient **workspace** holds numbered media folders `0-sources` … `6-photos-by-dest`
  (`6-photos-by-dest` is read-only staging that merge joins into the permanent digiKam library — it is
  *not* the library).
- All control/artifact files live in a single `.photos-ingest/` control directory (config, guard
  sentinel `photos-00-workspace-guard`, handoff manifest, decision JSONs, journals, the SQLite cache
  `photos-00-ingest.db`, and `gpx/` when `gpx_root` is configured to live there). Prep skips this
  subtree wholesale, so artifacts can never be mistaken for media. One file there is **scratch, not record**: `photos-00-plan-memo.db`, the
  plan-time decode memo (`BLD-plan_memo`) — re-derivable fingerprints of files at the paths they were read
  from — written outside the plan/execute op model, never journalled or archived, safe to delete. The tracks
  geotag reads are record: a catalogue of every track file and the points of the window its readers reach, in
  `photos-00-ingest.db`, archived and sealed with it (`BLD-track_catalogue`); so is the `workspace_record` table, the state the last
  execute left (`BLD-workspace_record`), `photos-01-accepted-changes.json`, the hand changes accepted, and
  `photos-02-zone-table.json`, the table of countries downloaded for a host without one (`BLD-zone_table_download`).
  Finalize adds
  `photos-26-finalized-media.json` and the archival package (`photos-26-archive-manifest.json` +
  `photos-26-archive.tar.gz`); merge remakes it as `photos-35-archive-manifest.json` + `photos-35-archive-YYYY-MM-DD-HH-MM.tar.gz`, named
  for the minute it was made (local time) so many sealed workspaces' packages can share one folder.
- `photos-00-config.json` is the **workspace config**: seeded on first prep run from the in-code template
  `photos_utils.CONFIG`, then authoritative and hand-edited thereafter.
- A whole-run lock covers planning *and* execution so runs never overlap.

### Module structure

- `cartographer/photos_utils.py` — shared config template (`CONFIG`) + utilities; the phase
  modules import it package-relatively (`from .photos_utils import ...`).
- `cartographer/photos_1_prep.py` — the prep workflow; owns *only* filesystem prep,
  no-clobber moves, dedup/quarantine, SQLite/hash cache, and the handoff manifest. It must not plan or
  apply GPS/time fixes.
- `cartographer/photos_2_geotag.py` — the geotag workflow: camera-clock-offset inference,
  resolve-to-UTC, GPX-based GPS placement, and destination-local renaming.
- `cartographer/photos_3_merge.py` — the merge workflow: safe merge of the finalized
  `6-photos-by-dest` staging tree into the permanent digiKam library.
- `tests/` — `test_prep_split`, `test_idempotency_cache`, `test_exif_metadata`,
  `test_workspace_prep`, `test_concurrency` (named for what they test, not the old phase numbers).
- `spec/` — the authoritative specs (see below).

## Specs are the source of truth

The pipeline is **specification-driven**: behavior is defined by the spec corpus in `spec/` — `intent/`
(what the tool guarantees), `rationale/` (why) and `build/` (how this build does it), each in four documents — the
shared contract, prep, geotag and merge. When changing pipeline behavior, update the governing spec; the spec is
authoritative, not just the code, so reconcile differences between a script and its spec rather than treating
the existing code as ground truth.

The specs carry **behaviour only** — never output wording, UI, log lines, or implementation/comfort
detail. Affordance decisions (the console/editor and their sub-decisions, output phrasing, and
deliberately-rejected options) are logged in `docs/design/decisions.md`; a local affordance with one
code site is logged by a comment at that site plus a regression test. So: behaviour → `spec/`,
code-level affordance → comment + test, standing/rejected affordance → `docs/design/decisions.md`.
