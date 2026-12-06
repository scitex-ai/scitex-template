# Paper project on the scitex-writer workspace.
#
# The manuscript lives in .scitex/writer (alias: paper/). This template ships
# no copy of it: `make paper-init` asks the installed scitex-writer to create
# the workspace, so the layout and compile engine are always the ones that
# scitex-writer version pins (the same layout the research template uses).
WRITER    ?= scitex-writer
WORKSPACE := .scitex/writer
.DEFAULT_GOAL := help
.PHONY: help paper-init track-media compile compile-supplementary compile-revision check clean-paper

help:
	@echo "make paper-init             create the writer workspace $(WORKSPACE) (alias paper/; network on first run)"
	@echo "make compile                build paper/01_manuscript/manuscript.pdf"
	@echo "make compile-supplementary  build paper/02_supplementary/supplementary.pdf"
	@echo "make compile-revision       build paper/03_revision/revision.pdf"
	@echo "make check                  check the paper -> $(WORKSPACE) link and cross-references"
	@echo "make clean-paper            remove git-ignored build outputs from the workspace"

# The workspace is tracked by THIS repository, so it gets no git of its own
# (--git-strategy none). writer's compile engine needs to sit inside a git
# work tree (it exits 128 otherwise), so a project copied without git gets one.
# create-project leaves an existing workspace alone: safe to re-run.
paper-init:
	@git rev-parse --show-toplevel >/dev/null 2>&1 || git init -q
	$(WRITER) create-project . --git-strategy none --yes
	@$(MAKE) --no-print-directory track-media
	@echo "writer workspace ready: $(WORKSPACE)  (alias: paper/)"

# The workspace's own .gitignore (shipped by scitex-writer) ignores every
# png/csv/pdf/... in it, figure and table media included, and a parent
# .gitignore cannot re-include what a deeper one ignores. Re-include the media
# next to their captions there, once (idempotent; the workspace is yours).
MEDIA_MARK := scitex-template paper: track figure and table media
track-media:
	@grep -qF "$(MEDIA_MARK)" $(WORKSPACE)/.gitignore 2>/dev/null || { \
	  printf '\n### %s\n' "$(MEDIA_MARK)"; \
	  for ext in png jpg jpeg pdf svg tif tiff csv xlsx; do \
	    printf '!**/caption_and_media/*.%s\n' "$$ext"; \
	  done; } >> $(WORKSPACE)/.gitignore

compile:
	$(WRITER) compile-manuscript -p . --yes

compile-supplementary:
	$(WRITER) compile-supplementary -p . --yes

compile-revision:
	$(WRITER) compile-revision -p . --yes

check:
	$(WRITER) check-paper-symlink -p . --level error
	$(WRITER) check-references -p .

# Every git-ignored path in the workspace is a build output; tracked
# manuscript text is never touched.
clean-paper:
	git clean -fdX -- $(WORKSPACE)
