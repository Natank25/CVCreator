# Agent Instructions

## Project overview

CVCreator is a local Python application for managing CV data and generating CVs. The current UI is built with PyQt6; data is stored in YAML, and CV templates use Jinja2.

## Repository map

- `main.py`: application entry point.
- `src/models/`: data models.
- `src/services/`: project persistence, filtering, template rendering, and export logic.
- `src/utils/`: shared file I/O, date, and validation helpers.
- `src/ui/`: PyQt6 application, screens, widgets, and theme.
- `data/` and `configs/`: user/project data and saved configurations.
- `templates/`: Jinja2 HTML CV templates.
- `docs/`: user guides and focused LLM references.

## Working guidelines

- Follow the style and patterns of the surrounding code; keep changes focused and preserve existing behavior unless the task calls for a change.
- Trace behavior through the relevant UI, service, model, and utility before changing it. Keep persistence and business logic out of UI code when existing services already provide that behavior.
- For creating or editing `data/projects.yaml`, [`docs/PROJECTS_GUIDE_LLM.md`](docs/PROJECTS_GUIDE_LLM.md) is the sole, standalone source of truth; do not require other files to determine its schema or authoring rules. For creating or editing `data/personal.yaml`, [`docs/PERSONAL_GUIDE_LLM.md`](docs/PERSONAL_GUIDE_LLM.md) is the equivalent standalone source of truth. For template work, consult [`docs/TEMPLATE_GUIDE_LLM.md`](docs/TEMPLATE_GUIDE_LLM.md). [`docs/llms.txt`](docs/llms.txt) indexes these references.
- `SPEC.md` provides product context but may not fully reflect the current application. When implementing application behavior, trace the relevant implementation; for project or personal YAML authoring, follow the corresponding canonical LLM reference above.
- Do not alter existing files under `data/` or `configs/` unless the task explicitly requires changing the sample/user data.
- Use the repository virtual environment (`venv/`) for Python commands when it is available; for example, run the application with `venv/bin/python main.py`.
- Check for existing tests and project test configuration before choosing validation commands. Run relevant checks for behavioral changes; for documentation-only changes, review links and claims instead of running the application.