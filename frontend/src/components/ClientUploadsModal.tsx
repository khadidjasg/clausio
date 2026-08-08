import React, { useEffect, useState } from "react";
import { COLORS } from "../layouts/AuthLayout";
import { depositsApi, Deposit } from "../api/deposits.api";
import { Project } from "../types";

interface ClientUploadsModalProps {
  clientId: string | null;
  clientName?: string;
  projects: Project[];
  onClose: () => void;
}

const IconClose = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M18 6L6 18" strokeLinecap="round" />
    <path d="M6 6l12 12" strokeLinecap="round" />
  </svg>
);

const SOURCE_LABEL: Record<string, string> = {
  audio: "Audio",
  video: "Video",
  whatsapp_export: "WhatsApp export",
  whatsapp_live: "WhatsApp (live)",
};

const STATUS_STYLE: Record<string, { bg: string; color: string; label: string }> = {
  pending: { bg: "#F1F5F9", color: "#475569", label: "Pending" },
  transcribing: { bg: "#FEF3C7", color: "#92400E", label: "Transcribing..." },
  transcribed: { bg: "#DCFCE7", color: "#166534", label: "Transcribed" },
  failed: { bg: "#FEE2E2", color: "#B91C1C", label: "Failed" },
};

/**
 * Lists all deposits for a given client, filtered client-side by project IDs.
 * Fetches from GET /api/deposits/ (apps/deposits/views.py).
 */
const ClientUploadsModal: React.FC<ClientUploadsModalProps> = ({
                                                                 clientId,
                                                                 clientName,
                                                                 projects,
                                                                 onClose,
                                                               }) => {
  const [deposits, setDeposits] = useState<Deposit[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!clientId) return;

    let cancelled = false;
    setIsLoading(true);
    setError(null);

    depositsApi
      .listDeposits()
      .then((all) => {
        if (cancelled) return;
        const projectIds = new Set(
          projects.filter((p) => p.clientId === clientId).map((p) => p.id)
        );
        const filtered = all
          .filter((d) => projectIds.has(d.project))
          .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
        setDeposits(filtered);
      })
      .catch(() => {
        if (!cancelled) setError("Couldn't load uploads for this client.");
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [clientId, projects]);

  if (!clientId) return null;

  const projectNameFor = (projectId: string) =>
    projects.find((p) => p.id === projectId)?.name || "Unknown project";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4" style={{ background: "rgba(0,0,0,0.4)" }}>
      <div
        className="rounded-2xl sm:rounded-3xl p-4 sm:p-6 max-w-lg w-full max-h-[85vh] sm:max-h-[80vh] flex flex-col"
        style={{ background: "white", boxShadow: "0 20px 60px rgba(0,0,0,0.15)" }}
      >
        <div className="flex items-center justify-between mb-3 sm:mb-4">
          <div>
            <h2 className="text-base sm:text-lg font-semibold" style={{ color: COLORS.dark }}>
              Uploads
            </h2>
            {clientName && (
              <p className="text-sm" style={{ color: COLORS.textMuted }}>
                Everything received from {clientName}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full flex items-center justify-center hover:bg-black/5"
            aria-label="Close"
          >
            <IconClose />
          </button>
        </div>

        <div className="overflow-y-auto flex-1 -mx-2 px-2">
          {isLoading && (
            <p className="text-sm py-8 text-center" style={{ color: COLORS.textMuted }}>
              Loading...
            </p>
          )}

          {!isLoading && error && (
            <p className="text-sm py-8 text-center" style={{ color: "#B91C1C" }}>
              {error}
            </p>
          )}

          {!isLoading && !error && deposits.length === 0 && (
            <div className="text-center py-10" style={{ color: COLORS.textMuted }}>
              <p className="text-sm">No uploads yet for this client.</p>
              <p className="text-xs mt-1">
                Manual uploads and live WhatsApp messages will show up here automatically.
              </p>
            </div>
          )}

          <div className="space-y-2">
            {deposits.map((deposit) => {
              const status = STATUS_STYLE[deposit.status] || STATUS_STYLE.pending;
              return (
                <div
                  key={deposit.id}
                  className="flex items-center justify-between gap-2 sm:gap-3 rounded-xl px-3 sm:px-4 py-2.5 sm:py-3"
                  style={{ background: "#F8FAFC" }}
                >
                  <div className="min-w-0">
                    <p className="text-[13px] sm:text-sm font-medium truncate" style={{ color: COLORS.dark }}>
                      {SOURCE_LABEL[deposit.source_type] || deposit.source_type}
                      <span className="mx-1.5" style={{ color: COLORS.textMuted }}>
                        ·
                      </span>
                      <span style={{ color: COLORS.textMuted, fontWeight: 400 }}>
                        {projectNameFor(deposit.project)}
                      </span>
                    </p>
                    <p className="text-xs mt-0.5" style={{ color: COLORS.textMuted }}>
                      {new Date(deposit.created_at).toLocaleString("en-US", {
                        month: "short",
                        day: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </p>
                  </div>
                  <span
                    className="text-[11px] font-semibold rounded-full px-2.5 py-1 flex-none"
                    style={{ background: status.bg, color: status.color }}
                  >
                    {status.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ClientUploadsModal;
