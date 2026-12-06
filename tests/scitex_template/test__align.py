"""Tests for aligning an existing project with a template (never overwrite).

``clone`` refuses a non-empty target, so an existing repository had no way
to pick up a template's files. ``align_template_from_cache`` (CLI:
``clone --into-existing``) adds only what is missing and reports everything
else; it never overwrites a file and never writes through a symlink.

PA-306 no-mocks: module attributes are swapped by hand and restored, as in
test__cache.py.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from scitex_template import _cache, align_template_from_cache, registry
from scitex_template.cli import main

_MISSING = object()


def _swap_attr(module: Any, name: str, value: Any):
    saved = getattr(module, name, _MISSING)
    setattr(module, name, value)

    def _restore():
        if saved is _MISSING:
            delattr(module, name)
        else:
            setattr(module, name, saved)

    return _restore


@pytest.fixture
def fake_cache(tmp_path):
    cache = tmp_path / "cache"
    alpha = cache / "templates" / "alpha"
    (alpha / "sub").mkdir(parents=True)
    (alpha / "file.txt").write_text("template")
    (alpha / "new.txt").write_text("new")
    (alpha / "sub" / "deep.txt").write_text("deep")
    (alpha / "link").symlink_to("file.txt")
    (cache / "templates" / "REGISTRY.yaml").write_text(
        "templates:\n"
        "  - id: alpha\n"
        "    description: test\n"
        '    version: "0.0.1"\n'
        "    path: templates/alpha\n"
    )
    restores = [
        _swap_attr(_cache, "CACHE_ROOT", cache),
        _swap_attr(_cache, "ensure_cache", lambda **kw: cache),
        _swap_attr(registry, "_editable_checkout_root", lambda: None),
        _swap_attr(registry, "CACHE_ROOT", cache),
    ]
    try:
        yield cache
    finally:
        for restore in reversed(restores):
            restore()


@pytest.fixture
def existing(tmp_path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    (project / "file.txt").write_text("mine")
    return project


class TestAlignAddsOnlyWhatIsMissing:
    def test_existing_file_is_never_overwritten(self, fake_cache, existing):
        # Arrange
        # (project/file.txt already holds the user's content)
        # Act
        align_template_from_cache("alpha", existing)
        # Assert
        assert (existing / "file.txt").read_text() == "mine"

    def test_missing_file_is_added(self, fake_cache, existing):
        # Arrange
        # Act
        align_template_from_cache("alpha", existing)
        # Assert
        assert (existing / "sub" / "deep.txt").read_text() == "deep"

    def test_missing_symlink_is_recreated_as_a_symlink(self, fake_cache, existing):
        # Arrange
        # Act
        align_template_from_cache("alpha", existing)
        # Assert
        assert (existing / "link").is_symlink()

    def test_report_lists_added_and_kept_paths(self, fake_cache, existing):
        # Arrange
        # Act
        result = align_template_from_cache("alpha", existing)
        # Assert
        assert ("file.txt" in result.kept, "new.txt" in result.added) == (True, True)

    def test_manifest_is_added_when_missing(self, fake_cache, existing):
        # Arrange
        # Act
        align_template_from_cache("alpha", existing)
        # Assert
        assert (existing / ".scitex" / "template" / "MANIFEST.yaml").is_file()

    def test_dry_run_writes_nothing(self, fake_cache, existing):
        # Arrange
        before = sorted(p.name for p in existing.rglob("*"))
        # Act
        result = align_template_from_cache("alpha", existing, dry_run=True)
        # Assert
        assert (sorted(p.name for p in existing.rglob("*")), bool(result.added)) == (
            before,
            True,
        )


class TestAlignNeverWritesThroughSymlinksOrOverTypes:
    def test_symlinked_directory_in_target_is_not_written_through(
        self, fake_cache, existing, tmp_path
    ):
        # Arrange
        outside = tmp_path / "outside"
        outside.mkdir()
        (existing / "sub").symlink_to(outside)
        # Act
        result = align_template_from_cache("alpha", existing)
        # Assert
        assert (list(outside.iterdir()), "sub" in result.conflicts) == ([], True)

    def test_file_where_template_has_a_directory_is_left_alone(
        self, fake_cache, existing
    ):
        # Arrange
        (existing / "sub").write_text("a file, not a dir")
        # Act
        result = align_template_from_cache("alpha", existing)
        # Assert
        assert ((existing / "sub").read_text(), "sub" in result.conflicts) == (
            "a file, not a dir",
            True,
        )


class TestCloneCli:
    def test_plain_clone_into_non_empty_target_points_to_into_existing(
        self, fake_cache, existing
    ):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(main, ["clone", "alpha", str(existing)])
        # Assert
        assert (result.exit_code, "--into-existing" in result.output) == (2, True)

    def test_into_existing_adds_missing_and_keeps_existing(self, fake_cache, existing):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(
            main, ["clone", "alpha", str(existing), "--into-existing"]
        )
        # Assert
        assert (
            result.exit_code,
            (existing / "file.txt").read_text(),
            (existing / "new.txt").is_file(),
        ) == (0, "mine", True)

    def test_into_existing_dry_run_lists_the_plan_and_writes_nothing(
        self, fake_cache, existing
    ):
        # Arrange
        runner = CliRunner()
        # Act
        result = runner.invoke(
            main, ["clone", "alpha", str(existing), "--into-existing", "--dry-run"]
        )
        # Assert
        assert (
            result.exit_code,
            "new.txt" in result.output,
            (existing / "new.txt").exists(),
        ) == (0, True, False)
