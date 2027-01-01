# How to Fill In Personal Information

Your personal information, education, and work experience are stored in `data/personal.yaml` and used when generating a CV. The simplest way to manage them is through the application; the LLM reference [`PERSONAL_GUIDE_LLM.md`](PERSONAL_GUIDE_LLM.md) is the standalone authority if you need to create or edit the YAML file directly.

## 1. Enter your profile

1. Open the **Personnel** screen.
2. Enter your name. This is the only required field on this screen.
3. Add any contact details you want shown on your CV: email, phone, address, and LinkedIn profile.
4. Write a short professional summary if you want one.
5. Enter languages and interests as comma-separated values, for example `French, English` or `Reading, Hiking`.
6. Add a skills subsection, give it a name (such as `Programming Languages`), and enter its skills separated by commas, for example `Python, JavaScript`.
7. Select **Enregistrer**.

Use **Ajouter une sous-section** to organize skills under as many headings as you need. Each heading must be unique; subsections without skills are not saved.

Contact details, the summary, languages, and interests are optional. The application does not check email or LinkedIn formatting, so review these values yourself. Include only contact information you are comfortable sharing on a CV.

## 2. Add education

1. Open **Formation** and choose **Créer**.
2. Enter the institution and degree; both are required.
3. Add start and end dates if known. Leave the end date blank if the education is ongoing.
4. Add an optional description, such as a specialization or relevant program details.
5. Confirm the dialog to save the entry.

## 3. Add work experience

1. Open **Expérience** and choose **Créer**.
2. Enter the company and position; both are required.
3. Add start and end dates if known. Leave the end date blank for a current role.
4. Add an optional description of your responsibilities and contributions.
5. Confirm the dialog to save the entry.

Education and experience dates may be entered as `DD-MM-YYYY` (for example, `15-03-2024`) or `MM-YYYY` (for example, `03-2024`). The application checks that a non-empty date is a real date in one of these formats. It does not check that an end date comes after a start date. If the start date is blank, the entry's period is not displayed in its table.

## 4. Writing useful CV content

- Use a concise summary focused on your role, strengths, and target work. To tailor it to one CV, write a replacement in the **Résumé** tab of that configuration (configuration editor); leave it empty to keep this summary.
- Describe specific responsibilities and contributions rather than only listing duties.
- List each language and interest as a separate value in `personal.yaml`; the profile form accepts comma-separated values.
- Keep skills relevant and use consistent names; group related skills into named subsections and separate skills within each subsection with commas.
- Be accurate. Do not add qualifications, dates, responsibilities, or results you cannot support.
- Review the generated CV to check that the details and contact information appear as intended.

## 5. Editing the YAML file directly

The file is `data/personal.yaml`. Back it up before manual edits, keep the top-level keys and nested field names shown in [`PERSONAL_GUIDE_LLM.md`](PERSONAL_GUIDE_LLM.md), and quote date strings. The personal profile form rewrites the recognized profile fields when you save; extra top-level fields or contact keys not shown in that form may not be retained. Use the LLM reference for the complete YAML structure and constraints.