#!/usr/bin/env python3
# File: scripts/mnist/05_register_claims.py

"""Register every claim of the manuscript (scitex-writer -> clew).

One claim of each kind a reader sees in the live paper: values, a key
sentence, a statistical test, a results table whose cells are claims, and
the figures.

Values. For every entry of config/CLAIMS.yaml this script reads the value
from the file a recorded run wrote (through scitex-io, so the read is
recorded too), rounds it to the precision the text shows, and registers it
with scitex-writer, which stores it in the scitex-clew claim store together
with:

  * the manuscript location: the \\clewval{<ID>} call site in the paper,
  * the source file and a JSON-pointer locator, so `clew verify` re-reads
    the value and compares it with what the text states.

Sentences. A key sentence's wording comes from config/CLAIMS.yaml; each
number in it is read from its source and located there, so clew checks the
numbers the sentence states (scitex-writer claim type "sentence").

Statistics. A test result is registered with its fields (chi2, df, p);
scitex-writer typesets it and clew checks the located fields.

Tables. The results table's every cell is a value claim located in the
table's CSV by row and column. This script writes the CSV scitex-writer
typesets (a \\clewval{<cell id>} per cell) and registers the table itself as
a table claim at its caption's \\label{tab:<name>}.

Figures. Every figure caption of the manuscript (writer's
figures/caption_and_media/<name>.tex, labelled \\label{fig:<name>}) is
registered as a figure claim with id <name>, located at its \\label line.
Its source is the file the caption's media <name>.<ext> links to, which a
recorded run saved under the same <name>. scitex-clew exports that name as
the claim's figure_id, so a reader matches \\ref{fig:<name>}, the figure
file and the claim by one name.

Nothing is typed here: if a source file is missing, a \\clewval is not in
the manuscript, or a figure file is not named after its label, registration
fails loudly.
"""

import os
import re
from pathlib import Path

import pandas as pd
import scitex_io as sio
import scitex_session as sess
import scitex_writer as sw

#: \label{fig:<name>} outside a TeX comment.
FIGURE_LABEL = re.compile(r"\\label\{fig:([^{}]+)\}")
#: \label{tab:<name>} outside a TeX comment.
TABLE_LABEL = re.compile(r"\\label\{tab:([^{}]+)\}")
TEX_COMMENT = re.compile(r"(?<!\\)%.*")
#: Media a writer caption can show, in order of preference.
FIGURE_SUFFIXES = (".svg", ".png", ".pdf", ".jpg", ".jpeg", ".tif", ".tiff")


def resolve_pointer(document, pointer):
    """Value at an RFC 6901 JSON pointer (no escapes needed for our keys)."""
    node = document
    for part in pointer.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def source_path(CONFIG, dotted):
    """'RESULTS.METRICS' -> CONFIG.PATH.RESULTS.METRICS (an f-string literal)."""
    node = CONFIG.PATH
    for part in dotted.split("."):
        node = node[part]
    return node


def stated_value(raw, digits):
    """The value exactly as the manuscript writes it."""
    return round(float(raw)) if digits == 0 else round(float(raw), digits)


def caption_labels(caption_dir, pattern=FIGURE_LABEL):
    """``[(name, caption file, line)]`` of every label *pattern* matches."""
    found = []
    for caption in sorted(Path(caption_dir).glob("*.tex")):
        text = sio.load(str(caption), as_lines=False, strip=False)
        for number, line in enumerate(text.splitlines(), start=1):
            for match in pattern.finditer(TEX_COMMENT.sub("", line)):
                found.append((match.group(1).strip(), caption, number))
    return found


def figure_labels(caption_dir):
    """``[(name, caption file, line)]`` of every ``\\label{fig:<name>}``."""
    return caption_labels(caption_dir, FIGURE_LABEL)


def table_caption(caption_dir, name):
    """``(caption file, line)`` of ``\\label{tab:<name>}``; fails loudly."""
    for found, caption, line in caption_labels(caption_dir, TABLE_LABEL):
        if found == name:
            return caption, line
    raise FileNotFoundError(
        f"no caption with \\label{{tab:{name}}} in {caption_dir}: write "
        f"{name}.tex there (\\caption{{...}} and \\label{{tab:{name}}})"
    )


