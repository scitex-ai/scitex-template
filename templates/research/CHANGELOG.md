# Changelog

All notable changes to the SciTeX Research Template will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed (a complete short paper with every claim kind)
- The showcase manuscript is a complete short paper: an Introduction
  grounded in the reproducibility and provenance literature, Methods with
  the evaluation metrics and the statistical test justified by references,
  Results, a Discussion with conclusions and limitations, and 18
  references, each with a DOI.
- Sentence claims are `\sclaim{<id>}{<supports>}{<sentence>}` (scitex-writer
  2.52, scitex-clew 0.56): the Discussion's conclusions rest on the McNemar
  test, Table 1, Figure 1, the accuracies and the cited papers; a Methods
  sentence rests on `config/MNIST.yaml`. The template-filled `SENTENCES`
  section of `config/CLAIMS.yaml` is gone.
- Citation claims: every `\citep` key is registered at compile and checked
  against the record its DOI resolves to (offline `crossref-local` /
  `openalex-local`), besides scitex-scholar's citation verdicts.
- The statistic carries its effect size: McNemar's odds ratio from
  scitex-stats, typeset as `OR` by scitex-writer 2.52.2.
- No number in the text is typed: the dataset sizes and the image size
  are value claims from the dataset record, and the significance level
  from the test result; the two non-result numbers (a survey size quoted
  from the literature, a licence version) are `\noclaim{}`.
- Floors: scitex-writer 2.52.2, scitex-clew 0.56.0, scitex-live-paper
  0.5.40, scitex-stats 1.2.0, scitex-scholar 1.29.8.

### Fixed (Figure 1)
- Figure 1 is composed in figrecipe's tiled (mm) mode, so every panel keeps
  its rendered millimetre size; with figrecipe 0.47.9 the A-C labels sit
  outside the tick labels and titles (the C label covered "1.00") and panel
  B keeps its colour bar.

### Added (every claim kind)
- The showcase registers a claim of every kind the live paper lists:
  values, a key sentence (`SENTENCES` in `config/CLAIMS.yaml`; its numbers
  are filled from `metrics.json` and checked), a statistic (McNemar's test
  as `chi2`/`df`/`p`, typeset by scitex-writer), a results table (Table 1,
  `TABLES`: every cell is a claim located in
  `data/results/classifier_metrics.csv`, which `02_train_classifiers.py`
  now writes) and the figure. `05_register_claims.py` writes the table's
  CSV for scitex-writer, with `\clewval{<cell id>}` in each cell.
- The bare `mcnemar_chi2` value claim became the `mcnemar_test` statistic.

### Added (provenance marks)
- The showcase manuscript compiles with provenance marks
  (`clew_presentation: on` in `.scitex/writer/config.yaml`): the
  "Provenance marks" box with the claims badge under the abstract, and a
  status-coloured underline on every result value. The Results write each
  number as `\clewval{<id>}` (was `\vclaim{<id>}`); the values are the same
  registered claims.

### Changed (live-paper bundle)
- `make live-paper-build` writes the bundle with `clew export-live-paper`:
  besides the PDF, claims, evidence report and figures, it now carries the
  writer's `pdf-anchors.json` (where each claim and figure is printed, so the
  reader boxes them) and `citation-verification.json` (each citation's
  verdict). `scripts/live_paper/place_figures.sh` is gone; clew places the
  figure claims' figures.
- `make live-paper` serves the bundle with the standalone Live Paper viewer
  (`scitex-live-paper serve`), the same reader SciTeX Hub shows. The static
  site stays in `data/live_paper/site/`.
- Floors: scitex-clew 0.46.0, scitex-writer 2.51.5, scitex-live-paper[server]
  0.5.14.

### Fixed (live-paper bundle)
- Every figure is now a figure claim. `make claims` registers one claim per
  `\label{fig:<name>}` caption, sourced from the file the caption's media
  links to. The figure is saved under its label's name (Figure 1:
  `data/figures/01_mnist_overview.png`, formerly `fig1_mnist.png`), so
  scitex-clew (>= 0.39) exports `figure_id: 01_mnist_overview` and the bundle
  ships `figz/01_mnist_overview.png`. A figure file not named after its label
  is refused.
- The bundle's figures come from the figure claims
  (`scripts/live_paper/place_figures.sh`), not from a hard-coded copy.
- `make live-paper-build` runs `clew verify` before exporting, so
  `claims.json` carries each claim's checked status instead of `registered`.

### Changed (manuscript location)
- The manuscript text is committed in the writer workspace `.scitex/writer/`,
  with `manuscript/` kept as an alias link. The SciTeX Hub editor, your editor
  and `make paper` now read and write the same files; `make paper-init` no
  longer copies text over the workspace, so it never discards edits. It only
  installs the writer engine around the text (scitex-writer 2.46.0 or later).
- Figure 1 and the resolved bibliography are committed relative links, so a
  fresh checkout initialises before the analysis has produced them.
- `make clean-paper` removes the installed engine and build outputs only.

### Changed (MNIST showcase, 0.2.0)
- The MNIST example now runs the SciTeX ecosystem end to end: scitex-scholar
  (references), scitex-dataset (checksummed fetch), scitex-session/io/config/repro,
  scitex-ml, scitex-stats (McNemar), figrecipe (mm panels composed from recipes),
  scitex-notebook, scitex-clew (registered claims with locators, `verify --strict`,
  minimal slices), scitex-writer (`\vclaim`) and scitex-live-paper.
- `make all`, `make live-paper` (guided tour), `make verify`, `make demo-fault`
  (planted fault, hash-checked restore); optional `make hpc`, `make container`.
- Scripts import the standalone packages; torch/torchvision/umap are no longer needed.

### Removed
- `scripts/mnist/01_download.py` ... `06_register_claims.py`, `main.sh`,
  `scripts/verify/check_schema.py` and `make solve` (superseded by the showcase).

### Added
- Comprehensive README with collapsible sections
- Documentation for `scitex.io` and `scitex.session` core modules
- Symlink architecture documentation (environment, AI prompts, writer, script outputs)
- Writer setup guidance with `make setup-writer`
- CHANGELOG.md for tracking changes

### Changed
- `scitex/writer/` is now cloned on-demand via `make setup-writer` (not included in template)
- Removed noisy directories: `scitex/vis/{metadata,panels,pinned,previews}`
- Updated project structure documentation
- Improved Makefile with cleaner target organization

### Removed
- Pre-included `scitex/writer/` content (now cloned independently)
- Unused `.gitkeep` files in cleaned directories

## [0.1.0] - 2024-11-18

### Added
- Initial template structure
- MNIST example pipeline (01_download through 05_plot_conf_mat)
- Script template (`scripts/template.py`) with `@stx.session` decorator
- Makefile with setup, run, test, and clean targets
- SciTeX directory structure (`scitex/{writer,scholar,vis,code,ai,uploads}`)
- Configuration files (`config/PATH.yaml`, `config/MNIST.yaml`)
- Test infrastructure (`tests/`)
- Management scripts (`management/scripts/`)

### Dependencies
- scitex >= 2.0.0
- Python >= 3.10

---

## Version History

| Version | Date | Description |
|---------|------|-------------|
| 0.1.0 | 2024-11-18 | Initial release with MNIST example |

## Links

- [SciTeX Documentation](https://scitex.ai)
- [SciTeX GitHub](https://github.com/ywatanabe1989/scitex-python)
- [Template Repository](https://github.com/ywatanabe1989/scitex-research-template)
