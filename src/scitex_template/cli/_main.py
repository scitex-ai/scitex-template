"""CLI for scitex-template.

Subcommands follow the verb-noun convention (general/03_interface_02_cli):

    scitex-template list-templates          # list registered templates
    scitex-template show-info <id>          # show one template
    scitex-template clone <id> <target>     # populate target from cache
    scitex-template refresh-cache           # force re-clone of monorepo cache
    scitex-template list-python-apis        # introspect public Python API
    scitex-template mcp list-tools          # introspect MCP tool surface
    scitex-template mcp start               # launch the MCP server
"""

from __future__ import annotations

import json as _json
import sys
from pathlib import Path

import click


def _version() -> str:
    try:
        from importlib.metadata import version

        return version("scitex-template")
    except Exception:  # pragma: no cover
        return "unknown"


def _show_recursive_help(ctx: click.Context) -> None:
    """Print help for the root group plus every subcommand recursively."""
    click.echo(ctx.get_help())
    click.echo()
    group = ctx.command
    if isinstance(group, click.Group):
        for name in sorted(group.list_commands(ctx)):
            cmd = group.get_command(ctx, name)
            if cmd is None or cmd.hidden:
                continue
            sub_ctx = click.Context(cmd, parent=ctx, info_name=name)
            click.echo("=" * 60)
            click.echo(f"Command: {name}")
            click.echo("=" * 60)
            click.echo(sub_ctx.get_help())
            click.echo()
            if isinstance(cmd, click.Group):
                for sub_name in sorted(cmd.list_commands(sub_ctx)):
                    sub_cmd = cmd.get_command(sub_ctx, sub_name)
                    if sub_cmd is None or sub_cmd.hidden:
                        continue
                    sub_sub_ctx = click.Context(
                        sub_cmd, parent=sub_ctx, info_name=sub_name
                    )
                    click.echo("-" * 60)
                    click.echo(f"Command: {name} {sub_name}")
                    click.echo("-" * 60)
                    click.echo(sub_sub_ctx.get_help())
                    click.echo()


@click.group(
    context_settings={"help_option_names": ["-h", "--help"]},
    invoke_without_command=True,
)
@click.version_option(_version(), "-V", "--version", prog_name="scitex-template")
@click.option("--help-recursive", is_flag=True, help="Show help for all subcommands.")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Emit structured JSON output (propagates to subcommands that honour it).",
)
@click.pass_context
def main(ctx: click.Context, help_recursive: bool, as_json: bool) -> None:
    """scitex-template — clone scitex-* project templates from the monorepo cache.

    \b
    Config is loaded with the SciTeX precedence chain:
      config.yaml -> $SCITEX_TEMPLATE_CONFIG -> ~/.scitex/template/config.yaml -> defaults
    """
    ctx.ensure_object(dict)
    ctx.obj["as_json"] = as_json
    if help_recursive:
        _show_recursive_help(ctx)
        ctx.exit(0)
    elif ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command("list-templates")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON instead of a human-readable table.",
)
@click.pass_context
def list_cmd(ctx: click.Context, as_json: bool) -> None:
    """List all registered templates.

    Reads templates/REGISTRY.yaml from an editable checkout if there is one,
    otherwise from the cache as last refreshed (default branch: main). It does
    not contact the network; run `refresh-cache` (or any `clone`) to update.

    \b
    Example:
      $ scitex-template list-templates
      $ scitex-template list-templates --json
    """
    from ..registry import load_registry

    as_json = as_json or bool(ctx.obj.get("as_json"))

    entries = load_registry()
    if as_json:
        click.echo(
            _json.dumps(
                [
                    {
                        "id": e.id,
                        "version": e.version,
                        "description": e.description,
                        "path": str(e.path),
                    }
                    for e in entries
                ],
                indent=2,
            )
        )
        return

    width = max((len(e.id) for e in entries), default=12)
    for e in entries:
        click.echo(f"  {e.id:<{width}}  v{e.version}  {e.description}")


