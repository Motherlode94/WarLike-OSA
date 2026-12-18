#!/usr/bin/env python3
"""Checks the catalogues bundled with the app against the rules the app applies when it reads them.

The app drops, without a word, any entry it does not accept, and shows an empty list if a file is
malformed. This check says so before the APK is built.

    python3 tools/check_catalog.py            # checks this repository, exit code 1 on error

Standard library only. It reads files; it starts nothing and contacts nothing.
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CATALOG_SCHEMA = "warlike.android.hub.catalog.v1"
PACKAGES_SCHEMA = "warlike.android.packages.v1"
SPECIAL_FILTERS = {"Tout", "Favoris", "Récents"}
APP_KEYS = {"id": str, "name": str, "category": str, "description": str, "url": str, "delivery": str}
# The same rules as AndroidPackages.validate and MainActivity.isAllowedService. `kotlin_rules` checks that
# the Kotlin sources still state them, so that this file and the app cannot drift apart unnoticed.
OFFICIAL_RELEASE = re.compile(r"^https://github\.com/Motherlode94/WarLike-[A-Za-z0-9-]+/releases/download/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+\.apk$")
PACKAGE_NAME = re.compile(r"^com\.warlike\.[a-z0-9.]{2,80}$")
PACKAGE_ID = re.compile(r"^[a-z0-9-]{2,64}$")
DIGEST = re.compile(r"^[a-f0-9]{64}$")
ALLOWED_HOSTS = {"warlike-mail.vikktor7.chatgpt.site", "warlike-server.vikktor7.chatgpt.site"}
ALLOWED_GITHUB_PATHS = {"/Motherlode94/WarLike-OSA", "/Motherlode94/WarLike-OSW"}
KOTLIN_MARKERS = [
    'host.endsWith(".pages.dev")',
    'host == "warlike-mail.vikktor7.chatgpt.site"',
    'host == "warlike-server.vikktor7.chatgpt.site"',
    'uri.path == "/Motherlode94/WarLike-OSA" || uri.path == "/Motherlode94/WarLike-OSW"',
    'app.delivery == "web"',
    f'require(catalog.getString("schema") == "{CATALOG_SCHEMA}")',
    f'require(root.getString("schema") == "{PACKAGES_SCHEMA}")',
    r'Regex("^https://github\\.com/Motherlode94/WarLike-[A-Za-z0-9-]+/releases/download/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+\\.apk$")',
    r'Regex("^com\\.warlike\\.[a-z0-9.]{2,80}$")',
    'Regex("^[a-f0-9]{64}$")',
    'Regex("^[a-z0-9-]{2,64}$")',
    "require(packages.length() <= 100)",
]


def allowed_service(url):
    """Mirror of MainActivity.isAllowedService."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    host = parts.hostname
    if parts.scheme != "https" or not host or parts.username is not None or parts.password is not None or port not in (None, 443):
        return False
    return host.endswith(".pages.dev") or host in ALLOWED_HOSTS or (host == "github.com" and parts.path in ALLOWED_GITHUB_PATHS)


def check_catalog(catalog, categories):
    """Errors of the service catalogue (apps.json), as a list of sentences."""
    if not isinstance(catalog, dict) or catalog.get("schema") != CATALOG_SCHEMA:
        return [f'apps.json : "schema" doit valoir {CATALOG_SCHEMA}, sinon l\'application affiche une liste vide']
    apps = catalog.get("apps")
    if not isinstance(apps, list) or not apps:
        return ['apps.json : "apps" doit être une liste non vide']
    errors, seen = [], set()
    for position, app in enumerate(apps):
        where = f"apps.json, entrée {position + 1}"
        if not isinstance(app, dict):
            errors.append(f"{where} : doit être un objet")
            continue
        where += f" ({app.get('id', '?')})"
        missing = [key for key, kind in APP_KEYS.items() if not isinstance(app.get(key), kind) or not app[key].strip()]
        if missing:
            # One missing text makes the app reject the whole file.
            errors.append(f"{where} : champ manquant ou vide ({', '.join(missing)}) ; toute la liste serait rejetée")
            continue
        if app["id"] in seen:
            errors.append(f"{where} : identifiant en double (les favoris sont rangés par identifiant)")
        seen.add(app["id"])
        if app["delivery"] != "web":
            errors.append(f'{where} : "delivery" vaut {app["delivery"]!r} ; l\'application ne montre que "web"')
        if not allowed_service(app["url"]):
            errors.append(f"{where} : adresse non admise par l'application, l'entrée serait masquée ({app['url']})")
        if app["category"] not in categories:
            errors.append(f"{where} : catégorie {app['category']!r} sans filtre dans l'application ({', '.join(sorted(categories))})")
        if app.get("androidApk") is not None:
            errors.append(f'{where} : "androidApk" doit rester null tant qu\'aucun APK officiel signé n\'existe')
    return errors


