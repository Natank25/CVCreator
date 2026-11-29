"""CVCreator CLI — commandes interactives avec saisie étape par étape via stdin."""

from __future__ import annotations

import sys
from typing import List, Optional

import click

from src.cli.options import (
    CONFIGS_DIR_PATH,
    PERSONAL_FILE,
    PROJECTS_FILE,
    TEMPLATES_DIR_PATH,
)
from src.models.config import CVConfig
from src.models.personal import Education, Experience, PersonalInfo
from src.models.project import Project
from src.services.export_service import ExportService
from src.services.filter_service import FilterService
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.utils.dates import calculate_duration, format_date_display, validate_date_format
from src.utils.file_io import list_yaml_files, read_yaml, write_yaml


# ─── Utilitaires ─────────────────────────────────────────────────────────────

def _prompt_non_empty(prompt: str, default: str = "") -> str:
    """Demander à l'utilisateur jusqu'à obtenir une valeur non vide ou accepter la valeur par défaut."""
    while True:
        value = click.prompt(prompt, default=default, show_default=False)
        if value.strip():
            return value.strip()
        if default:
            click.echo("  → Utilisation de la valeur par défaut.")
            return default
        click.echo("  → Ce champ est obligatoire. Veuillez saisir une valeur.", err=True)


def _prompt_optional(prompt: str, default: str = "") -> str:
    """Demander un champ facultatif ; retourne une chaîne vide si laissé vide."""
    value = click.prompt(prompt, default=default, show_default=(default != ""))
    return value.strip()


def _prompt_comma_list(prompt: str, default: str = "") -> List[str]:
    """Demander une liste séparée par des virgules et retourner les éléments nettoyés."""
    raw = click.prompt(prompt, default=default, show_default=(default != ""))
    raw = raw.strip()
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def _prompt_date(prompt: str, default: str = "") -> str:
    """Demander une date au format JJ-MM-AAAA ou MM-AAAA, avec validation."""
    while True:
        value = click.prompt(prompt, default=default, show_default=(default != ""))
        value = value.strip()
        if not value:
            return ""
        if validate_date_format(value):
            return value
        click.echo("  → Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.", err=True)


def _prompt_member_count(prompt: str, default: Optional[int] = None) -> Optional[int]:
    """Demander un nombre de membres facultatif et valider sa valeur."""
    while True:
        value = click.prompt(
            prompt,
            default="" if default is None else str(default),
            show_default=default is not None,
        ).strip()
        if not value:
            return None
        try:
            member_count = int(value)
            if member_count > 0:
                return member_count
        except ValueError:
            pass
        click.echo("  → Entrez un entier positif ou laissez vide.", err=True)


def _prompt_links() -> dict[str, str]:
    """Demander des liens un par un."""
    links: dict[str, str] = {}
    click.echo("  → Ajouter des liens (ex. : github, site web). Appuyez sur Entrée sans nom pour terminer.")
    while True:
        name = click.prompt("  Nom du lien", default="", show_default=False)
        name = name.strip()
        if not name:
            break
        url = click.prompt("  URL", default="", show_default=False)
        url = url.strip()
        if url:
            links[name] = url
    return links


def _prompt_project_type(default: str = "") -> str:
    """Demander le type de projet (personnel ou académique)."""
    click.echo("  Type de projet :")
    click.echo("  1. Personnel")
    click.echo("  2. Académique")
    click.echo("  3. Aucun")
    while True:
        choice = click.prompt("  Choisissez (1/2/3)", default="", show_default=False)
        choice = choice.strip()
        if choice == "1":
            return "personal"
        if choice == "2":
            return "academic"
        if choice == "3":
            return ""
        click.echo("  → Choix invalide. Entrez 1, 2 ou 3.", err=True)


def _select_project_index(service: ProjectService) -> Optional[int]:
    """Afficher la liste numérotée des projets et demander un indice de sélection."""
    projects = service.list_projects()
    if not projects:
        click.echo("Aucun projet trouvé.")
        return None
    click.echo("\n  Projets :")
    for i, p in enumerate(projects, 1):
        tags = ", ".join(p.tags) if p.tags else ""
        click.echo(f"  {i}. {p.title} ({tags})")
    while True:
        raw = click.prompt("\n  Sélectionnez un numéro", default="", show_default=False)
        raw = raw.strip()
        if not raw:
            return None
        try:
            idx = int(raw)
            if 1 <= idx <= len(projects):
                return idx - 1
        except ValueError:
            pass
        click.echo("  → Sélection invalide. Réessayez.", err=True)


