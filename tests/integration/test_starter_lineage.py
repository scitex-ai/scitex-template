#!/usr/bin/env python3
"""End to end: a new project's starter claim traces back to its data.

Create a project, add the starter pipeline, record its run against a real
claim store, then ask scitex-clew: ``clew verify --strict`` passes and each
starter claim is supported with an evidence graph that reaches
``data/sample.csv`` through the recorded run.

Needs the SciTeX analysis stack (scitex-session, scitex-io, figrecipe,
scitex-writer, scitex-clew, psycopg) and an explicitly chosen disposable
PostgreSQL store in ``SCITEX_TEMPLATE_TEST_DSN`` (each run gets its own
schema, dropped afterwards). Without them the module is skipped with the
reason. Real store, real processes; no mocks.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import quote

import pytest
from scitex_template import STARTER_CLAIM_IDS, add_starter_pipeline, record_starter_run

DSN = os.environ.get("SCITEX_TEMPLATE_TEST_DSN", "")
STACK = ("scitex_session", "scitex_io", "figrecipe", "scitex_writer", "scitex_clew")

pytestmark = pytest.mark.skipif(
    not DSN, reason="set SCITEX_TEMPLATE_TEST_DSN to a disposable PostgreSQL store"
)

REPORT = """
import json, sys
from scitex_clew._evidence_provider._report import build_evidence_report
json.dump(build_evidence_report(sys.argv[1], None, {}), sys.stdout)
"""


@pytest.fixture(scope="module", name="store_env")
def _store_env():
    for name in STACK:
        pytest.importorskip(name)
    psycopg = pytest.importorskip("psycopg")
    schema = f"starter_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute(f'CREATE SCHEMA "{schema}"')
    joiner = "&" if "?" in DSN else "?"
    env = dict(os.environ)
    env["SCITEX_STORE_DSN"] = (
        f"{DSN}{joiner}options={quote(f'-csearch_path={schema}', safe='')}"
    )
    env["SCITEX_CLEW_PROJECT"] = f"starter-e2e-{schema}"
    yield env
    with psycopg.connect(DSN, autocommit=True) as conn:
        conn.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')


@pytest.fixture(scope="module", name="recorded")
def _recorded(store_env, tmp_path_factory):
    """A new project whose starter run has been recorded."""
    project = tmp_path_factory.mktemp("starter") / "my-first-project"
    writer = project / ".scitex" / "writer"
    (writer / "00_shared").mkdir(parents=True)
    (writer / "01_manuscript" / "contents").mkdir(parents=True)
    (writer / "01_manuscript" / "contents" / "abstract.tex").write_text(
        "Replace this text\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    add_starter_pipeline(project, writer_dir=writer)
    outcome = record_starter_run(project, writer, env=store_env)
    return project, store_env, outcome


@pytest.fixture(scope="module", name="report")
def _report(recorded):
    project, env, outcome = recorded
    assert outcome, outcome.output
    done = subprocess.run(
        [sys.executable, "-c", REPORT, str(project)],
        env=env,
        cwd=project,
        capture_output=True,
        text=True,
        check=True,
    )
    return {c["claim_id"]: c for c in json.loads(done.stdout)["claims"]}


def test_starter_run_succeeds(recorded):
    # Arrange
    _, _, outcome = recorded
    # Act
    ok = bool(outcome)
    # Assert
    assert ok, outcome.output


def test_run_saves_the_recipe_the_abstract_names(recorded):
    # Arrange
    project, _, _ = recorded
    # Act
    recipe = project / "figures" / "sample_plot.yaml"
    # Assert
    assert recipe.is_file()


def test_clew_verify_strict_passes(recorded):
    # Arrange
    project, env, _ = recorded
    clew = shutil.which("clew", path=str(Path(sys.executable).parent)) or "clew"
    # Act
    done = subprocess.run(
        [clew, "verify", "--strict"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
    )
    # Assert
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_starter_claim_is_supported(report):
    # Arrange
    expected = {claim_id: "supported" for claim_id in STARTER_CLAIM_IDS}
    # Act
    states = {claim_id: report[claim_id]["state"] for claim_id in STARTER_CLAIM_IDS}
    # Assert
    assert states == expected


def test_evidence_graph_reaches_the_sample_data(report):
    # Arrange
    wanted = {"input:data/sample.csv", "output:results/sample_summary.json"}
    # Act
    found = set()
    for claim_id in STARTER_CLAIM_IDS:
        for node in report[claim_id]["graph"]["nodes"]:
            label = node.get("label", "")
            if label.endswith("results/sample_summary.json"):
                label = "results/sample_summary.json"
            found.add(f"{node.get('kind')}:{label}")
    # Assert
    assert wanted <= found


def test_evidence_graph_has_the_recorded_run(report):
    # Arrange
    graph = report[STARTER_CLAIM_IDS[0]]["graph"]
    # Act
    kinds = [node.get("kind") for node in graph["nodes"]]
    # Assert
    assert "process" in kinds


# EOF
