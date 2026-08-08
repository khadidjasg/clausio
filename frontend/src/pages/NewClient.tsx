import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { COLORS } from "../layouts/AuthLayout";
import DashboardLayout from "../layouts/Dashboardlayout ";
import PageBanner from "../components/Pagebanner ";
import { useData } from "../context/DataContext";
import { AxiosError } from "axios";

/* ---------- Icons ---------- */
const IconUserPlus = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
    <circle cx="9" cy="8" r="3.2" />
    <path d="M2.5 20c0-3.5 2.9-6 6.5-6s6.5 2.5 6.5 6" strokeLinecap="round" />
    <path d="M18 8v6M15 11h6" strokeLinecap="round" />
  </svg>
);
const IconSparklesLg = () => (
  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="1.8">
    <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1" strokeLinecap="round" />
  </svg>
);
const IconHandshake = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke={COLORS.coral} strokeWidth="1.8">
    <path d="M2 12l5-4 4 3 3-3 8 5-3 3-3-2-4 4-4-3-3 3-3-3z" strokeLinejoin="round" strokeLinecap="round" />
  </svg>
);

/* ---------- Field helpers ---------- */
const FieldLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <label className="flex items-center gap-1.5 text-[13.5px] font-medium mb-2" style={{ color: COLORS.text }}>
    <span className="cursive-label">{children}</span>
  </label>
);

const inputStyle: React.CSSProperties = {
  borderColor: "#E5E9EC",
  background: "#FBFCFD",
  color: COLORS.text,
  transition: "all 0.3s ease",
};

// Mirrors the backend's deterministic initials/color logic (apps/clients/serializers.py)
// as an optimistic local preview -- the backend recomputes these server-side anyway
// and the values below are ignored once the real response comes back.
const AVATAR_PALETTE = [
  "#F87171", "#FB923C", "#FBBF24", "#A3E635", "#34D399",
  "#22D3EE", "#60A5FA", "#818CF8", "#C084FC", "#F472B6",
];

