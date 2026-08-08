/**
 * GitHub OAuth — Authorization Code flow.
 *
 * GitHub has no JS SDK: the frontend redirects the user to GitHub,
 * GitHub redirects back to VITE_GITHUB_REDIRECT_URI with ?code=...,
 * and the callback page forwards that code to the backend
 * (POST /auth/github/). The backend exchanges the code with GitHub
 * server-side (social_auth.py) — the client secret never touches the frontend.
 *
 * Required frontend env vars:
 *   VITE_GITHUB_CLIENT_ID
 *   VITE_GITHUB_REDIRECT_URI
 *
 * The Client Secret lives in the backend .env only
 * (GITHUB_OAUTH_CLIENT_ID / GITHUB_OAUTH_CLIENT_SECRET).
 *
 * Scope "user:email" is mandatory: the backend rejects the login if no
 * verified email is found on the GitHub account.
 */

export function redirectToGithubAuth() {
  const clientId = import.meta.env.VITE_GITHUB_CLIENT_ID;
  const redirectUri = import.meta.env.VITE_GITHUB_REDIRECT_URI;

  if (!clientId || !redirectUri) {
    throw new Error(
      "Missing VITE_GITHUB_CLIENT_ID or VITE_GITHUB_REDIRECT_URI in the frontend .env."
    );
  }

  const params = new URLSearchParams({
    client_id: clientId,
    redirect_uri: redirectUri,
    scope: "user:email",
  });

  window.location.href = `https://github.com/login/oauth/authorize?${params.toString()}`;
}
