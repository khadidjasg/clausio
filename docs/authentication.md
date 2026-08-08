# Authentication

Clausio supports two ways to sign in: local email/password accounts, and
OAuth via Google or GitHub. Both ultimately issue the same JWT access/refresh
token pair, consumed identically by the frontend regardless of how the user
signed in.

## JWT Tokens

Issued via `djangorestframework-simplejwt`.

| Token | Default lifetime | Notes |
|---|---|---|
| Access token | 1 hour | Sent as `Authorization: Bearer <access_token>` on every authenticated request |
| Refresh token | 7 days (default) | 1 day for a normal login, extended to **30 days** when `rememberMe: true` is sent to `POST /api/auth/login/` |

The frontend (`src/api/axios.ts`) attaches the access token to every request
automatically via an Axios request interceptor, and transparently retries a
request once after refreshing the token on a `401` response — except for
requests to the auth endpoints themselves (`/auth/login`, `/auth/refresh`,
`/auth/register`, `/auth/github`, `/auth/google`), where a `401` means an
invalid credential, not an expired session, and refreshing would mask the
real error. Concurrent `401`s are coalesced: only one refresh request is
in flight at a time, and other failed requests wait on its result.

## Local (Email/Password) Accounts

1. `POST /api/auth/register/` creates the account (`auth_provider=local`,
   `email_verified=False`) and sends a 6-digit verification code to the
   user's email.
2. `POST /api/auth/verify-email/` confirms the code and sets
   `email_verified=True`. `POST /api/auth/resend-verification/` re-sends a
   fresh code if needed.
3. `POST /api/auth/login/` authenticates by **email**, not the technical
   Django username field — the frontend never exposes or asks for a
   username. Login is rejected with `403` and
   `code: "email_not_verified"` if the account hasn't confirmed its email
   yet.
4. Password reset: `POST /api/auth/forgot-password/` sends a 6-digit code;
   `POST /api/auth/reset-password/` consumes it to set a new password.
   `POST /api/auth/change-password/` handles the authenticated
   change-password flow instead.

### Email Change Flow

Changing the address on file is a two-step, code-confirmed process so that
`User.email` (the login identifier) is never updated to an address the user
hasn't proven ownership of:

1. `POST /api/auth/change-email/` stores the new address on
   `User.pending_email` and emails a code to that new address —
   `User.email` is untouched at this point.
2. `POST /api/auth/confirm-email-change/` verifies the code and only then
   copies `pending_email` into `email`.

## OAuth (Google & GitHub)

Implemented in `apps/accounts/social_auth.py`. Core security principle: **the
backend never trusts what the frontend claims** (email, name, verification
status). It always verifies directly with the provider that the
token/code is genuine, and only stores information the provider itself
confirms as verified.

### Google

`POST /api/auth/google/` with `{"id_token": "..."}`. The token is verified
cryptographically against Google's servers (signature, expiration, and
match against `GOOGLE_OAUTH_CLIENT_ID`) using `google.oauth2.id_token`. The
call is rejected unless Google reports `email_verified: true` on the token
payload.

### GitHub

`POST /api/auth/github/` with `{"code": "..."}` — the authorization code
from GitHub's OAuth redirect. The backend performs a three-step server-side
exchange with GitHub:

1. Exchange the authorization `code` for an `access_token`
   (`POST https://github.com/login/oauth/access_token`, using
   `GITHUB_OAUTH_CLIENT_ID` / `GITHUB_OAUTH_CLIENT_SECRET`).
2. Fetch the GitHub profile (`GET /user`) for the display name.
3. Fetch the user's emails (`GET /user/emails`) and select the **verified,
   primary** address — falling back to any verified address if no primary
   one is marked. GitHub's public profile email can be empty or
   unverified, so it's never used directly.

Network or malformed-response errors from GitHub are caught and converted
into a clean, generic `401` ("Could not reach GitHub right now") rather than
leaking connection internals to the client; the real cause is logged
server-side.

### Account Linking Rule: One Email, One Provider

`User.email` has a case-insensitive uniqueness constraint
(`accounts/migrations/0010_user_unique_email_ci.py`), enforcing one email =
one account across the whole system. When an OAuth login resolves an email
that already has an account:

- **Same provider** → this is just a repeat login; proceed normally.
- **Different provider** (a local password account, or the other OAuth
  provider) → the login is **refused** with `403` and
  `code: "email_already_registered"`, telling the user exactly which
  sign-in method already owns that email.

This is a deliberate choice: silently auto-linking a fresh OAuth attempt to
an existing account the person didn't necessarily intend to reuse would be
confusing, and — for accounts with a local password — would weaken the
account's effective security model by adding an implicit second way in.

A newly created OAuth account gets `email_verified=True` immediately (no
re-verification needed, since the provider already verified it) and
`set_unusable_password()` (no local password exists for it).

## Account Deletion

`DELETE /api/auth/delete-account/` permanently removes the account. Every
user-owned model (clients, projects, activity, billing, settings, editor
drafts, deposits, specifications…) points to `AUTH_USER_MODEL` with
`on_delete=CASCADE`, so a single `User.delete()` call is sufficient to wipe
the account's entire footprint — no manual cleanup of related tables is
required.
