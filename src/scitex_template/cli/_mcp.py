"""`scitex-template mcp ...` command group."""

from __future__ import annotations

import json as _json

import click


@click.group(invoke_without_command=True)
@click.pass_context
def mcp(ctx: click.Context) -> None:
    """MCP (Model Context Protocol) server commands."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@mcp.command("start")
@click.option("--dry-run", is_flag=True, help="Print launch plan without starting.")
@click.option(
    "-y", "--yes", is_flag=True, help="Suppress interactive confirmation (assume yes)."
)
def mcp_start(dry_run: bool, yes: bool) -> None:
    """Start the scitex-template MCP server.

    \b
    Example:
      $ scitex-template mcp start
      $ scitex-template mcp start --dry-run
    """
    if dry_run:
        click.echo("DRY RUN — would start scitex-template MCP server (stdio transport)")
        return
    from scitex_template.mcp_server import main as mcp_main

    mcp_main()


@mcp.command("list-tools")
@click.option("-v", "--verbose", count=True, help="Verbosity: -v +desc, -vv full doc")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
@click.pass_context
def mcp_list_tools(ctx: click.Context, verbose: int, as_json: bool) -> None:
    """List available MCP tools.

    \b
    Example:
      $ scitex-template mcp list-tools
      $ scitex-template mcp list-tools -vv
      $ scitex-template mcp list-tools --json
    """
    from scitex_template._mcp.tool_schemas import get_tool_schemas

    as_json = as_json or bool(ctx.obj.get("as_json"))

    tools = get_tool_schemas()

    if as_json:
        payload = {
            "total": len(tools),
            "tools": [
                {
                    "name": getattr(t, "name", str(t)),
                    "description": getattr(t, "description", "") or "",
                }
                for t in tools
            ],
        }
        click.echo(_json.dumps(payload, indent=2))
        return

    click.secho(f"scitex-template MCP: {len(tools)} tools", fg="cyan", bold=True)
    for t in sorted(tools, key=lambda x: getattr(x, "name", str(x))):
        name = getattr(t, "name", str(t))
        desc = getattr(t, "description", "") or ""
        click.echo(f"  {name}")
        if verbose >= 1 and desc:
            line = desc.split("\n")[0] if verbose == 1 else desc.strip()
            click.echo(f"    {line}")


@mcp.command("doctor")
def mcp_doctor() -> None:
    """Check MCP server dependencies.

    \b
    Example:
      $ scitex-template mcp doctor
    """
    click.secho("Checking MCP dependencies...", fg="cyan")

    try:
        import fastmcp

        click.secho("  OK ", fg="green", nl=False)
        click.echo(f"fastmcp {fastmcp.__version__}")
    except ImportError:
        click.secho("  NG ", fg="red", nl=False)
        click.echo("fastmcp not installed")
        click.echo("     Install: pip install scitex-template[mcp]")
        return

    try:
        from scitex_template._mcp.tool_schemas import get_tool_schemas

        n_tools = len(get_tool_schemas())
        click.secho("  OK ", fg="green", nl=False)
        click.echo(f"scitex-template MCP server ({n_tools} tools)")
    except Exception as exc:
        click.secho("  NG ", fg="red", nl=False)
        click.echo(f"MCP server error: {exc}")
        return

    click.secho("\nMCP server ready.", fg="green")
    click.echo("Run: scitex-template mcp start")


@mcp.command("install")
@click.option("--claude-code", is_flag=True, help="Show Claude Code config.")
def mcp_install(claude_code: bool) -> None:
    """Show MCP installation instructions.

    \b
    Example:
      $ scitex-template mcp install
      $ scitex-template mcp install --claude-code
    """
    if claude_code:
        click.secho("Add to Claude Code MCP config:", fg="cyan")
        click.echo()
        click.echo('  "scitex-template": {')
        click.echo('    "command": "scitex-template",')
        click.echo('    "args": ["mcp", "start"]')
        click.echo("  }")
        return

    click.secho("scitex-template MCP Server Installation", fg="cyan", bold=True)
    click.echo("=" * 40)
    click.echo()
    click.echo("1. Install: pip install scitex-template[mcp]")
    click.echo("2. Config:  scitex-template mcp install --claude-code")
    click.echo("3. Test:    scitex-template mcp doctor")
