import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
  AuthShellWithNavbar,
  AuthInput,
  AuthPrimaryButton,
  AuthSocialButton,
  IconMail,
  IconLock,
  IconUser,
  IconEye,
  IconGoogle,
  IconGithub,
  COLORS,
} from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { getGoogleIdToken } from "../lib/googleAuth";
import { redirectToGithubAuth } from "../lib/githubAuth";

const SignUp: React.FC = () => {
  const navigate = useNavigate();
  const { signup, loginWithGoogle } = useAuth();
  const [isSocialLoading, setIsSocialLoading] = useState(false);

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [agreed, setAgreed] = useState(false);

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Basic validation
    if (!agreed) {
      setError("You must agree to the Terms & Privacy Policy.");
      return;
    }

    if (!fullName.trim() || !email.trim() || !password || !confirmPassword) {
      setError("Please fill in all fields.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);

    try {
      const result = await signup({ fullName, email, password, confirmPassword });

      if (!result.success) {
        setError(result.error ?? "Something went wrong. Please try again.");
        setIsSubmitting(false);
        return;
      }

      setSuccess(true);

      // Backend doesn't auto-authenticate after signup — a verification code
      // is emailed instead. Password is kept in navigation state (never
      // localStorage) so the user can be auto-logged-in once the code is
      // verified, skipping /signin.
      setTimeout(() => {
        navigate("/verify-email", { state: { email, password } });
      }, 900);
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
      console.error("Google sign-in error:", err);
      setError("Google sign-in is currently unavailable. Please sign up with your email instead.");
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
      setError("GitHub sign-in is currently unavailable. Please sign up with your email instead.");
    }
  };

  return (
    <AuthShellWithNavbar
      active="signup"
      title="Create your Account"
      subtitle="Start transforming client conversations into professional project specifications."
      onToggle={(mode) => {
        navigate(mode === "signup" ? "/signup" : "/signin");
      }}
    >
      <form onSubmit={handleSubmit}>
        <div className="mt-7 space-y-4">
          <AuthInput
            icon={<IconUser />}
            placeholder="Full name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
          <AuthInput
            icon={<IconMail />}
            placeholder="you@company.com"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <AuthInput
            icon={<IconLock />}
            placeholder="Create a password"
            type={showPassword ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            toggle={
              <button onClick={() => setShowPassword((v) => !v)} type="button">
                <IconEye open={showPassword} />
              </button>
            }
          />
          <AuthInput
            icon={<IconLock />}
            placeholder="Confirm password"
            type={showConfirm ? "text" : "password"}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            toggle={
              <button onClick={() => setShowConfirm((v) => !v)} type="button">
                <IconEye open={showConfirm} />
              </button>
            }
          />
        </div>

        {error && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#C0392B" }}>
            {error}
          </p>
        )}
        {success && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#16A34A" }}>
            Account created! Check your inbox for a verification code...
          </p>
        )}

        <label className="flex items-start gap-2 mt-4 text-sm" style={{ color: COLORS.textMuted }}>
          <input
            type="checkbox"
            className="rounded mt-0.5"
            checked={agreed}
            onChange={(e) => setAgreed(e.target.checked)}
          />
          <span>
            I agree to the{" "}
            <Link
              to="/terms"
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: COLORS.primary }}
              className="font-medium hover:underline"
            >
              Terms
            </Link>{" "}
            &{" "}
            <Link
              to="/privacy"
              target="_blank"
              rel="noopener noreferrer"
              style={{ color: COLORS.primary }}
              className="font-medium hover:underline"
            >
              Privacy Policy
            </Link>
          </span>
        </label>

        <div className="mt-6">
          <AuthPrimaryButton
            label={isSubmitting ? "Creating account..." : "Create Account"}
            gradient={[COLORS.coral, "#e26b62"]}
            type="submit"
            disabled={isSubmitting || success}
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
        Already have an account?{" "}
        <Link to="/signin" style={{ color: COLORS.coral }} className="font-medium hover:underline">
          Sign In
        </Link>
      </p>
    </AuthShellWithNavbar>
  );
};

export default SignUp;
