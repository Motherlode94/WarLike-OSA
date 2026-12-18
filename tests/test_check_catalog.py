import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_catalog as cc  # noqa: E402

CATEGORIES = {"Jeux", "Outils"}
APP = {"id": "engine", "name": "WarLike Engine", "category": "Jeux", "description": "Créer des jeux", "url": "https://warlike-engine.pages.dev/", "delivery": "web", "androidApk": None}
PACKAGE = {"id": "soldier", "name": "WarLike Soldier", "packageName": "com.warlike.soldier", "versionCode": 10,
           "downloadUrl": "https://github.com/Motherlode94/WarLike-Soldier/releases/download/v1.0.0/warlike-soldier.apk", "sha256": "a" * 64}


def catalog(*apps):
    return {"schema": cc.CATALOG_SCHEMA, "version": 1, "apps": [copy.deepcopy(app) for app in apps]}


def registry(*packages):
    return {"schema": cc.PACKAGES_SCHEMA, "version": 1, "packages": [copy.deepcopy(item) for item in packages]}


class Repository(unittest.TestCase):
    def test_the_bundled_catalogues_are_valid(self):
        self.assertEqual(cc.check_repository(), [])

    def test_the_kotlin_sources_still_state_the_rules_checked_here(self):
        categories, drift = cc.kotlin_rules(cc.kotlin_sources())
        self.assertEqual(drift, [])
        self.assertEqual(categories, ["Jeux", "Création", "Musique", "Communication", "Outils"])

    def test_a_rule_removed_from_the_app_is_reported(self):
        source = cc.kotlin_sources().replace('host.endsWith(".pages.dev")', 'host.endsWith(".example")')
        self.assertTrue(any(".pages.dev" in line for line in cc.kotlin_rules(source)[1]))

    def test_the_readme_gives_the_real_number_of_services(self):
        count = len(json.loads((ROOT / "app/src/main/assets/apps.json").read_text(encoding="utf-8"))["apps"])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{count} applications et services", readme)


class Services(unittest.TestCase):
    def test_a_valid_entry_passes(self):
        self.assertEqual(cc.check_catalog(catalog(APP), CATEGORIES), [])

    def test_addresses_the_app_would_hide(self):
        for url in ["http://warlike-engine.pages.dev/", "https://exemple.test/", "https://user@warlike-engine.pages.dev/",
                    "https://warlike-engine.pages.dev:8443/", "https://pages.dev.exemple.test/", "https://github.com/Motherlode94/Autre",
                    "https://github.com/Motherlode94/WarLike-OSA/releases", "javascript:alert(1)", "https://[::1", ""]:
            with self.subTest(url=url):
                self.assertFalse(cc.allowed_service(url))
        for url in ["https://warlike-engine.pages.dev/", "https://warlike-asset-stores.pages.dev/extensions.html", "https://warlike-hub.pages.dev:443/",
                    "https://github.com/Motherlode94/WarLike-OSW", "https://warlike-mail.vikktor7.chatgpt.site/"]:
            with self.subTest(url=url):
                self.assertTrue(cc.allowed_service(url))

    def test_each_fault_is_named(self):
        cases = {
            "en double": catalog(APP, APP),
            "serait masquée": catalog({**APP, "url": "https://exemple.test/"}),
            "sans filtre": catalog({**APP, "category": "Divers"}),
            '"delivery"': catalog({**APP, "delivery": "apk"}),
            "toute la liste serait rejetée": catalog({key: value for key, value in APP.items() if key != "description"}),
            "androidApk": catalog({**APP, "androidApk": {"packageName": "com.warlike.engine"}}),
            "liste vide": {"schema": "autre", "apps": [APP]},
            "non vide": {"schema": cc.CATALOG_SCHEMA, "apps": []},
            "doit être un objet": catalog("engine"),
        }
        for expected, data in cases.items():
            with self.subTest(expected=expected):
                errors = cc.check_catalog(data, CATEGORIES)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(expected, errors[0])

    def test_a_number_where_a_text_is_expected_is_a_missing_field(self):
        self.assertIn("name", cc.check_catalog(catalog({**APP, "name": 3}), CATEGORIES)[0])


class Packages(unittest.TestCase):
    def test_the_empty_registry_and_a_valid_entry_pass(self):
        self.assertEqual(cc.check_packages(registry()), [])
        self.assertEqual(cc.check_packages(registry(PACKAGE)), [])

    def test_each_fault_is_named(self):
        cases = {
            "release GitHub officielle": {**PACKAGE, "downloadUrl": "https://github.com/outsider/fake/releases/download/v1/test.apk"},
            "hors de com.warlike.": {**PACKAGE, "packageName": "com.other.app"},
            "SHA-256": {**PACKAGE, "sha256": "A" * 64},
            "versionCode": {**PACKAGE, "versionCode": 0},
            "identifiant invalide": {**PACKAGE, "id": "Soldier!"},
            "nom manquant": {**PACKAGE, "name": " "},
        }
        for expected, item in cases.items():
            with self.subTest(expected=expected):
                errors = cc.check_packages(registry(item))
                self.assertEqual(len(errors), 1, errors)
                self.assertIn(expected, errors[0])
        self.assertIn("versionCode", cc.check_packages(registry({**PACKAGE, "versionCode": True}))[0])
        self.assertTrue(any("en double" in error for error in cc.check_packages(registry(PACKAGE, PACKAGE))))
        self.assertEqual(len(cc.check_packages(registry(*[PACKAGE] * 101))), 1)
        self.assertEqual(len(cc.check_packages({"schema": "autre", "packages": []})), 1)


if __name__ == "__main__":
    unittest.main()
