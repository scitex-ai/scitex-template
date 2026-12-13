# ============================================
# SciTeX Research Template - Makefile
# ============================================
# The MNIST showcase runs the SciTeX ecosystem end to end:
#
#   literature -> data -> analysis -> statistics -> figures -> claims
#              -> manuscript -> live paper
#
#   make all          everything below, offline except the first data fetch
#   make live-paper   build the live paper and serve it (guided tour)
#   make verify       clew verify --strict + the minimal graph of each claim
#   make demo-fault   plant a fault, watch the live paper flag it, restore
#
# Provenance store: scitex-clew records runs in the SciTeX PostgreSQL store
# (SCITEX_STORE_DSN, else the per-host default). See README "Provenance store".

.PHONY: \
	help install install-dev \
	all run refs fetch register-source train stats figures notebook claims \
	paper-init paper live-paper-build live-paper verify slice demo-fault \
	hpc container submit \
	lint format test clean clean-outputs clean-paper clean-all info tree

.DEFAULT_GOAL := help
# The pipeline steps are ordered; never run them concurrently (even with -j).
.NOTPARALLEL:

PYTHON     ?= python3
CLEW       ?= clew
WRITER     ?= scitex-writer
LIVE_PAPER ?= scitex-live-paper
LINTER     ?= scitex-dev linter
MNIST_DIR  := scripts/mnist
WORKSPACE  := .scitex/writer
BUNDLE     := data/live_paper/bundle
SITE       := data/live_paper/site
LP_HOST    ?= 127.0.0.1
LP_PORT    ?= 8765
# Every claim of config/CLAIMS.yaml (values, statistics, tables)
CLAIM_IDS   = $$($(PYTHON) -c "import yaml;c=yaml.safe_load(open('config/CLAIMS.yaml'));print(' '.join(i['ID'] for k in ('ITEMS','STATISTICS','TABLES') for i in c.get(k) or []))")

help:
	@echo ""
	@echo "SciTeX research template - MNIST showcase"
	@echo ""
	@echo "  make install           Install the pinned SciTeX packages (requirements.txt)"
	@echo "  make all               Run the whole showcase end to end (about 2 min on a CPU)"
	@echo "  make live-paper        Build the live paper and serve it on http://$(LP_HOST):$(LP_PORT)/"
	@echo "  make verify            clew verify --strict, then the minimal graph of each claim"
	@echo "  make demo-fault        Plant a fault, render the live paper of it, restore (hash-checked)"
	@echo ""
	@echo "  Steps:  refs (online, optional) | fetch | register-source | train | stats"
	@echo "          figures | notebook | claims | paper-init | paper | live-paper-build"
	@echo "  Optional: hpc (Slurm via scitex-hpc) | container (Apptainer) | submit (placeholder)"
	@echo "  Quality:  lint | test | format"
	@echo "  Cleanup:  clean-outputs | clean-paper | clean-all"
	@echo ""

# ============================================
# Installation
# ============================================
install:
	$(PYTHON) -m pip install -r requirements.txt

install-dev: install
	$(PYTHON) -m pip install pytest ruff

# ============================================
# The showcase, end to end
# ============================================
all: run claims paper live-paper-build verify
	@echo ""
	@echo "Done. Next: make live-paper   (then follow the guided tour it prints)"

run: fetch register-source train stats figures notebook

# 0. Literature (ONLINE, optional): resolve + enrich the bibliography with
#    scitex-scholar. Its result is committed, so `make all` does not need it.
refs:
	$(PYTHON) $(MNIST_DIR)/00_resolve_references.py

# 1. Data: scitex-dataset fetch (sha256-checked, cached, recorded)
fetch:
	$(PYTHON) $(MNIST_DIR)/01_fetch_mnist.py

# Pin the downloaded file as a trusted source: claims are then green only if
# their provenance chain reaches it (clew's registered-source gate).
register-source:
	$(CLEW) register-source --yes data/raw/mnist/mnist.npz

# 2-4. Analysis (scitex-ml), statistics (scitex-stats), figures (figrecipe)
train:
	$(PYTHON) $(MNIST_DIR)/02_train_classifiers.py

