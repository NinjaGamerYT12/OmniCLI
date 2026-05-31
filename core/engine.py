"""
OmniCLI Engine – Core logic for introspecting and executing scripts.

The :class:`ScriptEngine` orchestrates the full lifecycle:

1. Accept a shell command or script path.
2. Optionally introspect it via ``--help`` to discover arguments.
3. Execute the command as a subprocess, streaming stdout/stderr in real time
   via user-supplied callbacks.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional

from core.parser import ScriptArgument, parse_command_arguments, parse_help_output


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class ExecutionResult:
    """Container for the result of a completed subprocess execution."""

    command: str
    return_code: int
    stdout: str
    stderr: str

    @property
    def success(self) -> bool:
        return self.return_code == 0


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class ScriptEngine:
    """High-level API for parsing, introspecting, and running CLI scripts.

    Parameters
    ----------
    command:
        The raw command string to operate on (e.g. ``"python train.py --lr 0.01"``).
    """

    def __init__(self, command: str) -> None:
        self._raw_command = command
        self._base_command: str = ""
        self._arguments: List[ScriptArgument] = []
        self._parsed = False

    # -- Properties --------------------------------------------------------

    @property
    def raw_command(self) -> str:
        return self._raw_command

    @property
    def base_command(self) -> str:
        if not self._parsed:
            self.parse()
        return self._base_command

    @property
    def arguments(self) -> List[ScriptArgument]:
        if not self._parsed:
            self.parse()
        return list(self._arguments)

    # -- Parsing -----------------------------------------------------------

    def parse(self) -> List[ScriptArgument]:
        """Parse the raw command string into base command + arguments."""
        self._base_command, self._arguments = parse_command_arguments(
            self._raw_command
        )
        self._parsed = True
        return list(self._arguments)

    def introspect(self) -> List[ScriptArgument]:
        """Run ``<base_command> --help`` and parse the output for arguments.

        Falls back to :meth:`parse` if the help invocation fails.

        Returns
        -------
        list[ScriptArgument]
            Arguments discovered from the help text.
        """
        if not self._parsed:
            self.parse()

        executable = self._base_command
        if not shutil.which(executable):
            return self._arguments

        try:
            result = subprocess.run(
                [executable, "--help"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            help_text = result.stdout or result.stderr
            if help_text:
                discovered = parse_help_output(help_text)
                if discovered:
                    self._arguments = discovered
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass  # Graceful degradation – keep manually parsed args

        return list(self._arguments)

    # -- Execution (sync) --------------------------------------------------

    def run(
        self,
        extra_args: Optional[List[str]] = None,
        cwd: Optional[str] = None,
        env: Optional[dict[str, str]] = None,
    ) -> ExecutionResult:
        """Execute the command synchronously and return an :class:`ExecutionResult`.

        Parameters
        ----------
        extra_args:
            Additional arguments to append to the command.
        cwd:
            Working directory for the subprocess.
        env:
            Environment variable overrides (merged with ``os.environ``).
        """
        cmd = self._raw_command
        if extra_args:
            cmd += " " + " ".join(extra_args)

        run_env = dict(os.environ)
        if env:
            run_env.update(env)

        proc = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd,
            env=run_env,
        )
        return ExecutionResult(
            command=cmd,
            return_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
        )

    # -- Execution (async / streaming) -------------------------------------

    async def run_async(
        self,
        on_stdout: Optional[Callable[[str], None]] = None,
        on_stderr: Optional[Callable[[str], None]] = None,
        extra_args: Optional[List[str]] = None,
        cwd: Optional[str] = None,
    ) -> ExecutionResult:
        """Execute the command asynchronously, streaming output line-by-line.

        Parameters
        ----------
        on_stdout / on_stderr:
            Callbacks invoked for each line of stdout / stderr respectively.
        extra_args:
            Additional arguments to append.
        cwd:
            Working directory for the subprocess.
        """
        cmd = self._raw_command
        if extra_args:
            cmd += " " + " ".join(extra_args)

        proc = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
        )

        stdout_lines: list[str] = []
        stderr_lines: list[str] = []

        async def _read_stream(
            stream: asyncio.StreamReader,
            collector: list[str],
            callback: Optional[Callable[[str], None]],
        ) -> None:
            async for raw_line in stream:
                line = raw_line.decode(errors="replace").rstrip("\n")
                collector.append(line)
                if callback:
                    callback(line)

        assert proc.stdout is not None
        assert proc.stderr is not None

        await asyncio.gather(
            _read_stream(proc.stdout, stdout_lines, on_stdout),
            _read_stream(proc.stderr, stderr_lines, on_stderr),
        )

        return_code = await proc.wait()

        return ExecutionResult(
            command=cmd,
            return_code=return_code,
            stdout="\n".join(stdout_lines),
            stderr="\n".join(stderr_lines),
        )

    # -- Utilities ---------------------------------------------------------

    def validate_executable(self) -> bool:
        """Return ``True`` if the base command is found on ``$PATH``."""
        if not self._parsed:
            self.parse()
        return shutil.which(self._base_command) is not None

    def __repr__(self) -> str:
        return f"ScriptEngine(command={self._raw_command!r})"
