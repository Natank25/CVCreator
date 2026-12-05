from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from src.models._parsing import require, to_date_str, to_str, to_str_dict, to_str_list


@dataclass
class Education:
    """Represents an educational background entry."""

    institution: str
    degree: str
    start_date: str
    end_date: str = ""
    description: str = ""

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary for serialization."""
        return {
            "institution": self.institution,
            "degree": self.degree,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Education":
        """Create an Education instance from a dictionary."""
        return cls(
            institution=str(require(data, "institution", "Education")),
            degree=str(require(data, "degree", "Education")),
            start_date=to_date_str(require(data, "start_date", "Education")),
            end_date=to_date_str(data.get("end_date")),
            description=to_str(data.get("description")),
        )


@dataclass
class Experience:
    """Represents a work experience entry."""

    company: str
    position: str
    start_date: str
    end_date: str = ""
    description: str = ""

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary for serialization."""
        return {
            "company": self.company,
            "position": self.position,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Experience":
        """Create an Experience instance from a dictionary."""
        return cls(
            company=str(require(data, "company", "Experience")),
            position=str(require(data, "position", "Experience")),
            start_date=to_date_str(require(data, "start_date", "Experience")),
            end_date=to_date_str(data.get("end_date")),
            description=to_str(data.get("description")),
        )


@dataclass
class PersonalInfo:
    """Stores personal details for CV generation."""

    name: str
    contact: Dict[str, str] = field(default_factory=dict)
    summary: str = ""
    skills: Dict[str, List[str]] = field(default_factory=dict)
    languages: List[str] = field(default_factory=list)
    interests: List[str] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    experience: List[Experience] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name,
            "contact": self.contact,
            "summary": self.summary,
            "skills": self.skills,
            "languages": self.languages,
            "interests": self.interests,
            "education": [edu.to_dict() for edu in self.education],
            "experience": [exp.to_dict() for exp in self.experience],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "PersonalInfo":
        """Create a PersonalInfo instance from a dictionary."""
        skills_data = data.get("skills") or {}
        if isinstance(skills_data, list):
            skills = {"Général": to_str_list(skills_data)}
        elif isinstance(skills_data, dict):
            skills = {
                str(section): to_str_list(section_skills)
                for section, section_skills in skills_data.items()
                if isinstance(section_skills, list)
            }
        else:
            skills = {}

        return cls(
            name=str(require(data, "name", "Personal info")),
            contact=to_str_dict(data.get("contact")),
            summary=to_str(data.get("summary")),
            skills=skills,
            languages=to_str_list(data.get("languages")) if isinstance(data.get("languages"), list) else [],
            interests=to_str_list(data.get("interests")) if isinstance(data.get("interests"), list) else [],
            education=[
                Education.from_dict(e) for e in data.get("education") or []
            ],
            experience=[
                Experience.from_dict(e) for e in data.get("experience") or []
            ],
        )
