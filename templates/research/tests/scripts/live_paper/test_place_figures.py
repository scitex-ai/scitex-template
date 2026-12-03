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


def figure_claim(tmp_path, figure_id, name="saved.png"):
    figure = tmp_path / name
    figure.write_bytes(name.encode())
    return {
        "claim_id": figure_id,
        "claim_type": "figure",
        "figure_id": figure_id,
        "figure_path": str(figure),
    }


def test_every_figz_file_has_a_matching_figure_claim(tmp_path):
    # Arrange
    claims = [
        {"claim_id": "n", "claim_type": "value"},
        figure_claim(tmp_path, "01_overview", "a.png"),
        figure_claim(tmp_path, "02_roc", "b.svg"),
    ]
    bundle = make_bundle(tmp_path, claims)
    run(bundle)
    # Act
    stems = {p.stem for p in (bundle / "figz").iterdir()}
    # Assert
    assert stems == {"01_overview", "02_roc"}


def test_two_figure_claims_with_one_figure_id_fail_loudly(tmp_path):
    # Arrange
    claims = [
        figure_claim(tmp_path, "01_overview", "a.png"),
        figure_claim(tmp_path, "01_overview", "b.png"),
    ]
    bundle = make_bundle(tmp_path, claims)
    # Act
    result = run(bundle)
    # Assert
    assert result.returncode != 0 and "share figure_id" in result.stderr


def test_a_figz_file_no_figure_claim_names_fails_loudly(tmp_path):
    # Arrange
    bundle = make_bundle(tmp_path, [figure_claim(tmp_path, "01_overview")])
    (bundle / "figz").mkdir()
    (bundle / "figz" / "orphan.png").write_bytes(b"x")
    # Act
    result = run(bundle)
    # Assert
    assert result.returncode != 0 and "orphan.png" in result.stderr


def test_a_figure_claim_without_figure_id_fails_loudly(tmp_path):
    # Arrange
    bundle = make_bundle(
        tmp_path, [{"claim_id": "f", "claim_type": "figure", "source_file": "x.png"}]
    )
    # Act
    result = run(bundle)
    # Assert
    assert result.returncode != 0 and "figure_id" in result.stderr
