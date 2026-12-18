# How to Write a CV Template

This guide explains how to create a new CV template for CVCreator. Templates are **Jinja2 HTML files** placed in the `templates/` directory. They receive two top-level variables: `personal` (your info) and `projects` (selected projects).

---

## 1. File Requirements

- **Name**: Any name, with the `.html` extension (e.g., `creative.html`).
- **Location**: `templates/` directory at the project root.
- **Format**: Valid HTML with embedded Jinja2 syntax (`{{ }}` for variables, `{% %}` for control flow).
- **CSS**: Inline `<style>` block inside the `<head>` (recommended for PDF export via WeasyPrint, which doesn't load external stylesheets).

---

## 2. Data Available in Templates

### 2.1. `personal` — PersonalInfo Object

| Attribute | Type | Description | Example |
|---|---|---|---|
| `personal.name` | `str` | Full name | `"Jean Dupont"` |
| `personal.contact` | `dict` | Contact details (keys may or may not exist) | See below |
| `personal.summary` | `str` | Professional summary paragraph | `"Développeur passionné..."` |
| `personal.skills` | `dict[str, list[str]]` | Skill subsection names mapped to ordered skill lists | `{"Languages": ["Python", "C++"]}` |
| `personal.languages` | `list[str]` | Languages as individual strings | `["French", "English"]` |
| `personal.interests` | `list[str]` | Interests as individual strings | `["Reading", "Hiking"]` |
| `personal.education` | `list[Education]` | Education entries | See below |
| `personal.experience` | `list[Experience]` | Work experience entries | See below |

#### `personal.contact` Dictionary

Keys that may be present (check with `{% if %}` before accessing):

| Key | Type | Description |
|---|---|---|
| `email` | `str` | Email address |
| `phone` | `str` | Phone number |
| `linkedin` | `str` | LinkedIn profile URL |
| `github` | `str` | GitHub profile URL |

#### `Education` Object

| Attribute | Type | Description |
|---|---|---|
| `edu.institution` | `str` | School/university name |
| `edu.degree` | `str` | Degree obtained |
| `edu.start_date` | `str` | Start date (stored as DD-MM-YYYY or MM-YYYY) |
| `edu.end_date` | `str` | End date (may be empty string) |
| `edu.description` | `str` | Description of the program (may be empty) |

#### `Experience` Object

| Attribute | Type | Description |
|---|---|---|
| `exp.company` | `str` | Company name |
| `exp.position` | `str` | Job title/position |
| `exp.start_date` | `str` | Start date (DD-MM-YYYY or MM-YYYY) |
| `exp.end_date` | `str` | End date (may be empty string if current) |
| `exp.description` | `str` | Description of responsibilities |

### 2.2. `projects` — List of Project Objects

| Attribute | Type | Description |
|---|---|---|
| `project.title` | `str` | Project name |
| `project.description` | `str` | Short project summary |
| `project.highlights` | `list[str]` | Bullet points (may be empty; the config decides which projects keep them) |
| `project.technologies` | `list[str]` | Technologies used |
| `project.tags` | `list[str]` | Tags (fullstack, devops, etc.) |
| `project.start_date` | `str` | Start date (DD-MM-YYYY or MM-YYYY) |
| `project.end_date` | `str` or `None` | End date (None if ongoing) |
| `project.links` | `dict` | Links (label → URL) |
| `project.project_type` | `str` | `"personal"` or `"academic"` (may be empty) |
| `project.member_count` | `int` or `None` | Optional positive number of people on the project team |
| `project.duration_weeks` | `int` or `None` | Optional time spent, in weeks; display it with the `weeks` filter |

---

## 3. Custom Jinja2 Filters

Two custom filters are registered for date handling:

### `format_date` — Display a date as MM-YYYY

Converts stored dates (DD-MM-YYYY or MM-YYYY) to a clean display format.

```jinja2
{{ project.start_date | format_date }}
{# Output: "09-2026" #}
```

### `duration` — Calculate and display duration in French

Takes an optional end date as argument. Returns a human-readable duration string.

```jinja2
{{ project.start_date | duration(project.end_date) }}
{# Output: "2 mois" or "1 an et 5 mois" #}
```

### `weeks` — Display a duration stored in weeks

Shows weeks below 8 weeks and months from 8 weeks on. Returns an empty string for a missing value. Built-in templates show it instead of the computed `duration` when a project has one.

```jinja2
{% if project.duration_weeks %}{{ project.duration_weeks | weeks }}{% endif %}
{# Output: "6 semaines" or "3 mois" #}
```

---

## 4. Common Patterns

### 4.1. Displaying a Date Range with Duration

This is the standard pattern used in both existing templates:

```jinja2
{% if project.start_date %}{{ project.start_date | format_date }}{% endif %}
{% if project.start_date and project.end_date %} – {% endif %}
{% if project.end_date %}{{ project.end_date | format_date }}{% elif project.start_date %} – Présent{% endif %}
{% if project.start_date %} ({{ project.start_date | duration(project.end_date) }}){% endif %}
```

Output example: `09-2026 – 11-2026 (2 mois)` or `01-2024 – Présent (2 ans et 10 mois)`

### 4.2. Conditional Sections

Wrap sections in `{% if %}` so they only appear when data exists:

```jinja2
{% if personal.summary %}
<section>
    <h2>Résumé Professionnel</h2>
    <p>{{ personal.summary }}</p>
</section>
{% endif %}
```

### 4.3. Iterating Over Lists

```jinja2
{% for project in projects %}
<div class="project">
    <h3>{{ project.title }}</h3>
    <p>{{ project.description }}</p>
</div>
{% endfor %}
```

### 4.4. Displaying Project Type in French

```jinja2
{% if project.project_type %}
    ({{ project.project_type | replace('personal', 'Personnel') | replace('academic', 'Académique') }})
{% endif %}
```

### 4.5. Displaying Contact Info

```jinja2
{% if personal.contact.email %}
    <span>{{ personal.contact.email }}</span>
{% endif %}
{% if personal.contact.phone %}
    <span>{{ personal.contact.phone }}</span>
{% endif %}
{% if personal.contact.linkedin %}
    <a href="{{ personal.contact.linkedin }}">LinkedIn</a>
{% endif %}
{% if personal.contact.github %}
    <a href="{{ personal.contact.github }}">GitHub</a>
{% endif %}
```

---

## 5. Template Structure Checklist

A complete template should include:

1. **`<!DOCTYPE html>`** declaration with `<html lang="fr">`
2. **`<head>`** with charset, title, and inline `<style>` block
3. **Header** with `{{ personal.name }}` and contact info
4. **Optional sections** (wrapped in `{% if %}`):
   - Résumé Professionnel (`personal.summary`)
   - Compétences (`personal.skills`)
   - Langues (`personal.languages`)
   - Centres d’intérêt (`personal.interests`)
   - Projets (`projects`)
   - Expérience Professionnelle (`personal.experience`)
   - Formation (`personal.education`)
5. **PDF-friendly CSS**: Use inline styles, avoid external resources

---

## 6. Minimal Working Example

```html
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <title>{{ personal.name }} - CV</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px 20px;
            color: #333;
        }
        h1 { margin-bottom: 10px; }
        h2 { border-bottom: 1px solid #ddd; padding-bottom: 5px; margin-top: 25px; }
        .project { margin-bottom: 20px; }
    </style>
</head>
<body>
    <header>
        <h1>{{ personal.name }}</h1>
        {% if personal.contact.email %}<p>{{ personal.contact.email }}</p>{% endif %}
    </header>

    {% if personal.summary %}
    <section>
        <h2>Résumé Professionnel</h2>
        <p>{{ personal.summary }}</p>
    </section>
    {% endif %}

    {% if personal.skills %}
    <section>
        <h2>Compétences</h2>
        {% for subsection, skills in personal.skills.items() %}
        {% if skills %}
        <h3>{{ subsection }}</h3>
        <ul>
            {% for skill in skills %}
            <li>{{ skill }}</li>
            {% endfor %}
        </ul>
        {% endif %}
        {% endfor %}
    </section>
    {% endif %}

    {% if personal.languages %}
    <section>
        <h2>Langues</h2>
        <ul>
            {% for language in personal.languages %}
            <li>{{ language }}</li>
            {% endfor %}
        </ul>
    </section>
    {% endif %}

    {% if personal.interests %}
    <section>
        <h2>Centres d’intérêt</h2>
        <ul>
            {% for interest in personal.interests %}
            <li>{{ interest }}</li>
            {% endfor %}
        </ul>
    </section>
    {% endif %}

    {% if projects %}
    <section>
        <h2>Projets</h2>
        {% for project in projects %}
        <div class="project">
            <h3>{{ project.title }}</h3>
            <p>{{ project.description }}</p>
            {% if project.technologies %}
            <p>Technologies: {{ project.technologies | join(', ') }}</p>
            {% endif %}
        </div>
        {% endfor %}
    </section>
    {% endif %}
</body>
</html>
```

---

## 7. Testing Your Template

1. Save the file as `templates/my-template.html`.
2. Run `python3 main.py generate-cv`.
3. When prompted for template, select `my-template`.
4. Choose Markdown export to quickly preview, or PDF for final output.

The template name (without `.html`) will appear in the template selection list automatically.

---

## 8. PDF Export Tips (WeasyPrint)

- **Inline CSS only**: WeasyPrint does not load external stylesheets or web fonts.
- **Avoid JavaScript**: No JS execution in PDF rendering.
- **Use standard fonts**: Stick to system fonts (Segoe UI, Arial, Helvetica, Times New Roman).
- **Page breaks**: Use `page-break-inside: avoid;` on project/experience blocks to prevent splitting across pages.
- **Local images**: Relative URLs (for example `<img src="assets/photo.jpg">` or a CSS `url(...)`) are resolved against the `templates/` directory in PDF export and in the live preview. Remote URLs are not recommended; base64 data URIs also work.
