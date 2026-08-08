# n8n Workflows

This folder contains the JSON exports of n8n workflows (export from the n8n interface: Workflow > Download).

Intended use of n8n in this project: optional external integrations, not the main AI pipeline (which lives in `backend/core/services/`).

Example workflows to build:
- Slack notification when a project specification is generated
- Automatic export to Notion
- Email reminder to the freelancer if a deposit stays in an error state for more than 24h
