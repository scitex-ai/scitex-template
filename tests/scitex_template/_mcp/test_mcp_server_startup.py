"""scitex-template-mcp must be able to build its server at startup.

Regression: with mcp 2.x installed, ``TemplateServer()`` raised
``AttributeError: 'Server' object has no attribute 'list_tools'`` because
mcp 2.0 removed the 1.x decorator API. The extras now pin ``mcp<2``.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

PYPROJECT = Path(__file__).resolve().parents[3] / "pyproject.toml"


def test_template_server_builds_with_installed_mcp():
    # Arrange
    pytest.importorskip("mcp")
    from scitex_template.mcp_server import TemplateServer

    # Act
    server = TemplateServer()
    # Assert
    assert server.server.name == "scitex-template"


@pytest.mark.parametrize("extra", ["mcp", "dev"])
def test_extra_pins_mcp_below_2(extra):
    # Arrange
    text = PYPROJECT.read_text()
    block = re.search(rf"^{extra} = \[(.*?)^\]", text, re.DOTALL | re.MULTILINE)
    # Act
    specs = re.findall(r'"mcp([^"]*)"', block[1]) if block else []
    # Assert
    assert specs and all("<2" in s for s in specs), f"{extra}: {specs}"
