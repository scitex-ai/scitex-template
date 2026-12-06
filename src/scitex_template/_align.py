"""Align an existing project with a template: add only what is missing.

``clone_template_from_cache`` refuses a non-empty target, which left an
existing repository no way to pick up a template's files. This walks the
template and copies a file or symlink only where the target has nothing at
that path. It never overwrites, never deletes, and never writes through a
symlink in the target (a symlinked directory is reported as a conflict, not
followed), so the worst case is "nothing added".
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from ._cache import _write_manifest, resolve_template_source

MANIFEST_RELPATH = ".scitex/template/MANIFEST.yaml"


@dataclass
class AlignResult:
    """What an alignment added, kept, and refused (paths relative to target)."""

    target: Path
    added: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    dry_run: bool = False


def _plan(source: Path, target: Path, result: AlignResult) -> list[tuple[Path, Path]]:
    """Fill ``result`` and return the (src, dst) pairs to copy."""
    copies: list[tuple[Path, Path]] = []
    for dirpath, dirnames, filenames in os.walk(source, followlinks=False):
        here = Path(dirpath)
        rel_dir = here.relative_to(source)
        leaves = list(filenames)
        for name in sorted(dirnames):
            if (here / name).is_symlink():
                leaves.append(name)  # copy the link itself, do not descend
        descend = []
        for name in sorted(dirnames):
            if (here / name).is_symlink():
                continue
            rel = (rel_dir / name).as_posix()
            dst = target / rel
            if dst.is_symlink() or (dst.exists() and not dst.is_dir()):
                result.conflicts.append(rel)  # never write through / over it
            else:
                descend.append(name)
        dirnames[:] = descend
        for name in sorted(leaves):
            rel = (rel_dir / name).as_posix()
            dst = target / rel
            if dst.exists() or dst.is_symlink():
                result.kept.append(rel)
            else:
                result.added.append(rel)
                copies.append((here / name, dst))
    return copies


def align_template_from_cache(
    template_id: str,
    target: str | Path,
    branch: str = "main",
    force_refresh: bool = False,
    offline: bool = False,
    dry_run: bool = False,
) -> AlignResult:
    """Add to ``target`` every file of ``template_id`` it does not have yet.

    Existing files, links and directories are left exactly as they are;
    a path where the target has a symlink or a file in place of a template
    directory is reported in ``conflicts`` and skipped. The provenance
    manifest (``.scitex/template/MANIFEST.yaml``) is added only if missing.
    ``dry_run=True`` reports the same plan and writes nothing.

    Raises:
        CacheRefreshError: if the cache cannot be refreshed (not offline).
        KeyError: if ``template_id`` is not in the registry.
        NotADirectoryError: if ``target`` exists and is not a directory.
    """
    entry, source, cache_root = resolve_template_source(
        template_id, branch=branch, force_refresh=force_refresh, offline=offline
    )
    target_path = Path(target)
    if target_path.exists() and not target_path.is_dir():
        raise NotADirectoryError(f"target {target_path} is not a directory")

    result = AlignResult(target=target_path, dry_run=dry_run)
    copies = _plan(source, target_path, result)
    manifest = target_path / MANIFEST_RELPATH
    linked = [p for p in (manifest.parent.parent, manifest.parent) if p.is_symlink()]
    add_manifest = not (manifest.exists() or manifest.is_symlink() or linked)
    if linked:
        result.conflicts.append(MANIFEST_RELPATH)
    elif add_manifest:
        result.added.append(MANIFEST_RELPATH)
    if dry_run:
        return result

    for src, dst in copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        # follow_symlinks=False recreates a symlink as a symlink.
        shutil.copy2(src, dst, follow_symlinks=False)
    if add_manifest:
        _write_manifest(target_path, entry, branch=branch, cache_root=cache_root)
    return result
