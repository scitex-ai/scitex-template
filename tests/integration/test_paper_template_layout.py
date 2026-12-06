"""The paper template produces the layout scitex-writer creates.

A current paper project keeps its manuscript in the writer workspace
``<project>/.scitex/writer`` with ``paper`` as an alias of it (what
``scitex-writer create-project`` makes and ``scitex-writer
check-paper-symlink`` checks). The template used to ship the pre-writer
scaffold (``manuscript/``, ``revision/``, ``supplementary/`` with their own
compile scripts): its README named files that do not exist, it shipped
ChatGPT/``OPENAI_API_KEY`` scripts and a stray editor temp file, and nothing
in it matched the research template's writer layout. These tests pin the
replacement: the template ships no workspace of its own and defers to
scitex-writer for it, so the workspace is always the one the installed
scitex-writer pins.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PAPER = Path(__file__).resolve().parents[2] / "templates" / "paper"


def _template_files() -> list[Path]:
    return sorted(p for p in PAPER.rglob("*") if p.is_file() or p.is_symlink())


def test_paper_is_an_alias_of_the_writer_workspace():
    # Arrange
    alias = PAPER / "paper"
    # Act
    target = os.readlink(alias)
    # Assert
    assert target == ".scitex/writer"


def test_the_template_ships_no_writer_workspace():
    # Arrange
    # (create-project leaves an existing, non-empty workspace alone, so a
    # shipped workspace would stop the real one from ever being created)
    workspace = PAPER / ".scitex" / "writer"
    # Act
    shipped = workspace.exists() or workspace.is_symlink()
    # Assert
    assert not shipped


@pytest.mark.parametrize(
    "legacy", ["manuscript", "revision", "supplementary", "scripts", "compile"]
)
def test_the_pre_writer_scaffold_is_gone(legacy):
    # Arrange
    path = PAPER / legacy
    # Act
    present = path.exists() or path.is_symlink()
    # Assert
    assert not present


def test_no_file_mentions_openai_or_chatgpt():
    # Arrange
    pattern = re.compile(r"openai|chatgpt|_by_GPT", re.IGNORECASE)
    # Act
    hits = [
        str(p.relative_to(PAPER))
        for p in _template_files()
        if not p.is_symlink()
        and (pattern.search(p.name) or pattern.search(p.read_text(errors="ignore")))
    ]
    # Assert
    assert hits == []


def test_no_editor_temp_files_are_shipped():
    # Arrange
    temp = re.compile(r"\.[A-Za-z0-9]{6}$|~$|\.swp$|^#.*#$")
    # Act
    hits = [str(p.relative_to(PAPER)) for p in _template_files() if temp.search(p.name)]
    # Assert
    assert hits == []


def test_paper_init_defers_to_scitex_writer_create_project():
    # Arrange
    makefile = (PAPER / "Makefile").read_text()
    # Act
    recipe = re.search(
        r"^paper-init:.*?(?=^\S)", makefile, re.DOTALL | re.MULTILINE
    ).group(0)
    # Assert
    assert "create-project ." in recipe


def test_paper_init_reincludes_media_the_writer_gitignore_drops(tmp_path):
    # Arrange
    # (scitex-writer's workspace .gitignore ignores **/*.png and **/*.csv,
    # and a parent .gitignore cannot re-include them; run the real target on a
    # stand-in workspace, twice, to also check it is idempotent)
    shutil.copy2(PAPER / "Makefile", tmp_path / "Makefile")
    ws = tmp_path / ".scitex" / "writer"
    ws.mkdir(parents=True)
    (ws / ".gitignore").write_text("**/*.png\n**/*.csv\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for _ in range(2):
        subprocess.run(
            ["make", "-s", "-C", str(tmp_path), "track-media"],
            check=True,
            capture_output=True,
        )
    fig = ".scitex/writer/01_manuscript/contents/figures/caption_and_media/01_fig.png"
    tab = ".scitex/writer/01_manuscript/contents/tables/caption_and_media/01_tab.csv"
    # Act
    verdict = (
        _ignored(tmp_path, fig),
        _ignored(tmp_path, tab),
        (ws / ".gitignore").read_text().count("track figure and table media"),
    )
    # Assert
    assert verdict == (False, False, 1)


def test_readme_names_only_paths_the_template_or_paper_init_provides():
    # Arrange
    readme = (PAPER / "README.md").read_text()
    provided_by_writer = {".scitex/writer", "paper"}
    named = set(re.findall(r"`\./([^`\s]+)`", readme))
    # Act
    missing = sorted(
        n
        for n in named
        if n.split("/")[0] not in provided_by_writer
        and not (PAPER / n).exists()
        and not n.startswith(".scitex/writer")
    )
    # Assert
    assert missing == []


def _ignored(repo: Path, relpath: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(repo), "check-ignore", "--no-index", "-q", relpath],
        check=False,
        capture_output=True,
    )
    return result.returncode == 0


@pytest.fixture(scope="module")
def paper_repo(tmp_path_factory) -> Path:
    """A git repo holding only the paper template's .gitignore, so git's
    verdict is the one a cloned project sees."""
    repo = tmp_path_factory.mktemp("paper-repo")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    shutil.copy2(PAPER / ".gitignore", repo / ".gitignore")
    return repo


@pytest.mark.parametrize(
    "relpath",
    [
        ".scitex/writer/00_shared/title.tex",
        ".scitex/writer/00_shared/bib_files/references.bib",
        ".scitex/writer/01_manuscript/contents/results.tex",
        ".scitex/writer/01_manuscript/contents/figures/caption_and_media/01_fig.png",
        ".scitex/writer/01_manuscript/contents/tables/caption_and_media/01_tab.csv",
        ".scitex/writer/01_manuscript/contents/wordcounts/results_count.txt",
        ".scitex/writer/scripts/shell/compile_manuscript.sh",
        "scripts/threshold.py",
    ],
)
def test_manuscript_sources_are_tracked(paper_repo, relpath):
    # Arrange
    # (the paper template's own .gitignore, alone)
    # Act
    ignored = _ignored(paper_repo, relpath)
    # Assert
    assert not ignored


@pytest.mark.parametrize(
    "relpath",
    [
        ".scitex/writer/01_manuscript/manuscript.tex",
        ".scitex/writer/01_manuscript/manuscript_diff.tex",
        ".scitex/writer/01_manuscript/manuscript.aux",
        ".scitex/writer/01_manuscript/contents/figures/compiled/01_fig.tex",
        ".scitex/writer/01_manuscript/archive/manuscript_v001.pdf",
        ".scitex/writer/02_supplementary/supplementary.tex",
        ".scitex/writer/src/scitex_writer/__init__.py",
        ".scitex/writer/pyproject.toml",
        ".scitex/writer/.github/workflows/ci.yml",
        ".scitex/template/runtime/cache/templates/REGISTRY.yaml",
        ".env",
        ".venv/bin/python",
    ],
)
def test_build_outputs_and_secrets_are_ignored(paper_repo, relpath):
    # Arrange
    # (paths the writer compile generates, plus local secrets/venv)
    # Act
    ignored = _ignored(paper_repo, relpath)
    # Assert
    assert ignored


# EOF
