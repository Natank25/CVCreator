import unittest

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.cv_builder import CVBuilder
from src.services.filter_service import FilterService


def _titles(projects):
    return [project.title for project in projects]


class FilterServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.filter = FilterService()
        self.projects = [
            Project("Old", "d", tags=["Web"], start_date="15-03-2023", end_date="01-06-2023"),
            Project("New", "d", tags=["api"], start_date="01-2025", end_date="06-2025"),
            Project("Ongoing", "d", tags=["web", "api"], start_date="01-02-2025"),
            Project("Undated", "d", tags=["misc"]),
        ]

    def test_tags_match_any_tag_case_insensitively(self) -> None:
        self.assertEqual(_titles(self.filter.filter_by_tags(self.projects, ["WEB"])), ["Old", "Ongoing"])
        self.assertEqual(_titles(self.filter.filter_by_tags(self.projects, [])), _titles(self.projects))

    def test_date_range_compares_real_dates(self) -> None:
        # Regression: DD-MM-YYYY strings used to be compared as text.
        result = self.filter.filter_by_date_range(self.projects, {"start": "01-01-2025"})
        self.assertEqual(_titles(result), ["New", "Ongoing"])

    def test_date_range_end_keeps_ongoing_projects(self) -> None:
        result = self.filter.filter_by_date_range(self.projects, {"end": "31-12-2023"})
        self.assertEqual(_titles(result), ["Old", "Ongoing"])

    def test_empty_range_keeps_everything(self) -> None:
        self.assertEqual(len(self.filter.filter_by_date_range(self.projects, None)), 4)
        self.assertEqual(len(self.filter.filter_by_date_range(self.projects, {})), 4)

    def test_invalid_range_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.filter.filter_by_date_range(self.projects, {"start": "2025-01-01"})

    def test_select_by_titles_is_case_insensitive(self) -> None:
        self.assertEqual(_titles(self.filter.select_by_titles(self.projects, ["new", " OLD "])), ["Old", "New"])

    def test_filter_by_type(self) -> None:
        projects = [Project("A", "d", project_type="personal"), Project("B", "d", project_type="academic")]
        self.assertEqual(_titles(self.filter.filter_by_type(projects, "Personal")), ["A"])


class CVBuilderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.builder = CVBuilder()
        self.projects = [
            Project("Alpha", "Backend", tags=["backend"], technologies=["Python", "Docker"], start_date="01-2024"),
            Project("Beta", "Design", tags=["design"], start_date="01-2020", end_date="01-2021"),
        ]

    def test_tags_take_precedence_over_titles(self) -> None:
        config = CVConfig(name="c", filter_tags=["backend"], selected_projects=["Beta"])
        self.assertEqual(_titles(self.builder.select_projects(self.projects, config)), ["Alpha"])

    def test_titles_then_all(self) -> None:
        self.assertEqual(
            _titles(self.builder.select_projects(self.projects, CVConfig(name="c", selected_projects=["beta"]))),
            ["Beta"],
        )
        self.assertEqual(_titles(self.builder.select_projects(self.projects, CVConfig(name="c"))), ["Alpha", "Beta"])

    def test_date_range_is_applied(self) -> None:
        config = CVConfig(name="c", date_range={"start": "01-2023"})
        self.assertEqual(_titles(self.builder.select_projects(self.projects, config)), ["Alpha"])

    def test_missing_projects(self) -> None:
        config = CVConfig(name="c", selected_projects=["alpha", "Gone"])
        self.assertEqual(self.builder.missing_projects(self.projects, config), ["Gone"])

    def test_build_applies_content_without_mutating_inputs(self) -> None:
        personal = PersonalInfo(name="P", skills={"Tools": ["Docker", "Make"], "Lang": ["Python"]})
        config = CVConfig(
            name="c",
            selected_projects=["Alpha"],
            selected_skill_groups=["Tools"],
            selected_technologies=["docker"],
            project_descriptions={"Alpha": "Tailored"},
        )
        built_personal, built_projects = self.builder.build(personal, self.projects, config)
        self.assertEqual(built_personal.skills, {"Tools": ["Docker", "Make"]})
        self.assertEqual(built_projects[0].technologies, ["Docker"])
        self.assertEqual(built_projects[0].description, "Tailored")
        self.assertEqual(self.projects[0].description, "Backend")
        self.assertIn("Lang", personal.skills)


if __name__ == "__main__":
    unittest.main()
