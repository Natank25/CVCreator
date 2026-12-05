import os
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from unittest.mock import patch

import yaml

from src.models.config import CVConfig
from src.models.personal import Education, Experience, PersonalInfo
from src.models.project import Project
from src.services.config_service import ConfigService, validate_config_name
from src.services.personal_service import PersonalService
from src.services.project_service import ProjectService
from src.utils.file_io import list_yaml_files, read_yaml, write_yaml


class FileIOTest(unittest.TestCase):
    def test_write_is_atomic_and_leaves_no_temp_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "data.yaml")
            write_yaml(path, {"a": 1})
            write_yaml(path, {"a": 2})
            self.assertEqual(read_yaml(path), {"a": 2})
            self.assertEqual(os.listdir(directory), ["data.yaml"])

    def test_failed_write_keeps_previous_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "data.yaml")
            write_yaml(path, {"a": 1})
            with patch("src.utils.file_io.os.replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    write_yaml(path, {"a": 2})
            self.assertEqual(read_yaml(path), {"a": 1})
            self.assertEqual(os.listdir(directory), ["data.yaml"])

    def test_read_rejects_non_mapping_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "list.yaml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("- a\n- b\n")
            with self.assertRaises(ValueError):
                read_yaml(path)

    def test_list_yaml_files_includes_yml_sorted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            for name in ("b.yml", "a.yaml", "note.txt"):
                open(os.path.join(directory, name), "w").close()
            self.assertEqual(
                [os.path.basename(p) for p in list_yaml_files(directory)], ["a.yaml", "b.yml"]
            )


class ModelParsingTest(unittest.TestCase):
    def test_round_trips(self) -> None:
        project = Project("App", "Desc", ["Py"], ["web"], "01-2024", "02-2024", {"git": "https://x"}, "personal", 3)
        self.assertEqual(Project.from_dict(project.to_dict()), project)
        personal = PersonalInfo(
            name="P",
            contact={"email": "p@example.com"},
            skills={"Tools": ["Git"]},
            education=[Education("U", "BSc", "09-2020")],
            experience=[Experience("Co", "Dev", "07-2022")],
        )
        self.assertEqual(PersonalInfo.from_dict(personal.to_dict()), personal)

    def test_unquoted_yaml_dates_are_normalized(self) -> None:
        data = yaml.safe_load("title: A\ndescription: B\nstart_date: 2024-03-15\n")
        self.assertIsInstance(data["start_date"], date)
        self.assertEqual(Project.from_dict(data).start_date, "15-03-2024")

    def test_missing_required_field_has_readable_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing required field 'description'"):
            Project.from_dict({"title": "A"})
        with self.assertRaisesRegex(ValueError, "Experience: missing required field 'company'"):
            PersonalInfo.from_dict({"name": "P", "experience": [{"position": "Dev", "start_date": ""}]})

    def test_null_sections_are_treated_as_empty(self) -> None:
        personal = PersonalInfo.from_dict(
            {"name": "P", "contact": None, "summary": None, "skills": None, "education": None}
        )
        self.assertEqual(personal.contact, {})
        self.assertEqual(personal.summary, "")
        self.assertEqual(personal.skills, {})
        self.assertEqual(personal.education, [])

    def test_config_date_range_drops_empty_bounds(self) -> None:
        config = CVConfig.from_dict({"name": "C", "date_range": {"start": "", "end": "06-2024"}})
        self.assertEqual(config.date_range, {"end": "06-2024"})
        self.assertIsNone(CVConfig.from_dict({"name": "C", "date_range": {"start": ""}}).date_range)


class ConfigServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = self._tmp.name
        self.service = ConfigService(self.directory)

    def _files(self):
        return sorted(os.listdir(self.directory))

    def test_create_list_get_delete(self) -> None:
        self.service.save_config(CVConfig(name="  Beta "))
        self.service.save_config(CVConfig(name="alpha"))
        self.assertEqual([c.name for c in self.service.list_configs()], ["alpha", "Beta"])
        self.assertEqual(self.service.get_config("BETA").name, "Beta")
        self.assertTrue(self.service.delete_config("beta"))
        self.assertFalse(self.service.delete_config("beta"))
        self.assertEqual(self._files(), ["alpha.yaml"])

    def test_duplicate_name_is_rejected(self) -> None:
        self.service.save_config(CVConfig(name="Main"))
        with self.assertRaises(ValueError):
            self.service.save_config(CVConfig(name="main"))

    def test_rename_cannot_overwrite_another_config(self) -> None:
        self.service.save_config(CVConfig(name="A", template="minimal"))
        self.service.save_config(CVConfig(name="B", template="detailed"))
        with self.assertRaises(ValueError):
            self.service.save_config(CVConfig(name="B"), previous_name="A")
        self.assertEqual(self.service.get_config("B").template, "detailed")
        self.assertIsNotNone(self.service.get_config("A"))

    def test_rename_replaces_old_file_including_yml_and_mismatched_stem(self) -> None:
        write_yaml(os.path.join(self.directory, "legacy file.yml"), CVConfig(name="Old").to_dict())
        self.service.save_config(CVConfig(name="New"), previous_name="Old")
        self.assertEqual(self._files(), ["New.yaml"])

    def test_update_in_place(self) -> None:
        self.service.save_config(CVConfig(name="Main", template="minimal"))
        self.service.save_config(CVConfig(name="Main", template="detailed"), previous_name="Main")
        self.assertEqual(self.service.get_config("Main").template, "detailed")
        self.assertEqual(self._files(), ["Main.yaml"])

    def test_invalid_names(self) -> None:
        for name in ("", "  ", "a/b", "..", ".hidden", "a\\b", "x:y"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_config_name(name)
        self.assertEqual(os.listdir(self.directory), [])

    def test_unreadable_files_are_reported_not_fatal(self) -> None:
        self.service.save_config(CVConfig(name="Good"))
        with open(os.path.join(self.directory, "broken.yaml"), "w", encoding="utf-8") as f:
            f.write("name: [unclosed\n")
        self.assertEqual([c.name for c in self.service.list_configs()], ["Good"])
        self.assertEqual([name for name, _ in self.service.load_errors], ["broken.yaml"])


class PersonalServiceTest(unittest.TestCase):
    def test_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = PersonalService(os.path.join(directory, "personal.yaml"))
            self.assertIsNone(service.load_optional())
            with self.assertRaises(FileNotFoundError):
                service.load()

    def test_invalid_file_raises_instead_of_returning_none(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "personal.yaml")
            with open(path, "w", encoding="utf-8") as f:
                f.write("contact: {}\n")  # no name
            with self.assertRaises(ValueError):
                PersonalService(path).load_optional()

    def test_save_preserves_unknown_root_keys(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "personal.yaml")
            write_yaml(path, {"name": "P", "custom": "keep"})
            service = PersonalService(path)
            service.save(replace(service.load(), summary="Hi"))
            data = read_yaml(path)
            self.assertEqual(data["custom"], "keep")
            self.assertEqual(data["summary"], "Hi")


class ProjectServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.service = ProjectService(os.path.join(self._tmp.name, "projects.yaml"))
        write_yaml(os.path.join(self._tmp.name, "projects.yaml"), {"projects": []})

    def test_crud(self) -> None:
        self.service.add_project(Project("App", "Desc", ["Py, Qt"], ["Web"]))
        project = self.service.get_project("app")
        self.assertEqual(project.technologies, ["Py", "Qt"])
        self.assertEqual(project.tags, ["web"])
        with self.assertRaises(ValueError):
            self.service.add_project(Project("APP", "Other"))
        self.service.edit_project("App", description="New", end_date="")
        self.assertEqual(self.service.get_project("App").description, "New")
        self.assertIsNone(self.service.get_project("App").end_date)
        self.assertTrue(self.service.delete_project("App"))
        self.assertEqual(self.service.list_projects(), [])

    def test_dates_are_validated(self) -> None:
        with self.assertRaises(ValueError):
            self.service.add_project(Project("App", "Desc", start_date="2024-01-01"))
        self.service.add_project(Project("App", "Desc", start_date="01-2024"))
        with self.assertRaises(ValueError):
            self.service.edit_project("App", end_date="31-02-2024")
        self.assertIsNone(self.service.get_project("App").end_date)


if __name__ == "__main__":
    unittest.main()
