/* eslint-disable react-refresh/only-export-components */

/**
 * Editor Context — manages the active contract/draft state for DocumentEditor.
 *
 * Bridges AI generation (AIContractGenerator) and the editor:
 * 1. AI generates a document and calls setActiveContract().
 * 2. The editor reads the active contract from this context and saves
 *    changes in real time via updateActiveContract().
 *
 * Mock switcher: VITE_USE_MOCK_DATA toggles between localStorage (mock)
 * and the real backend (editorApi). The backend endpoint /api/editor/active
 * is live (apps/editor), so non-mock mode works for real.
 */

import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { editorApi } from "../api/editor.api";
import { useAuth } from "./AuthContext";

// ===================== TYPES =====================

export type SectionAlign = "left" | "center" | "right" | "justify";

export type SectionType =
  | "heading1"
  | "heading2"
  | "heading3"
  | "paragraph"
  | "list"
  | "checklist";

export interface DocumentSection {
  id: string;
  title: string;
  content: string;
  type: SectionType;
  align: SectionAlign;
}

export type AiOutputLanguage = "English" | "Français" | "Arabic";

export interface ActiveContract {
  contractId?: string;
  title: string;
  clientName?: string;
  projectName?: string;
  // Project this draft is tagged to (picked from the editor selector).
  // Still a single draft per user — this only labels which project it's for.
  projectId?: string;
  language: AiOutputLanguage;
  sections: DocumentSection[];
  source: "ai-generated" | "manual";
  createdAt: string;
  updatedAt?: string; // Server-side last-save timestamp (ActiveDraft.updated_at)
}

// ===================== CONFIGURATION & MOCK SWITCHER =====================
// Previously forced mock mode permanently via `|| true`. Fixed to respect
// the env variable so the real backend can be used when set to false.
const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === "true";

const ACTIVE_CONTRACT_STORAGE_KEY = "app_active_contract";

// ===================== INTERFACE CONTEXT =====================
interface EditorContextType {
  // State
  activeContract: ActiveContract | null;
  isLoading: boolean;
  isMockMode: boolean;

  // Active contract actions
  setActiveContract: (contract: ActiveContract) => Promise<void>;
  updateActiveContract: (
    updates: Partial<Omit<ActiveContract, "sections">> & {
      sections?: DocumentSection[];
    }
  ) => Promise<void>;
  updateActiveSections: (sections: DocumentSection[]) => Promise<void>;
  clearActiveContract: () => Promise<void>;

  // AI generation
  generateContractWithAi: (promptData: {
    prompt: string;
    language: string;
    clientName?: string;
    projectName?: string;
  }) => Promise<ActiveContract>;
}

// ===================== CREATE CONTEXT =====================
const EditorContext = createContext<EditorContextType | undefined>(undefined);

// ===================== STORAGE HELPERS (MOCK ONLY) =====================
function loadFromStorage<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    if (raw) return JSON.parse(raw) as T;
  } catch {
    // Corrupted storage — fall back.
  }
  return fallback;
}

function saveToStorage<T>(key: string, value: T | null): void {
  try {
    if (value) {
      localStorage.setItem(key, JSON.stringify(value));
    } else {
      localStorage.removeItem(key);
    }
  } catch {
    // Storage may be full or blocked.
  }
}

