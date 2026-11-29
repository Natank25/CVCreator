# Personal YAML — Canonical LLM Reference

> This is the complete, standalone source of truth for creating or editing `data/personal.yaml`. No other repository file is needed to produce a valid personal-data file. Follow this contract rather than relying on other guides or implementation details.

## File structure

The file must be valid UTF-8 YAML containing a top-level mapping. It is the personal-data mapping itself; do not wrap it in a `personal` key. The `name` field is required. Other top-level fields are `contact`, `summary`, `skills`, `languages`, `interests`, `education`, and `experience`.

There is no valid empty profile because `name` is required. A minimal profile is:

```yaml
name: "Alex Martin"
```

Keep existing profile details and list entries when adding information; do not replace them unless asked.

## Top-level fields

| Key | YAML type | Required? | Authoring rules |
|---|---|---:|---|
| `name` | string | Yes | Must contain non-whitespace text. |
| `contact` | mapping of strings to strings | No | Defaults to `{}`. Common keys are `email`, `phone`, `address`, `linkedin`, and `github`; include only non-empty values. The profile form edits only `email`, `phone`, `address`, and `linkedin`. Other keys such as `github` can be used by templates but are not shown in that form and may be dropped when it is saved. |
| `summary` | string | No | Defaults to `""`. Use a concise, accurate professional summary. |
| `skills` | mapping of subsection names to sequences of strings | No | Defaults to `{}`. Use each subsection name as a key and its skills as an ordered sequence. Preserve spelling and order; omit blank names, empty subsections, and blank skills. The profile form accepts comma-separated skills per subsection, trims whitespace, and omits blanks; it does not deduplicate. |
| `languages` | sequence of strings | No | Defaults to `[]`. Store each language as a separate list item. The profile form accepts comma-separated values, trims whitespace, and omits blanks; it does not deduplicate. |
| `interests` | sequence of strings | No | Defaults to `[]`. Store each interest as a separate list item. The profile form accepts comma-separated values, trims whitespace, and omits blanks; it does not deduplicate. |
| `education` | sequence of education mappings | No | Defaults to `[]`. See the education fields below. |
| `experience` | sequence of experience mappings | No | Defaults to `[]`. See the experience fields below. |

Do not add extra top-level keys. The profile form serializes the recognized profile fields as the complete YAML document, so unrelated top-level fields are not guaranteed to survive saving.

## Education entries

Each item in `education` is a mapping with these fields:

| Key | YAML type | Required? | Authoring rules |
|---|---|---:|---|
| `institution` | string | Yes | Must contain non-whitespace text when entered through the form. |
| `degree` | string | Yes | Must contain non-whitespace text when entered through the form. |
| `start_date` | string | Yes | The key must be present; an empty string is allowed when unknown. Otherwise use a supported date format. |
| `end_date` | string | No | Defaults to `""`; use an empty string for ongoing education or when unknown. Otherwise use a supported date format. |
| `description` | string | No | Defaults to `""`; optionally describe relevant program details. |

## Experience entries

Each item in `experience` is a mapping with these fields:

| Key | YAML type | Required? | Authoring rules |
|---|---|---:|---|
| `company` | string | Yes | Must contain non-whitespace text when entered through the form. |
| `position` | string | Yes | Must contain non-whitespace text when entered through the form. |
| `start_date` | string | Yes | The key must be present; an empty string is allowed when unknown. Otherwise use a supported date format. |
| `end_date` | string | No | Defaults to `""`; use an empty string for a current role or when unknown. Otherwise use a supported date format. |
| `description` | string | No | Defaults to `""`; optionally describe responsibilities and contributions. |

## Dates, validation, and saving behavior

- Use quoted strings in `DD-MM-YYYY` format (for example, `"15-03-2024"`) or `MM-YYYY` format (for example, `"03-2024"`). Dates must be real calendar dates. Quoting prevents YAML from interpreting a date as a different type.
- Empty start dates are accepted by the forms, but the `start_date` key is required when authoring an education or experience entry because each entry must be loadable from YAML.
- The forms reject blank institution/degree or company/position values, and reject invalid non-empty dates. They do not enforce chronological ordering between start and end dates.
- Contact values and URLs are not validated by the personal form. Do not invent missing contact details, skills, dates, qualifications, or responsibilities.
- The personal form saves all eight top-level fields. It omits blank contact values, trims the name and summary, and splits skills, languages, and interests on commas while trimming and dropping blank entries. Subsection names must be unique (case-insensitively); empty subsection names and subsections without skills are omitted. It does not deduplicate list values. Older profiles with `skills` as a sequence of strings remain loadable; they are treated as the `Général` subsection and saved in the mapping format.
- Each education and experience item is saved with all five fields, including empty `end_date` and `description` strings. The education and experience screens update their respective list in the YAML mapping without replacing the other root-level fields.
- The model expects `name` in the root mapping and expects `institution`, `degree`, and `start_date` on every education item and `company`, `position`, and `start_date` on every experience item. Omit optional fields only where allowed above.

## Minimal complete example

```yaml
name: "Alex Martin"
contact:
  email: "alex@example.com"
summary: "Software developer focused on reliable web applications."
skills:
  Languages:
    - Python
    - JavaScript
  Tools:
    - Docker
languages:
  - French
  - English
interests:
  - Reading
  - Hiking
education: []
experience: []
```

## Example with education and experience

```yaml
name: "Alex Martin"
contact:
  email: "alex@example.com"
  phone: "+33 6 12 34 56 78"
  address: "Paris, France"
  linkedin: "https://linkedin.com/in/alex-martin"
summary: "Software developer with experience building data-focused web tools."
skills:
  Programming Languages:
    - Python
    - Flask
  Data:
    - Data analysis
education:
  - institution: "Example University"
    degree: "MSc Computer Science"
    start_date: "09-2020"
    end_date: "06-2022"
    description: "Specialization in distributed systems."
experience:
  - company: "Example Company"
    position: "Software Developer"
    start_date: "07-2022"
    end_date: ""
    description: "Built and maintained internal data tools."
```

## Authoring checklist

1. Write a top-level YAML mapping with a non-blank `name`; do not add a `personal` wrapper.
2. Use only the documented top-level fields and field types; `skills` is a mapping from subsection names to lists of skill strings.
3. Include required nested keys, including `start_date`; use `""` when a start date is unknown.
4. Quote non-empty dates and use only the supported formats.
5. Preserve existing profile details and list entries, and do not invent personal or career information.
6. Save the file as `data/personal.yaml` and check that it parses as YAML.