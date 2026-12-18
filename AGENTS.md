# Règles du dépôt — WarLike OSA

## Ce dépôt

Un lanceur Android natif (Kotlin) qui sert d'espace d'accueil à l'écosystème WarLike et peut être choisi comme application d'accueil. Il s'exécute sur Android ; il ne remplace ni le noyau ni le système.

## Avant de proposer un changement

```sh
python3 -m unittest discover -s tests     # catalogues et règles, sans Android
python3 tools/check_catalog.py
gradle :app:assembleDebug                 # JDK 17, Android SDK 35, Gradle 8.9
```

Les essais sur émulateur (`gradle :app:connectedDebugAndroidTest`) tournent dans la CI.

## Interdit ici

- Annoncer un service web comme une application Android, ou un APK comme disponible avant qu'une release signée existe (WL-HONEST-001).
- Ajouter au registre des APK (`android-apps.json`) une entrée sans release GitHub officielle `Motherlode94/WarLike-*`, sans empreinte SHA-256 ou hors de `com.warlike.` ; assouplir `AndroidPackages.validate` ou `isAllowedService`.
- Changer une règle dans le code Kotlin sans la reporter dans `tools/check_catalog.py` : les tests le signalent.
- Une entrée de catalogue que l'application masquerait (adresse non admise, catégorie sans filtre) : la vérification la refuse.
- WebView, navigateur intégré, exécution de code téléchargé, permission ajoutée sans raison écrite dans le README.
- Clé de signature, mot de passe ou keystore dans le dépôt : la signature passe par les secrets de la CI.
- Effacer les préférences enregistrées (WL-DATA-001). Clé : `warlike.androidhub.v1`.

## Autorisations

- Travail sur branche dédiée ; cinq pull requests ouvertes au plus (WL-PR-005).
- Ouvrir une PR, fusionner, modifier `main`, publier une release : autorisation explicite du propriétaire (WL-PR-006).

## Règles communes

Ce dépôt suit la bible de production WarLike (dépôt `WarLike-Bible-`). Quand les capacités changent, le README et `versionName` changent dans la même PR (WL-WORK-004).
