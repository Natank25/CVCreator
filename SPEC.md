# CVCreator - Specification Document

## Overview & Goals
The CVCreator app is a personal tool to generate customized CVs by selecting projects from a library or filtering by job type/tags. The goal is to create tailored CVs quickly for different job applications without manual editing.

## User Stories
- As a user, I want to maintain a library of my projects with metadata (title, description, tech stack, tags, dates, links) so I can reuse them across multiple CVs.
- As a user, I want to tag projects with categories (e.g., full stack, devops, video game, hardware) so I can filter them by job type.
- As a user, I want to select specific projects manually to include in a CV for targeted applications.
- As a user, I want to generate a formatted CV (PDF/Markdown) that includes my personal info, selected projects, and relevant sections.
- As a user, I want to save CV templates or configurations so I can regenerate CVs later.

## Functional Requirements
1. **Project Management**: Add, edit, delete, and list projects with metadata (title, description, technologies, tags, dates, links, role).
2. **Tag System**: Assign custom tags to projects; filter projects by one or more tags.
3. **CV Generation**: Generate a CV from selected projects or tag-based filtering.
4. **Template Support**: Support multiple CV layouts/templates (e.g., minimal, detailed, creative).
5. **Export**: Export CVs to PDF and/or Markdown format.
6. **Personal Info**: Store and manage personal details (name, contact, summary, skills, languages, interests, education, experience).
7. **Saved Configurations**: Save project selections or filter rules for quick CV regeneration.

## Out of Scope (for now)
- Web-based UI or cloud sync
- Multi-user support
- AI-powered content generation
- Job application tracking

## Non-Functional Requirements
- **Simplicity**: CLI or simple UI, easy to use locally.
- **Portability**: No external dependencies beyond standard tools.
- **Data Format**: Store project and CV data in human-readable formats (JSON/YAML/Markdown).

---

## Technical Design

### Key Decisions
- **Language/Framework**: Python for simplicity and broad library support (PDF generation, YAML/JSON parsing, CLI).
- **Data Storage**: YAML files for project library and personal info (human-readable, easy to version control).
- **Output Format**: PDF as primary export (via WeasyPrint), Markdown as secondary.
- **UI**: CLI-based using `click` library for quick setup.
- **Template Engine**: Jinja2 for CV templating (flexible, supports conditional sections, loops).

### Quality Principles
- **Modular design**: All source code lives under `src/` organized by responsibility (models, services, CLI, utilities).
- **Single-Responsibility Principle (SRP)**: Each function and class does exactly one thing. Services are split by domain (project CRUD, filtering, templating, export).
- **Readability**: Clear naming, type hints, docstrings, and consistent formatting.
- **Separation of concerns**: CLI layer handles user interaction, services handle business logic, models handle data structure, utilities handle I/O and validation.

### File Structure
```
CVCreator/
├── main.py                    # CLI entry point (thin wrapper, delegates to src/cli)
├── src/
│   ├── __init__.py
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── commands.py        # CLI command definitions (add-project, list, filter, generate)
│   │   └── options.py         # Shared CLI options and argument parsers
│   ├── models/
│   │   ├── __init__.py
│   │   ├── project.py         # Project data model (title, description, tech, tags, dates, links, role)
│   │   ├── personal.py        # PersonalInfo model (name, contact, summary, skills, languages, interests, education, experience)
│   │   └── config.py          # CVConfig model (filter rules, manual selections)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── project_service.py # Project CRUD operations only
│   │   ├── filter_service.py  # Tag/date filtering logic only
│   │   ├── template_service.py# Template loading & rendering only
│   │   └── export_service.py  # PDF/Markdown export only
│   └── utils/
│       ├── __init__.py
│       ├── file_io.py         # YAML/JSON file read/write operations
│       └── validators.py      # Data validation utilities
├── templates/                 # Jinja2 CV templates
│   ├── minimal.html
│   └── detailed.html
├── data/
│   ├── projects.yaml          # Project library
│   └── personal.yaml          # Personal info
├── configs/                   # Saved CV configurations
├── requirements.txt           # Python dependencies
└── SPEC.md                    # Specification document
```

