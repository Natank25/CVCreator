from __future__ import annotations

import logging
import os
from dataclasses import replace
from pathlib import Path
from typing import List, Optional, Tuple

from src.models.config import CVConfig
from src.utils.file_io import list_yaml_files, read_yaml, write_yaml

logger = logging.getLogger(__name__)

# Characters that cannot appear in a config name because it doubles as a filename.
_FORBIDDEN_NAME_CHARS = set('/\\:*?"<>|') | {chr(code) for code in range(32)}


def validate_config_name(name: str) -> str:
    """Return the cleaned config name, or raise ValueError if it is unusable."""
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Le nom de la configuration ne peut pas être vide.")
    if cleaned in (".", "..") or cleaned.startswith("."):
        raise ValueError("Le nom de la configuration ne peut pas commencer par un point.")
    if any(char in _FORBIDDEN_NAME_CHARS for char in cleaned):
        raise ValueError(
            "Le nom de la configuration ne peut pas contenir les caractères / \\ : * ? \" < > |."
        )
    return cleaned


class ConfigService:
    """Handles CRUD operations for saved CV configurations.

    Each configuration is stored as one YAML file in the configs directory.
    The file is normally named after the config, but files whose stem differs
    from the ``name`` field inside are still found and updated in place.

    Single responsibility: configuration persistence only.
    """

    def __init__(self, configs_dir: str) -> None:
        self._configs_dir = configs_dir
        self.load_errors: List[Tuple[str, str]] = []

    def _entries(self) -> List[Tuple[str, CVConfig]]:
        """Load (path, config) pairs, recording unreadable files in load_errors."""
        entries: List[Tuple[str, CVConfig]] = []
        errors: List[Tuple[str, str]] = []
        for path in list_yaml_files(self._configs_dir):
            try:
                data = read_yaml(path)
                if not data:
                    continue
                entries.append((path, CVConfig.from_dict(data)))
            except Exception as exc:  # noqa: BLE001 - report and keep loading others
                logger.warning("Skipping unreadable config %s: %s", path, exc)
                errors.append((os.path.basename(path), str(exc)))
        self.load_errors = errors
        return entries

    def _paths_for(self, name: str) -> List[str]:
        """Return every file that stores the config called ``name``."""
        key = name.strip().casefold()
        return [path for path, config in self._entries() if config.name.strip().casefold() == key]

    def list_configs(self) -> List[CVConfig]:
        """List all readable configs, sorted by name (case-insensitive)."""
        configs = [config for _, config in self._entries()]
        return sorted(configs, key=lambda config: config.name.casefold())

    def get_config(self, name: str) -> Optional[CVConfig]:
        """Return the config called ``name`` (case-insensitive), or None."""
        key = name.strip().casefold()
        for config in self.list_configs():
            if config.name.strip().casefold() == key:
                return config
        return None

    def save_config(self, config: CVConfig, previous_name: Optional[str] = None) -> CVConfig:
        """Create or update a config.

        Args:
            config: The config to write.
            previous_name: Name of the config being edited, if any. Pass it when
                renaming so the old file is replaced instead of duplicated.

        Returns:
            The saved config (with its name cleaned).

        Raises:
            ValueError: If the name is invalid or already used by another config.
        """
        name = validate_config_name(config.name)
        if name != config.name:
            config = replace(config, name=name)

        entries = self._entries()
        previous_key = previous_name.strip().casefold() if previous_name else None
        old_paths = [
            path for path, existing in entries
            if previous_key is not None and existing.name.strip().casefold() == previous_key
        ]
        for path, existing in entries:
            if path in old_paths:
                continue
            if existing.name.strip().casefold() == name.casefold():
                raise ValueError(f"Une configuration nommée '{name}' existe déjà.")

        new_path = str(Path(self._configs_dir) / f"{name}.yaml")
        if os.path.exists(new_path) and new_path not in old_paths:
            raise ValueError(
                f"Le fichier '{os.path.basename(new_path)}' existe déjà dans le dossier des configurations."
            )

        # Write the new file first so a failure never loses the old config.
        write_yaml(new_path, config.to_dict())
        for old_path in old_paths:
            if os.path.abspath(old_path) != os.path.abspath(new_path):
                os.remove(old_path)
        return config

    def delete_config(self, name: str) -> bool:
        """Delete the config called ``name``. Returns True if a file was removed."""
        paths = self._paths_for(name)
        for path in paths:
            os.remove(path)
        return bool(paths)
