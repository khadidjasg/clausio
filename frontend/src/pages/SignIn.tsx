import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
  AuthShellWithNavbar,
  AuthInput,
  AuthPrimaryButton,
  AuthSocialButton,
  IconMail,
  IconLock,
  IconEye,
  IconGoogle,
  IconGithub,
  COLORS,
} from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { getGoogleIdToken } from "../lib/googleAuth";
import { redirectToGithubAuth } from "../lib/githubAuth";

const SignIn: React.FC = () => {
  const navigate = useNavigate();
  const { login, loginWithGoogle } = useAuth();

  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSocialLoading, setIsSocialLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password) {
      setError("Please enter your email and password.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await login(email, password, rememberMe);

      if (!result.success) {
        if (result.needsVerification) {
          navigate("/verify-email", { state: { email } });
          return;
        }
        setError(result.error ?? "Invalid email or password.");
        setIsSubmitting(false);
        return;
      }

      navigate("/dashboard");
    } catch {
      setError("An unexpected error occurred. Please try again.");
      setIsSubmitting(false);
    }
  };

  const handleGoogle = async () => {
    setError(null);
    setIsSocialLoading(true);
    try {
      const idToken = await getGoogleIdToken();
      const result = await loginWithGoogle(idToken);
      if (result.success) {
        navigate("/dashboard");
      } else {
        setError(result.error ?? "Google sign-in failed. Please try again.");
      }
    } catch (err) {
      // Never surface technical details (env vars, etc.) to the end user —
      // only logged to console for developers.
      console.error("Google sign-in error:", err);
      setError("Google sign-in is currently unavailable. Please use your email and password.");
    } finally {
      setIsSocialLoading(false);
    }
  };

  const handleGithub = () => {
    setError(null);
    try {
      redirectToGithubAuth();
    } catch (err) {
      console.error("GitHub sign-in error:", err);
      setError("GitHub sign-in is currently unavailable. Please use your email and password.");
    }
  };

  return (
    <AuthShellWithNavbar
      active="signin"
      title="Welcome Back"
      subtitle="Sign in to continue managing your AI-generated project specifications."
      onToggle={(mode) => {
        window.location.href = mode === "signup" ? "/signup" : "/signin";
      }}
    >
      <form onSubmit={handleSubmit}>
        <div className="mt-7 space-y-4">
          <AuthInput
            icon={<IconMail />}
            placeholder="you@company.com"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <AuthInput
            icon={<IconLock />}
            placeholder="Your password"
            type={showPassword ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            toggle={
              <button onClick={() => setShowPassword((v) => !v)} type="button">
                <IconEye open={showPassword} />
              </button>
            }
          />
        </div>

        {error && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#C0392B" }}>
            {error}
          </p>
        )}

        <div className="flex items-center justify-between mt-4 text-sm">
          <label className="flex items-center gap-2" style={{ color: COLORS.textMuted }}>
            <input
              type="checkbox"
              className="rounded"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
            />
            Remember me
          </label>
          <Link to="/forgot-password" style={{ color: COLORS.primary }} className="font-medium hover:underline">
            Forgot password?
          </Link>
        </div>

        <div className="mt-6">
          <AuthPrimaryButton
            label={isSubmitting ? "Signing in..." : "Sign In"}
            gradient={[COLORS.dark, COLORS.primary]}
            type="submit"
            disabled={isSubmitting}
          />
        </div>
      </form>

      <div className="flex items-center gap-3 my-6">
        <div className="flex-1 h-px" style={{ background: "#EEF1F3" }} />
        <span className="text-xs" style={{ color: COLORS.textMuted }}>
          OR
        </span>
        <div className="flex-1 h-px" style={{ background: "#EEF1F3" }} />
      </div>

      <div className="space-y-3">
        <AuthSocialButton
          label={isSocialLoading ? "Connecting..." : "Continue with Google"}
          icon={<IconGoogle />}
          onClick={handleGoogle}
          disabled={isSocialLoading}
        />
        <AuthSocialButton
          label="Continue with GitHub"
          icon={<IconGithub />}
          dark
          onClick={handleGithub}
        />
      </div>

      <p className="text-center text-sm mt-7" style={{ color: COLORS.textMuted }}>
        Don't have an account?{" "}
        <Link to="/signup" style={{ color: COLORS.coral }} className="font-medium hover:underline">
          Sign Up
        </Link>
      </p>
    </AuthShellWithNavbar>
  );
};

export default SignIn;
