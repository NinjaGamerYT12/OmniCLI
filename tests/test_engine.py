"""
Unit tests for OmniCLI core engine and parser.

Validates parsing logic, help-text extraction, command decomposition,
engine execution, and edge-case handling.
"""

from __future__ import annotations

import sys

import pytest

from core.parser import (
    ArgType,
    ScriptArgument,
    parse_command_arguments,
    parse_help_output,
)
from core.engine import ExecutionResult, ScriptEngine


# =====================================================================
# 1. parse_command_arguments – basic decomposition
# =====================================================================

class TestParseCommandArguments:
    """Tests for the raw command-string parser."""

    def test_simple_command_with_long_option(self) -> None:
        """Long options with values are parsed as OPTION type."""
        cmd, args = parse_command_arguments("python train.py --epochs 10")
        assert cmd == "python"
        assert len(args) == 2
        assert args[0].name == "train.py"
        assert args[0].arg_type == ArgType.POSITIONAL
        assert args[1].name == "epochs"
        assert args[1].arg_type == ArgType.OPTION
        assert args[1].default == "10"

    def test_short_flag(self) -> None:
        """Short boolean flags (no value) are parsed as FLAG type."""
        cmd, args = parse_command_arguments("ls -l")
        assert cmd == "ls"
        assert len(args) == 1
        assert args[0].name == "l"
        assert args[0].arg_type == ArgType.FLAG
        assert args[0].short == "-l"

    def test_mixed_arguments(self) -> None:
        """A command mixing positionals, flags, and options."""
        cmd, args = parse_command_arguments(
            "python script.py --output result.csv -v --lr 0.01"
        )
        assert cmd == "python"
        names = [a.name for a in args]
        assert "script.py" in names
        assert "output" in names
        assert "v" in names
        assert "lr" in names

    def test_empty_command(self) -> None:
        """An empty string produces no command or arguments."""
        cmd, args = parse_command_arguments("")
        assert cmd == ""
        assert args == []

    def test_pipeline_parses_first_segment(self) -> None:
        """Only the first segment before a pipe is parsed."""
        cmd, args = parse_command_arguments("cat file.txt | grep error")
        assert cmd == "cat"
        assert len(args) == 1
        assert args[0].name == "file.txt"


# =====================================================================
# 2. parse_help_output – regex extraction from --help text
# =====================================================================

SAMPLE_HELP = """\
Usage: mytool [OPTIONS] INPUT

  A handy tool for processing data.

Options:
  -o, --output FILE         Output file path [default: out.csv]
  -f, --format FORMAT       Output format {json,csv,yaml}
  -v, --verbose             Enable verbose logging
  -n, --num-workers INT     Number of workers (required)
  --dry-run                 Do not write anything
  -h, --help                Show this message and exit.
"""


class TestParseHelpOutput:
    """Tests for the --help text regex parser."""

    def test_discovers_options(self) -> None:
        args = parse_help_output(SAMPLE_HELP)
        assert len(args) >= 4
        names = [a.name for a in args]
        assert "output" in names
        assert "verbose" in names

    def test_extracts_defaults(self) -> None:
        args = parse_help_output(SAMPLE_HELP)
        output_arg = next(a for a in args if a.name == "output")
        assert output_arg.default == "out.csv"

    def test_extracts_choices(self) -> None:
        args = parse_help_output(SAMPLE_HELP)
        fmt_arg = next(a for a in args if a.name == "format")
        assert set(fmt_arg.choices) == {"json", "csv", "yaml"}

    def test_detects_required(self) -> None:
        args = parse_help_output(SAMPLE_HELP)
        nw = next(a for a in args if a.name == "num-workers")
        assert nw.required is True

    def test_flag_type_for_boolean(self) -> None:
        args = parse_help_output(SAMPLE_HELP)
        verbose = next(a for a in args if a.name == "verbose")
        assert verbose.arg_type == ArgType.FLAG


# =====================================================================
# 3. ScriptEngine – integration tests
# =====================================================================

class TestScriptEngine:
    """Tests for the high-level ScriptEngine class."""

    def test_parse_returns_arguments(self) -> None:
        engine = ScriptEngine("echo hello --flag value")
        args = engine.parse()
        assert engine.base_command == "echo"
        assert len(args) >= 1

    def test_run_echo(self) -> None:
        """Running 'echo hello' should succeed and capture stdout."""
        engine = ScriptEngine("echo hello")
        result = engine.run()
        assert result.success
        assert "hello" in result.stdout

    def test_run_failing_command(self) -> None:
        """A command that exits non-zero should report failure."""
        engine = ScriptEngine("python3 -c 'import sys; sys.exit(42)'")
        result = engine.run()
        assert not result.success
        assert result.return_code == 42

    def test_validate_executable_found(self) -> None:
        engine = ScriptEngine("echo test")
        assert engine.validate_executable() is True

    def test_validate_executable_not_found(self) -> None:
        engine = ScriptEngine("nonexistent_binary_xyz123 --help")
        assert engine.validate_executable() is False


# =====================================================================
# 4. ExecutionResult data model
# =====================================================================

class TestExecutionResult:
    def test_success_property(self) -> None:
        r = ExecutionResult(command="ls", return_code=0, stdout="", stderr="")
        assert r.success is True

    def test_failure_property(self) -> None:
        r = ExecutionResult(command="ls", return_code=1, stdout="", stderr="err")
        assert r.success is False


# =====================================================================
# 5. ScriptArgument data model
# =====================================================================

class TestScriptArgument:
    def test_display_name_long(self) -> None:
        a = ScriptArgument(name="output", long="--output")
        assert a.display_name == "--output"

    def test_display_name_short_only(self) -> None:
        a = ScriptArgument(name="v", short="-v")
        assert a.display_name == "-v"

    def test_display_name_fallback(self) -> None:
        a = ScriptArgument(name="file.txt")
        assert a.display_name == "file.txt"
