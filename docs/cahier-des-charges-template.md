# Structure du cahier des charges genere

Sections generees par l'IA (voir `core/domain/spec_sections.py`) :

1. **Contexte du projet** — resume de la demande du client
2. **Objectifs** — ce que le projet doit accomplir
3. **Perimetre et fonctionnalites** — ce qui est inclus (et implicitement, ce qui ne l'est pas)
4. **Contraintes techniques** — technologies imposees, integrations necessaires
5. **Delais et jalons** — dates cles extraites de la conversation
6. **Budget** — si mentionne dans les echanges
7. **Livrables** — ce que le freelance doit remettre au client

Chaque section est editable manuellement (editeur TipTap) ou modifiable via une instruction
en langage naturel envoyee a l'IA (`POST /api/specs/:id/ask-ai/`).
