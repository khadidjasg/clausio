# Contributing Guide — Clausio

This document explains how the team works on this repository. Read it before your first commit.

## The Three Permanent Branches

| Branch | Role | Who pushes directly |
|---|---|---|
| `main` | Stable version, the one presented at the defense/demo | No one — only via pull request from `dev` |
| `dev` | Integration branch, where everyone's work comes together | No one — only via pull request from a `feat/...` branch |
| `feat/...` | One branch per person / per feature | Directly — this is your workspace |

## Golden Rule

**Never work directly on `dev` or `main`.** Always use a `feat/...` branch.

## Day-to-Day Workflow

1. Update your local repo before starting:
   ```bash
   git checkout dev
   git pull origin dev
   ```
2. Create or resume your branch:
   ```bash
   git checkout -b feat/my-feature dev
   # or if it already exists:
   git checkout feat/my-feature
   ```
3. Work and commit regularly (small commits, clear messages):
   ```bash
   git add -A
   git commit -m "Add client creation endpoint"
   git push origin feat/my-feature
   ```
4. Once the feature is ready: open a **pull request** on GitHub, from `feat/my-feature` into `dev`.
5. CI (see below) must pass before merging. Another team member should briefly review the code before approval.
6. Periodically (once features are stable and tested), a pull request is opened from `dev` into `main`.

## Branch Ownership

| Branch | Scope |
|---|---|
| `feat/api-whatsapp` | Django endpoints, authentication, WhatsApp Business API webhook |
| `feat/pipeline-ia` | Processing pipeline (Celery), AI clients (Groq/Gemini), project specification generation |
| `feat/frontend` | React interface, pages, API integration |

## What CI Checks Automatically

On every push to `dev` or `main`, and on every pull request targeting these branches:

- **Backend**: static analysis (`ruff`), verification that no migration is missing, full test suite (`pytest`)
- **Frontend**: static analysis (`eslint`), test suite (`vitest`), production build

A pull request with a failing CI run **must not be merged**, even if the code "seems to work" locally.

## Commit Messages — Conventional Commits

All commits follow the format `<type>: <short description>`, written in English, in the imperative mood.

| Type | Used for |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `chore` | Configuration, dependencies, other technical tasks |
| `test` | Adding or updating tests |
| `refactor` | Code rewrite without changing behavior |

Examples:
```
feat: add client creation endpoint
fix: fix JWT token expiring too early
docs: add the contributing guide
chore: add the official color palette
test: add integration tests for deposits
refactor: split pipeline logic into separate services
```

A commit message must always describe *what* the commit does — never just `fix` or `update` on its own.

## Before Pushing Code

- Verify that `.env` is never committed (it's in `.gitignore`, but always check `git status` before `git add -A`)
- Run tests locally when possible before pushing, to avoid breaking CI for the rest of the team