@main.command("show-info")
@click.argument("template_id")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
@click.pass_context
def info_cmd(ctx: click.Context, template_id: str, as_json: bool) -> None:
    """Print details for a single template.

    \b
    Example:
      $ scitex-template show-info minimal
      $ scitex-template show-info research --json
    """
    from ..registry import find_template

    as_json = as_json or bool(ctx.obj.get("as_json"))

    e = find_template(template_id)
    if e is None:
        if as_json:
            click.echo(_json.dumps({"error": f"unknown template id: {template_id}"}))
        else:
            click.echo(f"unknown template id: {template_id}", err=True)
        sys.exit(1)
    if as_json:
        click.echo(
            _json.dumps(
                {
                    "id": e.id,
                    "version": e.version,
                    "description": e.description,
                    "path": str(e.path),
                },
                indent=2,
            )
        )
        return
    click.echo(f"id          : {e.id}")
    click.echo(f"version     : {e.version}")
    click.echo(f"description : {e.description}")
    click.echo(f"path        : {e.path}")


@main.command("clone")
@click.argument("template_id")
@click.argument("target", type=click.Path(path_type=Path))
@click.option(
    "--force-refresh",
    is_flag=True,
    help="Wipe and re-clone the monorepo cache before populating target.",
)
@click.option(
    "--branch",
    default="main",
    show_default=True,
    help="Branch of the scitex-template monorepo to track in the cache.",
)
@click.option(
    "--offline",
    is_flag=True,
    help="Use the existing cache without refreshing it (no network). "
    "Without this flag a failed refresh is an error, never a stale copy.",
)
@click.option(
    "--into-existing",
    is_flag=True,
    help="TARGET may already have files: add only the template files it is "
    "missing. Never overwrites, deletes, or writes through a symlink.",
)
@click.option("--dry-run", is_flag=True, help="Print clone plan without writing.")
@click.option(
    "-y", "--yes", is_flag=True, help="Suppress interactive confirmation (assume yes)."
)
def clone_cmd(
    template_id: str,
    target: Path,
    force_refresh: bool,
    branch: str,
    offline: bool,
    into_existing: bool,
    dry_run: bool,
    yes: bool,
) -> None:
    """Populate TARGET with the contents of TEMPLATE_ID.

    \b
    Example:
      $ scitex-template clone paper ./my-paper
      $ scitex-template clone research ./my-project --branch develop
      $ scitex-template clone pip-project ./my-package --dry-run
      $ scitex-template clone research ./my-project --offline
      $ scitex-template clone paper . --into-existing --dry-run
    """
    if into_existing:
        _align_cmd(template_id, target, branch, force_refresh, offline, dry_run)
        return
    if dry_run:
        click.echo(
            f"DRY RUN — would clone template '{template_id}' to {target} "
            f"(branch={branch}, force_refresh={force_refresh}, offline={offline})"
        )
        return
    from .._cache import CacheRefreshError, clone_template_from_cache

    try:
        out = clone_template_from_cache(
            template_id,
            target,
            branch=branch,
            force_refresh=force_refresh,
            offline=offline,
        )
    except CacheRefreshError as e:
        click.echo(f"error: {e}", err=True)
        sys.exit(3)
    except KeyError as e:
        click.echo(str(e), err=True)
        sys.exit(1)
    except FileExistsError as e:
        click.echo(str(e), err=True)
        sys.exit(2)
    click.echo(f"cloned {template_id} → {out}")


def _align_cmd(template_id, target, branch, force_refresh, offline, dry_run) -> None:
    """``clone --into-existing``: add missing files, report the rest."""
    from .._align import align_template_from_cache
    from .._cache import CacheRefreshError

    try:
        res = align_template_from_cache(
            template_id,
            target,
            branch=branch,
            force_refresh=force_refresh,
            offline=offline,
            dry_run=dry_run,
        )
    except CacheRefreshError as e:
        click.echo(f"error: {e}", err=True)
        sys.exit(3)
    except KeyError as e:
        click.echo(str(e), err=True)
        sys.exit(1)
    except NotADirectoryError as e:
        click.echo(str(e), err=True)
        sys.exit(2)
    verb = "would add" if dry_run else "added"
    for rel in res.added:
        click.echo(f"  {verb}: {rel}")
    for rel in res.conflicts:
        click.echo(f"  conflict (left alone): {rel}")
    click.echo(
        f"{'DRY RUN — ' if dry_run else ''}{template_id} → {target}: "
        f"{len(res.added)} {verb}, {len(res.kept)} already present, "
        f"{len(res.conflicts)} conflicts"
    )


