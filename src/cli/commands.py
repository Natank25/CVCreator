"""CVCreator CLI — commandes interactives avec saisie étape par étape via stdin."""

from __future__ import annotations

import glob
import os
import sys
from contextlib import contextmanager
from typing import Iterator, List, Optional

import click
import yaml

from src.models.config import CVConfig
from src.models.personal import Education, Experience, PersonalInfo
from src.models.project import Project
from src.paths import (
    CONFIGS_DIR_PATH,
    DEFAULT_CVS_FILE,
    PERSONAL_FILE,
    PROJECTS_FILE,
    TEMPLATES_DIR_PATH,
)
from src.services.config_service import ConfigService
from src.services.cv_builder import CVBuilder
from src.services.export_service import ExportService
from src.services.filter_service import FilterService
from src.services.personal_service import PersonalService
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.utils.dates import (
    calculate_duration,
    format_date_display,
    format_weeks,
    parse_duration_weeks,
    validate_date_format,
)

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


def _prompt_duration(prompt: str, default: Optional[int] = None) -> Optional[int]:
    """Demander une durée facultative (semaines ou mois) et la renvoyer en semaines."""
    while True:
        value = click.prompt(
            prompt,
            default="" if default is None else f"{default} semaines",
            show_default=default is not None,
        )
        try:
            return parse_duration_weeks(value)
        except ValueError as e:
            click.echo(f"  → {e}", err=True)


def _prompt_highlights() -> List[str]:
    """Demander des points clés un par un, jusqu'à une ligne vide."""
    highlights: List[str] = []
    click.echo("  → Points clés (un par ligne). Appuyez sur Entrée sur une ligne vide pour terminer.")
    while True:
        line = click.prompt("  Point clé", default="", show_default=False).strip()
        if not line:
            return highlights
        highlights.append(line)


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
        return PersonalService(PERSONAL_FILE).load()
    except FileNotFoundError:
        click.echo(
            "\n✗ Informations personnelles introuvables. Modifiez d'abord data/personal.yaml.",
            err=True,
        )
        sys.exit(1)
    except (ValueError, yaml.YAMLError) as e:
        click.echo(f"\n✗ data/personal.yaml est invalide : {e}", err=True)
        sys.exit(1)


def _save_personal(personal: PersonalInfo) -> None:
    """Sauvegarder les informations personnelles dans le fichier YAML."""
    PersonalService(PERSONAL_FILE).save(personal)


_EXTENSIONS = {"pdf": ".pdf", "markdown": ".md"}


def _with_extension(output_file: str, fmt: str) -> str:
    """Ajouter l'extension du format au nom de fichier si elle manque."""
    ext = _EXTENSIONS[fmt]
    return output_file if output_file.endswith(ext) else output_file + ext


def _complete_paths(text: str, ext: str) -> List[str]:
    """Chemins existants commençant par ``text`` : dossiers et fichiers ``ext``."""
    matches = []
    for path in sorted(glob.glob(glob.escape(os.path.expanduser(text)) + "*")):
        if os.path.isdir(path):
            matches.append(path + os.sep)
        elif path.endswith(ext):
            matches.append(path)
    return matches


@contextmanager
def _path_completion(ext: str) -> Iterator[None]:
    """Activer la complétion par tabulation des chemins pendant une saisie."""
    try:
        import readline
    except ImportError:  # pas de readline (ex. Windows) : saisie sans complétion
        yield
        return

    previous_completer = readline.get_completer()
    previous_delims = readline.get_completer_delims()
    cache: List[str] = []

    def completer(text: str, state: int) -> Optional[str]:
        if state == 0:
            cache[:] = _complete_paths(text, ext)
        return cache[state] if state < len(cache) else None

    readline.set_completer(completer)
    readline.set_completer_delims("\t\n")
    if "libedit" in (readline.__doc__ or ""):
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")
    try:
        yield
    finally:
        readline.set_completer(previous_completer)
        readline.set_completer_delims(previous_delims)


