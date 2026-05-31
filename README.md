<p align="center">
  <strong>⚡ OmniCLI</strong><br>
  <em>A universal framework that converts standard command-line scripts into accessible Terminal User Interfaces.</em>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#installation">Installation</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#testing">Testing</a> •
  <a href="#license">License</a>
</p>

---

## Features

- **Script Introspection** — Automatically discovers flags, options, and positional arguments from any CLI tool's `--help` output.
- **Interactive TUI Dashboard** — A rich, Textual-powered terminal UI with real-time stdout/stderr streaming, branded header, and keyboard shortcuts.
- **CLI Mode** — Execute and inspect commands directly from the terminal without entering the TUI.
- **Pipeline-Aware Parsing** — Intelligently handles piped commands by parsing the first segment.
- **Async Streaming** — Stream subprocess output line-by-line via async callbacks for responsive UIs.
- **Zero Configuration** — Point OmniCLI at any script and it works immediately.

## Installation

### Prerequisites

- **Python 3.10+**
- **macOS** (Intel x86_64 — fully tested)

### Setup

```bash
# Clone the repository
git clone https://github.com/<your-username>/OmniCLI.git
cd OmniCLI

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Launch the Interactive TUI

```bash
python main.py launch --interactive
```

This opens a full-screen terminal dashboard where you can:
- Paste any shell command into the input field
- Press **Enter** or click **▶ Run** to execute
- Watch stdout/stderr stream into the scrollable log in real time
- Use **Ctrl+L** to clear the log, **Ctrl+Q** to quit

### Run a Command Directly (CLI Mode)

```bash
# Execute a command
python main.py launch "echo Hello, OmniCLI!"

# Inspect a command's arguments
python main.py cli inspect "python3 --help"

# Run via the CLI sub-command
python main.py cli run "ls -la"
```

### Python API

```python
from core.engine import ScriptEngine

engine = ScriptEngine("python train.py --epochs 10 --lr 0.001")

# Parse the command string
args = engine.parse()
for arg in args:
    print(f"{arg.name} ({arg.arg_type.name}): {arg.default}")

# Execute and capture output
result = engine.run()
print(result.stdout)
print(f"Exit code: {result.return_code}")
```

## Architecture

```
OmniCLI/
├── core/
│   ├── __init__.py          # Public API re-exports
│   ├── engine.py            # ScriptEngine: parse, introspect, run, run_async
│   └── parser.py            # Regex-based --help parser & shlex command decomposer
├── ui/
│   ├── __init__.py
│   ├── cli.py               # Typer CLI commands: run, inspect
│   └── tui.py               # Textual dashboard with streaming output
├── tests/
│   ├── __init__.py
│   ├── test_engine.py       # 20 unit tests for core logic
│   └── test_ui.py           # 3 integration tests for CLI layer
├── main.py                  # Entry-point router (--interactive flag)
├── requirements.txt
├── README.md
└── .gitignore
```

### Core Components

| Component | Responsibility |
|---|---|
| `ScriptEngine` | Orchestrates parsing, `--help` introspection, sync/async execution |
| `parse_command_arguments()` | Decomposes raw command strings via `shlex` |
| `parse_help_output()` | Extracts structured args from `--help` text via regex |
| `OmniCLIDashboard` | Full Textual TUI with input, streaming log, status bar |
| `cli.py` | Typer commands for headless operation |

## Testing

```bash
# Activate the virtual environment
source venv/bin/activate

# Run all tests with verbose output
python -m pytest tests/ -v

# Run with coverage (install pytest-cov first)
python -m pytest tests/ --cov=core --cov=ui -v
```

All **23 tests** cover:
- Command string parsing (positionals, flags, options, pipelines, edge cases)
- `--help` output extraction (defaults, choices, required markers, types)
- Engine execution (success, failure, exit codes)
- Data model properties
- CLI integration via Typer's `CliRunner`

## Tech Stack

| Technology | Role |
|---|---|
| [Typer](https://typer.tiangolo.com/) | CLI framework and argument handling |
| [Textual](https://textual.textualize.io/) | Terminal User Interface framework |
| [Rich](https://rich.readthedocs.io/) | Terminal formatting and tables |
| [pytest](https://pytest.org/) | Test framework |

## License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ by the OmniCLI contributors.
</p>
