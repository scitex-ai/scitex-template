#!/usr/bin/env python3
"""The research template's live paper: one bundle, written by clew, with marks.

scitex-live-paper opens a figure claim by its ``figure_id`` in the bundle's
``figz/<figure_id>.<ext>``, boxes a claim through the bundle's
``pdf-anchors.json`` and shows citation verdicts from
``citation-verification.json``. ``clew export-live-paper`` writes all of them
from the figure claims and the writer's sidecars of the compiled PDF, so
``live-paper-build`` names no figure file by hand and copies no member itself.
The showcase manuscript writes its numbers as ``\\clewval{<id>}`` with
provenance marks on. Runs in this repo's CI with the standard library only.
"""

from __future__ import annotations

import re
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[2] / "templates" / "research"


def _recipe(target: str) -> str:
    makefile = (RESEARCH / "Makefile").read_text()
    return makefile.split(f"{target}: ", 1)[1].split("\n\n", 1)[0]


def test_live_paper_build_writes_the_bundle_with_clew():
    # Arrange
    recipe = _recipe("live-paper-build")
    # Act
    exports = "$(CLEW) export-live-paper" in recipe and "--out $(BUNDLE)" in recipe
    # Assert
    assert exports


def test_live_paper_build_names_no_figure_file_by_hand():
    # Arrange
    recipe = _recipe("live-paper-build")
    # Act
    named = {w for w in recipe.split() if w.endswith((".png", ".svg", ".jpg"))}
    # Assert
    assert named == set()


def test_live_paper_serves_the_bundle_in_the_standalone_viewer():
    # Arrange
    recipe = _recipe("live-paper")
    # Act
    serves = "$(LIVE_PAPER) serve $(BUNDLE)" in recipe
    # Assert
    assert serves


def test_showcase_results_are_provenance_marked_values():
    # Arrange
    results = (
        RESEARCH / ".scitex/writer/01_manuscript/contents/results.tex"
    ).read_text()
    # Act
    marked = re.findall(r"\\clewval\{([^{}]+)\}", results)
    legacy = re.findall(r"\\vclaim\{([^{}]+)\}", results)
    # Assert
    assert (len(marked) >= 6, legacy) == (True, [])


def test_showcase_compiles_with_provenance_marks_on():
    # Arrange
    config = (RESEARCH / ".scitex/writer/config.yaml").read_text()
    # Act
    on = re.search(r"^clew_presentation:\s*on\s*$", config, re.MULTILINE)
    # Assert
    assert on


# EOF
