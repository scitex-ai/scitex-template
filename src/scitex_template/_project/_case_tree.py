"""Read-only checks for internal project and distribution folder layouts."""

from __future__ import annotations

import hashlib
import re
import subprocess
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath, PureWindowsPath

_DELIVERY = "04_delivery"
_MEETINGS = "99_meetings"
_INTERNAL_DOCS = (
    "01_specification",
    "02_proposal",
    "03_contract",
    _DELIVERY,
    "90_development",
    _MEETINGS,
    "old",
)
_DISTRIBUTION_DOCS = (_DELIVERY, _MEETINGS)
_INTERNAL_ONLY = {
    ".agents",
    ".claude",
    ".env",
    ".git",
    ".scitex",
    "90_development",
    "AGENTS.md",
    "CLAUDE.md",
    "GITIGNORED",
}
_VERSION = re.compile(r"(?:^|[_\-. ])[vV]\d+(?=$|[_\-. ])")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_DETAIL_LIMIT = 5


def _is_dir(path: Path) -> bool:
    return not path.is_symlink() and path.is_dir()


def _is_file(path: Path) -> bool:
    return not path.is_symlink() and path.is_file()


def _walk(folder: Path, skip: frozenset[str] = frozenset()) -> Iterator[Path]:
    for item in sorted(folder.iterdir()):
        if item.name not in skip:
            yield item
            if _is_dir(item):
                yield from _walk(item, skip)


def _report(message: str, paths: Iterable[Path | str]) -> Iterator[str]:
    items = list(paths)
    if items:
        details = ", ".join(map(str, items[:_DETAIL_LIMIT]))
        remaining = len(items) - _DETAIL_LIMIT
        suffix = f" (+{remaining} more)" if remaining > 0 else ""
        yield f"{message}: {details}{suffix}"


def _duplicates(files: Iterable[Path]) -> Iterator[list[Path]]:
    by_size: dict[int, list[Path]] = defaultdict(list)
    for path in files:
        by_size[path.stat().st_size].append(path)
    for size, paths in by_size.items():
        if not size or len(paths) < 2:
            continue
        by_digest: dict[bytes, list[Path]] = defaultdict(list)
        for path in paths:
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(64 * 1_024), b""):
                    digest.update(chunk)
            by_digest[digest.digest()].append(path)
        yield from (group for group in by_digest.values() if len(group) > 1)


def _zip_beside_contents(archive: Path, files: set[Path]) -> bool:
    try:
        with zipfile.ZipFile(archive) as package:
            names = [item.filename for item in package.infolist() if not item.is_dir()]
    except zipfile.BadZipFile:
        return False
    if not names:
        return False
    members = [PurePosixPath(name) for name in names]
    if any(
        not member.parts
        or member.is_absolute()
        or ".." in member.parts
        or "\\" in name
        or PureWindowsPath(name).drive
        for name, member in zip(names, members)
    ):
        return False

    def alongside(parts: Iterable[tuple[str, ...]]) -> bool:
        candidates = (archive.parent.joinpath(*part) for part in parts)
        return all(path in files and path != archive for path in candidates)

    if alongside(member.parts for member in members):
        return True
    # Unpacking may remove the single directory wrapping all archive members.
    return (
        all(len(member.parts) > 1 for member in members)
        and len({member.parts[0] for member in members}) == 1
        and alongside(member.parts[1:] for member in members)
    )


def _tracked(root: Path, *places: str) -> list[str]:
    if not (root / ".git").exists():
        return []
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--", *places],
            check=True,
            capture_output=True,
            text=True,
            errors="surrogateescape",
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise OSError("could not check the Git index") from exc
    return result.stdout.rstrip("\0").split("\0") if result.stdout else []


