# Guide de contribution — Clausio

Ce document explique comment l'équipe travaille sur ce dépôt. À lire avant le premier commit.

## Les trois branches permanentes

| Branche | Rôle | Qui y pousse directement |
|---|---|---|
| `main` | Version stable, celle qu'on montre en soutenance | Personne — uniquement via pull request depuis `dev` |
| `dev` | Version d'intégration, où le travail de tous se rejoint | Personne — uniquement via pull request depuis une branche `feat/...` |
| `feat/...` | Une branche par personne / par fonctionnalité | Directement, c'est votre espace de travail |

## Règle d'or

**On ne travaille jamais directement sur `dev` ou `main`.** Toujours sur une branche `feat/...`.

## Workflow au quotidien

1. Se mettre à jour avant de commencer :
   ```bash
   git checkout dev
   git pull origin dev
   ```
2. Créer ou reprendre sa branche :
   ```bash
   git checkout -b feat/mon-sujet dev
   # ou si elle existe déjà :
   git checkout feat/mon-sujet
   ```
3. Travailler, committer régulièrement (petits commits, messages clairs) :
   ```bash
   git add -A
   git commit -m "Ajoute l'endpoint de creation de client"
   git push origin feat/mon-sujet
   ```
4. Une fois la fonctionnalité prête : ouvrir une **pull request** sur GitHub, de `feat/mon-sujet` vers `dev`.
5. La CI (voir plus bas) doit passer au vert avant de fusionner. Un autre membre de l'équipe relit rapidement le code avant validation.
6. Périodiquement (fonctionnalités stables et testées), une pull request est ouverte de `dev` vers `main`.

## Répartition des branches

| Branche | Périmètre |
|---|---|
| `feat/api-whatsapp` | Endpoints Django, authentification, webhook WhatsApp Business API |
| `feat/pipeline-ia` | Pipeline de traitement (Celery), clients IA (Groq/Gemini), génération du cahier des charges |
| `feat/frontend` | Interface React, pages, connexion à l'API |

## Ce que vérifie la CI automatiquement

À chaque push sur `dev` ou `main`, ou à chaque pull request vers ces branches :

- **Backend** : analyse statique (`ruff`), vérification qu'aucune migration n'est manquante, exécution de tous les tests (`pytest`)
- **Frontend** : analyse statique (`eslint`), exécution des tests (`vitest`), build de production

Une pull request dont la CI est rouge **ne doit pas être fusionnée**, même si le code "semble marcher" en local.

## Messages de commit — Conventional Commits

Tous les commits suivent le format `<type>: <description courte>`, en français, à l'impératif.

| Type | Utilisé pour |
|---|---|
| `feat` | Une nouvelle fonctionnalité |
| `fix` | Une correction de bug |
| `docs` | Documentation uniquement |
| `chore` | Configuration, dépendances, tâches techniques annexes |
| `test` | Ajout ou modification de tests |
| `refactor` | Réécriture de code sans changer le comportement |

Exemples :
```
feat: ajoute l'endpoint de creation de client
fix: corrige le token JWT qui expirait trop tot
docs: ajoute le guide de contribution
chore: ajoute la palette de couleurs officielle
test: ajoute les tests d'integration pour les depots
refactor: separe la logique du pipeline en services distincts
```

Un message doit toujours dire *ce que fait* le commit, jamais juste `fix` ou `update` tout seul.

## Avant de pousser du code

- Vérifier que `.env` n'est jamais commité (il est dans `.gitignore`, mais vérifiez toujours `git status` avant un `git add -A`)
- Lancer les tests localement si possible avant de pousser, pour ne pas casser la CI pour les autres
