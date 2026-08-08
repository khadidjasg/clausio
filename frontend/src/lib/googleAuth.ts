/**
 * Google Identity Services (GIS) — loads the official Google script directly.
 * No @react-oauth/google needed. Returns the "credential" (id_token) that
 * the backend already expects in GoogleAuthSerializer.
 *
 * Required frontend env var:
 *   VITE_GOOGLE_CLIENT_ID
 *
 * Create the Client ID at https://console.cloud.google.com/apis/credentials
 * (OAuth client ID → Web application → Authorized JavaScript origins).
 * The same ID must be set in the backend .env as GOOGLE_OAUTH_CLIENT_ID.
 */

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: {
            client_id: string;
            callback: (response: { credential: string }) => void;
          }) => void;
          prompt: () => void;
          renderButton: (parent: HTMLElement, options: Record<string, unknown>) => void;
        };
      };
    };
  }
}

let scriptLoadingPromise: Promise<void> | null = null;

function loadGoogleScript(): Promise<void> {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (scriptLoadingPromise) return scriptLoadingPromise;

  scriptLoadingPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Failed to load Google Identity Services script."));
    document.head.appendChild(script);
  });

  return scriptLoadingPromise;
}

/** Opens the Google account picker and resolves with the id_token (credential). */
export async function getGoogleIdToken(): Promise<string> {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
  if (!clientId) {
    throw new Error(
      "Missing VITE_GOOGLE_CLIENT_ID in the frontend .env. See src/lib/googleAuth.ts."
    );
  }

  await loadGoogleScript();

  return new Promise((resolve, reject) => {
    if (!window.google) {
      reject(new Error("Google Identity Services unavailable."));
      return;
    }

    window.google.accounts.id.initialize({
      client_id: clientId,
      callback: (response) => {
        if (response?.credential) {
          resolve(response.credential);
        } else {
          reject(new Error("Google returned no credential."));
        }
      },
    });

    window.google.accounts.id.prompt();
  });
}
