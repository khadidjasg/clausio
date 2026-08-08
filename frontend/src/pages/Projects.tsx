import React, { useState, useRef, useEffect } from "react";
import { COLORS } from "../layouts/AuthLayout";
import DashboardLayout from "../layouts/Dashboardlayout ";
import PageBanner from "../components/Pagebanner ";
import { useAuth } from "../context/AuthContext";

/* ---------- Icons ---------- */
const IconUser = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" strokeLinecap="round" />
    <circle cx="12" cy="7" r="4" />
  </svg>
);

const IconEdit = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.2">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconSave = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.2">
    <path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M17 21v-8H7v8" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M7 3v5h8" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconCancel = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
    <path d="M18 6L6 18" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M6 6l12 12" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconLock = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M12 15v2m-6 4h12a2 2 0 0 0 2-2v-6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2zm10-10V7a4 4 0 0 0-8 0v4h8z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const IconCamera = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2">
    <path d="M3 9a2 2 0 0 1 2-2h.93a2 2 0 0 0 1.664-.89l.812-1.22A2 2 0 0 1 10.07 4h3.86a2 2 0 0 1 1.664.89l.812 1.22A2 2 0 0 0 18.07 7H19a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9z" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M15 13a3 3 0 1 1-6 0 3 3 0 0 1 6 0z" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/* ---------- Types ---------- */
interface ProfileData {
  fullName: string;
  email: string;
  company: string;
  role: string;
  avatar: string | null;
}

const EMPTY_PROFILE: ProfileData = {
  fullName: "",
  email: "",
  company: "",
  role: "",
  avatar: null,
};