def _select_projects_manual(service: ProjectService) -> List[str]:
    """Permettre à l'utilisateur de sélectionner plusieurs projets par numéro (séparés par des virgules)."""
    projects = service.list_projects()
    if not projects:
        click.echo("Aucun projet trouvé.")
        return []
    click.echo("\n  Projets (sélectionnez par numéro, séparés par des virgules) :")
    for i, p in enumerate(projects, 1):
        tags = ", ".join(p.tags) if p.tags else ""
        click.echo(f"  {i}. {p.title} ({tags})")
    raw = click.prompt("\n  Sélectionnez les numéros", default="", show_default=False)
    raw = raw.strip()
    if not raw:
        return []
    selected: List[str] = []
    for part in raw.split(","):
        part = part.strip()
        try:
            idx = int(part)
            if 1 <= idx <= len(projects):
                selected.append(projects[idx - 1].title)
        except ValueError:
            click.echo(f"  → '{part}' n'est pas un numéro valide, ignoré.", err=True)
    if not selected:
        click.echo("Aucun projet sélectionné.")
        return []
    click.echo(f"  → Sélectionnés : {', '.join(selected)}")
    return selected


def _list_all_templates() -> List[str]:
    """Retourne les noms des modèles disponibles."""
    template_svc = TemplateService(TEMPLATES_DIR_PATH)
    return template_svc.list_templates()


def _load_personal() -> PersonalInfo:
    """Charger les informations personnelles depuis le fichier YAML."""
    try:
        data = read_yaml(PERSONAL_FILE)
        return PersonalInfo.from_dict(data)
    except FileNotFoundError:
        click.echo(
            "\n✗ Informations personnelles introuvables. Modifiez d'abord data/personal.yaml.",
            err=True,
        )
        sys.exit(1)


def _save_personal(personal: PersonalInfo) -> None:
    """Sauvegarder les informations personnelles dans le fichier YAML."""
    write_yaml(PERSONAL_FILE, personal.to_dict())


def _select_education_index(personal: PersonalInfo) -> Optional[int]:
    """Afficher la liste numérotée des formations et demander un indice de sélection."""
    educations = personal.education
    if not educations:
        click.echo("Aucune formation trouvée.")
        return None
    click.echo("\n  Formations :")
    for i, edu in enumerate(educations, 1):
        start_display = format_date_display(edu.start_date) if edu.start_date else ""
        end_display = format_date_display(edu.end_date) if edu.end_date else "Présent"
        period = f"{start_display} – {end_display}" if start_display else "—"
        duration = calculate_duration(edu.start_date, edu.end_date)
        if duration:
            period += f" ({duration})"
        click.echo(f"  {i}. {edu.degree} — {edu.institution} ({period})")
    while True:
        raw = click.prompt("\n  Sélectionnez un numéro", default="", show_default=False)
        raw = raw.strip()
        if not raw:
            return None
        try:
            idx = int(raw)
            if 1 <= idx <= len(educations):
                return idx - 1
        except ValueError:
            pass
        click.echo("  → Sélection invalide. Réessayez.", err=True)


def _select_experience_index(personal: PersonalInfo) -> Optional[int]:
    """Afficher la liste numérotée des expériences et demander un indice de sélection."""
    experiences = personal.experience
    if not experiences:
        click.echo("Aucune expérience trouvée.")
        return None
    click.echo("\n  Expériences :")
    for i, exp in enumerate(experiences, 1):
        start_display = format_date_display(exp.start_date) if exp.start_date else ""
        end_display = format_date_display(exp.end_date) if exp.end_date else "Présent"
        period = f"{start_display} – {end_display}" if start_display else "—"
        duration = calculate_duration(exp.start_date, exp.end_date)
        if duration:
            period += f" ({duration})"
        click.echo(f"  {i}. {exp.position} chez {exp.company} ({period})")
    while True:
        raw = click.prompt("\n  Sélectionnez un numéro", default="", show_default=False)
        raw = raw.strip()
        if not raw:
            return None
        try:
            idx = int(raw)
            if 1 <= idx <= len(experiences):
                return idx - 1
        except ValueError:
            pass
        click.echo("  → Sélection invalide. Réessayez.", err=True)


