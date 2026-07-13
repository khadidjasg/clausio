# Clausio

Generation automatique de cahiers des charges a partir de reunions (audio/video) et de conversations client (WhatsApp), a l'aide de l'IA.

## Stack

| Couche | Techno |
|---|---|
| Frontend | React + Vite + TypeScript + Tailwind CSS |
| Backend | Django + Django REST Framework + Poetry |
| Base de donnees | PostgreSQL (+ pgvector) |
| Cache / file d'attente | Redis + Celery |
| IA | Groq (Whisper + Llama) et Gemini (multimodal) |
| Automatisation externe | n8n |
| Auth | JWT (djangorestframework-simplejwt) |

## Architecture

Le backend suit une architecture en couches :

```
backend/
├── apps/            # Endpoints Django REST (vues fines, serializers)
├── core/
│   ├── domain/       # Logique metier pure, sans dependance Django
│   ├── services/      # Orchestration (pipeline IA, edition, webhook)
│   └── infrastructure/ # Clients externes (Groq, Gemini)
└── tests/
    ├── unit/          # Tests de domain/ et services/ (mockes, rapides)
    └── integration/    # Tests d'API (DB de test reelle)
```

Voir `docs/architecture.md` pour le detail.

## Demarrage rapide

1. Copier les fichiers d'environnement :
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```
2. Renseigner dans `backend/.env` : `GROQ_API_KEY`, `GEMINI_API_KEY` (gratuits, voir docs/architecture.md), `WHATSAPP_VERIFY_TOKEN`.
3. Lancer l'ensemble :
   ```bash
   docker compose up --build
   ```
4. Appliquer les migrations (dans un autre terminal) :
   ```bash
   docker compose exec backend python manage.py migrate
   docker compose exec backend python manage.py createsuperuser
   ```

Acces :
- Frontend : http://localhost:5173
- API : http://localhost:8000/api
- Documentation API (Swagger) : http://localhost:8000/api/docs
- n8n : http://localhost:5678

## Tests

```bash
# Backend
docker compose exec backend poetry run pytest

# Frontend
docker compose exec frontend npm run test
```

## Equipe

Voir `docs/repartition.md` pour la repartition des taches entre les 3 membres.
