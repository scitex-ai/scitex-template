"""scripts/mnist/05_register_claims.py: stated values and locators."""

import pytest
from conftest import load_script


@pytest.fixture(scope="module")
def claims():
    return load_script("05_register_claims")


def test_stated_value_is_an_integer_when_written_without_decimals(claims):
    # Arrange
    raw = 4_999.6
    # Act
    value = claims.stated_value(raw, 0)
    # Assert
    assert value == 5_000 and isinstance(value, int)


def test_stated_value_rounds_to_the_written_precision(claims):
    # Arrange
    raw = 0.961234
    # Act
    value = claims.stated_value(raw, 4)
    # Assert
    assert value == 0.9612


def test_resolve_pointer_walks_nested_dicts_and_lists(claims):
    # Arrange
    doc = {"SVC": {"accuracy": 0.96}, "table": [[1, 2], [3, 4]]}
    # Act
    value = claims.resolve_pointer(doc, "/table/1/0")
    # Assert
    assert value == 3


CAPTION = r"""%% Caption of Figure 1; \label{fig:commented_out} is not a label
\caption{\textbf{A figure.}}
\label{fig:01_overview}
"""


def raised(call):
    """The exception *call* raises, else None."""
    try:
        call()
    except Exception as exc:  # noqa: BLE001 - the test inspects it
        return exc
    return None


def write_caption(directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.tex").write_text(CAPTION, encoding="utf-8")
    return directory


def test_figure_labels_reads_each_label_with_its_line_and_skips_comments(
    claims, tmp_path
):
    # Arrange
    captions = write_caption(tmp_path / "captions", "01_overview")
    # Act
    found = claims.figure_labels(captions)
    # Assert
    assert found == [("01_overview", captions / "01_overview.tex", 3)]


def test_figure_media_without_a_file_fails_loudly(claims, tmp_path):
    # Arrange
    captions = write_caption(tmp_path / "captions", "01_overview")
    # Act
    error = raised(lambda: claims.figure_media(captions, "01_overview"))
    # Assert
    assert isinstance(error, FileNotFoundError) and "01_overview.<ext>" in str(error)


def test_figure_source_follows_the_media_link_one_step(claims, tmp_path):
    # Arrange
    run_dir = tmp_path / "scripts" / "plot_out"
    run_dir.mkdir(parents=True)
    (run_dir / "01_overview.png").write_bytes(b"png")
    figures = tmp_path / "data" / "figures"
    figures.mkdir(parents=True)
    (figures / "01_overview.png").symlink_to(run_dir / "01_overview.png")
    captions = write_caption(tmp_path / "captions", "01_overview")
    (captions / "01_overview.png").symlink_to("../data/figures/01_overview.png")
    # Act
    source = claims.figure_source(captions / "01_overview.png", tmp_path)
    # Assert
    assert source == "data/figures/01_overview.png"


def test_figure_source_refuses_a_file_not_named_after_its_label(claims, tmp_path):
    # Arrange
    figures = tmp_path / "data" / "figures"
    figures.mkdir(parents=True)
    (figures / "fig1.png").write_bytes(b"png")
    captions = write_caption(tmp_path / "captions", "01_overview")
    (captions / "01_overview.png").symlink_to("../data/figures/fig1.png")
    # Act
    error = raised(lambda: claims.figure_source(captions / "01_overview.png", tmp_path))
    # Assert
    assert isinstance(
        error, ValueError
    ) and "save the figure as 01_overview.png" in str(error)


TABLE_CAPTION = r"""\caption{\textbf{Metrics.}}
\label{tab:01_metrics}
"""

TABLE_ENTRY = {
    "ID": "01_metrics",
    "ROW_KEY": "key",
    "ROW_LABEL": "classifier",
    "ROW_HEADER": "Classifier",
    "COLUMNS": [
        {"COLUMN": "accuracy", "HEADER": "Accuracy", "DIGITS": 4},
        {"COLUMN": "n_errors", "HEADER": "Errors", "DIGITS": 0},
    ],
}


def test_table_caption_finds_the_label_line(claims, tmp_path):
    # Arrange
    captions = tmp_path / "tables"
    captions.mkdir()
    (captions / "01_metrics.tex").write_text(TABLE_CAPTION, encoding="utf-8")
    # Act
    found = claims.table_caption(captions, "01_metrics")
    # Assert
    assert found == (captions / "01_metrics.tex", 2)


def test_table_caption_without_a_label_fails_loudly(claims, tmp_path):
    # Arrange
    captions = tmp_path / "tables"
    captions.mkdir()
    # Act
    error = raised(lambda: claims.table_caption(captions, "01_metrics"))
    # Assert
    assert isinstance(error, FileNotFoundError) and "tab:01_metrics" in str(error)


def test_table_rows_put_a_claim_in_every_cell(claims):
    # Arrange
    pd = pytest.importorskip("pandas")
    table = pd.DataFrame(
        [{"key": "SVC", "classifier": "RBF-SVM", "accuracy": 0.96, "n_errors": 388}]
    )
    # Act
    header, rows = claims.table_rows(table, TABLE_ENTRY)
    # Assert
    assert (header, rows) == (
        ["Classifier", "Accuracy", "Errors"],
        [["RBF-SVM", r"\clewval{01_metrics_SVC_accuracy}",
          r"\clewval{01_metrics_SVC_n_errors}"]],
    )  # fmt: skip


def test_located_numbers_round_and_point_into_the_source(claims):
    # Arrange
    doc = {"SVC": {"accuracy": 0.961234}, "LOGREG": {"accuracy": 0.897311}}
    numbers = [
        {"NAME": "svc", "POINTER": "/SVC/accuracy", "DIGITS": 4},
        {"NAME": "logreg", "POINTER": "/LOGREG/accuracy", "DIGITS": 4},
    ]
    # Act
    located = claims.located_numbers(doc, numbers)
    # Assert
    assert located == (
        {"svc": 0.9612, "logreg": 0.8973},
        {"svc": {"pointer": "/SVC/accuracy"}, "logreg": {"pointer": "/LOGREG/accuracy"}},
    )
