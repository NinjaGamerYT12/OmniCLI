"""
OmniCLI Parser – Argument and flag extraction from shell commands and scripts.

This module provides utilities for introspecting command-line tools by parsing
their ``--help`` output and decomposing raw command strings into structured
argument objects that the UI layer can render as interactive form fields.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List, Optional


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

class ArgType(Enum):
    """Classification of a parsed argument."""
    POSITIONAL = auto()
    FLAG = auto()          # boolean flag (e.g. --verbose)
    OPTION = auto()        # key-value option (e.g. --output FILE)


@dataclass
class ScriptArgument:
    """A single parsed argument / flag extracted from a command."""

    name: str
    arg_type: ArgType = ArgType.POSITIONAL
    short: Optional[str] = None          # e.g. "-v"
    long: Optional[str] = None           # e.g. "--verbose"
    description: str = ""
    default: Optional[str] = None
    required: bool = False
    choices: List[str] = field(default_factory=list)

    # Convenience ---------------------------------------------------------
    @property
    def display_name(self) -> str:
        """Human-friendly label for the argument."""
        return self.long or self.short or self.name


# ---------------------------------------------------------------------------
# Help-text parser
# ---------------------------------------------------------------------------

# Regex that captures lines formatted as:
#   -s, --long-name <VALUE>   Description text
_OPTION_RE = re.compile(
    r"^\s+"                           # leading whitespace
    r"(?P<short>-[a-zA-Z0-9])?"       # optional short flag
    r"(?:,?\s*)?"                      # optional comma + space
    r"(?P<long>--[a-zA-Z0-9][-a-zA-Z0-9_]*)?"  # optional long flag
    r"(?:\s+(?P<meta>[A-Z_]+))?"      # optional meta-var (e.g. FILE)
    r"\s{2,}"                         # at least 2 spaces before description
    r"(?P<desc>.+)",                  # description
    re.MULTILINE,
)

_DEFAULT_RE = re.compile(r"\[default:\s*(.+?)\]", re.IGNORECASE)
_CHOICES_RE = re.compile(r"\{(.+?)\}")


def parse_help_output(help_text: str) -> List[ScriptArgument]:
    """Parse a ``--help`` output string and return a list of `ScriptArgument`s.

    The parser recognises the conventional formatting used by *argparse*,
    *click*, and *typer* help screens.

    Parameters
    ----------
    help_text:
        The raw standard-output captured from ``<cmd> --help``.

    Returns
    -------
    list[ScriptArgument]
        Structured arguments extracted from the help text.
    """
    results: List[ScriptArgument] = []

    for match in _OPTION_RE.finditer(help_text):
        short = match.group("short")
        long = match.group("long")
        meta = match.group("meta")
        desc = match.group("desc").strip()

        # Determine type
        if meta:
            arg_type = ArgType.OPTION
        elif long and not meta:
            arg_type = ArgType.FLAG
        else:
            arg_type = ArgType.OPTION if short else ArgType.POSITIONAL

        # Extract default value from description
        default_match = _DEFAULT_RE.search(desc)
        default = default_match.group(1) if default_match else None

        # Extract choices from description  e.g.  {json,csv,yaml}
        choices_match = _CHOICES_RE.search(desc)
        choices = (
            [c.strip() for c in choices_match.group(1).split(",")]
            if choices_match
            else []
        )

        name = (long or short or meta or "unknown").lstrip("-")
        required = "required" in desc.lower()

        results.append(
            ScriptArgument(
                name=name,
                arg_type=arg_type,
                short=short,
                long=long,
                description=desc,
                default=default,
                required=required,
                choices=choices,
            )
        )

    return results


# ---------------------------------------------------------------------------
# Raw command string parser
# ---------------------------------------------------------------------------

def parse_command_arguments(command: str) -> tuple[str, List[ScriptArgument]]:
    """Split a raw command string into the base command and its arguments.

    Examples
    --------
    >>> cmd, args = parse_command_arguments("python train.py --epochs 10 -v")
    >>> cmd
    'python'
    >>> [a.name for a in args]
    ['train.py', 'epochs', 'v']

    Parameters
    ----------
    command:
        A shell command string (may contain pipes, but only the first
        segment is parsed).

    Returns
    -------
    tuple[str, list[ScriptArgument]]
        The base executable and a list of extracted arguments.
    """
    if not command or not command.strip():
        return ("", [])

    # Only parse the first pipeline segment
    first_segment = command.split("|")[0].strip()
    tokens = shlex.split(first_segment)

    if not tokens:
        return ("", [])

    base_command = tokens[0]
    args: List[ScriptArgument] = []
    i = 1

    while i < len(tokens):
        token = tokens[i]

        if token.startswith("--"):
            # Long option
            name = token.lstrip("-")
            # Peek ahead for a value
            if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                args.append(
                    ScriptArgument(
                        name=name,
                        arg_type=ArgType.OPTION,
                        long=token,
                        default=tokens[i + 1],
                    )
                )
                i += 2
            else:
                args.append(
                    ScriptArgument(name=name, arg_type=ArgType.FLAG, long=token)
                )
                i += 1

        elif token.startswith("-") and len(token) == 2:
            # Short option
            name = token.lstrip("-")
            if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                args.append(
                    ScriptArgument(
                        name=name,
                        arg_type=ArgType.OPTION,
                        short=token,
                        default=tokens[i + 1],
                    )
                )
                i += 2
            else:
                args.append(
                    ScriptArgument(name=name, arg_type=ArgType.FLAG, short=token)
                )
                i += 1

        else:
            # Positional argument
            args.append(
                ScriptArgument(name=token, arg_type=ArgType.POSITIONAL)
            )
            i += 1

    return (base_command, args)
