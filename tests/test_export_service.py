import os
import tempfile
import unittest

from src.services.export_service import ExportService, _html_to_markdown


class MarkdownExportTest(unittest.TestCase):
    def test_converts_structure_and_entities(self) -> None:
        html = """
        <html><head><style>h1 { color: red; }</style></head><body>
          <h1>Jane &amp; Co</h1>
          <h2>Projets</h2>
          <p>Built <a href="https://x.dev">a site</a> &#39;fast&#39;&nbsp;!</p>
          <ul><li>Python</li><li>Qt</li></ul>
        </body></html>
        """
        md = _html_to_markdown(html)
        self.assertNotIn("color: red", md)
        self.assertIn("# Jane & Co", md)
        self.assertIn("## Projets", md)
        self.assertIn("Built [a site](https://x.dev) 'fast' !", md)
        self.assertIn("- Python\n- Qt", md)
        self.assertNotIn("\n\n\n", md)

    def test_export_forces_md_extension(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            ExportService().export_to_markdown("<h1>X</h1>", os.path.join(directory, "cv.pdf"))
            self.assertEqual(os.listdir(directory), ["cv.md"])


if __name__ == "__main__":
    unittest.main()
