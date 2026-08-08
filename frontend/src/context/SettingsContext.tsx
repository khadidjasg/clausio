/* eslint-disable react-refresh/only-export-components */

/**
 * Settings Context — manages preferences, workspace config, subscriptions
 * and billing history. All state is backed by real persisted Django models
 * (apps/settings/, apps/billing/) via settingsApi.
 */

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { UserPreferences, WorkspaceSettings } from "../types";
import { Plan, UserSubscription, BillingRecord, SystemSettings, BillingCycle } from "../types/settings";
import { useAuth } from "./AuthContext";
import {
  defaultPreferences,
  defaultWorkspaceSettings,
  defaultSubscription,
  defaultSystemSettings,
} from "../config/settingsDefaults";
import { settingsApi } from "../api/settings.api";

export type { BillingCycle };

// ===================== CONTEXT INTERFACE =====================
interface SettingsContextType {
  // State
  preferences: UserPreferences;
  workspaceSettings: WorkspaceSettings;
  subscription: UserSubscription;
  systemSettings: SystemSettings;
  plans: Plan[];
  billingHistory: BillingRecord[];
  isLoading: boolean;

  // Preferences actions
  updatePreferences: (prefs: Partial<UserPreferences>) => Promise<void>;
  resetPreferences: () => Promise<void>;

  // Workspace actions
  updateWorkspaceSettings: (settings: Partial<WorkspaceSettings>) => Promise<void>;
  resetWorkspaceSettings: () => Promise<void>;

  // Subscription actions
  upgradePlan: (planId: string, billingCycle: BillingCycle) => Promise<void>;
  cancelSubscription: () => Promise<void>;
  renewSubscription: () => Promise<void>;
  getCurrentPlan: () => Plan | undefined;
  getPlanById: (id: string) => Plan | undefined;

  // Utility actions
  resetAllSettings: () => Promise<void>;
  exportSettings: () => string;
  importSettings: (json: string) => Promise<boolean>;
}

// ===================== CONTEXT CREATION =====================
const SettingsContext = createContext<SettingsContextType | undefined>(undefined);

