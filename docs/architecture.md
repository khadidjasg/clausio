# Architecture technique de Clausio

## Vue d'ensemble

Le frontend React parle uniquement a l'API Django (REST, JSON). Le backend est organise
en trois couches pour separer les responsabilites :

- **apps/** (vues) : recoivent les requetes HTTP, valident les donnees (serializers), appellent un service. Ne contiennent jamais de logique metier.
- **core/services/** : orchestrent le travail (ex: `pipeline.py` enchaine transcription -> generation du cahier des charges). C'est la couche que les vues appellent.
- **core/domain/** : regles et structures metier pures (ex: la structure d'un cahier des charges), sans aucune dependance a Django. Testable en isolation totale.
- **core/infrastructure/** : clients vers les services externes (Groq, Gemini). Une interface commune (`TranscriptionClient`, `TextGenerationClient`) permet de changer de fournisseur IA sans modifier le reste du code.

## Flux de traitement d'un depot

1. L'utilisateur depose un fichier (audio/video) ou colle un export WhatsApp, OU un message arrive via le webhook WhatsApp Business API.
2. Un `Deposit` est cree en base, statut `pending`.
3. Une tache Celery asynchrone (`process_deposit_task`) est lancee : elle ne bloque pas la reponse HTTP.
4. La tache appelle `core/services/pipeline.py` qui : transcrit (si audio/video), puis genere un cahier des charges structure via l'IA.
5. Le resultat est sauvegarde dans `Specification` (JSONB) avec un historique dans `SpecRevision`.
6. Le frontend interroge le statut (polling ou refetch React Query) et affiche le resultat des qu'il est pret.

## Pourquoi Celery + Redis plutot que tout n8n

Le coeur du pipeline (IA, transcription) vit dans du code Python versionne et testable.
n8n reste utile pour les integrations externes optionnelles (notifications Slack, export Notion),
mais la logique metier critique ne depend pas d'un outil no-code externe.

## IA : Groq vs Gemini

Deux clients IA implementent la meme interface (`core/infrastructure/ai_client.py`) :

- **Groq** (Whisper large-v3 + Llama 3.3) : pipeline en deux etapes (transcription puis generation), rapide, tier gratuit genereux.
- **Gemini** (2.0 Flash) : peut traiter l'audio/video nativement en une seule requete (multimodal), pipeline plus simple a comparer en soutenance.

## Cles API gratuites

- Groq : https://console.groq.com
- Gemini : https://aistudio.google.com
- WhatsApp Business API (Meta Cloud API) : https://developers.facebook.com/docs/whatsapp/cloud-api

## Base de donnees

Une seule base PostgreSQL (via Supabase ou conteneur local) sert plusieurs usages :
- Donnees relationnelles classiques (clients, projets, depots)
- Champs JSONB pour le contenu flexible du cahier des charges
- Extension pgvector pour la recherche vectorielle (comparer un nouveau projet a l'historique)

Pas de base NoSQL separee : inutile a cette echelle et complexifierait le deploiement.