def written_cell(raw, digits):
    """A table cell's value claim, printed with all *digits* (0.8960, not 0.896)."""
    return {"value": stated_value(raw, digits), "template": f"{{value:.{digits}f}}"}


def cell_id(table_id, row_key, column):
    """The claim id of one table cell."""
    return f"{table_id}_{row_key}_{column}"


def located_numbers(document, numbers):
    """``({name: stated value}, {name: {"pointer": ...}})`` for *numbers*."""
    values, keys = {}, {}
    for number in numbers:
        name, pointer = number["NAME"], number["POINTER"]
        values[name] = stated_value(
            resolve_pointer(document, pointer), number["DIGITS"]
        )
        keys[name] = {"pointer": pointer}
    return values, keys


def table_rows(table, entry):
    """Rows of the CSV writer typesets: label column, then a claim per cell."""
    header = [entry["ROW_HEADER"]] + [c["HEADER"] for c in entry["COLUMNS"]]
    rows = [
        [row[entry["ROW_LABEL"]]]
        + [
            f"\\clewval{{{cell_id(entry['ID'], row[entry['ROW_KEY']], c['COLUMN'])}}}"
            for c in entry["COLUMNS"]
        ]
        for _, row in table.iterrows()
    ]
    return header, rows


def figure_media(caption_dir, name):
    """The caption's media file ``<name>.<ext>``; fails loudly when absent."""
    for suffix in FIGURE_SUFFIXES:
        media = Path(caption_dir) / f"{name}{suffix}"
        if media.is_symlink() or media.exists():
            return media
    raise FileNotFoundError(
        f"figure fig:{name} has no media {name}.<ext> in {caption_dir}: link "
        f"the saved figure there (e.g. {name}.png -> data/figures/{name}.png)"
    )


def figure_source(media, project_root):
    """The file *media* shows, relative to *project_root*.

    A link is followed one step only, so the source is the stable path a
    script saved to (``data/figures/<name>.png``), not the run directory it
    points into. The source must carry the label's name: that name is the
    claim's figure_id, which a reader matches against ``\\ref{fig:<name>}``.
    """
    media = Path(media)
    target = media
    if media.is_symlink():
        target = Path(os.path.normpath(media.parent / os.readlink(media)))
    if not target.exists():
        raise FileNotFoundError(f"{media} links to {target}, which does not exist")
    if target.stem != media.stem:
        raise ValueError(
            f"{media} shows {target.name}: save the figure as "
            f"{media.stem}{target.suffix} so its file, its label "
            f"fig:{media.stem} and its claim share one name"
        )
    return os.path.relpath(target.absolute(), Path(project_root).absolute())


def add_claim(workspace, claim_id, claim_type, value, logger, **kwargs):
    """``scitex_writer.claim.add`` that fails loudly."""
    result = sw.claim.add(workspace, claim_id, claim_type, value, **kwargs)
    if not result.get("success"):
        raise RuntimeError(
            f"{claim_type} claim {claim_id!r} was not registered: {result}"
        )
    logger.success(f"{claim_type} claim {claim_id}  <- {kwargs.get('output_file')}")
    return result


def register_sentences(workspace, CONFIG, logger):
    """Each key sentence, its numbers filled from (and located in) its source."""
    for entry in CONFIG.CLAIMS.SENTENCES:
        path = eval(source_path(CONFIG, entry["SOURCE"]))
        values, keys = located_numbers(sio.load(path), entry["NUMBERS"])
        add_claim(
            workspace, entry["ID"], "sentence",
            {"template": " ".join(entry["TEMPLATE"].split()), **values},
            logger, context=entry["CONTEXT"],
            output_file=path.removeprefix("./"), source_keys=keys,
        )  # fmt: skip


def register_statistics(workspace, CONFIG, logger):
    """Each test result with its located fields and the reported p-value."""
    for entry in CONFIG.CLAIMS.STATISTICS:
        path = eval(source_path(CONFIG, entry["SOURCE"]))
        document = sio.load(path)
        values, keys = located_numbers(document, entry["FIELDS"])
        values["p"] = float(resolve_pointer(document, entry["P_POINTER"]))
        add_claim(
            workspace, entry["ID"], "statistic", values, logger,
            context=entry["CONTEXT"], output_file=path.removeprefix("./"),
            source_keys=keys,
        )  # fmt: skip


