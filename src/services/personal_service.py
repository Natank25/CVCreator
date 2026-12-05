from __future__ import annotations

from typing import Optional

from src.models.personal import PersonalInfo
from src.utils.file_io import read_yaml, write_yaml


class PersonalService:
    """Loads and saves the personal information file.

    Single responsibility: personal data persistence only.
    """

    def __init__(self, personal_file: str) -> None:
        self._personal_file = personal_file

    def load(self) -> PersonalInfo:
        """Load personal info.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is empty or does not match the schema.
            yaml.YAMLError: If the file is not valid YAML.
        """
        data = read_yaml(self._personal_file)
        if not data:
            raise ValueError(f"{self._personal_file} is empty")
        return PersonalInfo.from_dict(data)

    def load_optional(self) -> Optional[PersonalInfo]:
        """Load personal info, returning None only when the file is missing or empty.

        Parse and schema errors are still raised so callers can report them.
        """
        try:
            data = read_yaml(self._personal_file)
        except FileNotFoundError:
            return None
        if not data:
            return None
        return PersonalInfo.from_dict(data)

    def save(self, personal: PersonalInfo) -> None:
        """Write personal info, preserving unknown root-level keys in the file."""
        try:
            data = read_yaml(self._personal_file)
        except FileNotFoundError:
            data = {}
        data.update(personal.to_dict())
        write_yaml(self._personal_file, data)
