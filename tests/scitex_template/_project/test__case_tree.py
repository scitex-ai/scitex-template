"""Exercise the folder checker with generated files."""

import subprocess
import zipfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from scitex_template._project._case_tree import check_case_tree
from scitex_template.cli import main


def _put(root: Path, name: str, text: str | None = None) -> Path:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(name if text is None else text, encoding="utf-8")
    return path


@pytest.fixture
def internal(tmp_path):
    for name in ("README.md", "AGENTS.md", "docs/01_specification/example.txt"):
        _put(tmp_path, name)
    return tmp_path


@pytest.fixture
def distribution(tmp_path):
    for name in ("README.md", "dist/example.txt", "docs/04_delivery/guide.txt"):
        _put(tmp_path, name)
    return tmp_path


def test_valid_internal_layout(internal):
    # Arrange
    _put(internal, "docs/99_meetings/2030-01-02/notes.txt")
    _put(internal, "docs/old/example_v2.txt")
    _put(internal, "docs/90_development/example_v2.txt")
    # Act
    findings = list(check_case_tree(internal))
    # Assert
    assert findings == []


def test_internal_layout_reports_documentation_findings(internal):
    # Arrange
    (internal / "AGENTS.md").unlink()
    _put(internal, "CLAUDE.md")
    _put(internal, "docs/misc/example_v2.txt")
    _put(internal, "docs/99_meetings/planning/notes.txt")
    _put(internal, "docs/01_specification/例/example_v2.txt", "duplicate")
    _put(internal, "docs/04_delivery/例/example.txt", "duplicate")
    # Act
    findings = list(check_case_tree(internal))
    # Assert
    assert findings == [
        "Missing regular file: AGENTS.md",
        "Use AGENTS.md as the only agent guide: CLAUDE.md",
        "Unexpected documentation entry: docs/misc",
        "Use YYYY-MM-DD for meeting directories: docs/99_meetings/planning",
        "Use ASCII for directory names: docs/01_specification/例",
        "Keep version numbers in Git: docs/01_specification/例/example_v2.txt",
        "Duplicate file contents: docs/01_specification/例/example_v2.txt = docs/04_delivery/例/example.txt",
    ]


_MEETING = "docs/99_meetings/2030-01-02/notes.txt"
_PRIVATE = "GITIGNORED/example.txt"


@pytest.mark.parametrize("staged", [(), (_MEETING, _PRIVATE)])
def test_internal_check_reports_git_index_entries(internal, staged):
    # Arrange
    _put(internal, _MEETING)
    _put(internal, _PRIVATE)
    git = ["git", "-C", str(internal)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "README.md", *staged], check=True)
    expected = [f"Git tracks internal files: {path}" for path in staged]
    # Act
    findings = list(check_case_tree(internal))
    # Assert
    assert findings == expected


def test_distribution_allows_payload_and_dated_meeting_notes(distribution):
    # Arrange
    _put(distribution, "dist/AGENTS.md")
    _put(distribution, "docs/99_meetings/2030-01-02/notes.txt")
    # Act
    findings = list(check_case_tree(distribution, distribution=True))
    # Assert
    assert findings == []


def test_distribution_flags_internal_entries_even_below_nested_dist(distribution):
    # Arrange
    _put(distribution, ".git/config")
    _put(distribution, "docs/04_delivery/dist/AGENTS.md")
    _put(distribution, "docs/02_proposal/guide.txt")
    _put(distribution, "scripts/example.py")
    # Act
    findings = list(check_case_tree(distribution, distribution=True))
    # Assert
    assert findings == [
        "Unexpected distribution entry: scripts",
        "Internal-only distribution entries: .git, docs/04_delivery/dist/AGENTS.md",
        "Unexpected documentation entry: docs/02_proposal",
    ]


def test_distribution_requires_nonempty_directories(distribution):
    # Arrange
    (distribution / "dist/example.txt").unlink()
    (distribution / "docs/04_delivery/guide.txt").unlink()
    # Act
    findings = list(check_case_tree(distribution, distribution=True))
    # Assert
    assert findings == [
        "Missing or empty directory: dist",
        "Missing or empty directory: docs/04_delivery",
    ]


def test_distribution_rejects_linked_docs(distribution):
    # Arrange
    docs = distribution / "docs"
    docs.rename(distribution / "other")
    docs.symlink_to("other", target_is_directory=True)
    # Act
    findings = list(check_case_tree(distribution, distribution=True))
    # Assert
    assert findings == [
        "Missing or empty directory: docs/04_delivery",
        "Unexpected distribution entry: other",
        "Symbolic links in distribution metadata: docs",
    ]


@pytest.mark.parametrize(
    ("member", "reported"),
    [
        ("guide.txt", True),
        ("bundle/guide.txt", True),
        ("other.txt", False),
        ("../README.md", False),
        ("bundle.zip", False),
    ],
)
def test_zip_beside_unpacked_contents(distribution, member, reported):
    # Arrange
    with zipfile.ZipFile(distribution / "docs/04_delivery/bundle.zip", "w") as archive:
        archive.writestr(member, "sample")
    # Act
    findings = list(check_case_tree(distribution, distribution=True))
    # Assert
    assert bool(findings) is reported


def test_broken_zip_empty_files_and_link_cycles(internal):
    # Arrange
    _put(internal, "docs/04_delivery/bundle.zip", "invalid archive")
    _put(internal, "docs/04_delivery/first.txt", "")
    _put(internal, "docs/04_delivery/second.txt", "")
    (internal / "docs/04_delivery/loop").symlink_to("..", target_is_directory=True)
    # Act
    findings = list(check_case_tree(internal))
    # Assert
    assert findings == []


def test_summary_limits_paths(internal):
    # Arrange
    for index in range(7):
        _put(internal, f"docs/note{index}.txt")
    # Act
    findings = list(check_case_tree(internal))
    # Assert
    assert findings == [
        (
            "Unexpected documentation entry: docs/note0.txt, docs/note1.txt, "
            "docs/note2.txt, docs/note3.txt, docs/note4.txt (+2 more)"
        )
    ]


@pytest.mark.parametrize(
    ("flags", "extra_paths", "exit_code", "messages"),
    [
        (["--distribution"], (), 0, ("{root}: OK",)),
        (["--distribution"], ("missing",), 1, ("{root}: OK", "missing: 1 finding")),
        ([], (), 1, ("Missing regular file: AGENTS.md",)),
    ],
)
def test_command_reports_findings_and_exit_status(
    distribution, flags, extra_paths, exit_code, messages
):
    # Arrange
    command = ["check-case-tree", *flags, str(distribution)]
    command.extend(str(distribution / name) for name in extra_paths)
    expected = tuple(message.format(root=distribution.name) for message in messages)
    # Act
    result = CliRunner().invoke(main, command)
    # Assert
    assert (
        result.exit_code,
        tuple(msg for msg in expected if msg in result.output),
    ) == (
        exit_code,
        expected,
    )
