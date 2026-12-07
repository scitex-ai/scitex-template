#!/usr/bin/env python3
# File: scripts/mnist/05_register_claims.py

"""Register the manuscript's results and figures as claims (scitex-writer -> clew).

Values. For every entry of config/CLAIMS.yaml this script reads the value
from the file a recorded run wrote (through scitex-io, so the read is
recorded too), rounds it to the precision the text shows, and registers it
with scitex-writer, which stores it in the scitex-clew claim store together
with:

  * the manuscript location: the \\clewval{<ID>} call site in the paper,
  * the source file and a JSON-pointer locator, so `clew verify` re-reads
    the value and compares it with what the text states.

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

import scitex_io as sio
import scitex_session as sess
import scitex_writer as sw

#: \label{fig:<name>} outside a TeX comment.
FIGURE_LABEL = re.compile(r"\\label\{fig:([^{}]+)\}")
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


def figure_labels(caption_dir):
    """``[(name, caption file, line)]`` of every ``\\label{fig:<name>}``."""
    found = []
    for caption in sorted(Path(caption_dir).glob("*.tex")):
        text = sio.load(str(caption), as_lines=False, strip=False)
        for number, line in enumerate(text.splitlines(), start=1):
            for match in FIGURE_LABEL.finditer(TEX_COMMENT.sub("", line)):
                found.append((match.group(1).strip(), caption, number))
    return found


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

    register_figures(workspace, eval(CONFIG.PATH.PAPER.FIGURE_CAPTIONS), logger)

    rendered = sw.claim.render(workspace)
    if not rendered.get("success"):
        raise RuntimeError(f"rendering the claim values failed: {rendered}")
    return 0


if __name__ == "__main__":
    main()

# EOF