def check_packages(registry):
    """Errors of the APK registry (android-apps.json)."""
    if not isinstance(registry, dict) or registry.get("schema") != PACKAGES_SCHEMA:
        return [f'android-apps.json : "schema" doit valoir {PACKAGES_SCHEMA}']
    packages = registry.get("packages")
    if not isinstance(packages, list) or len(packages) > 100:
        return ['android-apps.json : "packages" doit être une liste d\'au plus 100 entrées']
    errors, names = [], set()
    for position, item in enumerate(packages):
        where = f"android-apps.json, entrée {position + 1}"
        if not isinstance(item, dict):
            errors.append(f"{where} : doit être un objet")
            continue
        text = lambda key: item.get(key) if isinstance(item.get(key), str) else ""
        code = item.get("versionCode")
        checks = [
            (PACKAGE_ID.match(text("id")), "identifiant invalide"),
            (text("name").strip(), "nom manquant"),
            (PACKAGE_NAME.match(text("packageName")), "nom de package hors de com.warlike."),
            (isinstance(code, int) and not isinstance(code, bool) and code > 0, "versionCode doit être un entier positif"),
            (OFFICIAL_RELEASE.match(text("downloadUrl")), "l'APK doit venir d'une release GitHub officielle Motherlode94/WarLike-*"),
            (DIGEST.match(text("sha256")), "empreinte SHA-256 attendue : 64 caractères hexadécimaux en minuscules"),
        ]
        errors += [f"{where} : {message}" for ok, message in checks if not ok]
        if text("packageName") in names:
            errors.append(f"{where} : nom de package en double")
        names.add(text("packageName"))
    return errors


def kotlin_sources(root=ROOT):
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / "app/src/main/java").rglob("*.kt")))


def kotlin_rules(source):
    """The filters the app shows, and the rules of this file that the Kotlin sources no longer state."""
    listed = re.search(r'for \(name in listOf\(("Tout"[^)]*)\)\)', source)
    filters = re.findall(r'"([^"]+)"', listed.group(1)) if listed else []
    drift = [f"Règle absente du code Kotlin, à reporter dans tools/check_catalog.py : {marker}" for marker in KOTLIN_MARKERS if marker not in source]
    if not filters:
        drift.append("Liste des filtres introuvable dans MainActivity.kt")
    return [name for name in filters if name not in SPECIAL_FILTERS], drift


def check_repository(root=ROOT):
    categories, errors = kotlin_rules(kotlin_sources(root))
    assets = root / "app/src/main/assets"
    for name, check in (("apps.json", lambda data: check_catalog(data, set(categories))), ("android-apps.json", check_packages)):
        try:
            data = json.loads((assets / name).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            errors.append(f"{name} : illisible ({error})")
            continue
        errors += check(data)
    return errors


def main():
    errors = check_repository()
    for error in errors:
        print(f"ERREUR  {error}")
    if errors:
        return 1
    catalog = json.loads((ROOT / "app/src/main/assets/apps.json").read_text(encoding="utf-8"))
    print(f"Catalogues valides : {len(catalog['apps'])} services, tous acceptés par les règles de l'application.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