def check_case_tree(root: Path, distribution: bool = False) -> Iterator[str]:
    """Yield findings for one project root using the selected layout."""
    if not _is_dir(root):
        yield "Folder is missing or is a symbolic link"
        return

    docs = root / "docs"
    delivery = docs / _DELIVERY
    known = _DISTRIBUTION_DOCS if distribution else _INTERNAL_DOCS
    required_files = ("README.md",) if distribution else ("README.md", "AGENTS.md")
    for name in required_files:
        if not _is_file(root / name):
            yield f"Missing regular file: {name}"

    if distribution:
        for folder in (root / "dist", delivery):
            if (folder == delivery and not _is_dir(docs)) or not (
                _is_dir(folder) and any(folder.iterdir())
            ):
                yield f"Missing or empty directory: {folder.relative_to(root)}"
        children = sorted(root.iterdir())
        yield from _report(
            "Unexpected distribution entry",
            (
                item.name
                for item in children
                if item.name not in {"README.md", "dist", "docs"} | _INTERNAL_ONLY
            ),
        )
        visible = []
        for item in children:
            visible.append(item)
            if (
                item.name != "dist"
                and item.name not in _INTERNAL_ONLY
                and _is_dir(item)
            ):
                visible.extend(_walk(item))
        yield from _report(
            "Internal-only distribution entries",
            (item.relative_to(root) for item in visible if item.name in _INTERNAL_ONLY),
        )
        yield from _report(
            "Symbolic links in distribution metadata",
            (item.relative_to(root) for item in visible if item.is_symlink()),
        )
    else:
        if not _is_dir(docs) or not any(docs.iterdir()):
            yield "Missing or empty directory: docs"
        if _is_file(root / "CLAUDE.md"):
            yield "Use AGENTS.md as the only agent guide: CLAUDE.md"
        meetings_path = f"docs/{_MEETINGS}"
        tracked = _tracked(root, meetings_path, "GITIGNORED")
        for place in (meetings_path, "GITIGNORED"):
            yield from _report(
                "Git tracks internal files",
                (
                    name
                    for name in tracked
                    if name.startswith(place + "/") or name == place
                ),
            )

    if not _is_dir(docs):
        return
    yield from _report(
        "Unexpected documentation entry",
        (
            item.relative_to(root)
            for item in sorted(docs.iterdir())
            if item.name not in {"README.md", ".gitignore", *known} | _INTERNAL_ONLY
        ),
    )
    yield from _report(
        "Expected documentation directory",
        (
            f"docs/{name}"
            for name in known
            if (docs / name).exists() and not _is_dir(docs / name)
        ),
    )
    meetings = docs / _MEETINGS
    if _is_dir(meetings):
        yield from _report(
            "Use YYYY-MM-DD for meeting directories",
            (
                item.relative_to(root)
                for item in sorted(meetings.iterdir())
                if _is_dir(item) and not _DATE.fullmatch(item.name)
            ),
        )

    entries = [
        item
        for name in known
        if name not in {"old", "90_development"} and _is_dir(docs / name)
        for item in _walk(docs / name, frozenset({"old", "GITIGNORED"}))
        if not item.is_symlink()
    ]
    files = [item for item in entries if item.is_file()]
    file_set = set(files)
    yield from _report(
        "Use ASCII for directory names",
        (
            item.relative_to(root)
            for item in entries
            if item.is_dir()
            and not item.name.isascii()
            and delivery not in item.parents
        ),
    )
    yield from _report(
        "Keep version numbers in Git",
        (
            item.relative_to(root)
            for item in entries
            if _VERSION.search(item.name if item.is_dir() else item.stem)
        ),
    )
    yield from _report(
        "ZIP beside unpacked contents",
        (
            item.relative_to(root)
            for item in files
            if item.suffix.lower() == ".zip" and _zip_beside_contents(item, file_set)
        ),
    )
    yield from _report(
        "Duplicate file contents",
        (
            " = ".join(str(item.relative_to(root)) for item in group)
            for group in _duplicates(files)
        ),
    )
