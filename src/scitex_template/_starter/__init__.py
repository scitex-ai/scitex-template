#!/usr/bin/env python3
# File: src/scitex_template/_starter/__init__.py

"""The starter pipeline: a minimal project whose sample claim has real lineage.

A new SciTeX Minimal project carries a sample dataset and an abstract that
cites two numbers from it. For those numbers to trace back to the data, they
come from a **recorded run** rather than from typed text. This module ships
that run as ordinary project files:

* ``data/sample.csv`` -- the sample dose-response data;
* ``config/PATH.yaml``, ``config/STARTER.yaml`` -- every path and every
  cited number, in one place;
* ``scripts/analyze_sample.py`` -- one ``@stx.session`` script: it loads the
  data with scitex-io, saves the figure (figrecipe) and the summary, then
  registers the cited numbers as claims (scitex-writer -> scitex-clew) and
  renders their ``\\vclaim`` values.

:func:`add_starter_pipeline` writes those files (never overwriting one).
:func:`record_starter_run` runs the script once in the project, exactly as a
researcher would (``python scripts/analyze_sample.py`` from the project
root), so scitex-clew records data -> script -> figure/summary and each claim
gets its evidence graph. Nothing about the run is shipped or written by hand:
whoever runs it records it in the store their environment names.

The abstract that cites the numbers through ``\\vclaim`` is installed only
for a recorded run (:func:`record_starter_run`); until then the project
keeps the plain abstract (:data:`PLAIN_ABSTRACT`), whose numbers render
without a claim store.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

__all__ = [
    "ABSTRACT_RELPATH",
    "BOUND_ABSTRACT",
    "PLAIN_ABSTRACT",
    "STARTER_CLAIM_IDS",
    "STARTER_SCRIPT",
    "StarterRun",
    "add_starter_pipeline",
    "record_starter_run",
    "run_starter_pipeline",
]

PAYLOAD = Path(__file__).resolve().parent / "payload"
PROJECT_PAYLOAD = PAYLOAD / "project"

#: The script's switch for a host with no claim store.
NO_CLAIMS_FLAG = "--no-claims"
#: Suffix of payload files that are project code (stripped when written).
TEMPLATE_SUFFIX = ".tmpl"
#: The script a project runs to record the starter's claims.
STARTER_SCRIPT = "scripts/analyze_sample.py"
#: Claims the starter registers (config/STARTER.yaml), cited by the abstract.
STARTER_CLAIM_IDS = ("sample_response_min", "sample_response_max")
#: The abstract inside a Writer workspace.
ABSTRACT_RELPATH = "01_manuscript/contents/abstract.tex"
#: The abstract whose numbers are \vclaim calls bound to the recorded run.
BOUND_ABSTRACT = PAYLOAD / "writer" / ABSTRACT_RELPATH
#: The same abstract with the numbers as text (no claim store needed).
PLAIN_ABSTRACT = PAYLOAD / "writer_plain" / ABSTRACT_RELPATH
#: Text of the untouched scitex-writer abstract stub.
_WRITER_PLACEHOLDER = "Replace this text"

#: Default limit for one starter run (seconds).
DEFAULT_TIMEOUT = 300
#: How much of a run's output a :class:`StarterRun` keeps (characters).
OUTPUT_TAIL = 4_000


@dataclass(frozen=True)
class StarterRun:
    """What happened when the starter pipeline ran.

    Attributes
    ----------
    ok : bool
        The script exited 0.
    returncode : int or None
        Exit status; ``None`` when it did not finish (timeout, not started).
    output : str
        The last part of the run's combined stdout/stderr.
    reason : str or None
        Why it did not succeed, in one line.
    """

    ok: bool
    returncode: int | None
    output: str = ""
    reason: str | None = None

    def __bool__(self) -> bool:
        return self.ok


def _project_relpath(item: Path, source: Path) -> Path:
    """Where a payload file lands: ``<name>.tmpl`` is written as ``<name>``.

    Project scripts are stored as ``.py.tmpl``: they are files for the new
    project, not code of this package, so the package's own import and
    dependency checks do not treat their imports as package imports.
    """
    relative = item.relative_to(source)
    if relative.suffix == TEMPLATE_SUFFIX:
        relative = relative.with_suffix("")
    return relative


def _copy_missing(source: Path, destination: Path) -> list[Path]:
    written = []
    for item in sorted(source.rglob("*")):
        if item.is_dir() or "__pycache__" in item.parts:
            continue
        target = destination / _project_relpath(item, source)
        if target.exists() or target.is_symlink():
            continue  # a re-run only fills gaps; a user's file is never replaced
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        written.append(target)
    return written


def _is_replaceable(abstract: Path) -> bool:
    """The abstract is absent, the writer stub, or one of the starter's own."""
    if not abstract.is_file():
        return True
    text = abstract.read_bytes()
    if text in (BOUND_ABSTRACT.read_bytes(), PLAIN_ABSTRACT.read_bytes()):
        return True
    return _WRITER_PLACEHOLDER in text.decode("utf-8", errors="replace")


