// Baseline configuration used while the real settings are being fetched,
// and as a safe fallback for a logged-out state. Not demo/mock content --
// these are the application's actual default values.

import { UserPreferences, WorkspaceSettings } from "../types";
import { UserSubscription, SystemSettings } from "../types/settings";

export const defaultPreferences: UserPreferences = {
  autoGenerateSpec: true,
  autoSave: true,
  defaultExportFormat: "PDF",
  aiOutputLanguage: "English",
  theme: "light",
  notifications: true,
};

export const defaultWorkspaceSettings: WorkspaceSettings = {
  autoGenerateSpec: true,
  autoSave: true,
  defaultExportFormat: "PDF",
  aiOutputLanguage: "English",
  defaultTemplate: "Standard",
  branding: {
    companyName: "Clausio",
    logo: "",
    primaryColor: "#4F84A9",
    secondaryColor: "#2C4A6B",
  },
  security: {
    sessionTimeout: 30,
    require2FA: false,
  },
  integrations: {
    slack: false,
    googleDrive: false,
    dropbox: false,
  },
};

export const defaultSubscription: UserSubscription = {
  planId: "",
  status: "inactive",
  startDate: new Date(0),
  endDate: new Date(0),
  billingCycle: "monthly",
  autoRenew: false,
};

export const defaultSystemSettings: SystemSettings = {
  maintenanceMode: false,
  version: "",
  lastUpdated: new Date(0),
  features: {
    aiGeneration: true,
    documentEditor: true,
    teamCollaboration: true,
    analytics: true,
  },
};
