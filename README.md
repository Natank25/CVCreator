# CVCreator

A local desktop application for managing your CV data (personal info, experience,
education, projects) and generating tailored CVs from Jinja2 HTML templates, exported
to PDF or Markdown.

- **GUI** built with PyQt6 with a live PDF preview.
- **CLI** with interactive prompts for scripting or terminal use.
- **Data** stored in plain YAML files you can edit by hand or with an LLM.

## Setup

Requires Python 3.10+. WeasyPrint needs Pango installed on the system
(see the [WeasyPrint installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)).

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt        # or requirements-dev.txt for tests/lint
```

## Running

```bash
venv/bin/python main.py          # GUI
venv/bin/python main.py --cli --help   # CLI commands (generate-cv, generate-all, load-config, ...)
```

## Data layout

| Path | Contents | Reference |
|---|---|---|
| `data/personal.yaml` | Name, contact, summary, skills, languages, interests, education, experience | [`docs/PERSONAL_GUIDE.md`](docs/PERSONAL_GUIDE.md) |
| `data/projects.yaml` | Project library (description, technologies, tags, dates, links) | [`docs/PROJECTS_GUIDE.md`](docs/PROJECTS_GUIDE.md) |
| `configs/*.yaml` | Saved CV configurations: template, project selection (tags or titles), date range, skill/technology selections, per-CV description overrides | — |
| `templates/*.html` | Jinja2 CV templates | [`docs/TEMPLATE_GUIDE.md`](docs/TEMPLATE_GUIDE.md) |

Dates use `DD-MM-YYYY` or `MM-YYYY`; quote them in YAML. Files are written atomically,
so an interrupted save never leaves a truncated file.

JSON Schemas for editor completion and validation live in `schemas/`:
`personal.schema.json` for `data/personal.yaml` and `projects.schema.json` for
`data/projects.yaml`. In PyCharm, map them under *Settings → Languages & Frameworks →
Schemas and DTDs → JSON Schema Mappings* (schema version 7). They follow the canonical
guides; uniqueness of project titles (ignoring case) and real calendar dates are not
checked by the schemas.

## How a saved configuration selects content

1. **Projects**: if the config has tags, projects with any of those tags are used;
   otherwise the listed project titles (case-insensitive); otherwise all projects.
2. **Date range** (optional): keeps projects that start on/after `start` and end
   on/before `end`; ongoing projects satisfy any end bound.
3. **Content**: selected skill groups/skills and technologies narrow what is shown,
   and per-config description overrides replace project descriptions.

The GUI and CLI share this logic (`src/services/cv_builder.py`), so both produce the same CV.

## Default CVs and GitHub releases

`default_cvs.yaml` lists the CVs to publish, each built from a saved configuration
(for example a general CV and a software-engineering one):

```yaml
cvs:
  - config: ATS                      # saved config name (case-insensitive)
    output: CV_Pereira_Natan         # file name without extension (default: config name)
    formats: [pdf]                   # pdf and/or markdown (default: [pdf])
```

Build them all locally with `venv/bin/python main.py --cli generate-all` (written to
`output/`; `-d` picks another folder, `-m` another list). The CI workflow builds the same
CVs on every run and uploads them as the `cvs` workflow artifact; pushes to `main` also
replace the assets of the `cv-latest` GitHub release, so
`https://github.com/<owner>/<repo>/releases/download/cv-latest/<output>.pdf` always
serves the latest version.

## Development

```bash
venv/bin/pip install -r requirements-dev.txt
QT_QPA_PLATFORM=offscreen venv/bin/pytest -q
venv/bin/ruff check .
```

Project structure: `src/models` (dataclasses), `src/services` (persistence, filtering,
rendering, export), `src/utils` (file I/O, dates, validation), `src/ui` (PyQt6 screens
and widgets), `src/cli` (click commands). See [`AGENTS.md`](AGENTS.md) for contributor
and AI-agent guidelines.