def _output_path(path: str, fmt: str) -> Optional[str]:
    """Chemin final avec extension, ou None (message affiché) si c'est un dossier."""
    path = os.path.expanduser(path)
    output_file = _with_extension(path, fmt) if os.path.basename(path) else path
    if os.path.isdir(path) or os.path.isdir(output_file):
        click.echo(f"  → « {path} » est un dossier. Choisissez un nom de fichier.", err=True)
        return None
    return output_file


def _choose_output_file(
    fmt: str, default: str, given: Optional[str] = None, replace: bool = False
) -> str:
    """Fichier de sortie : ``given`` ou saisie avec complétion, puis confirmation d'écrasement.

    Avec ``replace``, un fichier existant est écrasé sans confirmation. Un ``given``
    invalide (dossier) termine la commande ; s'il existe et que l'écrasement est
    refusé, un autre nom est demandé.
    """
    candidate = given
    while True:
        if candidate is None:
            with _path_completion(_EXTENSIONS[fmt]):
                raw = _prompt_optional("  Nom du fichier de sortie (Tab pour compléter)", default)
            output_file = _output_path(raw or default, fmt)
            if output_file is None:
                continue
        else:
            output_file = _output_path(candidate, fmt)
            if output_file is None:
                sys.exit(1)
            candidate = None
        if replace or not os.path.exists(output_file):
            return output_file
        if click.confirm(f"  Le fichier « {output_file} » existe déjà. L'écraser ?", default=False):
            return output_file


def _resolve_format(fmt: Optional[str], output: Optional[str]) -> Optional[str]:
    """Normaliser --format et le déduire de l'extension de --output si absent.

    Raises:
        click.UsageError: Si l'extension de --output contredit --format.
    """
    if fmt is not None:
        fmt = "markdown" if fmt.lower() in ("md", "markdown") else "pdf"
    if output:
        inferred = next((f for f, ext in _EXTENSIONS.items() if output.lower().endswith(ext)), None)
        if fmt is None:
            return inferred
        if inferred is not None and inferred != fmt:
            raise click.UsageError(
                f"L'extension de --output ({output}) ne correspond pas au format '{fmt}'."
            )
    return fmt


def _choose_format(fmt: Optional[str]) -> str:
    """Retourner ``fmt`` s'il est fourni, sinon demander le format de sortie."""
    if fmt is not None:
        return fmt
    click.echo("\n  Format de sortie :")
    click.echo("  1. [PDF]")
    click.echo("  2. Markdown")
    while True:
        fmt_choice = click.prompt("  Choisissez (1/2)", default="1", show_default=False)
        fmt_choice = fmt_choice.strip()
        if fmt_choice in ("1", "2"):
            return "pdf" if fmt_choice == "1" else "markdown"
        click.echo("  → Choix invalide. Entrez 1 ou 2.", err=True)


def _export(html: str, fmt: str, output_file: str) -> None:
    """Exporter le HTML rendu au format demandé et quitter en cas d'erreur."""
    output_file = _with_extension(output_file, fmt)

    export_svc = ExportService(base_url=TEMPLATES_DIR_PATH)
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

@click.group(context_settings={"help_option_names": ["-h", "--help"]})
def cli() -> None:
    """CVCreator — générez des CV personnalisés à partir de votre bibliothèque de projets."""
    pass


