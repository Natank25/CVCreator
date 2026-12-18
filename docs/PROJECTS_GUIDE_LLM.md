# Projects YAML — Canonical LLM Reference

> This is the complete, standalone source of truth for creating or editing `data/projects.yaml`. No other repository file is needed to produce a valid project data file. For this task, follow this contract instead of treating code or other guides as additional specifications.

## File structure    - Catch2


The file must be valid UTF-8 YAML with a top-level mapping containing the `projects` key. Its value is a sequence of project mappings. Keep existing entries when adding projects; do not replace them unless asked.

An empty project library is:

```yaml
projects: []
```

Each project has no ID or other required metadata beyond the fields below. Do not add unsupported keys.

## Project fields

| Key | YAML type | Required? | Authoring rules |
|---|---|---:|---|
| `title` | string | Yes | Must contain non-whitespace text. Titles must be unique within the file, ignoring case. |
| `description` | string | Yes | Must contain non-whitespace text. A short summary of the project, ideally one sentence; it is always shown on the CV. |
| `highlights` | sequence of strings | No | Defaults to `[]`; omit if empty. Bullet points shown under the description: the person's own role, what they built, and concrete results. One point per entry; trim and omit blank entries. |
| `technologies` | sequence of strings | No | Defaults to `[]`. Trim surrounding whitespace, omit blank entries, and remove exact duplicates while preserving case and spelling. |
| `tags` | sequence of strings | No | Defaults to `[]`. Trim, lowercase, omit blanks, and remove duplicates. Use concise category labels; tags are not technologies. |
| `start_date` | string | No | Defaults to `""`. Use `DD-MM-YYYY` or `MM-YYYY`; quote date values in YAML. Leave empty or omit if unknown. |
| `end_date` | string or `null` | No | Use the same date formats and quote strings. Omit, use `null`, or use `""` for an ongoing project or unknown end date. |
| `links` | mapping of strings to strings | No | Omit if empty. Supported keys are `github` and `demo`; include only non-empty URLs. |
| `project_type` | string | No | Use exactly `personal` or `academic`. Omit if unknown; the application form defaults new entries to `personal`. |
| `member_count` | integer | No | Record the positive total number of project members when known; omit if unknown. |
| `duration_weeks` | integer | No | Time spent on the project, as a positive whole number of weeks; omit if unknown. Convert months to weeks with `round(months × 52 / 12)` (for example, 3 months → `13`). CVs show it in weeks below 8 weeks and in months from 8 weeks on; when present, templates show it instead of the duration computed from the dates. |

When optional keys are omitted, they are treated as empty lists, empty strings, an empty links mapping, or a null end date as applicable. When the application saves a project, it writes `title`, `description`, `technologies`, `tags`, and `start_date`; it omits empty `highlights`, a null `end_date`, empty `links`, empty `project_type`, unknown `member_count`, and unknown `duration_weeks`.

## Validation and normalization

- `title` and `description` must not be blank after trimming. Each `highlights` entry is trimmed, and blank entries are dropped. The application rejects a new title that matches an existing title without regard to case.
- Dates must be real calendar dates in one of these exact formats: `DD-MM-YYYY` (for example, `"15-03-2024"`) or `MM-YYYY` (for example, `"03-2024"`). The day and month use two digits. Quote dates so YAML readers preserve them as strings. Empty dates are allowed; no rule requires the end date to follow the start date.
- Technology values are trimmed and deduplicated case-sensitively. For example, `Python` and `python` are distinct values. Tags are trimmed, lowercased, and deduplicated after lowercasing.
- GitHub and demo URLs are not required and URL syntax is not validated. When present, prefer complete `https://` URLs.
- The supported project types are `personal` and `academic`; do not use translated display labels such as `Personnel` or `Académique` in YAML.
- `member_count`, when present, must be a positive integer (at least `1`); do not quote it as a string.
- `duration_weeks`, when present, must be a positive integer (at least `1`); do not quote it as a string.
- Do not invent missing descriptions, highlights, dates, technologies, tags, links, or project types. Omit optional information when it is not supplied.

## Minimal valid example

```yaml
projects:
  - title: "Inventory Dashboard"
    description: "Built a dashboard to track stock levels and flag items that need replenishment."
```

## Complete example

```yaml
projects:
  - title: "Inventory Dashboard"
    description: "Dashboard to track stock levels and flag items that need replenishment."
    highlights:
      - "Designed the PostgreSQL schema and the Flask REST API"
      - "Built the replenishment alerts used by 3 store managers"
    technologies:
      - Python
      - Flask
      - PostgreSQL
    tags:
      - web
      - data
    start_date: "03-2024"
    end_date: "11-2024"
    links:
      github: "https://github.com/example/inventory-dashboard"
      demo: "https://example.com/inventory"
    project_type: academic
    member_count: 4
    duration_weeks: 35
```

## Description and highlights guidance

Keep `description` to a concise summary of what the project is. Put the person's contribution in `highlights`: one point per role, feature, or concrete result, ideally starting with an action and including a number when one is known. For group work, distinguish the person's own role. A CV configuration can show highlights for only some projects, so the description must stand on its own. Never add unsupported achievements, scale, responsibilities, or technical details.

## File-authoring checklist

1. Write a YAML mapping with the `projects` key and a sequence value (`[]` when there are no projects).
2. Give every project a non-blank `title` and `description`; make titles unique ignoring case. Add `highlights` only when the contribution or results are known.
3. Use only the keys and value types in the field table. Keep dates quoted and in the supported formats.
4. Normalize tags and technologies as specified, and omit optional values that are unknown or empty.
5. Preserve unrelated existing entries and save the result as `data/projects.yaml`.