"""
OmniCLI – Main execution router.

Provides the top-level ``omnicli`` command that dispatches to either:
- The non-interactive CLI (default), or
- The interactive Textual TUI dashboard (``--interactive``).
"""

from __future__ import annotations

import typer
from rich.console import Console

from ui.cli import app as cli_app

console = Console()

main_app = typer.Typer(
    name="omnicli",
    help="OmniCLI – A universal framework that converts CLI scripts into accessible TUIs.",
    add_completion=False,
)


@main_app.command("launch")
def launch(
    interactive: bool = typer.Option(
        False,
        "--interactive",
        "-i",
        help="Launch the Textual TUI dashboard instead of running in CLI mode.",
    ),
    command: str = typer.Argument(
        None,
        help="A shell command to execute immediately (CLI mode only).",
    ),
) -> None:
    """Launch OmniCLI in CLI or interactive TUI mode."""
    if interactive:
        console.print("[bold green]🚀 Launching OmniCLI TUI Dashboard…[/bold green]")
        from ui.tui import launch_tui

        launch_tui()
    else:
        if not command:
            console.print(
                "[yellow]No command provided. Use [bold]--interactive[/bold] to open "
                "the TUI, or pass a command to run.[/yellow]"
            )
            raise typer.Exit(code=1)

        from core.engine import ScriptEngine

        engine = ScriptEngine(command)
        result = engine.run()

        if result.stdout:
            console.print(result.stdout)
        if result.stderr:
            console.print(f"[dim red]{result.stderr}[/dim red]")

        exit_style = "green" if result.success else "red"
        console.print(
            f"\n[bold {exit_style}]Exit code: {result.return_code}[/bold {exit_style}]"
        )
        raise typer.Exit(code=result.return_code)


# Mount the sub-app for direct CLI operations
main_app.add_typer(cli_app, name="cli", help="Direct CLI sub-commands (run, inspect).")


if __name__ == "__main__":
    main_app()
