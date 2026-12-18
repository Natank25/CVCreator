import unittest
from pathlib import Path

from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.template_service import TemplateService


class AtsProjectLinksTests(unittest.TestCase):
    def setUp(self) -> None:
        templates = Path(__file__).resolve().parents[1] / "templates"
        self.templates = TemplateService(str(templates))
        self.personal = PersonalInfo(name="Test Person")

    def test_github_link_makes_title_clickable_and_is_not_repeated(self) -> None:
        project = Project(
            title="Engine",
            description="Short",
            links={"github": "github.com/example/engine", "demo": "https://example.com/demo"},
        )
        rendered = self.templates.render("ats", self.personal, [project])

        self.assertIn('<h3><a href="https://github.com/example/engine">Engine</a>', rendered)
        self.assertIn(
            '<a class="gh" href="https://github.com/example/engine">GitHub</a>', rendered
        )
        self.assertNotIn("Github :", rendered)
        self.assertIn('<a href="https://example.com/demo">example.com/demo</a>', rendered)

    def test_title_stays_plain_without_github_link(self) -> None:
        rendered = self.templates.render(
            "ats", self.personal, [Project(title="Engine", description="Short")]
        )
        self.assertIn("<h3>Engine", rendered)
        self.assertNotIn('class="gh"', rendered)

    def test_undated_project_shows_technologies_on_title_line(self) -> None:
        project = Project(title="Engine", description="Short", technologies=["C++", "Lua"])
        rendered = self.templates.render("ats", self.personal, [project])

        self.assertIn('<div class="head-tech">C++, Lua</div>', rendered)
        self.assertNotIn("Technologies :", rendered)

    def test_dated_project_keeps_technologies_line(self) -> None:
        project = Project(
            title="Engine", description="Short", technologies=["C++"], start_date="01-2024"
        )
        rendered = self.templates.render("ats", self.personal, [project])

        self.assertNotIn('<div class="head-tech">', rendered)
        self.assertIn("Technologies :</span> C++", rendered)


if __name__ == "__main__":
    unittest.main()
