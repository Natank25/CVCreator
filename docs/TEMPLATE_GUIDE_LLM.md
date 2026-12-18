# CV Template Authoring — LLM Reference

> Purpose: provide implementation-aligned instructions for creating or modifying CVCreator HTML CV templates.

## Scope and sources of truth

- Human guide: [`TEMPLATE_GUIDE.md`](TEMPLATE_GUIDE.md)
- Template discovery, context, filters, and rendering: `src/services/template_service.py`
- Data models: `src/models/personal.py`, `src/models/project.py`
- Date filters: `src/utils/dates.py`
- PDF and Markdown export: `src/services/export_service.py`
- Template directory: `templates/`
- Current GUI workflow: `src/ui/screens/generate.py`; application entry point: `main.py`

When exact implementation behavior matters, use these source files as authoritative.

## File and rendering contract

- Add a `.html` file directly under `templates/`. The template selector uses the filename without `.html`.
- Templates use Jinja2 and receive exactly these application context variables:
  - `personal`: a `PersonalInfo` object.
  - `projects`: a list of selected `Project` objects.
- Jinja autoescaping is enabled. HTML-sensitive values are escaped when rendered.
- Registered custom filters: `format_date`, `duration` and `weeks` (details below).
- Inline CSS is the safest choice for self-contained PDF output. WeasyPrint generates PDFs from rendered HTML; Markdown export uses a simple HTML-to-Markdown converter and does not preserve CSS.
- Do not assume JavaScript executes or that external resources are available during export.

## Context schema

### `personal: PersonalInfo`

| Attribute | Type | Notes |
|---|---|---|
| `name` | string | Name; required by the model constructor. |
| `contact` | mapping of string to string | May be empty or lack individual keys. Common keys: `email`, `phone`, `linkedin`, `github`. Guard optional keys/values. |
| `summary` | string | May be empty. |
| `skills` | mapping of subsection names to lists of strings | May be empty; iterate over `.items()` to render a subsection title and its skills. |
| `languages` | list of strings | May be empty; each language is a separate value. |
| `interests` | list of strings | May be empty; each interest is a separate value. |
| `education` | list of `Education` | May be empty. |
| `experience` | list of `Experience` | May be empty. |

`Education` fields: `institution` (string), `degree` (string), `start_date` (string), `end_date` (string, may be empty), and `description` (string, may be empty).

`Experience` fields: `company` (string), `position` (string), `start_date` (string), `end_date` (string, may be empty for current work), and `description` (string, may be empty).

### `projects: list[Project]`

| Attribute | Type | Notes |
|---|---|---|
| `title` | string | Project title. |
| `description` | string | Short project summary. |
| `highlights` | list of strings | May be empty. Bullet points; already emptied for projects the config does not mark as detailed. |
| `technologies` | list of strings | May be empty. |
| `tags` | list of strings | May be empty. |
| `start_date` | string | May be empty. |
| `end_date` | string or `None` | `None` represents an ongoing project. |
| `links` | mapping of string to string | May be empty; UI commonly uses `github` and `demo`. |
| `project_type` | string | Common UI values are `personal` and `academic`; may be empty in model data. |
| `member_count` | integer or `None` | Optional positive number of people on the project team. |
| `duration_weeks` | integer or `None` | Optional time spent, in weeks. Display with the `weeks` filter; prefer it over the computed `duration` when present. |

Guard optional or empty fields with Jinja conditionals. Do not assume every contact key, list entry, date, link, or project type is present.

## Custom filters

### `format_date`

- Input: a date string in `DD-MM-YYYY` or `MM-YYYY` format (the utility also handles an integer year).
- Output: `MM-YYYY` when parsing succeeds; otherwise returns the input as a string.
- Example: `{{ project.start_date | format_date }}`

### `duration`

- Call as `{{ start_date | duration(end_date) }}`.
- Calculates a French duration such as `2 mois` or `1 an et 5 mois`.
- If `end_date` is empty/`None`, the current date is used.
- Returns an empty string when the start date is absent/invalid, or a provided end date is invalid.

### `weeks`

- Call as `{{ project.duration_weeks | weeks }}`.
- Below 8 weeks: `1 semaine`, `6 semaines`; from 8 weeks on: months rounded to the nearest whole month, such as `3 mois`.
- Returns an empty string for `None` or a non-positive value.

## Safe Jinja patterns

```jinja2
{% if personal.contact.get('email') %}
  <a href="mailto:{{ personal.contact.get('email') }}">{{ personal.contact.get('email') }}</a>
{% endif %}

{% if projects %}
  {% for project in projects %}
    <article>
      <h2>{{ project.title }}</h2>
      <p>{{ project.description }}</p>
      {% if project.technologies %}
        <p>{{ project.technologies | join(', ') }}</p>
      {% endif %}
    </article>
  {% endfor %}
{% endif %}
```

For date ranges, guard `start_date` before displaying a range or duration. If `end_date` is absent, optionally label it as ongoing (for example, `Présent`).

## Export compatibility

- PDF export calls WeasyPrint with rendered HTML. Use valid HTML, self-contained styling, and page-break rules where needed.
- Markdown export is a basic converter: it handles `h1`–`h3`, links, paragraphs, list items, `span`, and `div`, then strips remaining HTML tags and removes style/script blocks. It is not a full browser or HTML-to-Markdown engine.
- If Markdown export matters, prefer simple semantic HTML and verify the resulting Markdown in the application.
- Avoid relying on CSS, scripts, or complex layout to survive Markdown conversion.

## Current application workflow

1. Save a template as `templates/<name>.html`.
2. Launch the GUI with `python main.py`.
3. Use the CV generation screen to choose the template, inspect the preview, and export PDF or Markdown.

The template list is discovered from `.html` files in the configured template directory; the visible name is the filename without the extension.

## Assistant constraints

- Use only the context variables and filters listed here unless code confirms additional ones.
- Preserve optional-data guards and avoid rendering empty sections.
- Do not claim Markdown export preserves CSS or arbitrary HTML structure.
- Do not promise that remote assets, JavaScript, or web fonts will be available in exported output. Relative asset URLs are resolved against the `templates/` directory for PDF export and preview only (not Markdown).
- Keep generated templates valid HTML and Jinja; verify by rendering through the application when practical.