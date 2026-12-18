#!/usr/bin/env python3
"""CVCreator - Entry point for GUI and CLI modes.

Usage:
    python3 main.py              # Launch GUI (default)
    python3 main.py --cli        # Launch CLI
    python3 main.py -h, --help   # Show this help
    python3 main.py --cli -h     # Show CLI commands help
"""

import sys

USAGE = """\
Usage: main.py [--cli [COMMAND] [ARGS]...] [-h | --help]

CVCreator - generate tailored CVs from your project library.

Options:
  --cli       Run the command-line interface instead of the GUI.
              Use 'main.py --cli --help' to list CLI commands.
  -h, --help  Show this message and exit.

Without options, the graphical interface is launched.
"""


def main() -> None:
    """Launch the application based on command-line arguments."""
    if "--cli" in sys.argv:
        from src.cli.commands import cli
        sys.argv.remove("--cli")
        cli()
    elif "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
        print(USAGE, end="")
    else:
        from src.ui.app import run
        run()


if __name__ == "__main__":
    main()