stats:
	$(PYTHON) $(MNIST_DIR)/03_compare_classifiers.py

figures:
	$(PYTHON) $(MNIST_DIR)/04_plot_figure.py

# Notebook variant of one step (scitex-notebook): executed top to bottom,
# recorded like a script, then its cell DAG is checked.
notebook:
	$(CLEW) execute-notebook notebooks/01_count_classes.ipynb --cwd .
	scitex-notebook check-notebook notebooks/01_count_classes.ipynb
	scitex-notebook verify-notebook notebooks/01_count_classes.ipynb

# 5. Claims: register every claim of config/CLAIMS.yaml (values, sentences,
#    statistics, table cells) and the figure (writer -> clew)
claims: paper-init
	$(PYTHON) $(MNIST_DIR)/05_register_claims.py

# 6. Manuscript (scitex-writer). The manuscript text is committed in the
#    writer workspace itself ($(WORKSPACE), alias manuscript/), so there is
#    one copy of it: what the SciTeX Hub editor and your editor change is what
#    compiles. Figure 1 and the resolved bibliography are committed relative
#    links into data/ (they resolve once `make figures` / `make refs` ran).
#    paper-init installs the writer engine (scripts, styles, base.tex) around
#    that text. It only ADDS what is missing, so it is safe to re-run on an
#    edited manuscript; the first run fetches the engine (network).
paper-init:
	@$(WRITER) create-project . --yes >/dev/null
	@# writer's compile engine needs the workspace inside a git repo (it exits
	@# 128 otherwise); a copy made without git has none.
	@git -C $(WORKSPACE) rev-parse --show-toplevel >/dev/null 2>&1 || git -C $(WORKSPACE) init -q
	@echo "writer workspace ready: $(WORKSPACE)  (alias: manuscript/)"

paper: claims
	$(WRITER) compile-manuscript -p . --yes
	@echo "PDF: $(WORKSPACE)/01_manuscript/manuscript.pdf"

# 7. Live paper (scitex-live-paper, evidence from scitex-clew)
#    `clew verify` runs first so claims.json carries each claim's checked
#    status, not "registered". It is not the gate here (`make verify` is): a
#    claim that fails must still reach the live paper, which shows why.
#    `clew export-live-paper` writes the whole bundle: the PDF, claims.json,
#    the evidence report, figz/<figure_id>.<ext> from the figure claims, and
#    writer's sidecars of that PDF (pdf-anchors.json: where each claim and
#    figure is printed; citation-verification.json: the citation verdicts).
#    The same bundle is what SciTeX Hub hosts (data/live_paper/bundle).
live-paper-build: paper
	@rm -rf $(SITE)
	@$(CLEW) verify >/dev/null || echo "note: not every claim verifies; the live paper shows which (make verify for details)"
	$(CLEW) export-live-paper --manuscript $(WORKSPACE)/01_manuscript/manuscript.pdf --out $(BUNDLE)
	$(LIVE_PAPER) validate $(BUNDLE)
	$(LIVE_PAPER) render $(BUNDLE) --out $(SITE) \
		--evidence-report $(BUNDLE)/evidence-report.json \
		--title "MNIST showcase" --project-label "$$(basename "$$PWD")"
	@echo "live paper bundle: $(BUNDLE)   (static copy: $(SITE)/index.html)"