# ─── Commandes ───────────────────────────────────────────────────────────────

@click.group()
def cli() -> None:
    """CVCreator — générez des CV personnalisés à partir de votre bibliothèque de projets."""
    pass


@cli.command("add-project")
def add_project() -> None:
    """Ajouter un nouveau projet à la bibliothèque avec des invites interactives."""
    click.echo("=== Ajouter un Nouveau Projet ===\n")

    title = _prompt_non_empty("  Titre")
    description = _prompt_non_empty("  Description")
    member_count = _prompt_member_count("  Nombre de membres (facultatif)")
    technologies = _prompt_comma_list("  Technologies (séparées par des virgules)")
    tags = _prompt_comma_list("  Étiquettes (séparées par des virgules)")
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)")
    end_date = _prompt_date("  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)")
    project_type = _prompt_project_type()
    links = _prompt_links()

    project = Project(
        title=title,
        description=description,
        technologies=technologies,
        tags=tags,
        start_date=start_date,
        end_date=end_date if end_date else None,
        links=links,
        project_type=project_type,
        member_count=member_count,
    )

    service = ProjectService(PROJECTS_FILE)
    try:
        service.add_project(project)
        click.echo(f"\n✓ Projet '{title}' ajouté avec succès.")
    except ValueError as e:
        click.echo(f"\n✗ Erreur : {e}", err=True)
        sys.exit(1)


@cli.command("list-projects")
def list_projects() -> None:
    """Lister tous les projets de la bibliothèque."""
    service = ProjectService(PROJECTS_FILE)
    projects = service.list_projects()
    if not projects:
        click.echo("Aucun projet dans la bibliothèque. Utilisez 'add-project' pour en créer un.")
        return

    click.echo(f"\n  Projets ({len(projects)}):\n")
    for i, p in enumerate(projects, 1):
        tags = ", ".join(p.tags) if p.tags else "—"
        tech = ", ".join(p.technologies) if p.technologies else "—"
        type_label = {"personal": "Personnel", "academic": "Académique"}.get(p.project_type, "—")
        start_display = format_date_display(p.start_date) if p.start_date else ""
        end_display = format_date_display(p.end_date) if p.end_date else "Présent"
        period = f"{start_display} – {end_display}" if start_display else "—"
        duration = calculate_duration(p.start_date, p.end_date)
        click.echo(f"  {i}. {p.title}")
        click.echo(f"     Type : {type_label}")
        click.echo(f"     Membres : {p.member_count if p.member_count is not None else '—'}")
        if duration:
            click.echo(f"     Période : {period} ({duration})")
        else:
            click.echo(f"     Période : {period}")
        click.echo(f"     Étiquettes : {tags}")
        click.echo(f"     Technologies : {tech}")
        click.echo(f"     Description : {p.description}")
        if p.links:
            click.echo(f"     Liens : {', '.join(f'{k}: {v}' for k, v in p.links.items())}")
        click.echo()


@cli.command("edit-project")
def edit_project() -> None:
    """Modifier un projet existant avec des invites interactives."""
    service = ProjectService(PROJECTS_FILE)
    idx = _select_project_index(service)
    if idx is None:
        click.echo("Annulé.")
        return

    projects = service.list_projects()
    p = projects[idx]

    click.echo(f"\n=== Modification : {p.title} ===\n")

    description = _prompt_non_empty("  Description", p.description)
    member_count = _prompt_member_count("  Nombre de membres (facultatif)", p.member_count)
    technologies = _prompt_comma_list(
        "  Technologies (séparées par des virgules)",
        ", ".join(p.technologies),
    )
    tags = _prompt_comma_list("  Étiquettes (séparées par des virgules)", ", ".join(p.tags))
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)", p.start_date)
    end_date = _prompt_date(
        "  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)",
        p.end_date or "",
    )
    project_type = _prompt_project_type(p.project_type)

    click.echo("  → Liens (actuels) :")
    if p.links:
        for k, v in p.links.items():
            click.echo(f"    {k}: {v}")
    else:
        click.echo("    (aucun)")

    replace_links = click.confirm("  Remplacer les liens ?", default=False)
    if replace_links:
        links = _prompt_links()
    else:
        links = p.links

    try:
        service.edit_project(
            p.title,
            description=description,
            technologies=technologies,
            tags=tags,
            start_date=start_date,
            end_date=end_date if end_date else None,
            links=links,
            project_type=project_type,
            member_count=member_count,
        )
        click.echo(f"\n✓ Projet '{p.title}' mis à jour.")
    except ValueError as e:
        click.echo(f"\n✗ Erreur : {e}", err=True)
        sys.exit(1)


