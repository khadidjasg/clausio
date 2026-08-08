import { api } from "./axios";
import { UserPreferences, WorkspaceSettings } from "../types";
import {
  Plan,
  UserSubscription,
  BillingRecord,
  SystemSettings,
} from "../types/settings";

/**
 * Settings API service — persisted Django models, no local-only behaviour.
 * Routes: preferences, workspace, billing (plans/subscription/history),
 * system settings, import/reset.
 */

function normalizePlan(raw: {
  id: string;
  name: string;
  description: string;
  icon: string;
  price: number;
  currency: string;
  popular?: boolean;
  limits: { projects: number | "unlimited"; teamMembers: number | "unlimited"; aiGenerations: number | "unlimited"; storage: string };
  features: { label: string; included: boolean }[];
}): Plan {
  return {
    ...raw,
    period: raw.price === 0 ? "forever" : "month",
    limits: {
      ...raw.limits,
      // No support tier server-side — approximated from plan metadata.
      support: raw.popular ? "priority" : raw.price === 0 ? "email" : "24/7",
    },
  };
}

function normalizeSubscription(raw: {
  planId: string;
  billingCycle: "monthly" | "yearly";
  status: "active" | "cancelled" | "expired";
  autoRenew: boolean;
  startDate: string;
  endDate: string | null;
}): UserSubscription {
  return {
    planId: raw.planId,
    status: raw.status,
    startDate: new Date(raw.startDate),
    endDate: raw.endDate ? new Date(raw.endDate) : new Date(),
    billingCycle: raw.billingCycle,
    autoRenew: raw.autoRenew,
  };
}

function normalizeSystemSettings(raw: {
  maintenanceMode: boolean;
  version: string;
  lastUpdated: string;
  features: {
    aiGeneration: boolean;
    documentEditor: boolean;
    teamCollaboration: boolean;
    analytics: boolean;
  };
}): SystemSettings {
  return { ...raw, lastUpdated: new Date(raw.lastUpdated) } as unknown as SystemSettings;
}

export const settingsApi = {
  // ===================== User Preferences =====================
  async getPreferences(): Promise<UserPreferences> {
    const response = await api.get<UserPreferences>("/settings/preferences/");
    return response.data;
  },

  async updatePreferences(
    prefs: Partial<UserPreferences>
  ): Promise<UserPreferences> {
    const response = await api.patch<UserPreferences>(
      "/settings/preferences/",
      prefs
    );
    return response.data;
  },

  // ===================== Workspace Settings =====================
  async getWorkspaceSettings(): Promise<WorkspaceSettings> {
    const response = await api.get<WorkspaceSettings>("/settings/workspace/");
    return response.data;
  },

  async updateWorkspaceSettings(
    settings: Partial<WorkspaceSettings>
  ): Promise<WorkspaceSettings> {
    const response = await api.patch<WorkspaceSettings>(
      "/settings/workspace/",
      settings
    );
    return response.data;
  },

  // ===================== Subscriptions & Plans =====================
  async getSubscription(): Promise<UserSubscription> {
    const response = await api.get("/billing/subscription/");
    return normalizeSubscription(response.data);
  },

  async getPlans(): Promise<Plan[]> {
    const response = await api.get("/billing/plans/");
    return response.data.map(normalizePlan);
  },

  async upgradePlan(
    planId: string,
    billingCycle: "monthly" | "yearly"
  ): Promise<UserSubscription> {
    const response = await api.post("/billing/subscribe/", { planId, billingCycle });
    return normalizeSubscription(response.data);
  },

  async cancelSubscription(): Promise<UserSubscription> {
    const response = await api.post("/billing/subscription/cancel/");
    return normalizeSubscription(response.data);
  },

  async renewSubscription(): Promise<UserSubscription> {
    const response = await api.post("/billing/subscription/renew/");
    return normalizeSubscription(response.data);
  },

  // ===================== Billing History =====================
  async getBillingHistory(): Promise<BillingRecord[]> {
    const response = await api.get<
      { id: number; date: string; amount: string; currency: string; status: string; plan: string; description: string }[]
    >("/billing/history/");
    return response.data.map((r) => ({
      ...r,
      id: String(r.id),
      date: new Date(r.date),
      amount: Number(r.amount),
    })) as unknown as BillingRecord[];
  },

  // ===================== System Settings =====================
  async getSystemSettings(): Promise<SystemSettings> {
    const response = await api.get("/settings/system/");
    return normalizeSystemSettings(response.data);
  },

  // ===================== Reset =====================
  async resetSettings(): Promise<{ preferences: UserPreferences; workspaceSettings: WorkspaceSettings }> {
    const response = await api.post<{
      preferences: UserPreferences;
      workspaceSettings: WorkspaceSettings;
    }>("/settings/reset/");
    return response.data;
  },

  // ===================== Import =====================
  async importSettings(
    settingsJson: string
  ): Promise<{ preferences: UserPreferences; workspaceSettings: WorkspaceSettings }> {
    const response = await api.post<{
      preferences: UserPreferences;
      workspaceSettings: WorkspaceSettings;
    }>("/settings/import/", { data: settingsJson });
    return response.data;
  },
};
