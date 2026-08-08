import React from "react";
import { COLORS } from "../layouts/AuthLayout";

const IconWarning = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#C0392B" strokeWidth="1.8">
    <path d="M12 9v4M12 17h.01" strokeLinecap="round" />
    <path
      d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"
      strokeLinejoin="round"
    />
  </svg>
);

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: React.ReactNode;
  confirmLabel?: string;
  cancelLabel?: string;
  isLoading?: boolean;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Generic confirmation dialog for destructive actions.
 * Matches the visual language of Upgrade.tsx for consistency.
 */
const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
                                                       open,
                                                       title,
                                                       description,
                                                       confirmLabel = "Confirm",
                                                       cancelLabel = "Cancel",
                                                       isLoading = false,
                                                       danger = true,
                                                       onConfirm,
                                                       onCancel,
                                                     }) => {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4"
      style={{
        background: "rgba(0,0,0,0.4)",
        backdropFilter: "blur(8px)",
        WebkitBackdropFilter: "blur(8px)",
      }}
      onClick={onCancel}
    >
      <div
        className="rounded-2xl sm:rounded-3xl p-5 sm:p-6 md:p-8 max-w-sm sm:max-w-md w-full mx-3 sm:mx-4"
        style={{
          background: "rgba(255,255,255,0.97)",
          backdropFilter: "blur(20px)",
          WebkitBackdropFilter: "blur(20px)",
          border: "1px solid rgba(233,237,240,0.5)",
          boxShadow: "0 20px 60px rgba(0,0,0,0.15)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="text-center">
          <div
            className="w-12 h-12 sm:w-14 sm:h-14 rounded-full flex items-center justify-center mx-auto mb-3 sm:mb-4"
            style={{ background: danger ? "#C0392B14" : `${COLORS.primary}15` }}
          >
            <IconWarning />
          </div>
          <h2 className="text-base sm:text-lg font-semibold" style={{ color: "#151f27" }}>
            {title}
          </h2>
          <div className="text-sm mt-1.5 sm:mt-2" style={{ color: COLORS.textMuted }}>
            {description}
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2 sm:gap-3 mt-4 sm:mt-6">
          <button
            type="button"
            onClick={onConfirm}
            disabled={isLoading}
            className="flex-1 rounded-xl px-4 sm:px-6 py-2.5 sm:py-3 text-white text-sm font-semibold transition-all disabled:opacity-60"
            style={{ background: danger ? "#C0392B" : COLORS.primary }}
          >
            {isLoading ? "Please wait..." : confirmLabel}
          </button>
          <button
            type="button"
            onClick={onCancel}
            disabled={isLoading}
            className="flex-1 rounded-xl px-4 sm:px-6 py-2.5 sm:py-3 text-sm font-semibold border transition-all hover:bg-gray-50 disabled:opacity-60"
            style={{ borderColor: "#E5E9EC", color: COLORS.text }}
          >
            {cancelLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ConfirmDialog;