/* ---------- Page Profile ---------- */
const Profile: React.FC = () => {
  // Real user data now comes from AuthContext instead of being hardcoded.
  const { user, updateProfile, requestEmailChange, confirmEmailChange, changePassword } = useAuth();

  const [isEditing, setIsEditing] = useState(false);
  const [profile, setProfile] = useState<ProfileData>(EMPTY_PROFILE);
  const [tempProfile, setTempProfile] = useState<ProfileData>(EMPTY_PROFILE);
  // Actual file selected for the avatar, sent as multipart on save.
  // undefined = untouched this editing session (nothing sent);
  // null = the user explicitly removed their photo.
  const [avatarFile, setAvatarFile] = useState<File | null | undefined>(undefined);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Email change verification (2-step: request code -> confirm code).
  // `user.pendingEmail` is the source of truth (comes back from the backend
  // and survives a page reload), so the banner reappears if left unconfirmed.
  const [emailCode, setEmailCode] = useState("");
  const [emailChangeError, setEmailChangeError] = useState<string | null>(null);
  const [isConfirmingEmail, setIsConfirmingEmail] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [resendNotice, setResendNotice] = useState<string | null>(null);

  // Change password (separate self-contained form: requires the current
  // password, unlike "forgot password" which relies on an emailed code).
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null);
  const [isChangingPassword, setIsChangingPassword] = useState(false);
  // Undefined authProvider is treated as "local": only explicit
  // google/github should hide the password form.
  const isSocialAccount = user?.authProvider === "google" || user?.authProvider === "github";

  // Sync local form state whenever the authenticated user changes
  // (first load, after login, after another tab updates the profile, etc.)
  useEffect(() => {
    if (!user) return;
    const fromUser: ProfileData = {
      fullName: user.fullName,
      email: user.email,
      company: user.company ?? "",
      role: user.role ?? "",
      avatar: user.avatar ?? null,
    };
    setProfile(fromUser);
    setTempProfile(fromUser);
  }, [user]);

  const handleAvatarClick = () => {
    // Avatar changes are only allowed while editing, to keep uploads tied
    // to the Edit Profile / Save Changes flow.
    if (!isEditing) return;
    fileInputRef.current?.click();
  };

  const handleAvatarChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setAvatarFile(file);
      const reader = new FileReader();
      reader.onloadend = () => {
        setTempProfile((prev) => ({
          ...prev,
          avatar: reader.result as string,
        }));
      };
      reader.readAsDataURL(file);
    }
  };

  const handleEditToggle = async () => {
    if (!isEditing) {
      setTempProfile(profile);
      setIsEditing(true);
      return;
    }

    // Leaving edit mode -> persist the changes. Password changes are
    // handled by their own dedicated form below, not by this toggle.
    setSaveError(null);
    setIsSaving(true);
    try {
      await updateProfile(
        {
          fullName: tempProfile.fullName,
          company: tempProfile.company,
          role: tempProfile.role,
        },
        avatarFile
      );

      // Email is never sent through updateProfile (read-only on the
      // backend) -- a change goes through the verify-then-apply flow.
      const emailChanged = tempProfile.email.trim() !== profile.email.trim();
      if (emailChanged) {
        const result = await requestEmailChange(tempProfile.email.trim());
        if (!result.success) {
          setSaveError(result.error ?? "Could not start the email change.");
          // Keep editing open so the person can fix the email and retry,
          // but the rest of the profile (name/company/role/avatar) is
          // already saved above.
          setIsSaving(false);
          return;
        }
      }

      // Reflect the saved fields locally; email stays as the OLD value
      // until the new one is confirmed (AuthContext keeps it in
      // user.pendingEmail in the meantime).
      setProfile({ ...tempProfile, email: profile.email });
      setIsEditing(false);
      setAvatarFile(undefined);
    } finally {
      setIsSaving(false);
    }
  };

  const handleCancel = () => {
    setTempProfile(profile);
    setAvatarFile(undefined);
    setSaveError(null);
    setIsEditing(false);
  };

  const handleChange = (field: keyof ProfileData, value: string) => {
    setTempProfile({
      ...tempProfile,
      [field]: value,
    });
  };

  const handleConfirmEmailCode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (emailCode.trim().length !== 6) {
      setEmailChangeError("Enter the 6-digit code.");
      return;
    }
    setEmailChangeError(null);
    setIsConfirmingEmail(true);
    try {
      const result = await confirmEmailChange(emailCode.trim());
      if (!result.success) {
        setEmailChangeError(result.error ?? "Invalid or expired code.");
        return;
      }
      setEmailCode("");
      setResendNotice(null);
    } finally {
      setIsConfirmingEmail(false);
    }
  };

  const handleResendEmailCode = async () => {
    if (!user?.pendingEmail) return;
    setIsResending(true);
    setEmailChangeError(null);
    setResendNotice(null);
    try {
      const result = await requestEmailChange(user.pendingEmail);
      setResendNotice(result.success ? "A new code was sent." : null);
      if (!result.success) setEmailChangeError(result.error ?? "Could not resend the code.");
    } finally {
      setIsResending(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasswordError(null);
    setPasswordSuccess(null);

    if (!currentPassword || !newPassword || !confirmNewPassword) {
      setPasswordError("Please fill in all password fields.");
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setPasswordError("The two passwords do not match.");
      return;
    }

    setIsChangingPassword(true);
    try {
      const result = await changePassword({ currentPassword, newPassword, confirmNewPassword });
      if (!result.success) {
        setPasswordError(result.error ?? "Could not change password.");
        return;
      }
      setPasswordSuccess("Password changed successfully.");
      setCurrentPassword("");
      setNewPassword("");
      setConfirmNewPassword("");
    } finally {
      setIsChangingPassword(false);
    }
  };

  const inputStyle = {
    borderColor: "#E5E9EC",
    background: "#FBFCFD",
    color: COLORS.text,
    transition: "all 0.3s ease",
  };

  return (
    <DashboardLayout active="profile">
      <style>{`
        @keyframes shimmer {
          0% { background-position: -200% center; }
          100% { background-position: 200% center; }
        }
        @keyframes floatAvatar {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-4px); }
        }
        @keyframes pulseGlow {
          0%, 100% { box-shadow: 0 0 0 0 rgba(79,132,169,0.2); }
          50% { box-shadow: 0 0 20px 4px rgba(79,132,169,0.08); }
        }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        @keyframes slideDown {
          from { opacity: 0; transform: translateY(-10px); }
          to { opacity: 1; transform: translateY(0); }
        }

        .cursive-title {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          letter-spacing: 0.02em;
        }
        .cursive-subtitle {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          font-weight: 300;
          letter-spacing: 0.04em;
        }
        .cursive-label {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          font-weight: 400;
          letter-spacing: 0.06em;
          text-transform: uppercase;
          font-size: 0.7rem;
        }
        .cursive-input {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          font-weight: 300;
          letter-spacing: 0.03em;
        }
        .cursive-input::placeholder {
          font-style: italic;
          opacity: 0.6;
        }

        .profile-card {
          animation: fadeInUp 0.6s ease-out;
          background: rgba(255,255,255,0.85);
          backdrop-filter: blur(12px);
          -webkit-backdrop-filter: blur(12px);
          border: 1px solid rgba(233,237,240,0.6);
          box-shadow: 0 8px 40px rgba(79,132,169,0.06);
        }
        .profile-card:hover {
          box-shadow: 0 12px 50px rgba(79,132,169,0.1);
        }

        .avatar-wrapper {
          animation: floatAvatar 4s ease-in-out infinite;
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .avatar-wrapper:hover {
          transform: scale(1.05);
        }

        .avatar-overlay {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        .avatar-wrapper:hover .avatar-overlay {
          opacity: 1;
        }

        .input-field {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: rgba(251,252,253,0.8);
          backdrop-filter: blur(4px);
          -webkit-backdrop-filter: blur(4px);
        }
        .input-field:focus {
          border-color: ${COLORS.primary};
          box-shadow: 0 0 0 3px ${COLORS.primary}15, 0 4px 20px ${COLORS.primary}10;
          background: rgba(255,255,255,0.95);
          transform: translateY(-1px);
        }
        .input-field:hover {
          border-color: ${COLORS.primary}30;
        }

        .btn-edit {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: linear-gradient(135deg, ${COLORS.dark}, ${COLORS.primary});
          box-shadow: 0 4px 20px ${COLORS.primary}25;
        }
        .btn-edit:hover {
          transform: scale(1.04) translateY(-2px);
          box-shadow: 0 8px 35px ${COLORS.primary}35;
        }

        .btn-save {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: linear-gradient(135deg, ${COLORS.dark}, ${COLORS.primary});
          box-shadow: 0 4px 20px ${COLORS.primary}25;
        }
        .btn-save:hover {
          transform: scale(1.04) translateY(-2px);
          box-shadow: 0 8px 35px ${COLORS.primary}35;
        }

        .btn-cancel {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: rgba(255,255,255,0.7);
          backdrop-filter: blur(4px);
          -webkit-backdrop-filter: blur(4px);
        }
        .btn-cancel:hover {
          transform: scale(1.04);
          border-color: ${COLORS.textMuted}40;
          background: rgba(255,255,255,0.95);
        }

        .field-display {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          font-weight: 300;
          letter-spacing: 0.03em;
          background: rgba(249,250,251,0.8);
          backdrop-filter: blur(4px);
          -webkit-backdrop-filter: blur(4px);
          border: 1px solid transparent;
          transition: all 0.3s ease;
        }
        .field-display:hover {
          border-color: ${COLORS.primary}15;
          background: rgba(255,255,255,0.95);
        }

        .password-field {
          font-family: 'Georgia', 'Times New Roman', serif;
          font-style: italic;
          font-weight: 300;
          letter-spacing: 0.03em;
        }
      `}</style>

      <PageBanner
        badgeIcon={<IconUser />}
        badgeLabel="PROFILE"
        title="Your Profile"
        subtitle="Manage your personal information and workspace preferences."
        action={
          <button
            onClick={() => void handleEditToggle()}
            disabled={isSaving}
            className="btn-edit inline-flex items-center gap-2 rounded-xl px-5 py-3 text-white text-sm font-semibold no-underline disabled:opacity-60"
          >
            {isEditing ? <IconSave /> : <IconEdit />}
            {isEditing ? (isSaving ? "Saving..." : "Save Changes") : "Edit Profile"}
          </button>
        }
      />

      <div className="profile-card rounded-2xl overflow-hidden">
        {/* Avatar Section */}
        <div className="relative p-8 sm:p-10 border-b" style={{ borderColor: "#E9EDF0" }}>
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <div className="avatar-wrapper relative group">
              <div
                onClick={handleAvatarClick}
                className={`w-28 h-28 rounded-full bg-gradient-to-br from-[#1a2b3c] to-[#2c4a6b] flex items-center justify-center text-white text-4xl font-medium shadow-xl shadow-[#2c4a6b]/20 relative ${
                  isEditing ? "cursor-pointer" : "cursor-default"
                }`}
              >
                {tempProfile.avatar ? (
                  <img
                    src={tempProfile.avatar}
                    alt="Profile"
                    className="w-full h-full rounded-full object-cover"
                  />
                ) : (
                  (tempProfile.fullName || "?")
                    .split(" ")
                    .filter(Boolean)
                    .map((n) => n[0])
                    .join("")
                    .toUpperCase()
                )}
                {isEditing && (
                  <div className="avatar-overlay absolute inset-0 rounded-full bg-black/0 group-hover:bg-black/40 transition-all duration-300 flex items-center justify-center opacity-0">
                    <IconCamera />
                  </div>
                )}
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleAvatarChange}
                className="hidden"
              />
              {isEditing && (
                <span
                  className="text-xs mt-2 block text-center cursive-subtitle"
                  style={{ color: COLORS.textMuted }}
                >
                  Click to change photo
                </span>
              )}
            </div>

            <div className="text-center sm:text-left">
              <h2 className="cursive-title text-2xl font-semibold" style={{ color: "#151f27" }}>
                {tempProfile.fullName || "Unnamed User"}
              </h2>
              <p className="cursive-subtitle text-sm" style={{ color: COLORS.textMuted }}>
                {tempProfile.role || "No role set"}
              </p>
            </div>
          </div>
        </div>

        {/* Form Fields */}
        <div className="p-8 sm:p-10">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Full Name */}
            <div>
              <label className="cursive-label block mb-2" style={{ color: COLORS.text }}>
                Full Name
              </label>
              {isEditing ? (
                <input
                  type="text"
                  value={tempProfile.fullName}
                  onChange={(e) => handleChange("fullName", e.target.value)}
                  className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                />
              ) : (
                <div
                  className="field-display cursive-input w-full rounded-xl px-4 py-3 text-[14.5px]"
                  style={{ color: COLORS.text }}
                >
                  {profile.fullName || "—"}
                </div>
              )}
            </div>

            {/* Email */}
            <div>
              <label className="cursive-label block mb-2" style={{ color: COLORS.text }}>
                Email
              </label>
              {/* OAuth accounts (Google/GitHub) can't change their email here --
                  see RequestEmailChangeSerializer.validate_newEmail on the
                  backend for why: it's the sole key used to match the account
                  back up on the next provider login, so changing it away would
                  orphan the account. Shown as a locked, non-editable field with
                  an explanation instead of the normal edit input. */}
              {isSocialAccount ? (
                <div
                  className="field-display password-field w-full rounded-xl px-4 py-3 text-[14.5px] flex items-center gap-2"
                  style={{ color: COLORS.textMuted }}
                >
                  <IconLock />
                  {profile.email}
                </div>
              ) : isEditing ? (
                <input
                  type="email"
                  value={tempProfile.email}
                  onChange={(e) => handleChange("email", e.target.value)}
                  className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                />
              ) : (
                <div
                  className="field-display cursive-input w-full rounded-xl px-4 py-3 text-[14.5px]"
                  style={{ color: COLORS.text }}
                >
                  {profile.email || "—"}
                </div>
              )}
              {isSocialAccount && (
                <p className="mt-2 text-[12.5px]" style={{ color: COLORS.textMuted }}>
                  Managed by {user?.authProvider === "google" ? "Google" : "GitHub"} — sign in
                  with a different {user?.authProvider === "google" ? "Google" : "GitHub"}{" "}
                  account to use another email.
                </p>
              )}

              {/* Pending email verification banner: shows whenever the backend
                  has a pending_email waiting for its code, regardless of
                  isEditing, so it survives a page reload/relogin. */}
              {user?.pendingEmail && (
                <form
                  onSubmit={handleConfirmEmailCode}
                  className="mt-3 rounded-xl border p-4 space-y-2"
                  style={{ borderColor: "#F1C87A", background: "#FFF8EA" }}
                >
                  <p className="text-[13px] font-medium" style={{ color: "#8A6116" }}>
                    Confirm your new email: a 6-digit code was sent to{" "}
                    <span className="font-semibold">{user.pendingEmail}</span>. Your
                    email stays <span className="font-semibold">{profile.email}</span>{" "}
                    until it's confirmed.
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="text"
                      inputMode="numeric"
                      maxLength={6}
                      placeholder="123456"
                      value={emailCode}
                      onChange={(e) => setEmailCode(e.target.value.replace(/\D/g, ""))}
                      className="input-field cursive-input rounded-xl border px-3 py-2 text-[14.5px] outline-none w-32"
                      style={{ ...inputStyle, borderColor: "#F1C87A" }}
                    />
                    <button
                      type="submit"
                      disabled={isConfirmingEmail}
                      className="rounded-xl px-4 py-2 text-white text-[13px] font-semibold disabled:opacity-60"
                      style={{ background: COLORS.primary }}
                    >
                      {isConfirmingEmail ? "Verifying..." : "Verify"}
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleResendEmailCode()}
                      disabled={isResending}
                      className="text-[13px] font-medium underline disabled:opacity-60"
                      style={{ color: "#8A6116" }}
                    >
                      {isResending ? "Sending..." : "Resend code"}
                    </button>
                  </div>
                  {emailChangeError && (
                    <p className="text-[12.5px] font-medium" style={{ color: "#C0392B" }}>
                      {emailChangeError}
                    </p>
                  )}
                  {resendNotice && !emailChangeError && (
                    <p className="text-[12.5px]" style={{ color: "#8A6116" }}>
                      {resendNotice}
                    </p>
                  )}
                </form>
              )}
            </div>

            {/* Company */}
            <div>
              <label className="cursive-label block mb-2" style={{ color: COLORS.text }}>
                Company
              </label>
              {isEditing ? (
                <input
                  type="text"
                  value={tempProfile.company}
                  onChange={(e) => handleChange("company", e.target.value)}
                  className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                />
              ) : (
                <div
                  className="field-display cursive-input w-full rounded-xl px-4 py-3 text-[14.5px]"
                  style={{ color: COLORS.text }}
                >
                  {profile.company || "—"}
                </div>
              )}
            </div>

            {/* Role */}
            <div>
              <label className="cursive-label block mb-2" style={{ color: COLORS.text }}>
                Role
              </label>
              {isEditing ? (
                <input
                  type="text"
                  value={tempProfile.role}
                  onChange={(e) => handleChange("role", e.target.value)}
                  className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                />
              ) : (
                <div
                  className="field-display cursive-input w-full rounded-xl px-4 py-3 text-[14.5px]"
                  style={{ color: COLORS.text }}
                >
                  {profile.role || "—"}
                </div>
              )}
            </div>

          </div>

          {/* Change Password -- a self-contained form, independent from the
              Edit Profile toggle above: the backend applies it immediately
              once submitted, it isn't part of the "Save Changes" batch. */}
          <div className="mt-8 pt-8 border-t" style={{ borderColor: "#E9EDF0" }}>
            <label className="cursive-label block mb-2" style={{ color: COLORS.text }}>
              Password
            </label>
            {isSocialAccount ? (
              <div
                className="field-display password-field w-full rounded-xl px-4 py-3 text-[14.5px] flex items-center gap-2"
                style={{ color: COLORS.textMuted }}
              >
                <IconLock />
                Signed in with {user?.authProvider === "google" ? "Google" : "GitHub"} — no
                local password to manage here.
              </div>
            ) : (
              <form onSubmit={handleChangePassword} className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <input
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="input-field password-field w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                  placeholder="Current password"
                  autoComplete="current-password"
                />
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="input-field password-field w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                  placeholder="New password"
                  autoComplete="new-password"
                />
                <input
                  type="password"
                  value={confirmNewPassword}
                  onChange={(e) => setConfirmNewPassword(e.target.value)}
                  className="input-field password-field w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                  style={inputStyle}
                  placeholder="Confirm new password"
                  autoComplete="new-password"
                />
                <div className="md:col-span-3 flex flex-wrap items-center gap-3">
                  <button
                    type="submit"
                    disabled={isChangingPassword}
                    className="btn-save rounded-xl px-5 py-2.5 text-white text-[13px] font-semibold disabled:opacity-60"
                  >
                    {isChangingPassword ? "Changing..." : "Change Password"}
                  </button>
                  {passwordError && (
                    <p className="text-[12.5px] font-medium" style={{ color: "#C0392B" }}>
                      {passwordError}
                    </p>
                  )}
                  {passwordSuccess && !passwordError && (
                    <p className="text-[12.5px] font-medium" style={{ color: "#16A34A" }}>
                      {passwordSuccess}
                    </p>
                  )}
                </div>
              </form>
            )}
          </div>

          {/* Action Buttons */}
          {isEditing && (
            <div className="mt-8 pt-6 border-t" style={{ borderColor: "#E9EDF0" }}>
              {saveError && (
                <p className="text-[13.5px] font-medium mb-3" style={{ color: "#C0392B" }}>
                  {saveError}
                </p>
              )}
              <div className="flex flex-col sm:flex-row gap-3">
                <button
                  onClick={() => void handleEditToggle()}
                  disabled={isSaving}
                  className="btn-save flex-1 rounded-xl px-6 py-3 text-white text-sm font-semibold flex items-center justify-center gap-2 disabled:opacity-60"
                >
                  <IconSave /> {isSaving ? "Saving..." : "Save Changes"}
                </button>
                <button
                  onClick={handleCancel}
                  disabled={isSaving}
                  className="btn-cancel flex-1 rounded-xl px-6 py-3 text-sm font-semibold border flex items-center justify-center gap-2 disabled:opacity-60"
                  style={{ borderColor: "#E5E9EC", color: COLORS.text }}
                >
                  <IconCancel /> Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};

export default Profile;