@main.command("check-case-tree")
@click.argument("folders", nargs=-1, required=True, type=click.Path(path_type=Path))
@click.option(
    "--distribution",
    is_flag=True,
    help="Check the distribution folder layout.",
)
@click.pass_context
def check_case_tree_cmd(
    ctx: click.Context, folders: tuple[Path, ...], distribution: bool
) -> None:
    """Check project folder layouts and report findings."""
    from .._project._case_tree import check_case_tree

    failed = False
    for root in folders:
        try:
            findings = list(check_case_tree(root, distribution))
        except OSError as exc:
            findings = [f"Could not complete the check ({exc})"]
        label = root.name or str(root)
        if findings:
            failed = True
            click.echo(f"{label}: {len(findings)} finding(s)", err=True)
            for finding in findings:
                click.echo(f"  - {finding}", err=True)
        else:
            click.echo(f"{label}: OK")
    ctx.exit(int(failed))


@main.command("refresh-cache")
@click.option("--branch", default="main", show_default=True)
@click.option("--dry-run", is_flag=True, help="Print refresh plan without writing.")
@click.option(
    "-y", "--yes", is_flag=True, help="Suppress interactive confirmation (assume yes)."
)
def cache_refresh_cmd(branch: str, dry_run: bool, yes: bool) -> None:
    """Force-refresh the ~/.scitex/template/cache/ shallow clone.

    \b
    Example:
      $ scitex-template refresh-cache
      $ scitex-template refresh-cache --branch develop
      $ scitex-template refresh-cache --dry-run
    """
    if dry_run:
        click.echo(f"DRY RUN — would refresh cache (branch={branch})")
        return
    from .._cache import ensure_cache

    root = ensure_cache(branch=branch, force_refresh=True)
    click.echo(f"refreshed cache at {root}")


# -- Introspection ----------------------------------------------------------


@main.command("list-python-apis")
@click.option("-v", "--verbose", count=True, help="-v names, -vv +sigs, -vvv +docs")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
@click.pass_context
def list_python_apis(ctx: click.Context, verbose: int, as_json: bool) -> None:
    """List public Python APIs in scitex-template.

    \b
    Example:
      $ scitex-template list-python-apis
      $ scitex-template list-python-apis -vv
      $ scitex-template list-python-apis --json
    """
    import inspect

    import scitex_template

    as_json = as_json or bool(ctx.obj.get("as_json"))

    names = sorted(getattr(scitex_template, "__all__", []))
    apis = []
    for name in names:
        obj = getattr(scitex_template, name, None)
        if obj is None:
            continue
        entry = {"name": name, "type": type(obj).__name__}
        if callable(obj):
            try:
                entry["signature"] = str(inspect.signature(obj))
            except (TypeError, ValueError):
                pass
        doc = inspect.getdoc(obj) or ""
        if doc:
            entry["doc"] = doc.strip().split("\n")[0]
        apis.append(entry)

    if as_json:
        click.echo(_json.dumps({"module": "scitex_template", "apis": apis}, indent=2))
        return

    click.secho("scitex_template Python APIs", fg="cyan", bold=True)
    for api in apis:
        sig = api.get("signature", "")
        click.echo(f"  {click.style(api['name'], fg='green')}{sig}")
        if verbose >= 2 and api.get("doc"):
            click.echo(f"    {api['doc']}")


# -- Hidden deprecated names and the MCP group (own modules) ---------------
from ._deprecated import DEPRECATED_COMMANDS
from ._mcp import mcp

for _cmd in DEPRECATED_COMMANDS:
    main.add_command(_cmd)
main.add_command(mcp)

# §1a: install-shell-completion + print-shell-completion (canonical leaves)
try:
    from scitex_dev._cli._completion import attach_shell_completion

    attach_shell_completion(main, prog_name="scitex-template")
except ImportError:
    pass


if __name__ == "__main__":
    main()