### Architecture Diagram
```mermaid
graph LR
  A[main.py] --> B[src/cli/commands.py]
  B --> C[src/services/project_service.py]
  B --> D[src/services/filter_service.py]
  B --> E[src/services/template_service.py]
  B --> F[src/services/export_service.py]
  C --> G[src/utils/file_io.py]
  D --> G
  E --> H[templates/]
  F --> I[PDF/Markdown Output]
  C --> J[data/projects.yaml]
  E --> J
  E --> K[data/personal.yaml]
  G --> J
  G --> K
```

---

## Data Models

### Project
Represents a project in the library with metadata for CV generation.

| Field | Type | Description |
|-------|------|-------------|
| `title` | `str` | Project name |
| `description` | `str` | Brief description of the project |
| `technologies` | `List[str]` | Technologies used in the project |
| `tags` | `List[str]` | Categories/tags for filtering (e.g., "fullstack", "devops") |
| `start_date` | `str` | Start date in YYYY-MM-DD format |
| `end_date` | `str` | End date in YYYY-MM-DD format (optional) |
| `links` | `Dict[str, str]` | URLs related to the project (e.g., {"github": "...", "demo": "..."}) |
| `member_count` | `int` or `None` | Optional number of people on the project team |
| `role` | `str` | User's role in the project |

### PersonalInfo
Stores personal details for CV generation.

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Full name |
| `contact` | `Dict[str, str]` | Contact info (email, phone, linkedin, github, etc.) |
| `summary` | `str` | Professional summary or objective |
| `skills` | `Dict[str, List[str]]` | Skill subsection names mapped to technical or soft skill lists |
| `languages` | `List[str]` | Languages, stored as a list of strings |
| `interests` | `List[str]` | Centers of interest, stored as a list of strings |
| `education` | `List[Education]` | Educational background |
| `experience` | `List[Experience]` | Work experience history |

### Education
| Field | Type | Description |
|-------|------|-------------|
| `institution` | `str` | School/university name |
| `degree` | `str` | Degree obtained |
| `field_of_study` | `str` | Major/field |
| `start_date` | `str` | Start date |
| `end_date` | `str` | End date (or "Present") |

### Experience
| Field | Type | Description |
|-------|------|-------------|
| `company` | `str` | Company name |
| `position` | `str` | Job title |
| `start_date` | `str` | Start date |
| `end_date` | `str` | End date (or "Present") |
| `description` | `str` | Role description |

### CVConfig
Configuration for generating a CV.

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Configuration name |
| `template` | `str` | Template to use (e.g., "minimal", "detailed") |
| `filter_tags` | `List[str]` | Tags to filter projects by |
| `selected_projects` | `List[str]` | Manually selected project titles |
| `date_range` | `Dict[str, str]` | Optional date range filter |

---

## CLI Commands

### Project Management
```bash
# Add a new project
python main.py add-project --title "My Project" --description "..." --technologies python,jinja --tags fullstack,web --role "Lead Developer"

# List all projects
python main.py list-projects

# Edit an existing project
python main.py edit-project --title "My Project" --description "Updated description"

# Delete a project
python main.py delete-project --title "My Project"
```

### Filtering
```bash
# Filter projects by tags
python main.py filter-projects --tag devops --tag fullstack

# Filter by date range
python main.py filter-projects --start-date 2023-01-01 --end-date 2024-12-31
```

### CV Generation
```bash
# Generate CV with tag filtering
python main.py generate-cv --tag fullstack --template minimal --format pdf

# Generate CV with saved config
python main.py generate-cv --config my-cv.yaml --format pdf

# Generate CV with manual project selection
python main.py generate-cv --projects "Project A" "Project B" --template detailed --format markdown
```

### Configuration
```bash
# Save current filter/selection as a config
python main.py save-config --name "devops-cv" --tag devops --template minimal

# List saved configurations
python main.py list-configs
```

---

## Template Structure

### Minimal Template (`templates/minimal.html`)
Clean, single-column layout with:
- Header with name and contact info
- Professional summary
- Skills section
- Languages and interests sections
- Selected projects with brief descriptions
- Education and experience

### Detailed Template (`templates/detailed.html`)
Two-column layout with:
- Sidebar with contact, skills, languages, interests, and education
- Main content with summary, detailed projects, and experience
- Expanded project descriptions with technologies and links

---

## Risks
- **PDF rendering**: WeasyPrint may have platform-specific dependencies; fallback to Markdown export if needed.
- **Template maintenance**: Multiple templates require consistent data contracts; enforce schema validation via `utils/validators.py`.
- **Data migration**: If the data format evolves, a migration script may be needed.
