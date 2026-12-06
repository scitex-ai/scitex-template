"""The package source must stay importable on the declared Python floor.

``requires-python = ">=3.10"`` is a promise, but the CI matrix only runs
3.11+ (the CI image has no 3.10). So this test checks the source itself,
without needing a 3.10 interpreter:

1. every module parses with the 3.10 grammar (catches ``except*`` etc.);
2. no module imports a stdlib name that only exists from 3.11 on
   (e.g. ``from datetime import UTC``, which a lint autofix introduced
   once and broke ``import scitex_template`` on 3.10).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "src" / "scitex_template"
FLOOR = (3, 10)

# Stdlib names added in 3.11+ that a 3.10 floor cannot use unguarded.
# module -> names that do not exist on 3.10 (None = whole module is new).
NEWER_THAN_FLOOR: dict[str, set[str] | None] = {
    "tomllib": None,
    "wsgiref.types": None,
    "datetime": {"UTC"},
    "enum": {
        "StrEnum",
        "ReprEnum",
        "EnumCheck",
        "FlagBoundary",
        "verify",
        "member",
        "nonmember",
        "property",
        "global_enum",
    },
    "typing": {
        "Self",
        "LiteralString",
        "Never",
        "assert_never",
        "assert_type",
        "reveal_type",
        "dataclass_transform",
        "Required",
        "NotRequired",
        "TypeVarTuple",
        "Unpack",
        "override",
        "get_overloads",
        "clear_overloads",
        "TypeAliasType",
    },
    "asyncio": {"TaskGroup", "Runner", "timeout", "timeout_at", "Timeout"},
    "contextlib": {"chdir"},
    "operator": {"call"},
    "hashlib": {"file_digest"},
}


def _source_files() -> list[Path]:
    files = sorted(SRC.rglob("*.py"))
    assert files, f"no sources found under {SRC}"
    return files


def _violations(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            banned = NEWER_THAN_FLOOR.get(node.module, set())
            if banned is None:
                found.append(f"line {node.lineno}: from {node.module} import ...")
                continue
            for alias in node.names:
                if alias.name in banned:
                    found.append(
                        f"line {node.lineno}: from {node.module} import {alias.name}"
                    )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if NEWER_THAN_FLOOR.get(alias.name, set()) is None:
                    found.append(f"line {node.lineno}: import {alias.name}")
        elif (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.attr in (NEWER_THAN_FLOOR.get(node.value.id) or set())
        ):
            found.append(f"line {node.lineno}: {node.value.id}.{node.attr}")
    return found


def test_declared_floor_matches_this_check():
    # Arrange
    text = (REPO / "pyproject.toml").read_text()
    # Act
    match = re.search(r'requires-python\s*=\s*">=(\d+)\.(\d+)"', text)
    declared = (int(match[1]), int(match[2])) if match else None
    # Assert
    assert declared == FLOOR, (
        f"requires-python is {declared}; update FLOOR and NEWER_THAN_FLOOR here"
    )


def test_every_module_parses_with_the_floor_grammar():
    # Arrange
    bad: list[str] = []
    # Act
    for path in _source_files():
        try:
            ast.parse(path.read_text(), filename=str(path), feature_version=FLOOR)
        except SyntaxError as exc:
            bad.append(f"{path.relative_to(REPO)}: {exc}")
    # Assert
    assert not bad, "syntax newer than Python 3.10:\n" + "\n".join(bad)


def test_no_stdlib_names_newer_than_the_floor():
    # Arrange
    bad: list[str] = []
    # Act
    for path in _source_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        bad += [f"{path.relative_to(REPO)} {v}" for v in _violations(tree)]
    # Assert
    assert not bad, (
        "stdlib names that do not exist on Python 3.10 "
        "(use e.g. datetime.timezone.utc instead of datetime.UTC):\n" + "\n".join(bad)
    )


def test_checker_flags_datetime_utc_import():
    # Arrange
    tree = ast.parse("from datetime import UTC, datetime\nx = datetime.UTC\n")
    # Act
    found = _violations(tree)
    # Assert
    assert len(found) == 2
