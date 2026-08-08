import { api } from "./axios";
import {
  Project,
  Client,
  RecentActivity,
} from "../types";

/**
 * Data API service — axios-only, no React state.
 *
 * Real routes (apps/clients/urls.py, DefaultRouter):
 *   GET/POST   /api/clients/               -> list / create clients
 *   GET/PATCH/DELETE /api/clients/{id}/    -> client detail
 *   GET/POST   /api/clients/projects/      -> list / create projects
 *   GET/PATCH/DELETE /api/clients/projects/{id}/ -> project detail
 *
 * The DRF router is mounted under /api/clients/ (not /api/projects/);
 * the trailing slash is mandatory — Django returns a 301 redirect otherwise,
 * breaking POST/PATCH requests.
 *
 * The backend returns numeric ids (Django pk); the frontend expects strings
 * everywhere, so every response is normalized here.
 *
 * NOTE: contracts/specifications have no backend equivalent yet.
 * They stay on localStorage in DataContext until wired up.
 */

function normalizeId<T extends { id: string | number }>(item: T): T & { id: string } {
  return { ...item, id: String(item.id) };
}

// Backend returns clientId as a number; frontend types and compares it as a string.
// Normalizing to string prevents silent strict-equality failures (e.g. "12" === 12 is false).
function normalizeProject(item: Project): Project {
  const withId = normalizeId(item);
  return { ...withId, clientId: String(withId.clientId) };
}

export const dataApi = {
  // ===================== Projects =====================
  async getProjects(): Promise<Project[]> {
    const response = await api.get<Project[]>("/clients/projects/");
    return response.data.map(normalizeProject);
  },

  async createProject(
    project: Omit<Project, "id" | "createdAt" | "updatedAt">
  ): Promise<Project> {
    const response = await api.post<Project>("/clients/projects/", project);
    return normalizeProject(response.data);
  },

  async updateProject(id: string, updates: Partial<Project>): Promise<Project> {
    const response = await api.patch<Project>(`/clients/projects/${id}/`, updates);
    return normalizeProject(response.data);
  },

  async deleteProject(id: string): Promise<void> {
    await api.delete(`/clients/projects/${id}/`);
  },

  /** Permanently deletes every project owned by the authenticated user.
   * Clients themselves are left untouched. Cannot be undone. */
  async deleteAllProjects(): Promise<{ deleted: number }> {
    const response = await api.delete<{ deleted: number }>("/clients/projects/delete-all/");
    return response.data;
  },

  // ===================== Clients =====================
  async getClients(): Promise<Client[]> {
    const response = await api.get<Client[]>("/clients/");
    return response.data.map(normalizeId);
  },

  async createClient(client: Omit<Client, "id">): Promise<Client> {
    const response = await api.post<Client>("/clients/", client);
    return normalizeId(response.data);
  },

  async updateClient(id: string, updates: Partial<Client>): Promise<Client> {
    const response = await api.patch<Client>(`/clients/${id}/`, updates);
    return normalizeId(response.data);
  },

  async deleteClient(id: string): Promise<void> {
    await api.delete(`/clients/${id}/`);
  },

  /** Permanently deletes every client owned by the authenticated user.
   * The backend cascades this to each client's projects too (Project.client
   * is on_delete=CASCADE), so this also wipes the project list. Cannot be
   * undone. */
  async deleteAllClients(): Promise<{ deleted: number }> {
    const response = await api.delete<{ deleted: number }>("/clients/delete-all/");
    return response.data;
  },

  // ===================== Recent Activity =====================
  // GET /api/activity/ -> real backend (apps/activity/). Entries are
  // created automatically server-side — the frontend only reads them.
  async getActivities(): Promise<RecentActivity[]> {
    const response = await api.get<RecentActivity[]>("/activity/");
    // normalizeId prevents type mismatches between numeric backend ids and
    // string localStorage values (last-seen), which caused the notification
    // dot to reappear on every reload.
    return response.data.map(normalizeId);
  },
};