@cli.command("delete-project")
def delete_project() -> None:
    """Supprimer un projet de la bibliothèque."""
    service = ProjectService(PROJECTS_FILE)
    idx = _select_project_index(service)
    if idx is None:
        click.echo("Annulé.")
        return

    projects = service.list_projects()
    p = projects[idx]

    if click.confirm(f"\n  Supprimer '{p.title}' ?", default=False):
        service.delete_project(p.title)
        click.echo(f"✓ Projet '{p.title}' supprimé.")
    else:
        click.echo("Annulé.")


@cli.command("filter-projects")
def filter_projects() -> None:
    """Filtrer les projets par type ou étiquettes avec des invites interactives."""
    service = ProjectService(PROJECTS_FILE)
    all_projects = service.list_projects()
    if not all_projects:
        click.echo("Aucun projet dans la bibliothèque.")
        return

    filter_svc = FilterService()

    # Filtrer par type de projet
    click.echo("\n  Filtrer par type de projet ?")
    click.echo("  1. Tous")
    click.echo("  2. Personnel uniquement")
    click.echo("  3. Académique uniquement")
    while True:
        type_choice = click.prompt("  Choisissez (1/2/3)", default="1", show_default=False)
        type_choice = type_choice.strip()
        if type_choice in ("1", "2", "3"):
            break
        click.echo("  → Choix invalide. Entrez 1, 2 ou 3.", err=True)

    filtered = all_projects
    if type_choice == "2":
        filtered = filter_svc.filter_by_type(all_projects, "personal")
    elif type_choice == "3":
        filtered = filter_svc.filter_by_type(all_projects, "academic")

    # Collecter toutes les étiquettes disponibles
    all_tags: List[str] = sorted({tag for p in filtered for tag in p.tags})
    if all_tags:
        click.echo(f"\n  Étiquettes disponibles : {', '.join(all_tags)}")

    tags = _prompt_comma_list("  Filtrer par étiquettes (séparées par des virgules)")
    if tags:
        filtered = filter_svc.filter_by_tags(filtered, tags)

    if not filtered:
        click.echo("\n  Aucun projet ne correspond aux filtres sélectionnés.")
        return

    click.echo(f"\n  {len(filtered)} projet(s) trouvé(s) :\n")
    for i, p in enumerate(filtered, 1):
        tags_str = ", ".join(p.tags) if p.tags else "—"
        type_label = {"personal": "Personnel", "academic": "Académique"}.get(p.project_type, "")
        type_prefix = f" [{type_label}]" if type_label else ""
        click.echo(f"  {i}.{type_prefix} {p.title} ({tags_str})")
    click.echo()


