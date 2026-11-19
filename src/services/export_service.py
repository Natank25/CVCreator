from __future__ import annotations

from src.utils.file_io import write_text


class ExportService:
    """Handles exporting CV content to PDF and Markdown formats.

    Single responsibility: export only.
    """

    def export_to_pdf(self, html_content: str, output_path: str) -> None:
        """Export HTML content to a PDF file.

        Args:
            html_content: Rendered HTML string.
            output_path: Path to the output PDF file.

        Raises:
            ImportError: If WeasyPrint is not installed.
        """
        try:
            from weasyprint import HTML
        except ImportError:
            raise ImportError(
                "WeasyPrint is required for PDF export. "
                "Install it with: pip install WeasyPrint"
            )

        HTML(string=html_content).write_pdf(output_path)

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
    import re

    md = html

    # Remove script and style contents
    md = re.sub(r"<script[^>]*>.*?</script>", "", md, flags=re.DOTALL | re.IGNORECASE)
    md = re.sub(r"<style[^>]*>.*?</style>", "", md, flags=re.DOTALL | re.IGNORECASE)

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

    # Clean up HTML entities
    md = md.replace("&nbsp;", " ")
    md = md.replace("&lt;", "<")
    md = md.replace("&gt;", ">")
    md = md.replace("&amp;", "&")
    md = md.replace("–", " – ")
    md = md.replace("·", " · ")

    # Clean up whitespace
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = md.strip()

    return md
