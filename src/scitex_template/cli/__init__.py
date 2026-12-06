"""CLI for scitex-template (entry point ``scitex_template.cli:main``).

``_main`` holds the click group and its commands; ``_deprecated`` the hidden
deprecated aliases; ``_mcp`` the ``mcp`` subgroup.
"""

from ._main import main

__all__ = ["main"]
