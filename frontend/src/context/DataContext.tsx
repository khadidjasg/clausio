/* eslint-disable react-refresh/only-export-components */

/**
 * Data Context — core state layer for projects, clients, contracts and activity.
 *
 * Projects, clients and activity are backed by the real Django backend.
 * Contracts stay on localStorage until the AI pipeline's Specification model
 * is wired to a compatible endpoint (see USE_MOCK_CONTRACTS).
 */

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useMemo,
  ReactNode,
} from "react";
import {
  Project,
  Client,
  Contract,
  DashboardStat,
  RecentProject,
  RecentActivity,
  QuickAction,
} from "../types";
import { initialContracts as seedContracts } from "../mock/history";
import { quickActionsList } from "../config/quickActions";
import { dataApi } from "../api/data.api";
import { useAuth } from "./AuthContext";

// Contracts have no compatible backend endpoint yet.
const USE_MOCK_CONTRACTS = true;

const CONTRACTS_STORAGE_KEY = "app_contracts";
// Mirrors the backend cap (apps/activity/services.py::MAX_ACTIVITIES_PER_USER).
const MAX_ACTIVITIES_STORED = 15;
const LAST_SEEN_ACTIVITY_KEY = "app_last_seen_activity_id";

// ===================== CONTEXT INTERFACE =====================
interface DataContextType {
  // State
  projects: Project[];
  clients: Client[];
  contracts: Contract[];
  recentActivity: RecentActivity[];
  isLoading: boolean;

  hasUnreadActivity: boolean;
  markActivityAsSeen: () => void;

  // Dashboard
  dashboardStats: DashboardStat[];
  recentProjects: RecentProject[];
  quickActions: QuickAction[];

  addActivity: (activity: Omit<RecentActivity, "id">) => Promise<RecentActivity>;
  refreshActivity: () => Promise<void>;

  // Project actions
  addProject: (
    project: Omit<Project, "id" | "createdAt" | "updatedAt">
  ) => Promise<Project>;
  updateProject: (id: string, updates: Partial<Project>) => Promise<void>;
  deleteProject: (id: string) => Promise<void>;
  deleteAllProjects: () => Promise<number>;
  getProjectById: (id: string) => Project | undefined;
  getProjectsByClient: (clientId: string) => Project[];

  // Client actions
  addClient: (client: Omit<Client, "id">) => Promise<Client>;
  updateClient: (id: string, updates: Partial<Client>) => Promise<void>;
  deleteClient: (id: string) => Promise<void>;
  deleteAllClients: () => Promise<number>;
  getClientById: (id: string) => Client | undefined;

  // Contract actions
  addContract: (
    contract: Omit<Contract, "id" | "createdAt" | "lastModified">
  ) => Promise<Contract>;
  updateContract: (id: string, updates: Partial<Contract>) => Promise<void>;
  deleteContract: (id: string) => Promise<void>;
  toggleContractFavorite: (id: string) => Promise<void>;
  duplicateContract: (id: string) => Promise<Contract | undefined>;
  getContractById: (id: string) => Contract | undefined;
  getContractsByProject: (projectId: string) => Contract[];
}

// ===================== CONTEXT CREATION =====================
const DataContext = createContext<DataContextType | undefined>(undefined);

// ===================== STORAGE HELPERS (CONTRACTS ONLY) =====================
function loadFromStorage<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    if (raw) return JSON.parse(raw) as T;
  } catch {
    // Corrupted local content — fall back to seed data.
  }
  return fallback;
}

function saveToStorage<T>(key: string, value: T): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // LocalStorage may be full or blocked.
  }
}

function daysAgo(n: number): Date {
  return new Date(Date.now() - n * 24 * 60 * 60 * 1000);
}