function initialsFor(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function colorFor(seed: string): string {
  let hash = 0;
  for (let i = 0; i < seed.length; i++) hash = (hash * 31 + seed.charCodeAt(i)) >>> 0;
  return AVATAR_PALETTE[hash % AVATAR_PALETTE.length];
}

// The backend (DRF) returns per-field validation errors, e.g.
// { website: ["Enter a valid URL."] } or { phone: ["Enter a valid phone
// number..."] }, or { non_field_errors: [...] } for the phone uniqueness
// constraint. Extracts the first useful message instead of a generic one.
function getClientErrorMessage(err: unknown): string {
  if (err instanceof AxiosError && err.response?.data) {
    const data = err.response.data as Record<string, unknown>;
    const fieldLabels: Record<string, string> = {
      website: "Website",
      phone: "Phone",
      email: "Email",
      name: "Full name",
      non_field_errors: "",
    };
    const firstKey = Object.keys(data)[0];
    if (firstKey && Array.isArray(data[firstKey])) {
      const label = fieldLabels[firstKey] ?? firstKey;
      const message = String((data[firstKey] as unknown[])[0]);
      return label ? `${label}: ${message}` : message;
    }
    if (typeof data.detail === "string") return data.detail;
  }
  return "Something went wrong while adding this client. Please try again.";
}

const NewClient: React.FC = () => {
  const navigate = useNavigate();
  const { addClient, clients } = useData();

  const [name, setName] = useState("");
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [website, setWebsite] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  // No uniqueness constraint on name server-side (two clients can
  // legitimately share a name -- subsidiaries, homonyms, etc.). Creation
  // is never blocked, but the user is warned if a client with this exact
  // name already exists, to avoid accidental duplicates and ambiguity when
  // picking a client from a selector. A second click ("Create anyway")
  // forces creation.
  const [duplicateAcknowledged, setDuplicateAcknowledged] = useState(false);

  const existingDuplicate = clients.find(
    (c) => c.name.trim().toLowerCase() === name.trim().toLowerCase() && name.trim().length > 0
  );

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!name.trim()) {
      setError("Please enter the client's full name.");
      return;
    }

    if (existingDuplicate && !duplicateAcknowledged) {
      // Don't submit yet: the warning banner (see JSX, driven by
      // existingDuplicate) is already shown; wait for an explicit click on
      // "Create anyway" before creating a duplicate.
      return;
    }

    setIsSubmitting(true);
    try {
      // Backend expects a full URL (with http/https) for "website" --
      // handles the common case where the user just types "mysite.com".
      const normalizedWebsite = website.trim()
        ? website.trim().match(/^https?:\/\//i)
          ? website.trim()
          : `https://${website.trim()}`
        : "";

      await addClient({
        name: name.trim(),
        initials: initialsFor(name),
        avatarColor: colorFor(name.trim() || "?"),
        company: company.trim(),
        email: email.trim(),
        phone: phone.trim(),
        projectsCount: 0,
        address: address.trim(),
        website: normalizedWebsite,
        notes: notes.trim(),
      });
      navigate("/clients");
    } catch (err) {
      console.error("Failed to create client", err);
      setError(getClientErrorMessage(err));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <DashboardLayout active="clients">
      <style>{`
        @keyframes floatIcon {
          0%, 100% { transform: translateY(0px) rotate(-4deg); }
          50% { transform: translateY(-6px) rotate(4deg); }
        }
        @keyframes fadeInUp {
          from { opacity: 0; transform: translateY(12px); }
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
          letter-spacing: 0.04em;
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

        .form-card {
          animation: fadeInUp 0.6s ease-out;
          background: rgba(255,255,255,0.85);
          backdrop-filter: blur(12px);
          -webkit-backdrop-filter: blur(12px);
          border: 1px solid rgba(233,237,240,0.6);
          box-shadow: 0 8px 40px rgba(79,132,169,0.06);
        }
        .form-card:hover {
          box-shadow: 0 12px 50px rgba(79,132,169,0.1);
        }

        .side-card {
          animation: fadeInUp 0.8s ease-out;
          animation-delay: 0.2s;
          background: rgba(255,255,255,0.85);
          backdrop-filter: blur(12px);
          -webkit-backdrop-filter: blur(12px);
          border: 1px solid rgba(233,237,240,0.6);
          box-shadow: 0 8px 40px rgba(79,132,169,0.06);
        }
        .side-card:hover {
          box-shadow: 0 12px 50px rgba(79,132,169,0.1);
        }

        .input-field, .select-field, .textarea-field {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: rgba(251,252,253,0.8);
          backdrop-filter: blur(4px);
          -webkit-backdrop-filter: blur(4px);
        }
        .input-field:focus, .select-field:focus, .textarea-field:focus {
          border-color: ${COLORS.primary};
          box-shadow: 0 0 0 3px ${COLORS.primary}15, 0 4px 20px ${COLORS.primary}10;
          background: rgba(255,255,255,0.95);
          transform: translateY(-1px);
        }
        .input-field:hover, .select-field:hover, .textarea-field:hover {
          border-color: ${COLORS.primary}30;
        }
        .select-field { cursor: pointer; }

        .btn-create {
          transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
          background: linear-gradient(135deg, ${COLORS.dark}, ${COLORS.primary});
          box-shadow: 0 4px 20px ${COLORS.primary}25;
        }
        .btn-create:hover {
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

        .float-icon {
          animation: floatIcon 4s ease-in-out infinite;
        }
      `}</style>

      <PageBanner
        badgeIcon={<IconUserPlus />}
        badgeLabel="NEW CLIENT"
        title="Add a new client"
        subtitle="Store your client info to link projects and specifications."
      />

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-2 rounded-2xl p-5 sm:p-7 space-y-6 form-card"
          style={{ borderColor: "#E9EDF0" }}
        >
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <FieldLabel>Full Name</FieldLabel>
              <input
                type="text"
                placeholder="Ahmed Bensaid"
                value={name}
                onChange={(e) => {
                  setName(e.target.value);
                  setDuplicateAcknowledged(false);
                }}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
              {existingDuplicate && !duplicateAcknowledged && (
                <div
                  className="mt-2 rounded-lg px-3 py-2.5 text-[12.5px] leading-snug"
                  style={{ background: "#FFF7ED", border: "1px solid #FED7AA", color: "#9A3412" }}
                >
                  A client named <strong>{existingDuplicate.name}</strong>
                  {existingDuplicate.company ? ` (${existingDuplicate.company})` : ""} already
                  exists. You can still create this one if it's a different client —{" "}
                  <button
                    type="button"
                    onClick={() => setDuplicateAcknowledged(true)}
                    className="underline font-medium"
                  >
                    create anyway
                  </button>
                  .
                </div>
              )}
            </div>
            <div>
              <FieldLabel>Company</FieldLabel>
              <input
                type="text"
                placeholder="Bensaid Retail"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <FieldLabel>Email</FieldLabel>
              <input
                type="email"
                placeholder="ahmed@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
            </div>
            <div>
              <FieldLabel>Phone</FieldLabel>
              <input
                type="tel"
                placeholder="+213555000000"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <FieldLabel>Address</FieldLabel>
              <input
                type="text"
                placeholder="Algiers, Algeria"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
            </div>
            <div>
              <FieldLabel>Website</FieldLabel>
              <input
                type="text"
                placeholder="https://bensaidretail.com"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
                className="input-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none"
                style={inputStyle}
              />
            </div>
          </div>

          <div>
            <FieldLabel>Notes</FieldLabel>
            <textarea
              placeholder="Any relevant context about this client..."
              rows={4}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="textarea-field cursive-input w-full rounded-xl border px-4 py-3 text-[14.5px] outline-none resize-none"
              style={inputStyle}
            />
          </div>

          {error && (
            <p className="text-[13.5px] font-medium" style={{ color: "#C0392B" }}>
              {error}
            </p>
          )}

          <div className="flex items-center gap-3 pt-2">
            <button
              type="submit"
              disabled={isSubmitting}
              className="btn-create rounded-xl px-6 py-3 text-white text-sm font-semibold disabled:opacity-60"
            >
              {isSubmitting ? "Adding..." : "✦ Add Client"}
            </button>
            <a
              href="/clients"
              className="btn-cancel rounded-xl px-6 py-3 text-sm font-semibold border no-underline"
              style={{ borderColor: "#E5E9EC", color: COLORS.text }}
            >
              Cancel
            </a>
          </div>
        </form>

        {/* Sidebar */}
        <div className="space-y-6">
          <div
            className="side-card rounded-2xl p-5 sm:p-6 relative overflow-hidden"
            style={{ borderColor: "rgba(233,237,240,0.6)" }}
          >
            <div className="absolute -top-8 -right-8 w-32 h-32 rounded-full blur-3xl" style={{ background: COLORS.coral, opacity: 0.1 }} />
            <div className="absolute -bottom-8 -left-8 w-28 h-28 rounded-full blur-3xl" style={{ background: COLORS.primary, opacity: 0.08 }} />

            <div
              className="float-icon w-12 h-12 rounded-full flex items-center justify-center mb-4 relative"
              style={{
                background: `linear-gradient(135deg, ${COLORS.dark}, ${COLORS.primary})`,
                boxShadow: `0 4px 20px ${COLORS.primary}30`,
              }}
            >
              <IconSparklesLg />
            </div>
            <h3 className="cursive-title text-[17px] font-semibold mb-2" style={{ color: "#151f27" }}>
              Why add a client?
            </h3>
            <p className="cursive-subtitle text-[14px] leading-relaxed mb-5" style={{ color: COLORS.textMuted }}>
              Linking a client lets Clausio auto-fill their details on every new
              project and specification you create.
            </p>

            <ul className="space-y-3 text-[14px]" style={{ color: COLORS.text }}>
              {["Faster project setup", "Consistent client details", "Full project history per client", "One-click specification export"].map(
                (item) => (
                  <li key={item} className="flex items-center gap-2.5">
                    <span className="w-1.5 h-1.5 rounded-full" style={{ background: COLORS.primary }} />
                    <span className="cursive-label">{item}</span>
                  </li>
                )
              )}
            </ul>

            <div className="mt-5 pt-5 border-t" style={{ borderColor: "#E9EDF0" }}>
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-full flex items-center justify-center" style={{ background: `${COLORS.primary}12` }}>
                  <IconHandshake />
                </div>
                <div>
                  <div className="cursive-label text-[12px] font-medium" style={{ color: COLORS.text }}>
                    Built for agencies
                  </div>
                  <div className="cursive-subtitle text-[11px]" style={{ color: COLORS.textMuted }}>
                    Manage every client relationship in one place
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default NewClient;
