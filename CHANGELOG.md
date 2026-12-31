# Changelog

All notable changes to `scitex-template` are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); this project uses
[SemVer](https://semver.org/).

## [Unreleased]

## [0.8.0] – 2026-12-31

### Added
- `scitex-template check-case-tree` validates internal and distribution folder layouts.

### Fixed
- The email notification template skips delivery without an explicit recipient, and template examples omit personal email addresses.

## [0.7.13] – 2026-12-17

### Fixed
- `run_starter_pipeline`: a run that times out keeps the tail of what it
  printed. `TimeoutExpired` hands over the partial stdout/stderr as bytes,
  which were dropped, so a timed-out run's `StarterRun.output` was empty and
  never showed where the run was stuck. Both streams are now decoded (UTF-8,
  undecodable bytes replaced) and their tail is kept; the run is unbuffered
  (`PYTHONUNBUFFERED=1` unless the caller sets it) so the lines printed
  before the stop are not lost in the child's buffer.

## [0.7.12] – 2026-12-13

### Added
- `templates/research`: the MNIST showcase manuscript is a complete short
  paper (Introduction, Methods, Results, Discussion, 18 references with
  DOIs) with a claim of every kind: values, a statistic with its effect
  size (McNemar's test and odds ratio), a table, a figure, sentence claims
  (`\sclaim` conclusions resting on the claims and references they name)
  and citation claims (every reference checked against the record its DOI
  resolves to). No number in the text is typed. Floors: scitex-writer
  2.52.2, scitex-clew 0.56.1, scitex-live-paper 0.5.40, scitex-stats 1.2.0
  (#108).

## [0.7.11] – 2026-12-07

### Added
- `templates/research`: the MNIST showcase registers a claim of every kind
  the Live Paper lists: values, a key sentence (numbers filled from data),
  McNemar's test as a chi-square statistic, Table 1 (every cell a claim
  located in a session-written CSV) and Figure 1. Needs scitex-writer 2.51.7.

### Fixed
- `templates/research`: Figure 1 is composed in figrecipe's mm-tiled mode
  (figrecipe 0.47.9); the panel labels no longer cover tick labels, panel B
  keeps its colour bar, and the recall legend covers no marker.

## [0.7.10] – 2026-12-07

### Added
- `templates/research`: the MNIST showcase manuscript shows provenance
  marks (the "Provenance marks" box, the claims badge and coloured
  `\clewval` values), and its Live Paper bundle comes from
  `clew export-live-paper` with claim positions and citation verdicts;
  `make live-paper` opens it in the standalone viewer.

## [0.7.9] – 2026-12-07

### Added
- `scitex-template clone <id> <dir> --into-existing` (Python:
  `align_template_from_cache`, returns `AlignResult`): add a template's
  missing files to an existing repository. Never overwrites, deletes, or
  writes through a symlink; conflicts are listed and skipped. With
  `--dry-run` it lists every file it would add.

### Changed
- `templates/paper` (0.2.0) is now a paper project on the scitex-writer
  workspace: `make paper-init` runs `scitex-writer create-project`, `paper`
  is an alias of `.scitex/writer`, and the template ships Makefile, README
  and .gitignore only. The pre-writer scaffold (manuscript/, revision/,
  supplementary/, its compile scripts, the ChatGPT/OPENAI_API_KEY helpers and
  a stray `.compile.sh.PyyVm1`) is removed.
- `templates/research/.gitignore` (research 0.3.0) no longer ignores any path
  containing "old", every png/pdf/csv/txt, `data/*` or `scripts/**/*_out/`.
  It tracks script outputs, figures and tables and ignores session run
  records (`*_out/RUNNING/`, `*_out/FINISHED*/`), raw downloads, large binary
  formats, secrets, virtual environments and caches.

### Fixed
- `clone --help` used the template id `app`, which is not in the registry.
- `import scitex_template` works on Python 3.10 again (`_cache.py` used
  `datetime.UTC`, which exists only from 3.11). A source-level test now
  rejects 3.11+ syntax and stdlib names, since CI has no 3.10 leg.
- `scitex-template-mcp` crashed at start (`'Server' object has no attribute
  'list_tools'`) when pip resolved mcp 2.x, which removed the decorator API
  the server uses. The `mcp` and `dev` extras now require `mcp<2`.
- The research description in `templates/REGISTRY.yaml` (what
  `list-templates` prints) differed from `templates/research/template.yaml`;
  both agree now and a test pins every template's version and description.

## [0.7.8] – 2026-12-06

### Added
- `run_starter_pipeline(..., record=False)` for a host with no claim store:
  the starter script runs with `--no-claims` and `SCITEX_CLEW_CAPTURE=0`, so a
  new project still gets its figure and summary while nothing is registered
  and no store is opened or created. Run it again with a store to record.

## [0.7.7] – 2026-12-06

### Added
- Starter pipeline for a minimal project whose sample claim has real lineage:
  `add_starter_pipeline(project_dir, writer_dir=)` writes `data/sample.csv`,
  `config/{PATH,STARTER}.yaml` and `scripts/analyze_sample.py` (one
  `@stx.session` run: scitex-io load, figrecipe figure, summary, writer claims
  for the two numbers the abstract cites). `record_starter_run()` runs it once
  as a normal recorded run in the store the environment names and binds the
  abstract's numbers (`\vclaim`); a failed run puts the plain abstract back.
  `run_starter_pipeline()` runs the script only. End-to-end test: run, then
  `clew verify --strict` passes and both claims are supported with an evidence
  graph reaching `data/sample.csv` (needs `SCITEX_TEMPLATE_TEST_DSN`).
- Research template: every manuscript figure is registered as a figure claim
  and claims are verified before the live-paper bundle is exported; the
  bundle's `figz/` holds exactly the figure claims (#91, #93). The template
  ships its mirror config at `.scitex/git/publish.yaml` (scitex-git).

## [0.7.6] – 2026-11-28

### Changed
- Research template: the manuscript text is committed in the writer workspace
  `.scitex/writer/` (alias link `manuscript/`), so the SciTeX Hub's Writer opens
  a new research project and `make paper-init` only installs the writer engine
  around the text (scitex-writer >= 2.46.0), never overwriting edits. Figure 1
  and the bibliography are committed relative links. `customize_template`
  titles a manuscript in `.scitex/writer/00_shared/` (#84, #88).
### Changed
- Subprocess coverage is now configured declaratively in pyproject.toml via
  coverage.py's `patch = ["subprocess"]`; `tests/conftest.py` no longer
  installs a `.pth` hook into site-packages or overwrites `COVERAGE_PROCESS_START` /
  `COVERAGE_FILE`.

## [0.7.5] – 2026-11-26

### Fixed
- A failed cache refresh no longer serves the stale cached template silently
  (#81). `ensure_cache` refreshes with `git fetch --depth 1` + `reset --hard
  FETCH_HEAD` + `clean -ffdx` (works on a shallow clone and switches branches),
  checks every return code, and raises `CacheRefreshError` naming the cached
  commit, its date and age. `scitex-template clone` exits 3 with that message;
  `clone_project` no longer falls back to a remote clone on a refresh failure.

### Added
- `offline=True` / `scitex-template clone --offline`: the explicit opt-in to use
  the existing cache without refreshing it; it warns with the cached commit.

## [0.7.4] – 2026-11-20

### Fixed
- Export the documented `clone_template_from_cache`, `load_registry` and
  `find_template` functions from the package root. The installed standalone
  cache-clone path is now available through the Python imports shown in the
  quick start. Existing clone and registry checks exercise these public imports.
- Correct the quick-start links to the Python, CLI and MCP reference pages.

## [0.7.3] – 2026-11-20

### Fixed
- Use the canonical hosted, CI-gated release workflow instead of the legacy
  Spartan-only wrapper, which required an unavailable `/data/gpfs` path on
  fleet runners. Version 0.7.2 stopped before building or publishing; its tag
  remains unchanged. The MNIST research showcase is unchanged.

## [0.7.2] – 2026-11-20

### Added
- Research template 0.2.0: an MNIST showcase from literature and data to
  statistics, figures, registered claims, manuscript and live paper. Includes
  strict verification, minimal slices and a fault demo with hash-checked restore.

### Fixed
- Include the audited logging and dependency declarations already on develop,
  preserving main's cloner and provenance behavior. Diagnostics use
  scitex-logging, optional MCP imports report the correct installation remedy,
  and the empty legacy extra is removed.

## [0.7.1] – 2026-09-02

### Fixed
- `clone_scitex_minimal` discarded the cause of its own failures. Its handler
  logged the exception and then `return False`, with a comment claiming it
  preserved the traceback "for downstream consumers (e.g. hub slot-reset
  quarantine_reason)" — but `logger.exception` writes to the log while the
  caller receives a bare bool, so `clone_template_result` one frame up could
  only report `reason=None`. On 2026-08-28 that quarantined 16 visitor slots on
  scitex.ai with no explanation, and visitors were silently downgraded to
  read-only. The template now returns a falsy `CloneOutcome` carrying the
  exception type, message and traceback.
- `clone_template` did not enforce its own `-> bool` contract. It did a bare
  `return func(...)`, so the annotation was true only because every template
  happened to return a bool; the moment one returned the richer `CloneOutcome`,
  that type leaked out of the published bool API — past callers that check
  `result is True` by identity, including the CLI's exit code. It now coerces
  with `bool(...)`, which is exact because `CloneOutcome.__bool__` mirrors `.ok`.

### Changed
- A falsy return from a bool-only template no longer yields `reason=None`. It
  yields a sentence naming which template returned falsy without raising and
  that its clone function discards the cause.

  This REFINES, and does not remove, the three-valued `reason` documented under
  0.7.0 below. `ok` / `status` still carry the unknown; what changed is that the
  human-facing field now DESCRIBES the silence instead of being empty. An absent
  reason reaches an operator as a dead end; a stated one tells them where to
  look. No caller is asked to invent a cause it does not have.

### Compatibility
- No API signature changed. `clone_template` still returns `bool`, and every
  `if clone_scitex_minimal(...):` caller behaves as before.

## [0.7.0] – 2026-08-11

### Added
- `clone_template_result(...) -> CloneOutcome` — a clone that can say WHY it
  failed. `CloneOutcome` is a frozen dataclass with each signal in its own named
  field: `ok`, `status` (`cloned` | `failed`), `template_id`, `project_dir`, and
  a three-valued `reason` where `None` means "this template did not say" rather
  than "fine".
- `CloneOutcome` is exported at package top level alongside
  `clone_template_result`.

### Why
0.6.8 (below) fixed the scholar import that was quarantining every visitor slot
on scitex.ai, and explicitly left the `bool` contract alone. That left the other
half of the incident unfixed: the reason existed at the failure site and was
destroyed one frame later, so the whole operator-visible explanation for 14 dead
visitor slots was, for five days:

    "reset failed: Template clone returned falsy for default-project"

There is no possible follow-up from that message. 0.6.8 made the failure path log
its traceback — but a log line is not a return value, and the consumer three
frames up still received `False`. A `bool` has nowhere to put a sentence.

### Unchanged
- `clone_template(...) -> bool` keeps its exact published contract. It has live
  callers (scitex-hub, the CLI's exit code, and tests asserting `result is True`
  by identity), so this is a MIGRATION and not a rename: the new verb sits beside
  the old one, and `CloneOutcome.__bool__` lets the same object drop into any
  legacy `if success:` unchanged.

## [0.6.8] – 2026-07-08

### Fixed
- `clone_scitex_minimal`: import the scholar ensure callable explicitly
  (`from scitex_scholar.ensure_workspace import ensure_workspace`). The old
  `from scitex_scholar import ensure_workspace` bound the SUBMODULE (no
  released scitex-scholar 1.2.4/1.3.1/1.4.x re-exports the function at top
  level), so every clone raised `TypeError: 'module' object is not callable`
  and returned False — quarantining all visitor slots on scitex.ai
  prod+staging ("Template clone returned falsy").
- `clone_scitex_minimal`: failure path now logs with `logger.exception`
  (full traceback) instead of `logger.error(str(e))`, so downstream
  consumers (hub `quarantine_reason`) can see the real cause. The bool
  return contract is unchanged (TEMPLATES dispatcher + CLI exit code rely
  on it).

### Added
- `tests/scitex_template/_project/test_clone_scitex_minimal.py`: regression
  suite — asserts the imported ensure callables are functions
  (`inspect.isfunction`) and exercises the clone against hand-rolled fake
  modules mirroring the released scholar/writer package layout.

## [0.5.1] – 2026-04-25

### Fixed
- `_cache.py`: preserve intra-template symlinks when copying from the
  monorepo cache. Research template's `scitex/ai/prompts/{writer,scholar,code,vis}`
  and `.claude/commands/*.md` relative symlinks no longer crash the clone.
  `shutil.copytree(symlinks=True, ignore_dangling_symlinks=True)` for dirs;
  `dst.symlink_to(child.readlink())` for top-level links;
  `shutil.copy2(follow_symlinks=False)` for regular files.

## [0.5.0] – 2026-04-25

### Added
- `[legacy]` optional-dependency group for the scitex umbrella:
  `pip install scitex-template[legacy]` enables the remote-clone fallback
  that still imports `scitex.git` / `scitex.scholar` / `scitex.writer`.
- `_require_scitex_git()` helper raising a clear `ImportError` pointing at
  the legacy extra.

### Changed
- **`scitex` is no longer a hard runtime dependency** (general/01_arch_02
  downstream-dep rule). `dependencies = ["gitpython", "pyyaml"]` only.
  The cache fast-path for registered templates works with zero scitex.*
  imports.
- `from scitex.logging import getLogger` → stdlib `import logging;
  getLogger = logging.getLogger` across 13 files. `.success()` / `.fail()`
  shims installed on `logging.Logger` in `_logging_helpers.py` so existing
  `logger.success(...)` calls keep working.
- `scitex.config.get_scitex_dir` → inline `Path.home() / ".scitex"` with
  `SCITEX_DIR` env var honored (general/01_arch_06).
- `scitex.scholar.ensure_workspace` import guarded with `try/except`
  fallback to `SCHOLAR_SUBDIRS = ["bib_files", "library", "prompts"]`.

### Known issues
- `clone_research` standalone path requires the 0.5.1 symlink fix. Users on
  0.5.0 should upgrade or install with `[legacy]`.

## [0.4.0] – 2026-04-25

### Added
- `templates/paper/` vendored from the archived `paper-template` repo
  (996 KB — LaTeX manuscript scaffold).
- `_MONOREPO_REGISTRY_IDS["paper-template"] = "paper"` for the fast-path.

Consolidation now covers all 6 templates: pip-project, minimal, cloud-module,
research, singularity, paper.

## [0.3.0] – 2026-04-25

### Added
- Fast-path in `_clone_project.py`: when `template_name` maps to a registry
  id (`pip-project`, `minimal`, `cloud-module`, `research`, `singularity`,
  `paper`) and no branch/tag is requested, populate the target from
  `~/.scitex/template/cache/` instead of `git clone`-ing the per-template
  remote repo. Falls through to the legacy remote-clone flow otherwise.

## [0.2.0] – 2026-04-25

### Added
- **Vendoring** — 5 templates consolidated under `templates/`:
  - `pip-project/` (564 KB, from `pip-project-template`)
  - `minimal/` (4.4 MB, from `scitex-minimal-template`)
  - `cloud-module/` (88 KB, from `scitex-template-cloud-module`)
  - `singularity/` (8.1 MB, from `singularity_template`)
  - `research/` (8.3 MB, from `scitex-research-template` minimized — MNIST
    outputs and data excluded via `.gitignore`, regenerable via
    `scripts/mnist/main.sh`)
- `templates/REGISTRY.yaml` + per-template `template.yaml`.
- `scitex_template.registry` — `load_registry()`, `find_template(id)`.
- `scitex_template._cache` — `ensure_cache()` shallow-clones the monorepo
  into `~/.scitex/template/cache/`; `clone_template_from_cache(id, target)`
  copies a subtree from the cache into the user's target.

### Changed
- Hatch build config: `packages = ["src/scitex_template"]`. `templates/` is
  in git but intentionally NOT in the wheel — keeps the PyPI download
  ~100 KB while the git repo stays the single source of truth for template
  payload.

## [0.1.0] – 2026-04-25

### Added
- Initial extraction from `scitex.template` (lived inside `scitex-python`)
  into the standalone `scitex-template` PyPI package.
- `sys.modules` alias shim at `scitex-python/src/scitex/template/__init__.py`
  so every previous import path (including `scitex.template._mcp.handlers`,
  `scitex.template._project.*`) keeps resolving.
- scitex-python `pyproject.toml`: `template = ["scitex-template>=0.1.0"]`
  (general/01_arch_03 §12 compliant); console script relocated to
  `scitex_template.mcp_server:main`.

### Removed
- `tests/scitex/template/` from scitex-python (general/01_arch_03 §13 —
  dead tests at collection break CI).
- Dead `_code/`, `_project/`, `_mcp/`, `_skills/`, `_utils/` subtrees under
  `scitex-python/src/scitex/template/` (~7800 LoC, now living in this repo).
