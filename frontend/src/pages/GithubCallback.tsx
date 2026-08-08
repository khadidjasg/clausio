import React, { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { COLORS } from "../layouts/AuthLayout";

/**
 * GitHub redirects here with ?code=xxxx after the user authorizes the
 * application. This code is sent to the backend (POST /auth/github/),
 * which exchanges it with GitHub server-side (see social_auth.py).
 */
const GithubCallback: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { loginWithGithub } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const hasRun = useRef(false);

  useEffect(() => {
    // Avoid a double call (React StrictMode mounts effects twice in dev)
    if (hasRun.current) return;
    hasRun.current = true;

    const code = searchParams.get("code");
    const githubError = searchParams.get("error");

    if (githubError) {
      setError("GitHub authorization was cancelled or denied.");
      return;
    }
    if (!code) {
      setError("No authorization code received from GitHub.");
      return;
    }

    void (async () => {
      const result = await loginWithGithub(code);
      if (result.success) {
        navigate("/dashboard", { replace: true });
      } else {
        // A raw axios timeout message ("timeout of 35000ms exceeded") is
        // not something a user can act on, and in this specific case it's
        // also misleading: by the time it fires, the authorization `code`
        // has very likely already been consumed server-side (GitHub codes
        // are single-use), so simply "trying again" with the same code
        // cannot work either. Show a message that reflects that and points
        // to the only action that actually works: starting the GitHub
        // sign-in flow over again from /signin (a fresh code).
        const isTimeout =
          typeof result.error === "string" && /timeout of \d+ms exceeded/i.test(result.error);
        setError(
          isTimeout
            ? "GitHub is taking too long to respond. Please go back and click \"Sign in with GitHub\" again."
            : (result.error ?? "GitHub sign-in failed.")
        );
      }
    })();
  }, [searchParams, loginWithGithub, navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center max-w-sm px-6">
        {error ? (
          <>
            <p className="text-[15px] font-medium mb-4" style={{ color: "#C0392B" }}>
              {error}
            </p>
            <button
              onClick={() => navigate("/signin")}
              className="text-sm font-medium hover:underline"
              style={{ color: COLORS.primary }}
            >
              Back to sign in
            </button>
          </>
        ) : (
          <p className="text-[15px]" style={{ color: COLORS.textMuted }}>
            Signing you in with GitHub...
          </p>
        )}
      </div>
    </div>
  );
};

export default GithubCallback;
