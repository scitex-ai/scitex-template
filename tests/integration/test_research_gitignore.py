"""The research .gitignore keeps what a paper project must track.

The research template's .gitignore was a concatenation of personal global
ignore files. ``*old*`` ignored every path containing "old" (``threshold.py``,
``scaffold/``, ``bold.csv``); ``**/*.png|pdf|csv|txt`` and ``data/*`` ignored
the summaries, figures and tables a manuscript is built from. A project
derived from the template silently lost those files from version control.

The narrowed rules ignore only what is local or regenerable and large: the
``.old/`` trash bin, scitex session run records (``*_out/RUNNING/``,
``*_out/FINISHED*/``), downloaded raw data, large binary formats, secrets,
virtual environments and caches. Git is asked in an isolated repository
that holds only the template's .gitignore, so its verdict is the one a
cloned project sees.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

RESEARCH = Path(__file__).resolve().parents[2] / "templates" / "research"


@pytest.fixture(scope="module")
def research_repo(tmp_path_factory) -> Path:
    repo = tmp_path_factory.mktemp("research-repo")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    shutil.copy2(RESEARCH / ".gitignore", repo / ".gitignore")
    return repo


def _ignored(repo: Path, relpath: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(repo), "check-ignore", "--no-index", "-q", relpath],
        check=False,
        capture_output=True,
    )
    return result.returncode == 0


@pytest.mark.parametrize(
    "relpath",
    [
        "scripts/analysis/threshold.py",
        "scripts/scaffold/README.md",
        "config/holdout.yaml",
        "scripts/mnist/02_train_classifiers_out/metrics.yaml",
        "scripts/mnist/03_compare_classifiers_out/mcnemar.csv",
        "scripts/mnist/04_plot_figure_out/01_mnist_overview.png",
        "scripts/mnist/04_plot_figure_out/01_mnist_overview.pdf",
        "data/results/metrics.csv",
        "data/figures/01_mnist_overview.png",
        "docs/02_results/summary.txt",
        "requirements.txt",
        "scripts/lib/helpers.py",
    ],
)
def test_project_outputs_and_sources_are_tracked(research_repo, relpath):
    # Arrange
    # (the research template's own .gitignore, alone)
    # Act
    ignored = _ignored(research_repo, relpath)
    # Assert
    assert not ignored


@pytest.mark.parametrize(
    "relpath",
    [
        ".old/previous_try.py",
        "scripts/.old/previous_try.py",
        "scripts/mnist/02_train_classifiers_out/RUNNING/2026Y-01-01-abc/log.txt",
        "scripts/mnist/02_train_classifiers_out/FINISHED_SUCCESS/x/log.txt",
        "scripts/mnist/02_train_classifiers_out/FINISHED_ERROR/x/log.txt",
        "data/mnist/train_images.npy",
        "data/raw/mnist/mnist.npz",
        "data/live_paper/site/index.html",
        "scripts/mnist/02_train_classifiers_out/model.pth",
        "container/research.sif",
        ".env",
        "config/api_secret.yaml",
        ".venv/bin/python",
        "scripts/__pycache__/x.cpython-312.pyc",
        ".pytest_cache/v/cache/nodeids",
        ".scitex/session/state.json",
        ".scitex/clew/runtime/clew.db",
        ".scitex/template/runtime/cache/templates/REGISTRY.yaml",
        "GITIGNORED/notes.md",
    ],
)
def test_local_state_and_large_raw_data_are_ignored(research_repo, relpath):
    # Arrange
    # (local, secret, or regenerable-and-large paths)
    # Act
    ignored = _ignored(research_repo, relpath)
    # Assert
    assert ignored


# EOF