// ===================== DATAPROVIDER COMPONENT =====================
export const DataProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [projects, setProjects] = useState<Project[]>([]);
  const [clients, setClients] = useState<Client[]>([]);
  const [contracts, setContracts] = useState<Contract[]>([]);
  const [recentActivity, setRecentActivity] = useState<RecentActivity[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [lastSeenActivityId, setLastSeenActivityId] = useState<string | null>(() =>
    localStorage.getItem(LAST_SEEN_ACTIVITY_KEY)
  );

  const hasUnreadActivity =
    recentActivity.length > 0 && String(recentActivity[0]?.id) !== String(lastSeenActivityId);

  const markActivityAsSeen = () => {
    const newestId = recentActivity[0]?.id ?? null;
    if (newestId) {
      localStorage.setItem(LAST_SEEN_ACTIVITY_KEY, String(newestId));
    }
    setLastSeenActivityId(newestId ? String(newestId) : null);
  };

  // Mounted at the <App> level alongside AuthProvider. Fetching must wait
  // for auth to settle so it doesn't fire prematurely or leak previous
  // account data after logout.
  const { isAuthenticated, isLoading: isAuthLoading } = useAuth();

  useEffect(() => {
    if (isAuthLoading) return;

    if (!isAuthenticated) {
      // Clear real data on logout so nothing from the previous account lingers.
      setProjects([]);
      setClients([]);
      setRecentActivity([]);
      setIsLoading(false);
      return;
    }

    const initData = async () => {
      setIsLoading(true);

      const storedContracts = loadFromStorage<Contract[]>(CONTRACTS_STORAGE_KEY, seedContracts);
      setContracts(
        storedContracts.map((c) => ({
          ...c,
          createdAt: new Date(c.createdAt),
          lastModified: new Date(c.lastModified),
        }))
      );

      try {
        const [fetchedProjects, fetchedClients, fetchedActivity] = await Promise.all([
          dataApi.getProjects(),
          dataApi.getClients(),
          dataApi.getActivities(),
        ]);
        setProjects(fetchedProjects);
        setClients(fetchedClients);
        setRecentActivity(fetchedActivity);
      } catch (error) {
        console.error("Error while loading data from the API:", error);
      }

      setIsLoading(false);
    };

    void initData();
  }, [isAuthenticated, isAuthLoading]);

  // Persist contracts to localStorage.
  useEffect(() => {
    if (USE_MOCK_CONTRACTS && !isLoading) {
      saveToStorage(CONTRACTS_STORAGE_KEY, contracts);
    }
  }, [contracts, isLoading]);

  // ===================== DASHBOARD ACTIONS =====================

  /** Appends a local activity entry. Used by contract actions only — real
   * CRUD actions are logged server-side and re-fetched via refreshActivity. */
  const addActivity: DataContextType["addActivity"] = async (activity) => {
    const newActivity: RecentActivity = {
      ...activity,
      id: `activity-${Date.now()}`,
    };
    setRecentActivity((prev) => [newActivity, ...prev].slice(0, MAX_ACTIVITIES_STORED));
    return newActivity;
  };

  /** Re-fetches the activity feed from the backend. Call this after any
   * server-side action that logs an entry outside of DataContext. */
  const refreshActivity: DataContextType["refreshActivity"] = async () => {
    try {
      const fetched = await dataApi.getActivities();
      setRecentActivity(fetched);
    } catch {
      // Best-effort refresh.
    }
  };

  // ===================== DASHBOARD — COMPUTED VALUES =====================

  const dashboardStats: DashboardStat[] = useMemo(() => {
    const totalProjects = projects.length;
    const completedCount = projects.filter((p) => p.status === "Completed").length;
    const draftCount = projects.filter((p) => p.status === "Draft").length;
    const totalClients = clients.length;

    const projectsThisWeek = projects.filter(
      (p) => new Date(p.createdAt) >= daysAgo(7)
    ).length;
    const clientsThisWeek = clients.filter(
      (c) => c.createdAt && new Date(c.createdAt) >= daysAgo(7)
    ).length;
    const completionRate =
      totalProjects > 0 ? Math.round((completedCount / totalProjects) * 100) : 0;

    // NOTE: "Active Projects" was removed — status is only ever "Draft" today
    // and the card was always stuck at 0. "AI Generations" was also removed:
    // it counted localStorage mock contracts, misrepresenting them as live data.
    // Re-add once /api/specs/ is wired to real per-project generation counts.
    return [
      {
        id: "stat-total-projects",
        label: "Total Projects",
        value: totalProjects,
        trend: `+${projectsThisWeek} this week`,
      },
      {
        id: "stat-completed-projects",
        label: "Completed Projects",
        value: completedCount,
        trend: `${completionRate}% success rate`,
      },
      {
        id: "stat-draft-projects",
        label: "Draft Projects",
        value: draftCount,
        trend: "In draft",
        isLive: true,
      },
      {
        id: "stat-total-clients",
        label: "Total Clients",
        value: totalClients,
        trend: `+${clientsThisWeek} this week`,
      },
    ];
  }, [projects, clients]);

  const recentProjects: RecentProject[] = useMemo(() => {
    return [...projects]
      .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime())
      .slice(0, 4)
      .map((p) => ({
        id: p.id,
        name: p.name,
        clientName: p.clientName,
        status: p.status,
        progress: p.progress,
        source: p.source,
        createdAt: p.createdAt,
        updatedAt: p.updatedAt,
      }));
  }, [projects]);

  const quickActions: QuickAction[] = quickActionsList;

  // ===================== PROJECT ACTIONS =====================

  const addProject: DataContextType["addProject"] = async (project) => {
    const created = await dataApi.createProject(project);
    setProjects((prev) => [created, ...prev]);
    // Keep the client's projectsCount in sync locally.
    setClients((prev) =>
      prev.map((c) => (c.id === created.clientId ? { ...c, projectsCount: c.projectsCount + 1 } : c))
    );
    // Refresh activity feed so the dashboard reflects the backend log immediately.
    dataApi.getActivities().then(setRecentActivity).catch(() => undefined);
    return created;
  };

  const updateProject: DataContextType["updateProject"] = async (id, updates) => {
    const updated = await dataApi.updateProject(id, updates);
    setProjects((prev) => prev.map((p) => (p.id === id ? updated : p)));
  };

  const deleteProject: DataContextType["deleteProject"] = async (id) => {
    await dataApi.deleteProject(id);
    const target = projects.find((p) => p.id === id);
    setProjects((prev) => prev.filter((p) => p.id !== id));
    if (target) {
      setClients((prev) =>
        prev.map((c) =>
          c.id === target.clientId ? { ...c, projectsCount: Math.max(0, c.projectsCount - 1) } : c
        )
      );
    }
  };

  const deleteAllProjects: DataContextType["deleteAllProjects"] = async () => {
    const { deleted } = await dataApi.deleteAllProjects();
    setProjects([]);
    setClients((prev) => prev.map((c) => ({ ...c, projectsCount: 0 })));
    return deleted;
  };

  const getProjectById: DataContextType["getProjectById"] = (id) =>
    projects.find((p) => p.id === id);

  const getProjectsByClient: DataContextType["getProjectsByClient"] = (clientId) =>
    projects.filter((p) => p.clientId === clientId || p.clientName === clientId);

  // ===================== CLIENT ACTIONS =====================

  const addClient: DataContextType["addClient"] = async (client) => {
    const created = await dataApi.createClient(client);
    setClients((prev) => [created, ...prev]);
    dataApi.getActivities().then(setRecentActivity).catch(() => undefined);
    return created;
  };

  const updateClient: DataContextType["updateClient"] = async (id, updates) => {
    const updated = await dataApi.updateClient(id, updates);
    setClients((prev) => prev.map((c) => (c.id === id ? updated : c)));
  };

  const deleteClient: DataContextType["deleteClient"] = async (id) => {
    await dataApi.deleteClient(id);
    setClients((prev) => prev.filter((c) => c.id !== id));
    // Cascade-delete the client's projects locally so none are orphaned.
    setProjects((prev) => prev.filter((p) => p.clientId !== id));
  };

  const deleteAllClients: DataContextType["deleteAllClients"] = async () => {
    const { deleted } = await dataApi.deleteAllClients();
    // Backend cascades to projects — clear both lists locally.
    setClients([]);
    setProjects([]);
    return deleted;
  };

  const getClientById: DataContextType["getClientById"] = (id) =>
    clients.find((c) => c.id === id);

  // ===================== CONTRACT ACTIONS =====================
  // Always localStorage (USE_MOCK_CONTRACTS) — no compatible backend yet.

  const addContract: DataContextType["addContract"] = async (contract) => {
    const now = new Date();
    const newContract: Contract = {
      ...contract,
      id: `contract-${Date.now()}`,
      createdAt: now,
      lastModified: now,
    };
    setContracts((prev) => [newContract, ...prev]);

    void addActivity({
      title: "Specification generated",
      description: `${newContract.projectName} · ${newContract.type}`,
      date: now.toISOString().slice(0, 10),
      time: "Just now",
      user: "You",
      source: "AI",
      projectId: newContract.projectId,
      clientId: newContract.clientId,
      contractId: newContract.id,
    });

    return newContract;
  };

  const updateContract: DataContextType["updateContract"] = async (id, updates) => {
    setContracts((prev) =>
      prev.map((c) => (c.id === id ? { ...c, ...updates, lastModified: new Date() } : c))
    );
  };

  const deleteContract: DataContextType["deleteContract"] = async (id) => {
    setContracts((prev) => prev.filter((c) => c.id !== id));
  };

  const toggleContractFavorite: DataContextType["toggleContractFavorite"] = async (
    id
  ) => {
    setContracts((prev) =>
      prev.map((c) => (c.id === id ? { ...c, isFavorite: !c.isFavorite } : c))
    );
  };

  const duplicateContract: DataContextType["duplicateContract"] = async (id) => {
    const target = contracts.find((c) => c.id === id);
    if (!target) return undefined;

    const now = new Date();
    const duplicated: Contract = {
      ...target,
      id: `contract-${Date.now()}`,
      projectName: `${target.projectName} (Copy)`,
      createdAt: now,
      lastModified: now,
      isFavorite: false,
    };

    setContracts((prev) => [duplicated, ...prev]);
    return duplicated;
  };

  const getContractById: DataContextType["getContractById"] = (id) =>
    contracts.find((c) => c.id === id);

  const getContractsByProject: DataContextType["getContractsByProject"] = (
    projectId
  ) => contracts.filter((c) => c.projectId === projectId);

  return (
    <DataContext.Provider
      value={{
        projects,
        clients,
        contracts,
        recentActivity,
        isLoading,
        hasUnreadActivity,
        markActivityAsSeen,
        dashboardStats,
        recentProjects,
        quickActions,
        addActivity,
        refreshActivity,
        addProject,
        updateProject,
        deleteProject,
        deleteAllProjects,
        getProjectById,
        getProjectsByClient,
        addClient,
        updateClient,
        deleteClient,
        deleteAllClients,
        getClientById,
        addContract,
        updateContract,
        deleteContract,
        toggleContractFavorite,
        duplicateContract,
        getContractById,
        getContractsByProject,
      }}
    >
      {children}
    </DataContext.Provider>
  );
};

// ===================== CUSTOM HOOK =====================
export const useData = (): DataContextType => {
  const ctx = useContext(DataContext);
  if (!ctx) {
    throw new Error("useData must be used within a <DataProvider>");
  }
  return ctx;
};