@cli.command("add-project")
def add_project() -> None:
    """Ajouter un nouveau projet à la bibliothèque avec des invites interactives."""
    click.echo("=== Ajouter un Nouveau Projet ===\n")

    title = _prompt_non_empty("  Titre")
    description = _prompt_non_empty("  Description (une phrase)")
    highlights = _prompt_highlights()
    member_count = _prompt_member_count("  Nombre de membres (facultatif)")
    duration_weeks = _prompt_duration("  Durée (ex: 6 semaines, 3 mois ; facultatif)")
    technologies = _prompt_comma_list("  Technologies (séparées par des virgules)")
    tags = _prompt_comma_list("  Étiquettes (séparées par des virgules)")
    start_date = _prompt_date("  Date de début (JJ-MM-AAAA ou MM-AAAA)")
    end_date = _prompt_date("  Date de fin (JJ-MM-AAAA ou MM-AAAA, laissez vide si en cours)")
    project_type = _prompt_project_type()
    links = _prompt_links()

    project = Project(
        title=title,
        description=description,
        highlights=highlights,
        technologies=technologies,
        tags=tags,
        start_date=start_date,
        end_date=end_date if end_date else None,
        links=links,
        project_type=project_type,
        member_count=member_count,
        duration_weeks=duration_weeks,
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
        click.echo(f"     Durée : {format_weeks(p.duration_weeks) or '—'}")
        if duration:
            click.echo(f"     Période : {period} ({duration})")
        else:
            click.echo(f"     Période : {period}")
        click.echo(f"     Étiquettes : {tags}")
        click.echo(f"     Technologies : {tech}")
        click.echo(f"     Description : {p.description}")
        for highlight in p.highlights:
            click.echo(f"       • {highlight}")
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

    description = _prompt_non_empty("  Description (une phrase)", p.description)

    click.echo("  → Points clés (actuels) :")
    for highlight in p.highlights or ["(aucun)"]:
        click.echo(f"    {highlight}")
    if click.confirm("  Remplacer les points clés ?", default=False):
        highlights = _prompt_highlights()
    else:
        highlights = p.highlights

    member_count = _prompt_member_count("  Nombre de membres (facultatif)", p.member_count)
    duration_weeks = _prompt_duration(
        "  Durée (ex: 6 semaines, 3 mois ; facultatif)", p.duration_weeks
    )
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
            highlights=highlights,
            technologies=technologies,
            tags=tags,
            start_date=start_date,
            end_date=end_date if end_date else None,
            links=links,
            project_type=project_type,
            member_count=member_count,
            duration_weeks=duration_weeks,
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
@click.option(
    "-c",
    "--config",
    "config_name",
    metavar="NOM",
    help="Générer à partir d'une configuration enregistrée (nom, insensible à la casse).",
)
@click.option(
    "-f",
    "--format",
    "fmt",
    type=click.Choice(["pdf", "markdown", "md"], case_sensitive=False),
    help="Format de sortie (par défaut : déduit de --output, sinon demandé).",
)
@click.option(
    "-o",
    "--output",
    metavar="FICHIER",
    help="Fichier de sortie ; l'extension est ajoutée si elle manque.",
)
@click.option(
    "-r",
    "--replace",
    is_flag=True,
    help="Écraser le fichier de sortie s'il existe, sans confirmation.",
)
def generate_cv(
    config_name: Optional[str], fmt: Optional[str], output: Optional[str], replace: bool
) -> None:
    """Générer un CV avec sélection interactive des projets et paramètres.

    Avec --config, les projets, le modèle et le contenu proviennent de la
    configuration enregistrée ; seuls le format et le fichier de sortie sont demandés.
    Les options --format, --output et --replace évitent les questions correspondantes.
    """
    fmt = _resolve_format(fmt, output)
    if config_name is not None:
        config_svc = ConfigService(CONFIGS_DIR_PATH)
        cfg = config_svc.get_config(config_name)
        if cfg is None:
            click.echo(f"✗ Configuration introuvable : {config_name}", err=True)
            names = [c.name for c in config_svc.list_configs()]
            if names:
                click.echo(f"  Configurations disponibles : {', '.join(names)}", err=True)
            sys.exit(1)
        _generate_from_config(cfg, fmt, output, replace)
        return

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
    click.echo("  4. Utiliser une configuration enregistrée")

    while True:
        method = click.prompt("  Choisissez (1/2/3/4)", default="3", show_default=False)
        method = method.strip()
        if method in ("1", "2", "3", "4"):
            break
        click.echo("  → Choix invalide. Entrez 1, 2, 3 ou 4.", err=True)

    if method == "4":
        cfg = _choose_config(ConfigService(CONFIGS_DIR_PATH))
        if cfg is not None:
            _generate_from_config(cfg, fmt, output, replace)
        return

    filter_svc = FilterService()
    selected: List[Project] = []

    if method == "1":
        titles = _select_projects_manual(service)
        if not titles:
            click.echo("Aucun projet sélectionné. Abandon.")
            return
        selected = filter_svc.select_by_titles(all_projects, titles)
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

    fmt = _choose_format(fmt)
    output_file = _choose_output_file(fmt, f"cv_{template_name}", output, replace)

    # Rendu et export
    personal = _load_personal()
    try:
        html = TemplateService(TEMPLATES_DIR_PATH).render(template_name, personal, selected)
    except Exception as e:
        click.echo(f"\n✗ Erreur de modèle : {e}", err=True)
        sys.exit(1)

    _export(html, fmt, output_file)


def _load_default_cvs(manifest: str) -> List[dict]:
    """Lire la liste des CV par défaut ; quitter si le fichier est absent ou invalide."""
    try:
        with open(manifest, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except FileNotFoundError:
        click.echo(f"✗ Fichier introuvable : {manifest}", err=True)
        sys.exit(1)
    except yaml.YAMLError as e:
        click.echo(f"✗ {manifest} est invalide : {e}", err=True)
        sys.exit(1)

    entries = data.get("cvs") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not entries:
        click.echo(f"✗ {manifest} doit contenir une liste « cvs » non vide.", err=True)
        sys.exit(1)

    cvs: List[dict] = []
    for i, entry in enumerate(entries, 1):
        if isinstance(entry, str):
            entry = {"config": entry}
        if not isinstance(entry, dict) or not str(entry.get("config") or "").strip():
            click.echo(f"✗ Entrée n°{i} de {manifest} : « config » est obligatoire.", err=True)
            sys.exit(1)
        formats = entry.get("formats") or ["pdf"]
        if isinstance(formats, str):
            formats = [formats]
        invalid = [str(f) for f in formats if str(f).lower() not in ("pdf", "markdown", "md")]
        if invalid:
            click.echo(
                f"✗ Entrée n°{i} de {manifest} : format(s) inconnu(s) : {', '.join(invalid)} "
                "(pdf, markdown ou md).",
                err=True,
            )
            sys.exit(1)
        formats = [_resolve_format(str(f), None) for f in formats]
        config = str(entry["config"]).strip()
        output = str(entry.get("output") or config).strip()
        if os.path.basename(output) != output or output.startswith("."):
            click.echo(f"✗ Entrée n°{i} de {manifest} : « output » doit être un nom de fichier.", err=True)
            sys.exit(1)
        cvs.append({"config": config, "output": output, "formats": list(dict.fromkeys(formats))})

    outputs = [(cv["output"].casefold(), fmt) for cv in cvs for fmt in cv["formats"]]
    if len(outputs) != len(set(outputs)):
        click.echo(f"✗ {manifest} : plusieurs CV ont le même fichier de sortie.", err=True)
        sys.exit(1)
    return cvs


@cli.command("generate-all")
@click.option(
    "-m",
    "--manifest",
    default=DEFAULT_CVS_FILE,
    show_default="default_cvs.yaml",
    metavar="FICHIER",
    help="Fichier YAML listant les CV à générer.",
)
@click.option(
    "-d",
    "--output-dir",
    default="output",
    show_default=True,
    metavar="DOSSIER",
    help="Dossier où écrire les CV (créé si besoin, fichiers existants écrasés).",
)
def generate_all(manifest: str, output_dir: str) -> None:
    """Générer sans interaction tous les CV listés dans default_cvs.yaml.

    Chaque entrée référence une configuration enregistrée ; un CV manquant ou
    vide fait échouer la commande (utilisée par la publication GitHub).
    """
    cvs = _load_default_cvs(manifest)
    config_svc = ConfigService(CONFIGS_DIR_PATH)
    configs = []
    for entry in cvs:
        cfg = config_svc.get_config(entry["config"])
        if cfg is None:
            click.echo(f"✗ Configuration introuvable : {entry['config']}", err=True)
            names = [c.name for c in config_svc.list_configs()]
            if names:
                click.echo(f"  Configurations disponibles : {', '.join(names)}", err=True)
            sys.exit(1)
        configs.append(cfg)

    os.makedirs(output_dir, exist_ok=True)
    generated: List[str] = []
    for entry, cfg in zip(cvs, configs, strict=True):
        for fmt in entry["formats"]:
            output_file = _with_extension(os.path.join(output_dir, entry["output"]), fmt)
            if os.path.exists(output_file):
                os.remove(output_file)
            _generate_from_config(cfg, fmt, output_file, replace=True)
            if not os.path.exists(output_file):
                click.echo(f"\n✗ Aucun CV généré pour la configuration : {cfg.name}", err=True)
                sys.exit(1)
            generated.append(output_file)

    click.echo(f"\n✓ {len(generated)} CV généré(s) dans {output_dir}")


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
    try:
        config = ConfigService(CONFIGS_DIR_PATH).save_config(config)
    except (OSError, ValueError) as e:
        click.echo(f"\n✗ {e}", err=True)
        sys.exit(1)
    click.echo(f"\n✓ Configuration '{config.name}' enregistrée.")


@cli.command("load-config")
def load_config() -> None:
    """Charger une configuration enregistrée et générer un CV."""
    cfg = _choose_config(ConfigService(CONFIGS_DIR_PATH))
    if cfg is not None:
        _generate_from_config(cfg)


def _choose_config(config_svc: ConfigService) -> Optional[CVConfig]:
    """Lister les configurations enregistrées et en faire choisir une ; None si annulé."""
    configs = config_svc.list_configs()
    for filename, error in config_svc.load_errors:
        click.echo(f"  ⚠ Configuration ignorée ({filename}) : {error}", err=True)
    if not configs:
        click.echo("Aucune configuration enregistrée. Utilisez 'save-config' d'abord.")
        return None

    click.echo("\n  Configurations enregistrées :")
    for i, cfg in enumerate(configs, 1):
        tags = ", ".join(cfg.filter_tags) if cfg.filter_tags else "tous les projets"
        click.echo(f"  {i}. {cfg.name} (modèle : {cfg.template}, projets : {tags})")

    while True:
        raw = click.prompt("\n  Sélectionnez un numéro", default="", show_default=False)
        raw = raw.strip()
        if not raw:
            click.echo("Annulé.")
            return None
        try:
            idx = int(raw)
            if 1 <= idx <= len(configs):
                return configs[idx - 1]
        except ValueError:
            pass
        click.echo("  → Sélection invalide.", err=True)


def _generate_from_config(
    cfg: CVConfig,
    fmt: Optional[str] = None,
    output: Optional[str] = None,
    replace: bool = False,
) -> None:
    """Générer un CV à partir d'une configuration ; demande le format et le fichier non fournis."""
    click.echo(f"\n  Chargement de la configuration : {cfg.name}")

    # Résoudre les projets depuis la configuration
    all_projects = ProjectService(PROJECTS_FILE).list_projects()
    builder = CVBuilder()
    for title in builder.missing_projects(all_projects, cfg):
        click.echo(f"  ⚠ Projet introuvable dans la bibliothèque : {title}", err=True)

    try:
        selected = builder.select_projects(all_projects, cfg)
    except ValueError as e:
        click.echo(f"\n✗ {e}", err=True)
        sys.exit(1)

    if not selected:
        click.echo("Aucun projet ne correspond à cette configuration.")
        return

    click.echo(f"  → {len(selected)} projet(s) sélectionné(s), modèle : {cfg.template}")

    fmt = _choose_format(fmt)
    output_file = _choose_output_file(fmt, f"cv_{cfg.template}", output, replace)

    personal, selected = builder.apply_content(_load_personal(), selected, cfg)

    try:
        html = TemplateService(TEMPLATES_DIR_PATH).render(cfg.template, personal, selected)
    except Exception as e:
        click.echo(f"\n✗ Erreur de modèle : {e}", err=True)
        sys.exit(1)

    _export(html, fmt, output_file)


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
