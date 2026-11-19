#!/usr/bin/env python3
"""CVCreator - Entry point for GUI and CLI modes.

Usage:
    python3 main.py          # Launch GUI (default)
    python3 main.py --cli    # Launch CLI
"""

import sys


def main() -> None:
    """Launch the application based on command-line arguments."""
    if "--cli" in sys.argv:
        from src.cli.commands import cli
        sys.argv.remove("--cli")
        cli()
    else:
        from src.ui.app import run
        run()


if __name__ == "__main__":
    main()
