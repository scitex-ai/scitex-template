#!/usr/bin/env python3
# File: scripts/analyze_sample.py

"""Analyse the sample dose-response data and register the numbers the paper cites.

Run it from the project root:

    python scripts/analyze_sample.py

One recorded run (scitex-session) does three things:

  1. reads data/sample.csv (through scitex-io, so the read is recorded);
  2. saves the dose-response figure (figures/sample_plot.png with its
     figrecipe recipe) and the summary (results/sample_summary.json);
  3. registers every number of config/STARTER.yaml as a claim with
     scitex-writer, which stores it in the scitex-clew claim store with the
     summary file as its source, then renders the \\vclaim values.

scitex-clew records the run's inputs, script and outputs on its own, so each
claim traces back: claim <- results/sample_summary.json <- this run <-
data/sample.csv. Check it with `clew verify`. Change the data, run this
again, and the figure, the summary and the numbers in the abstract follow.
"""

import figrecipe as fr
import scitex_io as sio
import scitex_session as sess
import scitex_writer as sw


def summarize(table):
    """The numbers the manuscript states, from the loaded sample table."""
    response = table["response"]
    return {
        "n_doses": len(table),
        "dose_mg_min": float(table["dose_mg"].min()),
        "dose_mg_max": float(table["dose_mg"].max()),
        "response_min": float(response.min()),
        "response_max": float(response.max()),
    }


def plot_dose_response(table, cfg):
    """Response against dose, rendered at its final size in millimetres."""
    fig, ax = fr.subplots(
        axes_width_mm=cfg.AXES_WIDTH_MM,
        axes_height_mm=cfg.AXES_HEIGHT_MM,
        constrained_layout=False,
    )
    ax.plot(table["dose_mg"], table["response"], "o-")
    ax.set_xytc(cfg.X_LABEL, cfg.Y_LABEL, cfg.TITLE)
    return fig


def resolve_pointer(document, pointer):
    """Value at an RFC 6901 JSON pointer (plain keys only)."""
    node = document
    for part in pointer.strip("/").split("/"):
        node = node[part]
    return node


def register_claims(workspace, summary, summary_path, claims, logger):
    """Register each configured number as a value claim sourced from the summary."""
    for entry in claims:
        claim_id, pointer = entry["ID"], entry["POINTER"]
        value = round(float(resolve_pointer(summary, pointer)), entry["DIGITS"])
        result = sw.claim.add(
            workspace,
            claim_id,
            "value",
            {"value": value},
            context=entry["CONTEXT"],
            output_file=summary_path.removeprefix("./"),
            source_keys={"value": {"pointer": pointer}},
        )
        if not result.get("success"):
            raise RuntimeError(f"claim {claim_id!r} was not registered: {result}")
        logger.info(f"claim {claim_id} = {value}  <- {summary_path}#{pointer}")
    rendered = sw.claim.render(workspace)
    if not rendered.get("success"):
        raise RuntimeError(f"rendering the \\vclaim values failed: {rendered}")


@sess.session
def main(
    CONFIG=sess.INJECTED,
    plt=sess.INJECTED,
    COLORS=sess.INJECTED,
    rngg=sess.INJECTED,
    logger=sess.INJECTED,
):
    """Plot the sample data, save its summary and register the cited numbers."""
    P = CONFIG.PATH  # f-string leaves, resolved with eval() at each use

    table = sio.load(eval(P.DATA.SAMPLE))

    fig = plot_dose_response(table, CONFIG.STARTER.FIGURE)
    sio.save(fig, eval(P.FIGURES.SAMPLE_PLOT), symlink_from_cwd=True)

    summary = summarize(table)
    summary_path = eval(P.RESULTS.SUMMARY)
    sio.save(summary, summary_path, symlink_from_cwd=True)

    register_claims(
        eval(P.PAPER.WORKSPACE),
        summary,
        summary_path,
        CONFIG.STARTER.CLAIMS,
        logger,
    )
    logger.info(f"Figure -> {eval(P.FIGURES.SAMPLE_PLOT)}; summary -> {summary_path}")
    return 0


if __name__ == "__main__":
    main()

# EOF
