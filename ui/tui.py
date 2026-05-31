"""
OmniCLI TUI – Textual-based interactive dashboard.

Launches a rich terminal UI with:
- A header branded "OmniCLI Workspace"
- An input field for entering/pasting script commands
- A scrollable output log that streams stdout and stderr in real time
- Keyboard shortcuts for running, clearing, and quitting
"""

from __future__ import annotations

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, Horizontal
from textual.widgets import (
    Footer,
    Header,
    Input,
    RichLog,
    Static,
    Button,
)

from core.engine import ScriptEngine


class OmniCLIDashboard(App[None]):
    """The main OmniCLI Textual application."""

    TITLE = "OmniCLI Workspace"
    SUB_TITLE = "Convert any script into an interactive experience"

    CSS = """
    Screen {
        background: $surface;
    }

    #banner {
        dock: top;
        height: 3;
        content-align: center middle;
        background: $accent;
        color: $text;
        text-style: bold;
        padding: 0 2;
    }

    #input-bar {
        dock: top;
        height: 3;
        padding: 0 1;
    }

    #cmd-input {
        width: 1fr;
    }

    #run-btn {
        width: 12;
        min-width: 12;
    }

    #output-log {
        border: round $accent;
        margin: 1 2;
        height: 1fr;
    }

    #status-bar {
        dock: bottom;
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 2;
    }
    """

    BINDINGS = [
        Binding("ctrl+r", "run_command", "Run", show=True),
        Binding("ctrl+l", "clear_log", "Clear", show=True),
        Binding("ctrl+q", "quit", "Quit", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("⚡ OmniCLI Workspace — paste a command and press Enter", id="banner")
        with Horizontal(id="input-bar"):
            yield Input(placeholder="Enter a shell command…", id="cmd-input")
            yield Button("▶ Run", variant="success", id="run-btn")
        yield RichLog(highlight=True, markup=True, wrap=True, id="output-log")
        yield Static("Ready", id="status-bar")
        yield Footer()

    # -- Event handlers ----------------------------------------------------

    @on(Input.Submitted, "#cmd-input")
    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Trigger execution when the user presses Enter in the input."""
        if event.value.strip():
            self._execute_command(event.value.strip())

    @on(Button.Pressed, "#run-btn")
    def on_run_pressed(self) -> None:
        """Trigger execution when the Run button is clicked."""
        cmd_input = self.query_one("#cmd-input", Input)
        if cmd_input.value.strip():
            self._execute_command(cmd_input.value.strip())

    # -- Actions -----------------------------------------------------------

    def action_run_command(self) -> None:
        cmd_input = self.query_one("#cmd-input", Input)
        if cmd_input.value.strip():
            self._execute_command(cmd_input.value.strip())

    def action_clear_log(self) -> None:
        self.query_one("#output-log", RichLog).clear()
        self._set_status("Log cleared")

    # -- Async worker ------------------------------------------------------

    @work(exclusive=True, thread=True)
    def _execute_command(self, command: str) -> None:
        """Run the command in a background thread, streaming output to the log."""
        log = self.query_one("#output-log", RichLog)
        self._set_status(f"Running: {command}")

        log.write(f"[bold cyan]$ {command}[/bold cyan]")
        log.write("─" * 60)

        engine = ScriptEngine(command)
        result = engine.run()

        if result.stdout:
            for line in result.stdout.splitlines():
                log.write(line)
        if result.stderr:
            for line in result.stderr.splitlines():
                log.write(f"[red]{line}[/red]")

        status_style = "green" if result.success else "red"
        log.write(f"[bold {status_style}]Exit code: {result.return_code}[/bold {status_style}]")
        log.write("")

        exit_label = "✔ Completed" if result.success else "✘ Failed"
        self._set_status(f"{exit_label} (exit {result.return_code})")

    # -- Helpers -----------------------------------------------------------

    def _set_status(self, text: str) -> None:
        self.query_one("#status-bar", Static).update(text)


def launch_tui() -> None:
    """Entry-point helper to launch the TUI dashboard."""
    OmniCLIDashboard().run()
