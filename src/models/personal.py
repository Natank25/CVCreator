from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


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
            institution=str(data["institution"]),
            degree=str(data["degree"]),
            start_date=str(data["start_date"]),
            end_date=str(data.get("end_date", "")),
            description=str(data.get("description", "")),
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
            company=str(data["company"]),
            position=str(data["position"]),
            start_date=str(data["start_date"]),
            end_date=str(data.get("end_date", "")),
            description=str(data.get("description", "")),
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
        skills_data = data.get("skills", {})
        if isinstance(skills_data, list):
            skills = {"Général": [str(skill) for skill in skills_data]}
        elif isinstance(skills_data, dict):
            skills = {
                str(section): [str(skill) for skill in section_skills]
                for section, section_skills in skills_data.items()
                if isinstance(section_skills, list)
            }
        else:
            skills = {}

        languages_data = data.get("languages", [])
        languages = (
            [str(language) for language in languages_data]
            if isinstance(languages_data, list)
            else []
        )
        interests_data = data.get("interests", [])
        interests = (
            [str(interest) for interest in interests_data]
            if isinstance(interests_data, list)
            else []
        )

        return cls(
            name=str(data["name"]),
            contact={str(k): str(v) for k, v in data.get("contact", {}).items()},
            summary=str(data.get("summary", "")),
            skills=skills,
            languages=languages,
            interests=interests,
            education=[
                Education.from_dict(e) for e in data.get("education", [])
            ],
            experience=[
                Experience.from_dict(e) for e in data.get("experience", [])
            ],
        )
