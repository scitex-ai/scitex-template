#!/usr/bin/env python3
"""On a host with no claim store the starter still makes its figure, unrecorded.

``run_starter_pipeline(record=False)`` runs the script with ``--no-claims``
and capture off: the figure and the summary exist afterwards and no store is
opened or created. Needs the SciTeX analysis stack (skipped without it).
Real process, real files; no mocks.
"""

from __future__ import annotations

import os
import subprocess

import pytest
from scitex_template import add_starter_pipeline, run_starter_pipeline

STACK = ("scitex_session", "scitex_io", "figrecipe", "scitex_writer", "scitex_clew")


@pytest.fixture(scope="module", name="unrecorded")
def _unrecorded(tmp_path_factory):
    for name in STACK:
        pytest.importorskip(name)
    base = tmp_path_factory.mktemp("unrecorded")
    home = base / "home"
    home.mkdir()
    project = base / "my-first-project"
    (project / ".scitex" / "writer" / "01_manuscript" / "contents").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    add_starter_pipeline(project)
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("SCITEX_STORE", "SCITEX_CLEW"))
    }
    env["HOME"] = str(home)
    env["SCITEX_DIR"] = str(home / ".scitex")
    outcome = run_starter_pipeline(project, env=env, record=False)
    return project, home, outcome


def test_unrecorded_run_succeeds(unrecorded):
    # Arrange
    _, _, outcome = unrecorded
    # Act
    ok = bool(outcome)
    # Assert
    assert ok, outcome.output


def test_unrecorded_run_makes_the_figure_recipe(unrecorded):
    # Arrange
    project, _, _ = unrecorded
    # Act
    recipe = project / "figures" / "sample_plot.yaml"
    # Assert
    assert recipe.is_file()


def test_unrecorded_run_makes_the_summary(unrecorded):
    # Arrange
    project, _, _ = unrecorded
    # Act
    summary = project / "results" / "sample_summary.json"
    # Assert
    assert summary.is_file()


def test_unrecorded_run_creates_no_store(unrecorded):
    # Arrange
    _, home, _ = unrecorded
    # Act
    store = home / ".scitex" / "store"
    # Assert
    assert not store.exists()


# EOF
