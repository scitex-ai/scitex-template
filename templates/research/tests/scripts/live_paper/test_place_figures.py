"""scripts/live_paper/place_figures.sh: figz/ from the figure claims."""

import subprocess
import sys
from pathlib import Path

import scitex_io as sio

SCRIPT = Path(__file__).resolve().parents[3] / "scripts/live_paper/place_figures.sh"


def run(bundle):
    return subprocess.run(
        ["bash", str(SCRIPT), str(bundle)],
        env={"PATH": "/usr/bin:/bin", "PYTHON": sys.executable},
        capture_output=True,
        text=True,
        check=False,
    )


def make_bundle(tmp_path, claims):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    sio.save({"claims": claims}, str(bundle / "claims.json"), verbose=False)
    return bundle


def test_each_figure_claim_is_copied_as_a_regular_file_named_by_figure_id(tmp_path):
    # Arrange
    figure = tmp_path / "saved.png"
    figure.write_bytes(b"png")
    link = tmp_path / "01_overview.png"
    link.symlink_to(figure)
    bundle = make_bundle(
        tmp_path,
        [
            {"claim_id": "n", "claim_type": "value"},
            {
                "claim_id": "01_overview",
                "claim_type": "figure",
                "figure_id": "01_overview",
                "figure_path": str(link),
            },
        ],
    )
    # Act
    run(bundle)
    placed = bundle / "figz" / "01_overview.png"
    # Assert
    assert placed.is_file() and not placed.is_symlink()


def test_a_figure_claim_without_figure_id_fails_loudly(tmp_path):
    # Arrange
    bundle = make_bundle(
        tmp_path, [{"claim_id": "f", "claim_type": "figure", "source_file": "x.png"}]
    )
    # Act
    result = run(bundle)
    # Assert
    assert result.returncode != 0 and "figure_id" in result.stderr