// ===================== EDITOR PROVIDER =====================
export const EditorProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [activeContract, setActiveContractState] = useState<ActiveContract | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  // EditorProvider mounts globally in <App>, including public routes (/signin,
  // /signup, /). Waits for AuthContext to finish session validation before
  // fetching, avoiding 401s on unauthenticated pages. Clears state on logout
  // so the previous account's draft never lingers.
  const { isAuthenticated, isLoading: isAuthLoading } = useAuth();

  // ----- Initial load -----
  useEffect(() => {
    if (isAuthLoading) return;

    if (!USE_MOCK_DATA && !isAuthenticated) {
      setActiveContractState(null);
      setIsLoading(false);
      return;
    }

    const initEditor = async () => {
      setIsLoading(true);
      if (USE_MOCK_DATA) {
        // Mock mode: load from localStorage
        const stored = loadFromStorage<ActiveContract | null>(
          ACTIVE_CONTRACT_STORAGE_KEY,
          null
        );
        setActiveContractState(stored);
      } else {
        // API mode: fetch from server
        try {
          const fetched = await editorApi.getActiveContract();
          setActiveContractState(fetched);
        } catch (error) {
          console.error("Failed to load active contract from API:", error);
        }
      }
      setIsLoading(false);
    };

    void initEditor();
  }, [isAuthenticated, isAuthLoading]);

  // Persist to localStorage (mock only).
  useEffect(() => {
    if (USE_MOCK_DATA && !isLoading) {
      saveToStorage(ACTIVE_CONTRACT_STORAGE_KEY, activeContract);
    }
  }, [activeContract, isLoading]);

  // ===================== ACTIVE CONTRACT ACTIONS =====================

  /** Sets a new active contract (e.g. after AI generation or opening a template). */
  const setActiveContract: EditorContextType["setActiveContract"] = async (contract) => {
    setActiveContractState(contract);

    if (!USE_MOCK_DATA) {
      await editorApi.saveActiveContract(contract);
    }
  };

  /** Partial update of the active contract being edited. */
  const updateActiveContract: EditorContextType["updateActiveContract"] = async (
    updates
  ) => {
    if (!activeContract) return;

    const updatedContract: ActiveContract = {
      ...activeContract,
      ...updates,
    };

    setActiveContractState(updatedContract);

    if (!USE_MOCK_DATA) {
      await editorApi.updateActiveContract(updates);
    }
  };

  /** Direct replacement of the contract's section list. */
  const updateActiveSections: EditorContextType["updateActiveSections"] = async (
    sections
  ) => {
    await updateActiveContract({ sections });
  };

  /** Resets / deletes the active draft. */
  const clearActiveContract: EditorContextType["clearActiveContract"] = async () => {
    setActiveContractState(null);

    if (USE_MOCK_DATA) {
      saveToStorage(ACTIVE_CONTRACT_STORAGE_KEY, null);
    } else {
      await editorApi.clearActiveContract();
    }
  };

  // ===================== AI GENERATION =====================

  /** Generates a contract via AI and immediately sets it as active. */
  const generateContractWithAi: EditorContextType["generateContractWithAi"] = async (
    promptData
  ) => {
    setIsLoading(true);
    let generated: ActiveContract;

    if (USE_MOCK_DATA) {
      // Local mock simulation
      generated = {
        title: promptData.projectName || "Nouveau Contrat Généré",
        clientName: promptData.clientName || "Client",
        projectName: promptData.projectName || "Projet IA",
        language: (promptData.language as AiOutputLanguage) || "Français",
        source: "ai-generated",
        createdAt: new Date().toISOString(),
        sections: [
          {
            id: `sec-${Date.now()}-1`,
            title: "1. Objet du Contrat",
            content: `Document généré automatiquement à partir de la demande : "${promptData.prompt}".`,
            type: "heading1",
            align: "left",
          },
          {
            id: `sec-${Date.now()}-2`,
            title: "2. Obligations des parties",
            content: "Les parties s'engagent à respecter les termes définis ci-après...",
            type: "paragraph",
            align: "left",
          },
        ],
      };
    } else {
      // Real API call
      generated = await editorApi.generateContractWithAi(promptData);
    }

    await setActiveContract(generated);
    setIsLoading(false);
    return generated;
  };

  return (
    <EditorContext.Provider
      value={{
        activeContract,
        isLoading,
        isMockMode: USE_MOCK_DATA,
        setActiveContract,
        updateActiveContract,
        updateActiveSections,
        clearActiveContract,
        generateContractWithAi,
      }}
    >
      {children}
    </EditorContext.Provider>
  );
};

// ===================== CUSTOM HOOK =====================
export const useEditor = (): EditorContextType => {
  const ctx = useContext(EditorContext);
  if (!ctx) {
    throw new Error("useEditor must be used within an <EditorProvider>");
  }
  return ctx;
};
