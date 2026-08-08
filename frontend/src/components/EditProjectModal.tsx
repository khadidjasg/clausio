import React, { useEffect, useState } from "react";
import { AxiosError } from "axios";
import { COLORS } from "../layouts/AuthLayout";
import { Project } from "../types";

interface EditProjectModalProps {
  project: Project | null;
  onClose: () => void;
  onSave: (id: string, updates: Partial<Project>) => Promise<unknown>;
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

// Extracts the first DRF field error into a readable message.
function getProjectErrorMessage(err: unknown): string {
  if (err instanceof AxiosError && err.response?.data) {
    const data = err.response.data as Record<string, unknown>;
    const firstKey = Object.keys(data)[0];
    if (firstKey && Array.isArray(data[firstKey])) {
      return String((data[firstKey] as unknown[])[0]);
    }
    if (typeof data.detail === "string") return data.detail;
  }
  return "Something went wrong while saving this project. Please try again.";
}

/**
 * Edit existing project modal. Uses PATCH /clients/projects/{id}/ via updateProject().
 */
const EditProjectModal: React.FC<EditProjectModalProps> = ({ project, onClose, onSave }) => {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [budget, setBudget] = useState("");
  const [deadline, setDeadline] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (project) {
      setName(project.name ?? "");
      setDescription(project.description ?? "");
      setBudget(project.budget !== undefined ? String(project.budget) : "");
      setDeadline(project.deadline ?? "");
      setError(null);
    }
  }, [project]);

  if (!project) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!name.trim()) {
      setError("Please enter a project name.");
      return;
    }
    if (budget.trim() && Number(budget) < 0) {
      setError("Budget cannot be negative.");
      return;
    }

    setIsSubmitting(true);
    try {
      // `progress` is intentionally omitted: it is always derived from `status`
      // on the backend (Draft = 25%, Processing = 70%, Completed = 100%).
      await onSave(project.id, {
        name: name.trim(),
        description: description.trim(),
        budget: budget.trim() ? Number(budget) : undefined,
        deadline: deadline || undefined,
      });
      onClose();
    } catch (err) {
      console.error("Failed to update project", err);
      setError(getProjectErrorMessage(err));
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
          Edit project
        </h2>

        <form onSubmit={handleSubmit} className="space-y-3 sm:space-y-4">
          <div>
            <FieldLabel>Project name</FieldLabel>
            <input
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
              style={inputStyle}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          <div>
            <FieldLabel>Status</FieldLabel>
            <div
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] flex items-center justify-between"
              style={{ ...inputStyle, background: "#F1F3F5", color: COLORS.textMuted }}
            >
              <span style={{ color: COLORS.text }}>{project.status}</span>
              <span className="text-[11px]">Set automatically by the AI pipeline</span>
            </div>
          </div>

          <div>
            <FieldLabel>Progress</FieldLabel>
            <div
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] flex items-center gap-3"
              style={{ ...inputStyle, background: "#F1F3F5", color: COLORS.textMuted }}
            >
              <div
                className="flex-1 h-2 rounded-full overflow-hidden"
                style={{ background: "#E5E9EC" }}
              >
                <div
                  className="h-full rounded-full"
                  style={{ width: `${project.progress}%`, background: COLORS.primary }}
                />
              </div>
              <span style={{ color: COLORS.text }} className="font-medium shrink-0">
                {project.progress}%
              </span>
            </div>
            <p className="text-[12px] mt-1" style={{ color: COLORS.textMuted }}>
              Follows the status automatically — Draft 25%, Processing 70%, Completed 100%.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
            <div>
              <FieldLabel>Budget</FieldLabel>
              <input
                type="number"
                min={0}
                className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
                style={inputStyle}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
              />
            </div>
            <div>
              <FieldLabel>Deadline</FieldLabel>
              <input
                type="date"
                className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none"
                style={inputStyle}
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
              />
            </div>
          </div>

          <div>
            <FieldLabel>Description</FieldLabel>
            <textarea
              className="w-full rounded-xl border px-4 py-2.5 text-[14px] outline-none resize-none"
              style={inputStyle}
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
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

export default EditProjectModal;