def _write_abstract(writer_dir: Path, source: Path) -> bool:
    abstract = writer_dir / ABSTRACT_RELPATH
    if not _is_replaceable(abstract):
        return False
    abstract.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, abstract)
    return True


def add_starter_pipeline(project_dir, writer_dir=None) -> list[Path]:
    """Write the starter data, config and script into ``project_dir``.

    Existing files are never replaced. With ``writer_dir`` (the project's
    Writer workspace), the plain-number abstract replaces an untouched
    writer stub; an abstract the author wrote is left alone.

    Returns
    -------
    list of Path
        The project files written.
    """
    project = Path(project_dir)
    written = _copy_missing(PROJECT_PAYLOAD, project)
    if writer_dir is not None:
        _write_abstract(Path(writer_dir), PLAIN_ABSTRACT)
    return written


def _as_text(stream) -> str:
    """A captured stream as text.

    ``TimeoutExpired`` carries the partial output as bytes even when the run
    asked for text, so bytes are decoded here (undecodable bytes replaced).
    """
    if stream is None:
        return ""
    if isinstance(stream, bytes):
        return stream.decode("utf-8", errors="replace")
    return stream


def run_starter_pipeline(
    project_dir,
    *,
    env: Mapping[str, str] | None = None,
    python: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    record: bool = True,
) -> StarterRun:
    """Run ``scripts/analyze_sample.py`` from the project root.

    This is the same command a researcher types; scitex-session and
    scitex-clew record it in whichever store ``env`` names
    (``SCITEX_STORE_DSN``, ``SCITEX_CLEW_PROJECT``), else the caller's
    environment.

    ``record=False`` is for a host with no claim store: the script runs with
    ``--no-claims`` and ``SCITEX_CLEW_CAPTURE=0``, so it makes the figure and
    the summary, registers nothing and never opens a store.

    Parameters
    ----------
    project_dir
        The project root (holds ``scripts/`` and ``config/``).
    env
        The full environment of the run. Default: this process's.
    python
        Interpreter to run the script with. Default: this one.
    timeout
        Seconds before the run is stopped and reported as failed. A run
        that times out keeps the tail of what it printed so far, so its
        output shows where it was stuck.
    record
        Record the run and register the claims (default), or neither.
    """
    project = Path(project_dir)
    script = project / STARTER_SCRIPT
    if not script.is_file():
        return StarterRun(False, None, reason=f"{STARTER_SCRIPT} not found")
    command = [python or sys.executable, STARTER_SCRIPT]
    run_env = dict(os.environ if env is None else env)
    # Unbuffered, so a run that is stopped has already handed over what it
    # printed; a buffered child loses its last lines when it is killed.
    run_env.setdefault("PYTHONUNBUFFERED", "1")
    if not record:
        command.append(NO_CLAIMS_FLAG)
        run_env["SCITEX_CLEW_CAPTURE"] = "0"
    try:
        done = subprocess.run(
            command,
            cwd=project,
            env=run_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        partial = _as_text(exc.stdout) + _as_text(exc.stderr)
        return StarterRun(
            False, None, partial[-OUTPUT_TAIL:], f"timed out after {timeout:g} s"
        )
    output = _as_text(done.stdout) + _as_text(done.stderr)
    if done.returncode != 0:
        return StarterRun(
            False, done.returncode, output[-OUTPUT_TAIL:], f"exited {done.returncode}"
        )
    return StarterRun(True, 0, output[-OUTPUT_TAIL:])


def record_starter_run(
    project_dir,
    writer_dir,
    *,
    env: Mapping[str, str] | None = None,
    python: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> StarterRun:
    """Run the starter pipeline and bind the abstract's numbers to the run.

    The abstract whose numbers are ``\\vclaim`` calls is installed first, so
    the claims register at their call sites; if the run fails, the
    plain-number abstract is put back, so the manuscript never shows an
    unbound claim. An abstract the author wrote is never touched.
    """
    writer = Path(writer_dir)
    bound = _write_abstract(writer, BOUND_ABSTRACT)
    outcome = run_starter_pipeline(project_dir, env=env, python=python, timeout=timeout)
    if bound and not outcome:
        _write_abstract(writer, PLAIN_ABSTRACT)
    return outcome


# EOF
