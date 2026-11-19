from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


def read_yaml(file_path: str) -> Dict[str, Any]:
    """Read and parse a YAML file.

    Args:
        file_path: Path to the YAML file.

    Returns:
        Parsed dictionary from the YAML file.

    Raises:
        FileNotFoundError: If the file does not exist.
        yaml.YAMLError: If the file contains invalid YAML.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"YAML file not found: {file_path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if data is not None else {}


def write_yaml(file_path: str, data: Dict[str, Any]) -> None:
    """Write data to a YAML file.

    Args:
        file_path: Path to the output YAML file.
        data: Dictionary to serialize.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def read_json(file_path: str) -> Dict[str, Any]:
    """Read and parse a JSON file.

    Args:
        file_path: Path to the JSON file.

    Returns:
        Parsed dictionary from the JSON file.

    Raises:
        FileNotFoundError: If the file does not exist.
        json.JSONDecodeError: If the file contains invalid JSON.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(file_path: str, data: Dict[str, Any]) -> None:
    """Write data to a JSON file.

    Args:
        file_path: Path to the output JSON file.
        data: Dictionary to serialize.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def write_text(file_path: str, content: str) -> None:
    """Write raw text content to a file.

    Args:
        file_path: Path to the output file.
        content: Text content to write.
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def ensure_directory(directory: str) -> None:
    """Ensure a directory exists, creating it if necessary.

    Args:
        directory: Path to the directory.
    """
    Path(directory).mkdir(parents=True, exist_ok=True)


def list_yaml_files(directory: str) -> list[str]:
    """List all YAML files in a directory.

    Args:
        directory: Path to the directory.

    Returns:
        List of YAML file paths.
    """
    path = Path(directory)
    if not path.exists():
        return []
    return [str(f) for f in path.glob("*.yaml") if f.is_file()]
