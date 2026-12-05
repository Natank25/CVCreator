from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List

import yaml

YAML_SUFFIXES = (".yaml", ".yml")


def read_yaml(file_path: str) -> Dict[str, Any]:
    """Read and parse a YAML file whose root is a mapping.

    Args:
        file_path: Path to the YAML file.

    Returns:
        Parsed dictionary from the YAML file (empty if the file is empty).

    Raises:
        FileNotFoundError: If the file does not exist.
        yaml.YAMLError: If the file contains invalid YAML.
        ValueError: If the YAML root is not a mapping.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"YAML file not found: {file_path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{file_path}: the YAML root must be a mapping")
    return data


def write_yaml(file_path: str, data: Dict[str, Any]) -> None:
    """Write data to a YAML file atomically.

    Args:
        file_path: Path to the output YAML file.
        data: Dictionary to serialize.
    """
    content = yaml.safe_dump(
        data, default_flow_style=False, allow_unicode=True, sort_keys=False
    )
    write_text(file_path, content)


def write_text(file_path: str, content: str) -> None:
    """Write text to a file atomically.

    The content is written to a temporary file in the same directory, then
    moved over the target, so a crash mid-write never leaves a truncated file.

    Args:
        file_path: Path to the output file.
        content: Text content to write.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            os.chmod(tmp_path, path.stat().st_mode & 0o777)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
        raise


def list_yaml_files(directory: str) -> List[str]:
    """List all YAML files (.yaml and .yml) in a directory, sorted by name.

    Args:
        directory: Path to the directory.

    Returns:
        List of YAML file paths.
    """
    path = Path(directory)
    if not path.is_dir():
        return []
    return sorted(
        str(f) for f in path.iterdir()
        if f.is_file() and f.suffix.lower() in YAML_SUFFIXES
    )
