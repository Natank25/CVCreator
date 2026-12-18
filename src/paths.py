"""Filesystem locations used by both the GUI and the CLI."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

# Anchored to the project root via the src package.
BASE_DIR = Path(resources.files("src").parent)
DATA_DIR = BASE_DIR / "data"
CONFIGS_DIR = BASE_DIR / "configs"
TEMPLATES_DIR = BASE_DIR / "templates"

PROJECTS_FILE = str(DATA_DIR / "projects.yaml")
PERSONAL_FILE = str(DATA_DIR / "personal.yaml")
DEFAULT_CVS_FILE = str(BASE_DIR / "default_cvs.yaml")
CONFIGS_DIR_PATH = str(CONFIGS_DIR)
TEMPLATES_DIR_PATH = str(TEMPLATES_DIR)
