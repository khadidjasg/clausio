# Frontend Guide

The frontend is a React 18 + TypeScript single-page application, built with
Vite and styled with Tailwind CSS. It talks exclusively to the Django REST
API described in [`docs/api-reference.md`](api-reference.md).

## Project Structure

```
frontend/src/
├── api/            # One file per backend resource — thin Axios wrappers
├── components/     # Reusable UI components
├── context/         # React Context providers — the app's main state layer
├── features/        # Feature-specific modules
├── layouts/          # Page shells (AuthLayout, DashboardLayout)
├── lib/              # Third-party integration helpers (Google/GitHub auth)
├── mock/             # Mock data used before a backend endpoint exists
├── pages/            # Route-level components (one per screen)
├── store/            # Zustand store (minimal — see State Management)
├── tests/            # Vitest test setup and app-level tests
├── types/            # Shared TypeScript types
├── App.tsx           # Route definitions
└── main.tsx          # Application entry point
```

## API Layer (`src/api/`)

Each backend resource has a matching file exposing a plain object of async
functions, mirroring the Django app structure:

| File | Backend resource |
|---|---|
| `auth.api.ts` | `apps.accounts` |
| `data.api.ts` | `apps.clients` (clients & projects), `apps.specs`, `apps.activity`, `apps.billing` |
| `deposits.api.ts` | `apps.deposits` |
| `editor.api.ts` | `apps.editor` |
| `settings.api.ts` | `apps.settings` |

All requests go through the shared Axios instance in `api/axios.ts`, which:

- Sets the base URL from `VITE_API_BASE_URL` (defaults to
  `http://localhost:8000/api`).
- Attaches the JWT access token to every outgoing request automatically.
- Transparently retries a request once after refreshing an expired token —
  see [`docs/authentication.md`](authentication.md#jwt-tokens) for the exact
  behavior, including how concurrent `401`s are coalesced into a single
  refresh call.

## State Management

State is split across two layers, deliberately:

- **React Context** (`src/context/`) — the primary state layer for
  everything that involves API calls, caching, and cross-page state:
  - `AuthContext` — current user, login/register/OAuth flows, session
    persistence.
  - `DataContext` — clients, projects, specifications, activity, billing.
  - `EditorContext` — the active draft document (rich-text editor state).
  - `SettingsContext` — user preferences and workspace settings.
- **Zustand** (`src/store/authStore.ts`) — intentionally minimal, currently
  holding only the in-memory access token. Kept separate from
  `AuthContext` so non-React modules (like the Axios interceptors in
  `api/axios.ts`) can read the current token without needing to be inside
  the React tree.

`AuthContext` normalizes the backend's numeric user `id` (a Django primary
key) to a string on load, so the rest of the app never has to special-case
the type. User preferences currently have no backend model tied to
`AuthContext`'s local defaults — they persist to `localStorage`
(`app_preferences`), scoped per browser rather than per account, as a
stopgap ahead of full server-side sync via `apps.settings`.

## Routing (`App.tsx`)

Routing uses `react-router-dom`. Every route needing an authenticated
session is wrapped in `<ProtectedRoute>`, which redirects to `/signin` if
`AuthContext` reports no authenticated user.

| Path | Page | Protected |
|---|---|---|
| `/` | `Home` (logged out) or `DashboardPage` (logged in) | Conditional |
| `/signin`, `/signup` | `SignIn`, `SignUp` | No |
| `/verify-email` | `VerifyEmail` | No |
| `/forgot-password` | `ForgotPassword` | No |
| `/auth/github/callback` | `GithubCallback` | No |
| `/terms`, `/privacy` | `Terms`, `Privacy` | No |
| `/onboarding` | `Onboarding` | Yes |
| `/dashboard` | `DashboardPage` | Yes |
| `/projects`, `/projects/new` | `Projects`, `NewProject` | Yes |
| `/clients`, `/clients/new` | `Clients`, `NewClient` | Yes |
| `/ai-contract-generator` | `AIContractGenerator` | Yes |
| `/document-editor` | `DocumentEditor` | Yes |
| `/history` | `History` | Yes |
| `/activity` | `Activity` | Yes |
| `/profile` | `Profile` | Yes |
| `/settings` | `Settings` | Yes |
| `/upgrade` | `Upgrade` | Yes |
| `*` | Redirects to `/` | — |

The `/` route (`RootRoute` in `App.tsx`) shows a loading spinner while
`AuthContext` resolves the session, then renders `DashboardPage` if
authenticated or the public `Home` landing page otherwise. Logging out
redirects back to `/`.

## The Document Editor

`DocumentEditor` uses [TipTap](https://tiptap.dev) for rich-text editing of
specification sections, backed by `EditorContext` and the `apps.editor`
endpoints (the "active draft" scratch document — see
[`docs/api-reference.md`](api-reference.md#editor--apieditor)). Content is
sanitized server-side before storage (`apps/editor/sanitize.py` on the
backend). Export to PDF and DOCX is handled client-side via the `jspdf` and
`docx` npm packages.

## Testing

Frontend tests use [Vitest](https://vitest.dev) with
`@testing-library/react`. Test setup lives in `src/tests/setup.ts`; run with
`npm run test` (or `npm run test:watch` locally). See
[`docs/testing.md`](testing.md) for the full testing conventions across both
frontend and backend.

## Build & Lint

| Command | Purpose |
|---|---|
| `npm run dev` | Start the Vite dev server |
| `npm run build` | Type-check (`tsc -b`) then production build |
| `npm run lint` | ESLint, zero warnings allowed (`--max-warnings 0`) |
| `npm run preview` | Preview a production build locally |

These are the same commands run by `.github/workflows/frontend-ci.yml` on
every push/PR — see [`CONTRIBUTING.md`](../CONTRIBUTING.md) for the CI
policy.
