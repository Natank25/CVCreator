import os
import tempfile
import unittest
from unittest.mock import patch

from click.testing import CliRunner

from src.cli import commands
from src.models.config import CVConfig
from src.utils.file_io import write_yaml


class GenerateAllTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        self.configs_dir = os.path.join(self.root, "configs")
        os.makedirs(self.configs_dir)
        for name in ("General", "Software Engineering"):
            write_yaml(os.path.join(self.configs_dir, f"{name}.yaml"), CVConfig(name=name).to_dict())
        patcher = patch.object(commands, "CONFIGS_DIR_PATH", self.configs_dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.manifest = os.path.join(self.root, "default_cvs.yaml")
        self.output_dir = os.path.join(self.root, "out")

    def _run(self, manifest_data):
        write_yaml(self.manifest, manifest_data)
        calls = []

        def fake_generate(cfg, fmt, output, replace):
            calls.append((cfg.name, fmt, output, replace))
            with open(output, "w", encoding="utf-8") as f:
                f.write(cfg.name)

        with patch.object(commands, "_generate_from_config", side_effect=fake_generate):
            result = CliRunner().invoke(
                commands.cli, ["generate-all", "-m", self.manifest, "-d", self.output_dir]
            )
        return result, calls

    def test_generates_every_cv_and_format(self) -> None:
        result, calls = self._run({
            "cvs": [
                {"config": "general"},
                {"config": "Software Engineering", "output": "CV_SE", "formats": ["pdf", "md"]},
            ]
        })

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            [(name, fmt, os.path.basename(out), replace) for name, fmt, out, replace in calls],
            [
                ("General", "pdf", "general.pdf", True),
                ("Software Engineering", "pdf", "CV_SE.pdf", True),
                ("Software Engineering", "markdown", "CV_SE.md", True),
            ],
        )
        self.assertEqual(sorted(os.listdir(self.output_dir)), ["CV_SE.md", "CV_SE.pdf", "general.pdf"])

    def test_unknown_config_fails_before_generating(self) -> None:
        result, calls = self._run({"cvs": [{"config": "General"}, {"config": "Missing"}]})

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Missing", result.output)
        self.assertEqual(calls, [])

    def test_rejects_invalid_manifests(self) -> None:
        for data in (
            {"cvs": []},
            {"cvs": [{"output": "x"}]},
            {"cvs": [{"config": "General", "output": "../x"}]},
            {"cvs": [{"config": "General", "formats": ["docx"]}]},
            {"cvs": [{"config": "General", "output": "a"}, {"config": "Software Engineering", "output": "A"}]},
        ):
            with self.subTest(data=data):
                result, calls = self._run(data)
                self.assertEqual(result.exit_code, 1, result.output)
                self.assertEqual(calls, [])

    def test_fails_when_a_cv_is_not_written(self) -> None:
        write_yaml(self.manifest, {"cvs": ["General"]})
        with patch.object(commands, "_generate_from_config"):
            result = CliRunner().invoke(
                commands.cli, ["generate-all", "-m", self.manifest, "-d", self.output_dir]
            )

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Aucun CV généré", result.output)


if __name__ == "__main__":
    unittest.main()
