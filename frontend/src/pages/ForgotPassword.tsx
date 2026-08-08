import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
  AuthShellWithNavbar,
  AuthInput,
  AuthPrimaryButton,
  IconMail,
  IconLock,
  IconEye,
  COLORS,
} from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";

/**
 * Two-step forgot-password flow, backed by apps/accounts:
 *   1) POST /auth/forgot-password/ {email} -> sends a 6-digit code
 *      (valid 5 minutes). Response is generic in all cases (anti-
 *      enumeration), so success here doesn't confirm the account exists.
 *   2) POST /auth/reset-password/ {email, code, newPassword,
 *      confirmNewPassword} -> applies the new password if the code
 *      is valid.
 * Locally, the sent code appears in the backend container logs
 * (`docker compose logs -f backend`), EMAIL_BACKEND=console by default.
 */
const ForgotPassword: React.FC = () => {
  const navigate = useNavigate();
  const { forgotPassword, resetPassword } = useAuth();

  const [step, setStep] = useState<"request" | "reset">("request");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isResending, setIsResending] = useState(false);

  const handleRequestCode = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }

    setIsSubmitting(true);
    const result = await forgotPassword(email.trim());
    setIsSubmitting(false);

    if (!result.success) {
      setError(result.error ?? "Something went wrong. Please try again.");
      return;
    }

    setInfo("If an account exists for this email, a reset code has just been sent.");
    setStep("reset");
  };

  const handleResend = async () => {
    if (!email.trim()) {
      setError("Enter your email above first.");
      return;
    }
    setError(null);
    setInfo(null);
    setIsResending(true);
    const result = await forgotPassword(email.trim());
    setIsResending(false);
    setInfo(result.error ?? "If an account exists for this email, a new code was just sent.");
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);

    if (!code.trim() || !newPassword || !confirmNewPassword) {
      setError("Please fill in the code and your new password.");
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    const result = await resetPassword({
      email: email.trim(),
      code: code.trim(),
      newPassword,
      confirmNewPassword,
    });
    setIsSubmitting(false);

    if (!result.success) {
      setError(result.error ?? "Invalid or expired code.");
      return;
    }

    setInfo("Password reset! Redirecting you to sign in...");
    setTimeout(() => navigate("/signin"), 1200);
  };

  if (step === "request") {
    return (
      <AuthShellWithNavbar
        active="signin"
        title="Forgot your password?"
        subtitle="Enter your email and we'll send you a code to reset it."
        onToggle={(mode) => navigate(mode === "signup" ? "/signup" : "/signin")}
      >
        <form onSubmit={handleRequestCode}>
          <div className="mt-7 space-y-4">
            <AuthInput
              icon={<IconMail />}
              placeholder="you@company.com"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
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
              label={isSubmitting ? "Sending..." : "Send reset code"}
              gradient={[COLORS.dark, COLORS.primary]}
              type="submit"
              disabled={isSubmitting}
            />
          </div>
        </form>

        <p className="text-center text-sm mt-3" style={{ color: COLORS.textMuted }}>
          Already have a code?{" "}
          <button
            onClick={() => setStep("reset")}
            type="button"
            className="font-medium hover:underline"
            style={{ color: COLORS.coral }}
          >
            Enter it here
          </button>
        </p>

        <p className="text-center text-sm mt-3" style={{ color: COLORS.textMuted }}>
          <Link to="/signin" style={{ color: COLORS.primary }} className="font-medium hover:underline">
            Back to sign in
          </Link>
        </p>
      </AuthShellWithNavbar>
    );
  }

  return (
    <AuthShellWithNavbar
      active="signin"
      title="Reset your password"
      subtitle="Enter the 6-digit code we sent to your inbox and choose a new password."
      onToggle={(mode) => navigate(mode === "signup" ? "/signup" : "/signin")}
    >
      <form onSubmit={handleReset}>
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
          <AuthInput
            icon={<IconLock />}
            placeholder="New password"
            type={showPassword ? "text" : "password"}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            toggle={
              <button onClick={() => setShowPassword((v) => !v)} type="button">
                <IconEye open={showPassword} />
              </button>
            }
          />
          <AuthInput
            icon={<IconLock />}
            placeholder="Confirm new password"
            type={showPassword ? "text" : "password"}
            value={confirmNewPassword}
            onChange={(e) => setConfirmNewPassword(e.target.value)}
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
            label={isSubmitting ? "Resetting..." : "Reset password"}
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

export default ForgotPassword;
