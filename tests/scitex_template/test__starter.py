#!/usr/bin/env python3
"""The starter pipeline: files, abstract handling, and failure recovery.

Real files and real processes; no mocks. The recorded run against a claim
store is in tests/integration/test_starter_lineage.py.
"""

from __future__ import annotations

import csv
import re
import shutil
import sys

import pytest
import yaml
from scitex_template import (
    STARTER_CLAIM_IDS,
    STARTER_SCRIPT,
    add_starter_pipeline,
    record_starter_run,
    run_starter_pipeline,
)
from scitex_template._starter import (
    ABSTRACT_RELPATH,
    BOUND_ABSTRACT,
    PLAIN_ABSTRACT,
    PROJECT_PAYLOAD,
)

VERB_FORM = re.compile(r"^(analyze|plot|compute|summarize|register)_[a-z0-9_]+\.py$")


def _project(tmp_path, abstract_text=None):
    project = tmp_path / "project"
    writer = project / ".scitex" / "writer"
    (writer / "01_manuscript" / "contents").mkdir(parents=True)
    if abstract_text is not None:
        (writer / ABSTRACT_RELPATH).write_text(abstract_text, encoding="utf-8")
    return project, writer


def test_add_writes_data_config_and_script(tmp_path):
    # Arrange
    project, writer = _project(tmp_path)
    # Act
    written = add_starter_pipeline(project, writer_dir=writer)
    # Assert
    names = {p.relative_to(project).as_posix() for p in written}
    assert {
        "data/sample.csv",
        "config/PATH.yaml",
        "config/STARTER.yaml",
        STARTER_SCRIPT,
    } <= names


def test_add_never_replaces_an_existing_file(tmp_path):
    # Arrange
    project, writer = _project(tmp_path)
    (project / "data").mkdir()
    (project / "data" / "sample.csv").write_text("mine\n", encoding="utf-8")
    # Act
    add_starter_pipeline(project, writer_dir=writer)
    # Assert
    assert (project / "data" / "sample.csv").read_text(encoding="utf-8") == "mine\n"


def test_add_replaces_the_writer_stub_with_the_plain_abstract(tmp_path):
    # Arrange
    project, writer = _project(tmp_path, "Replace this text with your abstract.\n")
    # Act
    add_starter_pipeline(project, writer_dir=writer)
    # Assert
    assert (writer / ABSTRACT_RELPATH).read_bytes() == PLAIN_ABSTRACT.read_bytes()


def test_add_keeps_an_abstract_the_author_wrote(tmp_path):
    # Arrange
    project, writer = _project(tmp_path, "My own abstract.\n")
    # Act
    add_starter_pipeline(project, writer_dir=writer)
    # Assert
    assert (writer / ABSTRACT_RELPATH).read_text(
        encoding="utf-8"
    ) == "My own abstract.\n"


def test_plain_abstract_states_the_data_range():
    # Arrange
    with (PROJECT_PAYLOAD / "data" / "sample.csv").open(encoding="utf-8") as stream:
        response = [float(row["response"]) for row in csv.DictReader(stream)]
    text = PLAIN_ABSTRACT.read_text(encoding="utf-8")
    # Act
    stated = f"from {min(response)} to {max(response)}"
    # Assert
    assert stated in text


def test_bound_abstract_cites_every_starter_claim():
    # Arrange
    text = BOUND_ABSTRACT.read_text(encoding="utf-8")
    # Act
    cited = set(re.findall(r"\\vclaim\{([^{}]+)\}", text))
    # Assert
    assert cited == set(STARTER_CLAIM_IDS)


def test_config_registers_exactly_the_starter_claims():
    # Arrange
    config = yaml.safe_load((PROJECT_PAYLOAD / "config" / "STARTER.yaml").read_text())
    # Act
    ids = tuple(entry["ID"] for entry in config["CLAIMS"])
    # Assert
    assert ids == STARTER_CLAIM_IDS


def test_script_name_is_verb_form():
    # Arrange
    name = STARTER_SCRIPT.rsplit("/", 1)[-1]
    # Act
    match = VERB_FORM.match(name)
    # Assert
    assert match is not None


def test_run_without_the_script_reports_why(tmp_path):
    # Arrange
    project, _ = _project(tmp_path)
    # Act
    outcome = run_starter_pipeline(project)
    # Assert
    assert "not found" in outcome.reason


@pytest.fixture(name="timed_out_run")
def _timed_out_run(tmp_path):
    """A real starter script that prints, then sleeps past a short timeout."""
    project, _ = _project(tmp_path)
    script = project / STARTER_SCRIPT
    script.parent.mkdir(parents=True)
    script.write_text(
        "import sys, time\n"
        "print('STUCK-HERE-STDOUT')\n"
        "print('STUCK-HERE-STDERR', file=sys.stderr)\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )
    return run_starter_pipeline(project, python=sys.executable, timeout=3)


def test_timed_out_run_is_reported_as_timed_out(timed_out_run):
    # Arrange
    outcome = timed_out_run
    # Act
    reason = outcome.reason
    # Assert
    assert outcome.ok is False and "timed out" in reason


def test_timed_out_run_keeps_partial_stdout(timed_out_run):
    # Arrange
    outcome = timed_out_run
    # Act
    output = outcome.output
    # Assert
    assert "STUCK-HERE-STDOUT" in output


def test_timed_out_run_keeps_partial_stderr(timed_out_run):
    # Arrange
    outcome = timed_out_run
    # Act
    output = outcome.output
    # Assert
    assert "STUCK-HERE-STDERR" in output


@pytest.fixture(name="failed_record")
def _failed_record(tmp_path):
    """record_starter_run whose interpreter is a real program that exits 1."""
    project, writer = _project(tmp_path, "Replace this text\n")
    add_starter_pipeline(project, writer_dir=writer)
    outcome = record_starter_run(project, writer, python=shutil.which("false"))
    return outcome, writer


def test_failed_run_is_reported_as_failed(failed_record):
    # Arrange
    outcome, _ = failed_record
    # Act
    ok = bool(outcome)
    # Assert
    assert ok is False


def test_failed_run_puts_the_plain_abstract_back(failed_record):
    # Arrange
    _, writer = failed_record
    # Act
    text = (writer / ABSTRACT_RELPATH).read_bytes()
    # Assert
    assert text == PLAIN_ABSTRACT.read_bytes()


# EOF
