import React, { useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";
import {
  AuthShellWithNavbar,
  AuthInput,
  AuthPrimaryButton,
  IconMail,
  COLORS,
} from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";

/**
 * Mandatory step after signup: the backend emails a 6-digit code (valid for
 * 5 minutes). Locally, the code is printed to the backend container logs
 * (`docker compose logs -f backend`), since EMAIL_BACKEND=console until a
 * real SMTP provider is configured.
 */
const VerifyEmail: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { verifyEmail, resendVerification, login } = useAuth();

  const state = location.state as { email?: string; password?: string } | null;
  const initialEmail = state?.email ?? "";
  const carriedPassword = state?.password;
  const [email, setEmail] = useState(initialEmail);
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isResending, setIsResending] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (!email.trim() || !code.trim()) {
      setError("Please enter your email and the verification code.");
      return;
    }

    setIsSubmitting(true);
    const result = await verifyEmail(email.trim(), code.trim());
    setIsSubmitting(false);

    if (!result.success) {
      setError(result.error ?? "Invalid or expired code.");
      return;
    }

    if (carriedPassword) {
      // Normal case: just signed up, password is still in memory ->
      // auto-login and redirect straight to the dashboard.
      const loginResult = await login(email.trim(), carriedPassword, false);
      if (loginResult.success) {
        setInfo("Email verified! Redirecting you to your dashboard...");
        setTimeout(() => navigate("/dashboard", { replace: true }), 900);
        return;
      }
    }

    // Fallback case (e.g. user refreshed the page and lost the in-memory
    // password): ask them to sign in normally.
    setInfo("Email verified! Please sign in to continue.");
    setTimeout(() => navigate("/signin"), 1200);
  };

  const handleResend = async () => {
    if (!email.trim()) {
      setError("Enter your email above first.");
      return;
    }
    setError(null);
    setInfo(null);
    setIsResending(true);
    const result = await resendVerification(email.trim());
    setIsResending(false);
    setInfo(result.error ?? "If an unverified account exists for this email, a new code was just sent.");
  };

  return (
    <AuthShellWithNavbar
      active="signup"
      title="Verify your email"
      subtitle="Enter the 6-digit code we sent to your inbox to activate your account."
      onToggle={(mode) => navigate(mode === "signup" ? "/signup" : "/signin")}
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
          <input
            className="w-full py-3 px-4 rounded-xl border text-center text-lg tracking-[0.5em] font-semibold"
            style={{ borderColor: "#E5E9EC" }}
            placeholder="000000"
            maxLength={6}
            inputMode="numeric"
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
          />
        </div>

        {error && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#C0392B" }}>
            {error}
          </p>
        )}
        {info && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#16A34A" }}>
            {info}
          </p>
        )}

        <div className="mt-6">
          <AuthPrimaryButton
            label={isSubmitting ? "Verifying..." : "Verify email"}
            gradient={[COLORS.dark, COLORS.primary]}
            type="submit"
            disabled={isSubmitting}
          />
        </div>
      </form>

      <p className="text-center text-sm mt-6" style={{ color: COLORS.textMuted }}>
        Didn't get a code?{" "}
        <button
          onClick={handleResend}
          disabled={isResending}
          type="button"
          className="font-medium hover:underline disabled:opacity-60"
          style={{ color: COLORS.coral }}
        >
          {isResending ? "Sending..." : "Resend code"}
        </button>
      </p>

      <p className="text-center text-sm mt-3" style={{ color: COLORS.textMuted }}>
        <Link to="/signin" style={{ color: COLORS.primary }} className="font-medium hover:underline">
          Back to sign in
        </Link>
      </p>
    </AuthShellWithNavbar>
  );
};

export default VerifyEmail;