@cli.command("generate-cv")
def generate_cv() -> None:
    """Générer un CV avec sélection interactive des projets et paramètres."""
    service = ProjectService(PROJECTS_FILE)
    all_projects = service.list_projects()
    if not all_projects:
        click.echo("Aucun projet dans la bibliothèque. Ajoutez-en d'abord.")
        return

    click.echo("\n=== Générer un CV ===\n")
    click.echo("  Comment sélectionner les projets ?")
    click.echo("  1. Sélection manuelle")
    click.echo("  2. Filtrer par étiquettes")
    click.echo("  3. [Tous les projets]")

    while True:
        method = click.prompt("  Choisissez (1/2/3)", default="3", show_default=False)
        method = method.strip()
        if method in ("1", "2", "3"):
            break
        click.echo("  → Choix invalide. Entrez 1, 2 ou 3.", err=True)

    filter_svc = FilterService()
    selected: List[Project] = []

    if method == "1":
        titles = _select_projects_manual(service)
        if not titles:
            click.echo("Aucun projet sélectionné. Abandon.")
            return
        selected = [p for p in all_projects if p.title in titles]
    elif method == "2":
        all_tags: List[str] = sorted({tag for p in all_projects for tag in p.tags})
        if all_tags:
            click.echo(f"\n  Étiquettes disponibles : {', '.join(all_tags)}")
        tags = _prompt_comma_list("  Filtrer par étiquettes (séparées par des virgules)")
        if not tags:
            click.echo("Aucune étiquette fournie. Abandon.")
            return
        selected = filter_svc.filter_by_tags(all_projects, tags)
        if not selected:
            click.echo("Aucun projet ne correspond aux étiquettes sélectionnées.")
            return
    else:
        selected = all_projects

    click.echo(f"  → {len(selected)} projet(s) sélectionné(s) pour le CV.")

    # Sélection du modèle
    templates = _list_all_templates()
    if not templates:
        click.echo("Aucun modèle trouvé.")
        return

    click.echo(f"\n  Modèles disponibles : {', '.join(templates)}")
    template_name = click.prompt("  Modèle", default=templates[0])

    # Format de sortie
    click.echo("\n  Format de sortie :")
    click.echo("  1. [PDF]")
    click.echo("  2. Markdown")
    while True:
        fmt_choice = click.prompt("  Choisissez (1/2)", default="1", show_default=False)
        fmt_choice = fmt_choice.strip()
        if fmt_choice in ("1", "2"):
            fmt = "pdf" if fmt_choice == "1" else "markdown"
            break
        click.echo("  → Choix invalide. Entrez 1 ou 2.", err=True)

    output_file = _prompt_optional("  Nom du fichier de sortie", f"cv_{template_name}")

    # Rendu et export
    template_svc = TemplateService(TEMPLATES_DIR_PATH)
    export_svc = ExportService()

    try:
        personal_data = read_yaml(PERSONAL_FILE)
        personal = PersonalInfo.from_dict(personal_data)
    except FileNotFoundError:
        click.echo(
            "\n✗ Informations personnelles introuvables. Modifiez d'abord data/personal.yaml.", err=True
        )
        sys.exit(1)

    try:
        html = template_svc.render(template_name, personal, selected)
    except Exception as e:
        click.echo(f"\n✗ Erreur de modèle : {e}", err=True)
        sys.exit(1)

    # Assurer l'extension correcte
    if fmt == "pdf" and not output_file.endswith(".pdf"):
        output_file += ".pdf"
    elif fmt == "markdown" and not output_file.endswith(".md"):
        output_file += ".md"

    try:
        if fmt == "pdf":
            export_svc.export_to_pdf(html, output_file)
        else:
            export_svc.export_to_markdown(html, output_file)
        click.echo(f"\n✓ CV généré : {output_file}")
    except ImportError as e:
        click.echo(f"\n✗ {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"\n✗ Erreur d'export : {e}", err=True)
        sys.exit(1)


@cli.command("save-config")
def save_config() -> None:
    """Enregistrer une configuration de CV pour une utilisation ultérieure."""
    click.echo("\n=== Enregistrer la Configuration ===\n")

    name = _prompt_non_empty("  Nom de la configuration")
    templates = _list_all_templates()
    if not templates:
        click.echo("Aucun modèle trouvé.")
        return

    click.echo(f"  Modèles disponibles : {', '.join(templates)}")
    template = click.prompt("  Modèle", default=templates[0])

    click.echo("\n  Méthode de sélection des projets :")
    click.echo("  1. Tous les projets")
    click.echo("  2. Filtrer par étiquettes")
    while True:
        method = click.prompt("  Choisissez (1/2)", default="1", show_default=False)
        method = method.strip()
        if method in ("1", "2"):
            break
        click.echo("  → Choix invalide.", err=True)

    filter_tags: List[str] = []
    if method == "2":
        filter_tags = _prompt_comma_list("  Étiquettes (séparées par des virgules)")
        if not filter_tags:
            click.echo("Au moins une étiquette est requise pour le filtrage par étiquettes.")
            return

    config = CVConfig(
        name=name,
        template=template,
        filter_tags=filter_tags,
        selected_projects=[],
    )
    config_path = CONFIGS_DIR_PATH + "/" + name + ".yaml"
    write_yaml(config_path, config.to_dict())
    click.echo(f"\n✓ Configuration '{name}' enregistrée.")


@cli.command("load-config")
def load_config() -> None:
    """Charger une configuration enregistrée et générer un CV."""
    configs = list_yaml_files(CONFIGS_DIR_PATH)
    if not configs:
        click.echo("Aucune configuration enregistrée. Utilisez 'save-config' d'abord.")
        return

    click.echo("\n  Configurations enregistrées :")
    cfg_names: List[str] = []
    for i, cfg_path in enumerate(configs, 1):
        cfg_data = read_yaml(cfg_path)
        cfg = CVConfig.from_dict(cfg_data)
        cfg_names.append(cfg.name)
        tags = ", ".join(cfg.filter_tags) if cfg.filter_tags else "tous les projets"
        click.echo(f"  {i}. {cfg.name} (modèle : {cfg.template}, projets : {tags})")

    while True:
        raw = click.prompt("\n  Sélectionnez un numéro", default="", show_default=False)
        raw = raw.strip()
        if not raw:
            click.echo("Annulé.")
            return
        try:
            idx = int(raw)
            if 1 <= idx <= len(cfg_names):
                break
        except ValueError:
            pass
        click.echo("  → Sélection invalide.", err=True)

    chosen_name = cfg_names[idx - 1]
    cfg_path = configs[idx - 1]
    cfg_data = read_yaml(cfg_path)
    cfg = CVConfig.from_dict(cfg_data)

    click.echo(f"\n  Chargement de la configuration : {cfg.name}")

    # Résoudre les projets depuis la configuration
    service = ProjectService(PROJECTS_FILE)
    all_projects = service.list_projects()
    filter_svc = FilterService()

    if cfg.filter_tags:
        selected = filter_svc.filter_by_tags(all_projects, cfg.filter_tags)
    elif cfg.selected_projects:
        selected = [p for p in all_projects if p.title in cfg.selected_projects]
    else:
        selected = all_projects

    if not selected:
        click.echo("Aucun projet ne correspond à cette configuration.")
        return

    # Demander le format de sortie
    click.echo("\n  Format de sortie :")
    click.echo("  1. [PDF]")
    click.echo("  2. Markdown")
    while True:
        fmt_choice = click.prompt("  Choisissez (1/2)", default="1", show_default=False)
        fmt_choice = fmt_choice.strip()
        if fmt_choice in ("1", "2"):
            fmt = "pdf" if fmt_choice == "1" else "markdown"
            break
        click.echo("  → Choix invalide.", err=True)

    output_file = _prompt_optional("  Nom du fichier de sortie", f"cv_{cfg.template}")

    template_svc = TemplateService(TEMPLATES_DIR_PATH)
    export_svc = ExportService()

    try:
        personal_data = read_yaml(PERSONAL_FILE)
        personal = PersonalInfo.from_dict(personal_data)
    except FileNotFoundError:
        click.echo(
            "\n✗ Informations personnelles introuvables. Modifiez d'abord data/personal.yaml.", err=True
        )
        sys.exit(1)

    personal, selected = filter_svc.apply_content_filters(personal, selected, cfg)

    try:
        html = template_svc.render(cfg.template, personal, selected)
    except Exception as e:
        click.echo(f"\n✗ Erreur de modèle : {e}", err=True)
        sys.exit(1)

    if fmt == "pdf" and not output_file.endswith(".pdf"):
        output_file += ".pdf"
    elif fmt == "markdown" and not output_file.endswith(".md"):
        output_file += ".md"

    try:
        if fmt == "pdf":
            export_svc.export_to_pdf(html, output_file)
        else:
            export_svc.export_to_markdown(html, output_file)
        click.echo(f"\n✓ CV généré : {output_file}")
    except ImportError as e:
        click.echo(f"\n✗ {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"\n✗ Erreur d'export : {e}", err=True)
        sys.exit(1)


# ─── Gestion des expériences ─────────────────────────────────────────────────

@cli.command("add-experience")
def add_experience() -> None:
    """Ajouter une nouvelle expérience professionnelle avec des invites interactives."""
    click.echo("=== Ajouter une Expérience Professionnelle ===\n")

    company = _prompt_non_empty("  Entreprise")
    position = _prompt_non_empty("  Poste")
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)")
    end_date = _prompt_date("  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)")
    description = _prompt_optional("  Description (responsabilités, réalisations)")

    personal = _load_personal()
    exp = Experience(
        company=company,
        position=position,
        start_date=start_date,
        end_date=end_date if end_date else "",
        description=description,
    )
    personal.experience.append(exp)
    _save_personal(personal)
    click.echo(f"\n✓ Expérience '{position} chez {company}' ajoutée avec succès.")


@cli.command("edit-experience")
def edit_experience() -> None:
    """Modifier une expérience professionnelle existante avec des invites interactives."""
    personal = _load_personal()
    idx = _select_experience_index(personal)
    if idx is None:
        click.echo("Annulé.")
        return

    exp = personal.experience[idx]
    click.echo(f"\n=== Modification : {exp.position} chez {exp.company} ===\n")

    company = _prompt_non_empty("  Entreprise", exp.company)
    position = _prompt_non_empty("  Poste", exp.position)
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)", exp.start_date)
    end_date = _prompt_date(
        "  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)",
        exp.end_date,
    )
    description = _prompt_optional("  Description (responsabilités, réalisations)", exp.description)

    personal.experience[idx] = Experience(
        company=company,
        position=position,
        start_date=start_date,
        end_date=end_date if end_date else "",
        description=description,
    )
    _save_personal(personal)
    click.echo(f"\n✓ Expérience '{position} chez {company}' mise à jour.")


