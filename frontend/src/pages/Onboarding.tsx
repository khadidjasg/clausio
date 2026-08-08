// pages/Onboarding.tsx
// ------------------------------------------------------------------
// One-time step shown right after an account is created (classic
// signup, Google, or GitHub) since the backend never collects
// role/company at signup time. ProtectedRoute redirects here
// automatically whenever the logged-in user is missing either field,
// and sends them straight to /dashboard once both are filled in.
// ------------------------------------------------------------------
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AuthShellWithNavbar, AuthPrimaryButton, COLORS } from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";

const ROLE_OPTIONS = [
  "Freelancer",
  "Agency",
  "Project Manager",
  "Developer",
  "Designer",
  "Other",
];

const Onboarding: React.FC = () => {
  const navigate = useNavigate();
  const { user, updateProfile } = useAuth();

  const [role, setRole] = useState("");
  const [company, setCompany] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!role.trim() || !company.trim()) {
      setError("Please fill in both your role and your company.");
      return;
    }

    setIsSubmitting(true);
    try {
      await updateProfile({ role: role.trim(), company: company.trim() });
      navigate("/dashboard", { replace: true });
    } catch {
      setError("Something went wrong while saving your profile. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthShellWithNavbar
      active="signup"
      title={`Welcome${user?.fullName ? `, ${user.fullName.split(" ")[0]}` : ""}!`}
      subtitle="Two quick details and your workspace is ready."
    >
      <form onSubmit={handleSubmit}>
        <div className="mt-7 space-y-4">
          <div>
            <label className="block text-[13px] font-medium mb-2" style={{ color: COLORS.text }}>
              What's your role?
            </label>
            <div className="grid grid-cols-2 gap-2">
              {ROLE_OPTIONS.map((option) => (
                <button
                  key={option}
                  type="button"
                  onClick={() => setRole(option)}
                  className="rounded-xl border px-4 py-2.5 text-[14px] text-left transition-colors"
                  style={{
                    borderColor: role === option ? COLORS.primary : "#E5E9EC",
                    background: role === option ? `${COLORS.primary}12` : "#FBFCFD",
                    color: role === option ? COLORS.primary : COLORS.text,
                    fontWeight: role === option ? 600 : 400,
                  }}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-[13px] font-medium mb-2" style={{ color: COLORS.text }}>
              Company name
            </label>
            <div
              className="flex items-center gap-3 rounded-xl px-4 py-3 border"
              style={{ borderColor: "#E5E9EC", background: "#FBFCFD" }}
            >
              <input
                type="text"
                placeholder="Acme Inc."
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="flex-1 bg-transparent outline-none text-[15px]"
                style={{ color: COLORS.text }}
              />
            </div>
          </div>
        </div>

        {error && (
          <p className="mt-3 text-[13px] font-medium" style={{ color: "#C0392B" }}>
            {error}
          </p>
        )}

        <div className="mt-6">
          <AuthPrimaryButton
            label={isSubmitting ? "Saving..." : "Continue to your workspace"}
            gradient={[COLORS.dark, COLORS.primary]}
            type="submit"
            disabled={isSubmitting}
          />
        </div>
      </form>
    </AuthShellWithNavbar>
  );
};

export default Onboarding;