# The standalone Live Paper viewer: the same reader SciTeX Hub mounts.
live-paper: live-paper-build
	@echo ""
	@echo "Guided tour of the live paper (http://$(LP_HOST):$(LP_PORT)/):"
	@echo "  1. The manuscript, with every registered claim boxed by its state and"
	@echo "     the PDF's own 'Provenance marks' box under the abstract. The claim"
	@echo "     summary counts the claims per state; after a fresh 'make all' all"
	@echo "     are verified."
	@echo "  2. Click a boxed value (e.g. the SVM accuracy): the evidence panel"
	@echo "     shows its state, stated vs source value, file and JSON pointer, and"
	@echo "     its minimal graph: claim <- metrics.json <- training run <- arrays"
	@echo "     <- the MNIST file scitex-dataset fetched (sha256-pinned source)."
	@echo "     Figure 1 has a bar on its left: its claim leads to the run that drew it."
	@echo "  3. In the Discussion, click a conclusion sentence: it is a sentence claim"
	@echo "     (\\\\sclaim) resting on the test, the table, the figure and the papers it"
	@echo "     cites; it stays verified only while all of them do. The Citations tab"
	@echo "     lists every reference with the record its DOI resolves to."
	@echo "  4. Then run 'make demo-fault' and open data/live_paper/site-fault/paper.html:"
	@echo "     the changed claims move to the top, and their graph marks where the"
	@echo "     evidence broke (the CHANGED metrics.json)."
	@echo ""
	$(LIVE_PAPER) serve $(BUNDLE) --host $(LP_HOST) --port $(LP_PORT)

# ============================================
# Verification
# ============================================
verify:
	$(CLEW) verify --strict
	@$(MAKE) --no-print-directory slice

slice:
	@for id in $(CLAIM_IDS); do \
		echo "== minimal graph of claim $$id"; \
		$(CLEW) slice $$id || exit 1; \
	done

demo-fault:
	PYTHON=$(PYTHON) CLEW=$(CLEW) LIVE_PAPER=$(LIVE_PAPER) bash "$(CURDIR)/scripts/demo/plant_fault.sh"

# ============================================
# Optional: HPC, container, submission
# ============================================
# Run the compute-heavy step (02_train_classifiers.py) on a Slurm cluster
# through scitex-hpc. See README "Optional: HPC" -- the remote run is not yet
# recorded by clew, so `make verify` reports the synced outputs as having no
# lineage until clew can import a remote run.
HPC_HOST ?= spartan
HPC_ACCOUNT ?=
HPC_PARTITION ?=
hpc:
	@test -n "$(HPC_ACCOUNT)" -a -n "$(HPC_PARTITION)" || \
		{ echo "set HPC_ACCOUNT and HPC_PARTITION (e.g. make hpc HPC_ACCOUNT=punim0000 HPC_PARTITION=sapphire)"; exit 2; }
	$(PYTHON) scripts/hpc/run_on_slurm.py --host $(HPC_HOST) \
		--account $(HPC_ACCOUNT) --partition $(HPC_PARTITION)

# Apptainer image with this project's Python environment (scitex-container).
container:
	$(PYTHON) -c "import scitex_container.apptainer as a; print(a.build(def_path='container/research.def', output_dir='container', image_name='research', force=True, cwd='.'))"

submit:
	@echo "make submit: placeholder. Submission to the SciTeX agentic journal"
	@echo "(reviewers read the live paper) is under development; see README."

# ============================================
# Quality
# ============================================
lint:
	$(LINTER) validate-files scripts
	$(LINTER) validate-files tests
	ruff check scripts tests

format:
	ruff format scripts tests

test:
	$(PYTHON) -m pytest tests -q

# ============================================
# Cleanup
# ============================================
clean-outputs:
	find scripts notebooks -type d -name '*_out' ! -name '00_resolve_references_out' -prune -exec rm -rf {} +
	find data/mnist data/results -mindepth 1 ! -name .gitkeep -delete
	rm -rf data/figures data/live_paper

# Removes the installed writer engine and build outputs (every git-ignored
# path in the workspace). The committed manuscript text is never touched.
clean-paper:
	git clean -fdX -- $(WORKSPACE)

clean-all: clean-outputs clean-paper
	rm -rf data/raw .scitex/clew/runtime

info:
	@echo "Project: $$(basename "$$PWD")"
	@echo "Python:  $$($(PYTHON) --version 2>&1)"
	@echo "Scripts: $$(ls $(MNIST_DIR)/*.py | wc -l) in $(MNIST_DIR)"
	@echo "Claims:  $(CLAIM_IDS)"

tree:
	@tree -L 3 -I '__pycache__|*_out|.git|.venv' 2>/dev/null || ls -R

# EOF
