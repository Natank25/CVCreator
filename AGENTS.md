# Agent Instructions

## Project overview

CVCreator is a local Python application for managing CV data and generating CVs. The current UI is built with PyQt6; data is stored in YAML, and CV templates use Jinja2.

## Repository map

- `main.py`: application entry point.
- `src/models/`: data models.
- `src/paths.py`: shared data, config, and template locations.
- `src/services/`: persistence (projects, personal info, configs), filtering, config-to-CV selection (`cv_builder.py`), template rendering, and export logic.
- `src/cli/`: interactive click commands (`main.py --cli`).
- `src/utils/`: shared file I/O, date, and validation helpers.
- `src/ui/`: PyQt6 application, screens, widgets, and theme.
- `data/` and `configs/`: user/project data and saved configurations.
- `default_cvs.yaml`: saved configurations built by `generate-all` and published by CI (workflow artifact and `cv-latest` release).
- `templates/`: Jinja2 HTML CV templates.
- `docs/`: user guides and focused LLM references.
- `tests/`: unittest/pytest suite; run with `QT_QPA_PLATFORM=offscreen venv/bin/pytest -q` and lint with `venv/bin/ruff check .`.

## Working guidelines

- Follow the style and patterns of the surrounding code; keep changes focused and preserve existing behavior unless the task calls for a change.
- Trace behavior through the relevant UI, service, model, and utility before changing it. Keep persistence and business logic out of UI code when existing services already provide that behavior.
- For creating or editing `data/projects.yaml`, [`docs/PROJECTS_GUIDE_LLM.md`](docs/PROJECTS_GUIDE_LLM.md) is the sole, standalone source of truth; do not require other files to determine its schema or authoring rules. For creating or editing `data/personal.yaml`, [`docs/PERSONAL_GUIDE_LLM.md`](docs/PERSONAL_GUIDE_LLM.md) is the equivalent standalone source of truth. For template work, consult [`docs/TEMPLATE_GUIDE_LLM.md`](docs/TEMPLATE_GUIDE_LLM.md). [`docs/llms.txt`](docs/llms.txt) indexes these references.
- `SPEC.md` provides product context but may not fully reflect the current application. When implementing application behavior, trace the relevant implementation; for project or personal YAML authoring, follow the corresponding canonical LLM reference above.
- Do not alter existing files under `data/` or `configs/` unless the task explicitly requires changing the sample/user data.
- Use the repository virtual environment (`venv/`) for Python commands when it is available; for example, run the application with `venv/bin/python main.py`.
- Check for existing tests and project test configuration before choosing validation commands. Run relevant checks for behavioral changes; for documentation-only changes, review links and claims instead of running the application.