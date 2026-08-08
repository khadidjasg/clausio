import React, { useEffect, useState } from "react";
import { AxiosError } from "axios";
import { COLORS } from "../layouts/AuthLayout";
import { Client } from "../types";

interface EditClientModalProps {
  client: Client | null;
  onClose: () => void;
  onSave: (id: string, updates: Partial<Client>) => Promise<unknown>;
}

const inputStyle: React.CSSProperties = {
  borderColor: "#E5E9EC",
  background: "#FBFCFD",
  color: COLORS.text,
  transition: "all 0.3s ease",
};

const FieldLabel: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <label className="block text-[13px] font-medium mb-1.5" style={{ color: COLORS.text }}>
    {children}
  </label>
);

// Mirrors NewClient.tsx error handling: DRF returns per-field validation errors
// (e.g. { phone: ["..."] }). Extracts the first field error into a readable message.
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
  return "Something went wrong while saving this client. Please try again.";
}

/**
 * Edit existing client modal. Uses PATCH /clients/{id}/ via updateClient().
 */
const EditClientModal: React.FC<EditClientModalProps> = ({ client, onClose, onSave }) => {
  const [name, setName] = useState("");
  const [company, setCompany] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [website, setWebsite] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (client) {
      setName(client.name ?? "");
      setCompany(client.company ?? "");
      setEmail(client.email ?? "");
      setPhone(client.phone ?? "");
      setAddress(client.address ?? "");
      setWebsite(client.website ?? "");
      setNotes(client.notes ?? "");
      setError(null);
    }
  }, [client]);

  if (!client) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!name.trim()) {
      setError("Please enter the client's full name.");
      return;
    }

    setIsSubmitting(true);
    try {
      const normalizedWebsite = website.trim()
        ? website.trim().match(/^https?:\/\//i)
          ? website.trim()
          : `https://${website.trim()}`
        : "";

      await onSave(client.id, {
        name: name.trim(),
        company: company.trim(),
        email: email.trim(),
        phone: phone.trim(),
        address: address.trim(),
        website: normalizedWebsite,
        notes: notes.trim(),
      });
      onClose();
    } catch (err) {
      console.error("Failed to update client", err);
      setError(getClientErrorMessage(err));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4"
      style={{ background: "rgba(0,0,0,0.4)", backdropFilter: "blur(8px)", WebkitBackdropFilter: "blur(8px)" }}
      onClick={onClose}
    >
      <div
        className="rounded-2xl sm:rounded-3xl p-5 sm:p-6 md:p-7 max-w-sm sm:max-w-lg w-full mx-3 sm:mx-4 max-h-[92vh] sm:max-h-[90vh] overflow-y-auto"
        style={{
          background: "rgba(255,255,255,0.97)",
          backdropFilter: "blur(20px)",
          WebkitBackdropFilter: "blur(20px)",
          border: "1px solid rgba(233,237,240,0.5)",
          boxShadow: "0 20px 60px rgba(0,0,0,0.15)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="text-base sm:text-lg font-semibold mb-4 sm:mb-5" style={{ color: "#151f27" }}>
          Edit client
        </h2>

        <form onSubmit={handleSubmit} className="space-y-3 sm:space-y-4">
          <div>
            <FieldLabel>Full name</FieldLabel>
            <input
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
              style={inputStyle}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
            <div>
              <FieldLabel>Company</FieldLabel>
              <input
                className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
                style={inputStyle}
                value={company}
                onChange={(e) => setCompany(e.target.value)}
              />
            </div>
            <div>
              <FieldLabel>Phone</FieldLabel>
              <input
                className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
                style={inputStyle}
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </div>
          </div>

          <div>
            <FieldLabel>Email</FieldLabel>
            <input
              type="email"
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
              style={inputStyle}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div>
            <FieldLabel>Website</FieldLabel>
            <input
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
              style={inputStyle}
              placeholder="example.com"
              value={website}
              onChange={(e) => setWebsite(e.target.value)}
            />
          </div>

          <div>
            <FieldLabel>Address</FieldLabel>
            <input
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
              style={inputStyle}
              value={address}
              onChange={(e) => setAddress(e.target.value)}
            />
          </div>

          <div>
            <FieldLabel>Notes</FieldLabel>
            <textarea
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none resize-none"
              style={inputStyle}
              rows={3}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>

          {error && (
            <p className="text-[13px] font-medium" style={{ color: "#C0392B" }}>
              {error}
            </p>
          )}

          <div className="flex flex-col sm:flex-row gap-2 sm:gap-3 pt-2">
            <button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 rounded-xl px-4 sm:px-6 py-2.5 sm:py-3 text-white text-sm font-semibold transition-all disabled:opacity-60"
              style={{ background: `linear-gradient(135deg, ${COLORS.dark}, ${COLORS.primary})` }}
            >
              {isSubmitting ? "Saving..." : "Save changes"}
            </button>
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="flex-1 rounded-xl px-4 sm:px-6 py-2.5 sm:py-3 text-sm font-semibold border transition-all hover:bg-gray-50 disabled:opacity-60"
              style={{ borderColor: "#E5E9EC", color: COLORS.text }}
            >
              Cancel
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default EditClientModal;
