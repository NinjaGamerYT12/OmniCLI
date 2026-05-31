"""
OmniCLI CLI – Typer-based command-line entry points.

Provides the ``run`` and ``inspect`` sub-commands that power the non-interactive
workflow of OmniCLI.
"""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from core.engine import ScriptEngine

console = Console()
app = typer.Typer(
    name="omnicli",
    help="OmniCLI – Convert any script into an interactive experience.",
    add_completion=False,
)


@app.command()
def run(
    command: str = typer.Argument(..., help="The shell command to execute."),
    cwd: Optional[str] = typer.Option(None, "--cwd", help="Working directory."),
) -> None:
    """Execute a shell command and display its output."""
    engine = ScriptEngine(command)

    if not engine.validate_executable():
        console.print(
            f"[bold red]✘[/bold red] Executable [cyan]{engine.base_command}[/cyan] not found on $PATH."
        )
        raise typer.Exit(code=1)

    console.print(f"[bold green]▶[/bold green] Running: [cyan]{command}[/cyan]\n")
    result = engine.run(cwd=cwd)

    if result.stdout:
        console.print(result.stdout)
    if result.stderr:
        console.print(f"[dim red]{result.stderr}[/dim red]")

    exit_style = "green" if result.success else "red"
    console.print(
        f"\n[bold {exit_style}]Process exited with code {result.return_code}[/bold {exit_style}]"
    )
    raise typer.Exit(code=result.return_code)


@app.command()
def inspect(
    command: str = typer.Argument(..., help="The command to introspect."),
) -> None:
    """Parse a command and display its discovered arguments."""
    engine = ScriptEngine(command)
    args = engine.introspect()

    if not args:
        console.print("[yellow]No arguments discovered.[/yellow]")
        raise typer.Exit()

    table = Table(title=f"Arguments for [cyan]{engine.base_command}[/cyan]")
    table.add_column("Name", style="bold")
    table.add_column("Type", style="magenta")
    table.add_column("Short", style="dim")
    table.add_column("Default", style="green")
    table.add_column("Description")

    for arg in args:
        table.add_row(
            arg.name,
            arg.arg_type.name.lower(),
            arg.short or "",
            arg.default or "",
            arg.description or "",
        )

    console.print(table)
