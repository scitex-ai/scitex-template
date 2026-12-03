#!/usr/bin/env python3
"""The research template's live-paper bundle ships exactly its figure claims.

scitex-live-paper opens a figure claim by its ``figure_id`` in the bundle's
``figz/<figure_id>.<ext>``. The template fills figz/ from the figure claims
(``scripts/live_paper/place_figures.sh``), so every figz/ file has a matching
figure claim and no figure file is named by hand in ``live-paper-build``.
Runs in this repo's CI with the standard library only. Real files, no mocks.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[2] / "templates" / "research"
PLACE = RESEARCH / "scripts" / "live_paper" / "place_figures.sh"


def _bundle(tmp_path):
    """A bundle whose claims.json has one value claim and two figure claims."""
    claims = [{"claim_id": "n", "claim_type": "value"}]
    for figure_id, name in (("01_overview", "a.png"), ("02_roc", "b.svg")):
        figure = tmp_path / name
        figure.write_bytes(name.encode())
        claims.append(
            {
                "claim_id": figure_id,
                "claim_type": "figure",
                "figure_id": figure_id,
                "figure_path": str(figure),
            }
        )
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "claims.json").write_text(json.dumps({"claims": claims}))
    return bundle


def test_every_figz_file_has_a_matching_figure_claim(tmp_path):
    # Arrange
    bundle = _bundle(tmp_path)
    subprocess.run(
        ["bash", str(PLACE), str(bundle)],
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable},
        check=True,
        capture_output=True,
    )
    claims = json.loads((bundle / "claims.json").read_text())["claims"]
    figure_ids = {c["figure_id"] for c in claims if c["claim_type"] == "figure"}
    # Act
    stems = {p.stem for p in (bundle / "figz").iterdir()}
    # Assert
    assert stems == figure_ids


def test_live_paper_build_names_no_figure_file_by_hand():
    # Arrange
    makefile = (RESEARCH / "Makefile").read_text()
    recipe = makefile.split("live-paper-build: paper", 1)[1].split("\n\n", 1)[0]
    # Act
    named = {w for w in recipe.split() if w.endswith((".png", ".svg", ".jpg"))}
    # Assert
    assert named == set()


# EOF
