"""
Unit tests for OmniCLI UI layer (CLI entry points).

Uses Typer's CliRunner to validate the CLI commands without spawning
real subprocesses for Typer itself.
"""

from __future__ import annotations

from typer.testing import CliRunner

from ui.cli import app

runner = CliRunner()


class TestCLIRun:
    """Tests for the 'run' sub-command."""

    def test_run_echo(self) -> None:
        result = runner.invoke(app, ["run", "echo hello"])
        assert result.exit_code == 0
        assert "hello" in result.output

    def test_run_nonexistent_command(self) -> None:
        result = runner.invoke(app, ["run", "nonexistent_cmd_xyz"])
        assert result.exit_code != 0


class TestCLIInspect:
    """Tests for the 'inspect' sub-command."""

    def test_inspect_echo(self) -> None:
        result = runner.invoke(app, ["inspect", "echo --help"])
        # Should complete without crashing
        assert result.exit_code == 0
