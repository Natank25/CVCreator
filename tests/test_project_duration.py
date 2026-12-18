import os
import tempfile
import unittest
from pathlib import Path

from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.utils.dates import format_weeks, months_to_weeks, parse_duration_weeks, weeks_to_months
from src.utils.file_io import write_yaml


class ProjectDurationTests(unittest.TestCase):
    def test_format_uses_weeks_below_eight_and_months_from_eight(self) -> None:
        self.assertEqual(format_weeks(1), "1 semaine")
        self.assertEqual(format_weeks(7), "7 semaines")
        self.assertEqual(format_weeks(8), "2 mois")
        self.assertEqual(format_weeks(13), "3 mois")
        self.assertEqual(format_weeks(52), "12 mois")
        self.assertEqual(format_weeks(None), "")
        self.assertEqual(format_weeks(0), "")

    def test_months_round_trip_through_weeks(self) -> None:
        for months in range(2, 37):
            with self.subTest(months=months):
                self.assertEqual(weeks_to_months(months_to_weeks(months)), months)
        self.assertEqual(months_to_weeks(3), 13)

    def test_parse_accepts_weeks_months_and_empty(self) -> None:
        self.assertEqual(parse_duration_weeks("6"), 6)
        self.assertEqual(parse_duration_weeks(" 6 semaines "), 6)
        self.assertEqual(parse_duration_weeks("1 semaine"), 1)
        self.assertEqual(parse_duration_weeks("3 mois"), 13)
        self.assertEqual(parse_duration_weeks("3m"), 13)
        self.assertIsNone(parse_duration_weeks(""))
        self.assertIsNone(parse_duration_weeks("—"))
        for invalid in ("0", "-2", "abc", "3 ans", "2.5 mois"):
            with self.subTest(text=invalid), self.assertRaises(ValueError):
                parse_duration_weeks(invalid)

    def test_duration_round_trips_and_is_omitted_when_unknown(self) -> None:
        project = Project(title="App", description="Short", duration_weeks=6)
        self.assertEqual(Project.from_dict(project.to_dict()), project)
        self.assertNotIn("duration_weeks", Project(title="App", description="Short").to_dict())
        with self.assertRaises(ValueError):
            Project.from_dict({"title": "App", "description": "Short", "duration_weeks": "6"})

    def test_service_saves_edits_and_validates_duration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "projects.yaml")
            write_yaml(path, {"projects": []})
            service = ProjectService(path)
            service.add_project(Project(title="App", description="Short", duration_weeks=4))
            self.assertEqual(service.get_project("App").duration_weeks, 4)

            service.edit_project("App", duration_weeks=None)
            self.assertIsNone(service.get_project("App").duration_weeks)

            with self.assertRaises(ValueError):
                service.edit_project("App", duration_weeks=0)
            with self.assertRaises(ValueError):
                service.add_project(Project(title="Other", description="Short", duration_weeks=-1))

    def test_built_in_templates_prefer_explicit_duration(self) -> None:
        templates = Path(__file__).resolve().parents[1] / "templates"
        template_service = TemplateService(str(templates))
        personal = PersonalInfo(name="Test Person")
        dated = Project(
            title="App", description="Short",
            start_date="01-2024", end_date="01-2025", duration_weeks=6,
        )
        undated = Project(title="App", description="Short", duration_weeks=13)

        for template_name in ("minimal", "detailed", "editorial", "ats"):
            with self.subTest(template=template_name):
                rendered = template_service.render(template_name, personal, [dated])
                self.assertIn("6 semaines", rendered)
                self.assertNotIn("1 an", rendered)
                self.assertIn("3 mois", template_service.render(template_name, personal, [undated]))


if __name__ == "__main__":
    unittest.main()
