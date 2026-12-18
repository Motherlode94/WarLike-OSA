# WarLike OSA

WarLike OSA est une application Android native servant d'espace d'accueil pour l'écosystème WarLike. Elle peut être choisie comme application d'accueil dans les paramètres Android et donne accès aux applications installées ainsi qu'aux services WarLike.

Ce projet est un lanceur Android : il s'exécute sur Android et ne remplace pas le noyau ou le système de l'appareil. Les services web s'ouvrent dans le navigateur. OSA et Android Hub sont des applications distinctes, basées sur un catalogue initial commun.

Le catalogue embarqué (`app/src/main/assets/apps.json`) compte **21 applications et services WarLike**.

## Vérifier une modification

```sh
python3 -m unittest discover -s tests     # catalogues et règles, sans Android
python3 tools/check_catalog.py
```

L'application écarte sans rien dire une entrée de catalogue qu'elle n'admet pas, et affiche une liste vide si le fichier est mal formé. `tools/check_catalog.py` applique les mêmes règles avant la compilation : adresse admise, catégorie qui a un filtre, identifiants uniques, registre des APK conforme. Les tests vérifient aussi que ces règles sont toujours celles du code Kotlin.

## Construction

Android Studio, JDK 17, Android SDK 35 et Gradle 8.9 :

`gradle :app:assembleDebug`

GitHub Actions construit un APK de test. La signature de distribution, les tests sur téléphone et une release publique restent à effectuer. Pour revenir à un autre accueil : paramètres Android > Applications par défaut > Application d'accueil.
