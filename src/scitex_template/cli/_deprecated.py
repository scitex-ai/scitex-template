"""Hidden, deprecated scitex-template CLI names.

Each exits non-zero with a redirect to the current name.
"""

from __future__ import annotations

import click


@click.command(
    "version",
    hidden=True,
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
)
@click.pass_context
def version_cmd(ctx) -> None:
    """(deprecated) Use `scitex-template --version` instead."""
    click.echo(
        "error: `scitex-template version` was replaced by "
        "`scitex-template --version`.\n"
        "Re-run with: scitex-template --version",
        err=True,
    )
    ctx.exit(2)


@click.command(
    "list",
    hidden=True,
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
)
@click.pass_context
def _deprecated_list(ctx) -> None:
    """(deprecated) renamed to `list-templates`."""
    click.echo(
        "error: `scitex-template list` was renamed to "
        "`scitex-template list-templates`.\n"
        "Re-run with: scitex-template list-templates",
        err=True,
    )
    ctx.exit(2)


@click.command(
    "info",
    hidden=True,
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
)
@click.pass_context
def _deprecated_info(ctx) -> None:
    """(deprecated) renamed to `show-info`."""
    click.echo(
        "error: `scitex-template info` was renamed to "
        "`scitex-template show-info`.\n"
        "Re-run with: scitex-template show-info <id>",
        err=True,
    )
    ctx.exit(2)


@click.command(
    "cache-refresh",
    hidden=True,
    context_settings={"ignore_unknown_options": True, "allow_extra_args": True},
)
@click.pass_context
def _deprecated_cache_refresh(ctx) -> None:
    """(deprecated) renamed to `refresh-cache`."""
    click.echo(
        "error: `scitex-template cache-refresh` was renamed to "
        "`scitex-template refresh-cache`.\n"
        "Re-run with: scitex-template refresh-cache",
        err=True,
    )
    ctx.exit(2)


DEPRECATED_COMMANDS = (
    version_cmd,
    _deprecated_list,
    _deprecated_info,
    _deprecated_cache_refresh,
)