@cli.command("delete-experience")
def delete_experience() -> None:
    """Supprimer une expérience professionnelle."""
    personal = _load_personal()
    idx = _select_experience_index(personal)
    if idx is None:
        click.echo("Annulé.")
        return

    exp = personal.experience[idx]
    if click.confirm(f"\n  Supprimer '{exp.position} chez {exp.company}' ?", default=False):
        personal.experience.pop(idx)
        _save_personal(personal)
        click.echo(f"✓ Expérience '{exp.position} chez {exp.company}' supprimée.")
    else:
        click.echo("Annulé.")


# ─── Gestion des formations ──────────────────────────────────────────────────

@cli.command("add-education")
def add_education() -> None:
    """Ajouter une nouvelle formation avec des invites interactives."""
    click.echo("=== Ajouter une Formation ===\n")

    institution = _prompt_non_empty("  Établissement")
    degree = _prompt_non_empty("  Diplôme")
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)")
    end_date = _prompt_date("  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)")
    description = _prompt_optional("  Description (méthodologie, détails)")

    personal = _load_personal()
    edu = Education(
        institution=institution,
        degree=degree,
        start_date=start_date,
        end_date=end_date if end_date else "",
        description=description,
    )
    personal.education.append(edu)
    _save_personal(personal)
    click.echo(f"\n✓ Formation '{degree} à {institution}' ajoutée avec succès.")


