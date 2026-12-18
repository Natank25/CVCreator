# How to Fill In Projects

Projects are kept in a reusable library and can be selected or filtered when generating a CV. Add them from the **Projets** screen so the application can validate and save the information for you.

## 1. Add or Edit a Project

1. Open the **Projets** screen.
2. Select **Créer** to add a project, or select a row and choose **Modifier** to update it.
3. Fill in the project details described below.
4. Choose **OK** to save. The project appears in the list; use **Actualiser** if you need to reload the list.

The title and description are required. A project title must also be unique (titles are compared without regard to uppercase/lowercase).

## 2. What to Enter

| Field | Required? | Guidance |
|---|---|---|
| **Titre** | Yes | Use a short, recognizable project name. Choose it carefully: changing the title in the edit form is not currently saved. |
| **Description** | Yes | Summarize what the project is in one sentence. It is always shown on the CV. |
| **Points clés** | No | One bullet point per line: your role, what you built, and a concrete result where possible. If you worked in a team, make your own role clear here. A configuration shows points clés only for the projects checked in its **Points clés** tab (configuration editor); unchecked projects appear without them. |
| **Nombre de membres** | No | Enter the positive total number of people on the project team, including yourself, when known. Leave blank if unknown. |
| **Durée** | No | Time spent on the project. Enter a whole number and choose **semaines** or **mois**; it is stored in weeks (1 month ≈ 4.33 weeks). CVs show it in weeks below 8 weeks (`6 semaines`) and in months from 8 weeks on (`3 mois`), in place of the duration calculated from the dates. Leave blank if unknown. |
| **Technologies** | No | Enter tools, languages, and frameworks separated by commas, for example `Python, Flask, PostgreSQL`. Keep the list relevant to the project. |
| **Étiquettes** | No | Add one category at a time in the tag field and press Enter. Existing tags are suggested as you type; tags are saved in lowercase. Reuse consistent tags (for example `web`, `devops`, or `game`) to make projects easier to find and filter. |
| **Début** | No | Enter a date as `JJ-MM-AAAA` (day-month-year) or `MM-AAAA` (month-year), such as `03-2024` or `15-03-2024`. |
| **Fin** | No | Use the same date format. Leave this blank while the project is ongoing. |
| **GitHub** | No | Add the full repository URL, for example `https://github.com/example/project`. |
| **Démo** | No | Add the full URL of a live demo, if available. |
| **Type** | Choose one | Select **Personnel** or **Académique**. New projects default to **Personnel**. |

Dates are checked for their format, but the form does not check whether the end date is after the start date. If you leave the start date empty, the project period will not be shown in the projects table.

## 3. Writing a Useful CV Description

- Keep the description to one sentence explaining the purpose: what is the project?
- In the points clés, start each line with an action and mention the part you personally handled, especially for group or academic work.
- Include a result, scale, or technical challenge when you can; avoid claims you cannot support.
- Keep the description concise and specific. Put technologies in the **Technologies** field rather than listing them without context in the description.
- Add only tags that help distinguish the project or match the kinds of roles you want to target. Reuse existing spellings where possible.

For example, instead of “A web application made for a class,” describe what it does, what you implemented, and which problem it solves.

## 4. YAML Example

The application stores the project library in `data/projects.yaml`. This page is a user-facing walkthrough; [`PROJECTS_GUIDE_LLM.md`](PROJECTS_GUIDE_LLM.md) is the sole canonical reference for creating or editing that YAML file. You normally edit projects in the application; the following shows how the same information is represented in YAML:

```yaml
projects:
  - title: Inventory Dashboard
    description: Dashboard to track stock levels and flag items that need replenishment.
    highlights:
      - Designed the PostgreSQL schema and the Flask REST API
      - Built the replenishment alerts used by 3 store managers
    technologies:
      - Python
      - Flask
      - PostgreSQL
    tags:
      - web
      - data
    start_date: 03-2024
    end_date: 11-2024
    links:
      github: https://github.com/example/inventory-dashboard
      demo: https://example.com/inventory
    project_type: academic
    member_count: 4
    duration_weeks: 35
```

Optional details can be omitted. An ongoing project can omit `end_date`; the application treats an absent or empty end date as ongoing.