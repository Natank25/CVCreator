import unittest
from pathlib import Path

from src.models.personal import PersonalInfo
from src.services.template_service import TemplateService


class PersonalSkillsTest(unittest.TestCase):
    def test_skill_subsections_round_trip(self) -> None:
        sections = {
            "Programming Languages": ["Python", "JavaScript"],
            "Tools": ["Docker"],
        }

        personal = PersonalInfo.from_dict(
            {"name": "Test Person", "skills": sections}
        )

        self.assertEqual(personal.skills, sections)
        self.assertEqual(personal.to_dict()["skills"], sections)

    def test_flat_skills_are_loaded_as_general_subsection(self) -> None:
        personal = PersonalInfo.from_dict(
            {"name": "Test Person", "skills": ["Python", "Docker"]}
        )

        self.assertEqual(personal.skills, {"Général": ["Python", "Docker"]})

    def test_languages_and_interests_round_trip_as_string_lists(self) -> None:
        languages = ["French", "English"]
        interests = ["Photography", "Hiking"]
        personal = PersonalInfo.from_dict(
            {
                "name": "Test Person",
                "languages": languages,
                "interests": interests,
            }
        )

        self.assertEqual(personal.languages, languages)
        self.assertEqual(personal.interests, interests)
        self.assertEqual(personal.to_dict()["languages"], languages)
        self.assertEqual(personal.to_dict()["interests"], interests)

    def test_languages_and_interests_default_to_empty_lists(self) -> None:
        personal = PersonalInfo.from_dict({"name": "Test Person"})

        self.assertEqual(personal.languages, [])
        self.assertEqual(personal.interests, [])

    def test_built_in_templates_render_personal_content(self) -> None:
        personal = PersonalInfo(
            name="Test Person",
            skills={
                "Programming Languages": ["Python", "JavaScript"],
                "Tools": ["Docker"],
            },
            languages=["French", "English"],
            interests=["Photography", "Hiking"],
        )
        templates = Path(__file__).resolve().parents[1] / "templates"
        template_service = TemplateService(str(templates))

        for template_name in ("minimal", "detailed", "ats"):
            with self.subTest(template=template_name):
                rendered = template_service.render(template_name, personal, [])
                for text in (
                    "Programming Languages",
                    "Python",
                    "JavaScript",
                    "Tools",
                    "Docker",
                    "Langues",
                    "French",
                    "English",
                    "Centres d’intérêt",
                    "Photography",
                    "Hiking",
                ):
                    self.assertIn(text, rendered)


if __name__ == "__main__":
    unittest.main()