// src/api/deposits.api.ts
import { api } from "./axios";

/**
 * Deposits API service — real routes (apps/deposits/urls.py + views.py):
 *   GET/POST  /api/deposits/                  -> list / create
 *   GET       /api/deposits/{id}/             -> detail (status, transcript...)
 *   DELETE    /api/deposits/{id}/             -> delete
 *   POST      /api/deposits/import-whatsapp/  -> WhatsApp export import (.zip)
 *
 * Unlike auth/clients/projects, these endpoints expect multipart/form-data
 * (file uploads), not JSON — Content-Type is left to axios/the browser
 * (boundary is added automatically).
 *
 * Note: the backend serializer only accepts source_type "audio" or "video"
 * on POST /deposits/. The "whatsapp_export" type must go through
 * /deposits/import-whatsapp/ with a real .zip file.
 */

export type DepositSourceType = "audio" | "video";
export type DepositStatus = "pending" | "transcribing" | "transcribed" | "failed";

export interface Deposit {
  id: string;
  project: string;
  source_type: DepositSourceType | "whatsapp_export" | "whatsapp_live";
  status: DepositStatus;
  file: string | null;
  raw_text: string;
  transcript: string;
  created_at: string;
}

export interface WhatsappImportResult {
  deposits_created: Deposit[];
  text_deposits_count: number;
  media_deposits_count: number;
  skipped_attachments: string[];
  missing_attachments: string[];
}

function normalizeDeposit(raw: Deposit): Deposit {
  return { ...raw, id: String(raw.id), project: String(raw.project) };
}

export const depositsApi = {
  /** Upload a single audio or video file, attached to a project. */
  async createDeposit(
    projectId: string,
    file: File,
    sourceType: DepositSourceType
  ): Promise<Deposit> {
    const formData = new FormData();
    formData.append("project", projectId);
    formData.append("source_type", sourceType);
    formData.append("file", file);

    const response = await api.post<Deposit>("/deposits/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return normalizeDeposit(response.data);
  },

  /** Import a full WhatsApp export (.zip): creates multiple deposits at once. */
  async importWhatsappExport(
    projectId: string,
    zipFile: File
  ): Promise<WhatsappImportResult> {
    const formData = new FormData();
    formData.append("project", projectId);
    formData.append("file", zipFile);

    const response = await api.post<WhatsappImportResult>(
      "/deposits/import-whatsapp/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    return {
      ...response.data,
      deposits_created: response.data.deposits_created.map(normalizeDeposit),
    };
  },

  /** List all user deposits (optionally filtered by project on the client side). */
  async listDeposits(): Promise<Deposit[]> {
    const response = await api.get<Deposit[]>("/deposits/");
    return response.data.map(normalizeDeposit);
  },

  /** Fetch a specific deposit — useful for tracking its status (pending → transcribing → transcribed/failed). */
  async getDeposit(id: string): Promise<Deposit> {
    const response = await api.get<Deposit>(`/deposits/${id}/`);
    return normalizeDeposit(response.data);
  },

  async deleteDeposit(id: string): Promise<void> {
    await api.delete(`/deposits/${id}/`);
  },
};