@cli.command("edit-education")
def edit_education() -> None:
    """Modifier une formation existante avec des invites interactives."""
    personal = _load_personal()
    idx = _select_education_index(personal)
    if idx is None:
        click.echo("Annulé.")
        return

    edu = personal.education[idx]
    click.echo(f"\n=== Modification : {edu.degree} — {edu.institution} ===\n")

    institution = _prompt_non_empty("  Établissement", edu.institution)
    degree = _prompt_non_empty("  Diplôme", edu.degree)
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)", edu.start_date)
    end_date = _prompt_date(
        "  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)",
        edu.end_date,
    )
    description = _prompt_optional("  Description (méthodologie, détails)", edu.description)

    personal.education[idx] = Education(
        institution=institution,
        degree=degree,
        start_date=start_date,
        end_date=end_date if end_date else "",
        description=description,
    )
    _save_personal(personal)
    click.echo(f"\n✓ Formation '{degree} à {institution}' mise à jour.")


@cli.command("delete-education")
def delete_education() -> None:
    """Supprimer une formation."""
    personal = _load_personal()
    idx = _select_education_index(personal)
    if idx is None:
        click.echo("Annulé.")
        return

    edu = personal.education[idx]
    if click.confirm(f"\n  Supprimer '{edu.degree} à {edu.institution}' ?", default=False):
        personal.education.pop(idx)
        _save_personal(personal)
        click.echo(f"✓ Formation '{edu.degree} à {edu.institution}' supprimée.")
    else:
        click.echo("Annulé.")
