from __future__ import annotations

import html as html_lib
import re
from typing import List, Optional

from src.utils.file_io import write_text


class ExportService:
    """Handles exporting CV content to PDF and Markdown formats.

    Single responsibility: export only.
    """

    def __init__(self, base_url: Optional[str] = None) -> None:
        """Initialize the export service.

        Args:
            base_url: Directory used to resolve relative URLs (images, fonts,
                stylesheets) in rendered templates. Usually the templates dir.
        """
        self._base_url = base_url

    def render_pdf_bytes(self, html_content: str) -> bytes:
        """Render HTML content to PDF bytes.

        Raises:
            ImportError: If WeasyPrint is not installed.
        """
        try:
            from weasyprint import HTML
        except ImportError as exc:
            raise ImportError(
                "WeasyPrint is required for PDF export. "
                "Install it with: pip install WeasyPrint"
            ) from exc

        return HTML(string=html_content, base_url=self._base_url).write_pdf()

    def render_preview_pages(self, html_content: str, zoom: float = 2.0) -> List[bytes]:
        """Render HTML to PDF, then rasterize each page to PNG bytes.

        Safe to call from a worker thread: it uses no Qt objects.

        Raises:
            ImportError: If WeasyPrint or PyMuPDF is not installed.
        """
        pdf_bytes = self.render_pdf_bytes(html_content)
        import pymupdf

        pages: List[bytes] = []
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            matrix = pymupdf.Matrix(zoom, zoom)
            for page in doc:
                pages.append(page.get_pixmap(matrix=matrix).tobytes("png"))
        return pages

    def export_to_pdf(self, html_content: str, output_path: str) -> None:
        """Export HTML content to a PDF file.

        Args:
            html_content: Rendered HTML string.
            output_path: Path to the output PDF file.

        Raises:
            ImportError: If WeasyPrint is not installed.
        """
        pdf_bytes = self.render_pdf_bytes(html_content)
        with open(output_path, "wb") as output:
            output.write(pdf_bytes)

    def export_to_markdown(self, html_content: str, output_path: str) -> None:
        """Export HTML content to a Markdown file.

        Converts basic HTML structure to Markdown format.

        Args:
            html_content: Rendered HTML string.
            output_path: Path to the output Markdown file.
        """
        markdown = _html_to_markdown(html_content)
        # Ensure .md extension
        if not output_path.endswith(".md"):
            output_path = output_path.rsplit(".", 1)[0] + ".md"
        write_text(output_path, markdown)


def _html_to_markdown(html: str) -> str:
    """Convert basic HTML to Markdown.

    This is a simple converter that handles the CV template structure.

    Args:
        html: HTML string to convert.

    Returns:
        Markdown string.
    """
    md = html

    # Remove script, style and head contents (incl. <title>)
    md = re.sub(r"<script[^>]*>.*?</script>", "", md, flags=re.DOTALL | re.IGNORECASE)
    md = re.sub(r"<style[^>]*>.*?</style>", "", md, flags=re.DOTALL | re.IGNORECASE)
    md = re.sub(r"<head[^>]*>.*?</head>", "", md, flags=re.DOTALL | re.IGNORECASE)

    # Convert headings
    md = re.sub(r"<h1[^>]*>(.*?)</h1>", r"\n# \1\n", md, flags=re.DOTALL)
    md = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n## \1\n", md, flags=re.DOTALL)
    md = re.sub(r"<h3[^>]*>(.*?)</h3>", r"\n### \1\n", md, flags=re.DOTALL)

    # Convert links
    md = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", md, flags=re.DOTALL)

    # Convert paragraphs
    md = re.sub(r"<p[^>]*>(.*?)</p>", r"\n\1\n", md, flags=re.DOTALL)

    # Convert lists
    md = re.sub(r"<li[^>]*>(.*?)</li>", r"- \1\n", md, flags=re.DOTALL)
    md = re.sub(r"</?ul[^>]*>", "", md)
    md = re.sub(r"</?ol[^>]*>", "", md)

    # Convert spans to plain text
    md = re.sub(r"</?span[^>]*>", "", md, flags=re.IGNORECASE)

    # Convert divs to line breaks
    md = re.sub(r"</div>", "\n", md, flags=re.IGNORECASE)
    md = re.sub(r"<div[^>]*>", "", md, flags=re.IGNORECASE)

    # Remove remaining HTML tags
    md = re.sub(r"<[^>]+>", "", md)

    # Decode HTML entities (&amp;, &#39;, &nbsp;, ...)
    md = html_lib.unescape(md).replace("\xa0", " ")
    md = md.replace("–", " – ")
    md = md.replace("·", " · ")

    # Clean up whitespace: strip indentation left by the template markup
    md = "\n".join(line.strip() for line in md.splitlines())
    md = re.sub(r"[ \t]{2,}", " ", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = md.strip()

    return md