def register_tables(workspace, CONFIG, logger):
    """Each results table: its cells as value claims, itself as a table claim."""
    caption_dir = eval(CONFIG.PATH.PAPER.TABLE_CAPTIONS)
    for entry in CONFIG.CLAIMS.TABLES:
        path = eval(source_path(CONFIG, entry["SOURCE"]))
        source = path.removeprefix("./")
        table = sio.load(path)
        caption, line = table_caption(caption_dir, entry["ID"])
        location = {
            "tex_file": os.path.relpath(caption.absolute(), Path(workspace).absolute()),
            "line_number": line,
        }
        header, rows = table_rows(table, entry)
        sio.save(
            pd.DataFrame(rows, columns=header),
            str(Path(caption_dir) / f"{entry['ID']}.csv"),
            symlink_from_cwd=True,
            index=False,
        )
        for _, row in table.iterrows():
            for column in entry["COLUMNS"]:
                locator = {"row": {entry["ROW_KEY"]: row[entry["ROW_KEY"]]},
                           "column": column["COLUMN"]}  # fmt: skip
                add_claim(
                    workspace,
                    cell_id(entry["ID"], row[entry["ROW_KEY"]], column["COLUMN"]),
                    "value",
                    written_cell(row[column["COLUMN"]], column["DIGITS"]),
                    logger,
                    context=f"{entry['CONTEXT']}: {row[entry['ROW_LABEL']]}, "
                    f"{column['HEADER']}",
                    output_file=source,
                    source_keys={"value": locator},
                    **location,
                )
        add_claim(
            workspace, entry["ID"], "table", {"label": f"tab:{entry['ID']}"},
            logger, context=entry["CONTEXT"], output_file=source, **location,
        )  # fmt: skip


def register_figures(workspace, caption_dir, logger):
    """Register every labelled figure as a figure claim named after its label."""
    workspace = Path(workspace)
    for name, caption, line in figure_labels(caption_dir):
        source = figure_source(figure_media(caption_dir, name), Path.cwd())
        result = sw.claim.add(
            str(workspace),
            name,
            "figure",
            {"label": f"fig:{name}"},
            context=f"Figure fig:{name}, as saved by its recorded run",
            output_file=source,
            tex_file=os.path.relpath(caption.absolute(), workspace.absolute()),
            line_number=line,
        )
        if not result.get("success"):
            raise RuntimeError(f"figure claim {name!r} was not registered: {result}")
        logger.success(f"figure claim {name}  <- {source}")


@sess.session
def main(
    CONFIG=sess.INJECTED,
    plt=sess.INJECTED,
    COLORS=sess.INJECTED,
    rngg=sess.INJECTED,
    logger=sess.INJECTED,
):
    """Register every claim of config/CLAIMS.yaml and every figure in the clew store."""
    workspace = eval(CONFIG.PATH.PAPER.WORKSPACE)
    loaded = {}
    for entry in CONFIG.CLAIMS.ITEMS:
        # list items load as plain dicts (keys as written: upper case)
        claim_id, pointer = entry["ID"], entry["POINTER"]
        path = eval(source_path(CONFIG, entry["SOURCE"]))
        if path not in loaded:
            loaded[path] = sio.load(path)
        value = stated_value(resolve_pointer(loaded[path], pointer), entry["DIGITS"])
        result = sw.claim.add(
            workspace,
            claim_id,
            "value",
            {"value": value},
            context=entry["CONTEXT"],
            output_file=path.removeprefix("./"),
            source_keys={"value": {"pointer": pointer}},
        )
        if not result.get("success"):
            raise RuntimeError(f"claim {claim_id!r} was not registered: {result}")
        logger.success(f"claim {claim_id} = {value}  <- {path}#{pointer}")

    register_sentences(workspace, CONFIG, logger)
    register_statistics(workspace, CONFIG, logger)
    register_tables(workspace, CONFIG, logger)
    register_figures(workspace, eval(CONFIG.PATH.PAPER.FIGURE_CAPTIONS), logger)

    rendered = sw.claim.render(workspace)
    if not rendered.get("success"):
        raise RuntimeError(f"rendering the claim values failed: {rendered}")
    return 0


if __name__ == "__main__":
    main()

# EOF