// ===================== SETTINGS PROVIDER =====================
export const SettingsProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [preferences, setPreferences] = useState<UserPreferences>(defaultPreferences);
  const [workspaceSettings, setWorkspaceSettings] = useState<WorkspaceSettings>(defaultWorkspaceSettings);
  const [subscription, setSubscription] = useState<UserSubscription>(defaultSubscription);
  const [system, setSystem] = useState<SystemSettings>(defaultSystemSettings);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [billingHistory, setBillingHistory] = useState<BillingRecord[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Waits for AuthContext to finish session validation before fetching.
  // Re-fetches when the user becomes authenticated so the correct plan
  // loads immediately after login (no stale "Starter" default).
  const { isAuthenticated, isLoading: isAuthLoading } = useAuth();

  // ----- Initial load -----
  useEffect(() => {
    if (isAuthLoading) return;

    if (!isAuthenticated) {
      // Reset to defaults on logout so the previous account's data never lingers.
      setPreferences(defaultPreferences);
      setWorkspaceSettings(defaultWorkspaceSettings);
      setSystem(defaultSystemSettings);
      setSubscription(defaultSubscription);
      setPlans([]);
      setBillingHistory([]);
      setIsLoading(false);
      return;
    }

    const initSettings = async () => {
      setIsLoading(true);
      try {
        const [fetchedPrefs, fetchedWorkspace, fetchedSystem, fetchedSub, fetchedPlans, fetchedHistory] =
          await Promise.all([
            settingsApi.getPreferences(),
            settingsApi.getWorkspaceSettings(),
            settingsApi.getSystemSettings(),
            settingsApi.getSubscription(),
            settingsApi.getPlans(),
            settingsApi.getBillingHistory(),
          ]);
        setPreferences(fetchedPrefs);
        setWorkspaceSettings(fetchedWorkspace);
        setSystem(fetchedSystem);
        setSubscription(fetchedSub);
        setPlans(fetchedPlans);
        setBillingHistory(fetchedHistory);
      } catch (error) {
        console.error("Error while loading settings from the API:", error);
      }

      setIsLoading(false);
    };

    void initSettings();
  }, [isAuthenticated, isAuthLoading]);

  // ===================== PREFERENCES ACTIONS =====================

  const updatePreferences: SettingsContextType["updatePreferences"] = async (prefs) => {
    const updated = await settingsApi.updatePreferences(prefs);
    setPreferences(updated);
  };

  const resetPreferences: SettingsContextType["resetPreferences"] = async () => {
    const { preferences: reset } = await settingsApi.resetSettings();
    setPreferences(reset);
  };

  // ===================== WORKSPACE ACTIONS =====================

  const updateWorkspaceSettings: SettingsContextType["updateWorkspaceSettings"] = async (
    settings
  ) => {
    const updated = await settingsApi.updateWorkspaceSettings(settings);
    setWorkspaceSettings(updated);
  };

  const resetWorkspaceSettings: SettingsContextType["resetWorkspaceSettings"] = async () => {
    const { workspaceSettings: reset } = await settingsApi.resetSettings();
    setWorkspaceSettings(reset);
  };

  // ===================== SUBSCRIPTION ACTIONS =====================

  const getPlanById = (id: string): Plan | undefined => {
    return plans.find((p) => p.id === id);
  };

  const getCurrentPlan = (): Plan | undefined => {
    return getPlanById(subscription.planId);
  };

  const upgradePlan: SettingsContextType["upgradePlan"] = async (planId, billingCycle) => {
    const updated = await settingsApi.upgradePlan(planId, billingCycle);
    setSubscription(updated);
    // Refresh billing history so the new charge appears immediately.
    settingsApi.getBillingHistory().then(setBillingHistory).catch(() => undefined);
  };

  const cancelSubscription: SettingsContextType["cancelSubscription"] = async () => {
    const updated = await settingsApi.cancelSubscription();
    setSubscription(updated);
  };

  const renewSubscription: SettingsContextType["renewSubscription"] = async () => {
    const updated = await settingsApi.renewSubscription();
    setSubscription(updated);
    settingsApi.getBillingHistory().then(setBillingHistory).catch(() => undefined);
  };

  // ===================== UTILITY ACTIONS =====================

  const resetAllSettings: SettingsContextType["resetAllSettings"] = async () => {
    // Subscription is left untouched — it's live billing state, not a
    // preference, so it can only change via upgrade/cancel/renew.
    const { preferences: pref, workspaceSettings: ws } = await settingsApi.resetSettings();
    setPreferences(pref);
    setWorkspaceSettings(ws);
  };

  const exportSettings = (): string => {
    const data = {
      preferences,
      workspaceSettings,
      subscription,
      system,
      exportedAt: new Date().toISOString(),
      version: "1.0",
    };
    return JSON.stringify(data, null, 2);
  };

  const importSettings: SettingsContextType["importSettings"] = async (json) => {
    try {
      // Subscription is intentionally excluded — it must stay consistent
      // with billing and can only change via upgrade/cancel/renew.
      const { preferences: pref, workspaceSettings: ws } = await settingsApi.importSettings(json);
      setPreferences(pref);
      setWorkspaceSettings(ws);
      return true;
    } catch {
      return false;
    }
  };

  return (
    <SettingsContext.Provider
      value={{
        preferences,
        workspaceSettings,
        subscription,
        systemSettings: system,
        plans,
        billingHistory,
        isLoading,
        updatePreferences,
        resetPreferences,
        updateWorkspaceSettings,
        resetWorkspaceSettings,
        upgradePlan,
        cancelSubscription,
        renewSubscription,
        getCurrentPlan,
        getPlanById,
        resetAllSettings,
        exportSettings,
        importSettings,
      }}
    >
      {children}
    </SettingsContext.Provider>
  );
};

// ===================== CUSTOM HOOK =====================
export const useSettings = (): SettingsContextType => {
  const ctx = useContext(SettingsContext);
  if (!ctx) {
    throw new Error("useSettings must be used within a <SettingsProvider>");
  }
  return ctx;
};
