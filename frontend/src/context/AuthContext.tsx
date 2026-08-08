/* eslint-disable react-refresh/only-export-components */
import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { AxiosError } from "axios";
import { AuthUser, UserPreferences, SignUpData } from "../types";
import { authApi } from "../api/auth.api";

const ACCESS_TOKEN_KEY = "auth_token";
const REFRESH_TOKEN_KEY = "auth_refresh_token";

const DEFAULT_PREFERENCES: UserPreferences = {
  autoGenerateSpec: false,
  autoSave: true,
  defaultExportFormat: "PDF",
  aiOutputLanguage: "English",
  theme: "light",
  notifications: true,
};

// Backend returns id as a number (Django pk); normalize to string here
// so the rest of the app doesn't have to handle the mismatch.
function normalizeUser(raw: AuthUser): AuthUser {
  return {
    ...raw,
    id: String(raw.id),
    preferences: raw.preferences ?? loadLocalPreferences(),
  };
}

// Preferences have no backend model yet — kept in localStorage,
// scoped per browser rather than per account.
function loadLocalPreferences(): UserPreferences {
  try {
    const raw = localStorage.getItem("app_preferences");
    if (raw) return { ...DEFAULT_PREFERENCES, ...JSON.parse(raw) };
  } catch {
    // ignore
  }
  return DEFAULT_PREFERENCES;
}

function saveLocalPreferences(prefs: UserPreferences) {
  localStorage.setItem("app_preferences", JSON.stringify(prefs));
}

// Extracts a clean error message from an API error without using `any`.
function getErrorMessage(err: unknown, fallbackMessage: string): string {
  if (err instanceof AxiosError && err.response?.data) {
    const data = err.response.data as Record<string, unknown>;
    if (typeof data.detail === "string") return data.detail;
    if (typeof data.message === "string") return data.message;
    // DRF sometimes returns {field: ["message"]} — take the first one.
    const firstKey = Object.keys(data)[0];
    if (firstKey && Array.isArray(data[firstKey])) {
      return String((data[firstKey] as unknown[])[0]);
    }
    if (firstKey && typeof data[firstKey] === "string") {
      return String(data[firstKey]);
    }
  }
  if (err instanceof Error) {
    return err.message;
  }
  return fallbackMessage;
}

// ===================== Interfaces =====================
interface AuthResult {
  success: boolean;
  error?: string;
  /** True if the account was just created and is awaiting an email verification code. */
  needsVerification?: boolean;
}

interface AuthContextType {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;

  login: (email: string, password: string, rememberMe?: boolean) => Promise<AuthResult>;
  signup: (data: SignUpData) => Promise<AuthResult>;
  verifyEmail: (email: string, code: string) => Promise<AuthResult>;
  resendVerification: (email: string) => Promise<AuthResult>;
  forgotPassword: (email: string) => Promise<AuthResult>;
  resetPassword: (payload: {
    email: string;
    code: string;
    newPassword: string;
    confirmNewPassword: string;
  }) => Promise<AuthResult>;
  /** Changes the password of an already logged-in user. Unlike resetPassword,
   * it requires the current password rather than an email code. */
  changePassword: (payload: {
    currentPassword: string;
    newPassword: string;
    confirmNewPassword: string;
  }) => Promise<AuthResult>;
  loginWithGoogle: (idToken: string) => Promise<AuthResult>;
  loginWithGithub: (code: string) => Promise<AuthResult>;
  logout: () => Promise<void>;
  /** Permanently deletes the current account and everything owned by it,
   * then clears the local session (same effect as logout()). Irreversible.
   * `password` is required for local accounts, ignored for OAuth ones. */
  deleteAccount: (password?: string) => Promise<AuthResult>;
  updateProfile: (
    updates: Partial<Pick<AuthUser, "fullName" | "company" | "role" | "avatar">>,
    avatarFile?: File | null
  ) => Promise<void>;
  updatePreferences: (prefs: Partial<UserPreferences>) => Promise<void>;
  /** Starts an email change: a code is sent to `newEmail`, which only
   * becomes the account's email once confirmEmailChange() is called. */
  requestEmailChange: (newEmail: string) => Promise<AuthResult>;
  /** Confirms the email change with the received code. */
  confirmEmailChange: (code: string) => Promise<AuthResult>;
}

// ===================== Create Context =====================
const AuthContext = createContext<AuthContextType | undefined>(undefined);

// ===================== AuthProvider Component =====================
export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const isAuthenticated = !!user;

  // ----- Restore Session On Initial Load -----
  useEffect(() => {
    const initAuth = async () => {
      const token = localStorage.getItem(ACCESS_TOKEN_KEY);
      if (token) {
        try {
          const userData = await authApi.getCurrentUser();
          setUser(normalizeUser(userData));
        } catch {
          localStorage.removeItem(ACCESS_TOKEN_KEY);
          localStorage.removeItem(REFRESH_TOKEN_KEY);
          setUser(null);
        }
      }
      setIsLoading(false);
    };

    void initAuth();
  }, []);

  // Shared helper: persists tokens then fetches the full user profile.
  const finalizeApiLogin = async (access: string, refresh: string) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
    const userData = await authApi.getCurrentUser();
    const normalized = normalizeUser(userData);
    setUser(normalized);
    return normalized;
  };

  // ----- Actions -----

  const login = async (
    email: string,
    password: string,
    rememberMe = false
  ): Promise<AuthResult> => {
    try {
      const { access, refresh } = await authApi.login({ email, password, rememberMe });
      await finalizeApiLogin(access, refresh);
      return { success: true };
    } catch (err: unknown) {
      // Backend returns 403 + code "email_not_verified" for unconfirmed accounts.
      if (err instanceof AxiosError && err.response?.status === 403) {
        const data = err.response.data as { code?: string };
        if (data?.code === "email_not_verified") {
          return {
            success: false,
            needsVerification: true,
            error: "Please confirm your email address before logging in.",
          };
        }
      }
      const errorMessage = getErrorMessage(err, "Invalid credentials.");
      return { success: false, error: errorMessage };
    }
  };

  const signup = async (data: SignUpData): Promise<AuthResult> => {
    try {
      await authApi.signup(data);
      // Backend does NOT auto-authenticate after signup. A verification email
      // is sent; the user must enter the code before logging in.
      return { success: true, needsVerification: true };
    } catch (err: unknown) {
      const errorMessage = getErrorMessage(err, "Signup failed.");
      return { success: false, error: errorMessage };
    }
  };

  const verifyEmail = async (email: string, code: string): Promise<AuthResult> => {
    try {
      await authApi.verifyEmail(email, code);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Invalid or expired code.") };
    }
  };

  const resendVerification = async (email: string): Promise<AuthResult> => {
    try {
      await authApi.resendVerification(email);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Could not resend the code.") };
    }
  };

  const forgotPassword = async (email: string): Promise<AuthResult> => {
    try {
      await authApi.forgotPassword(email);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Something went wrong.") };
    }
  };

  const resetPassword = async (payload: {
    email: string;
    code: string;
    newPassword: string;
    confirmNewPassword: string;
  }): Promise<AuthResult> => {
    try {
      await authApi.resetPassword(payload);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Could not reset password.") };
    }
  };

  const changePassword = async (payload: {
    currentPassword: string;
    newPassword: string;
    confirmNewPassword: string;
  }): Promise<AuthResult> => {
    if (payload.newPassword !== payload.confirmNewPassword) {
      return { success: false, error: "The two passwords do not match." };
    }

    try {
      await authApi.changePassword(payload);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Could not change password.") };
    }
  };

  const loginWithGoogle = async (idToken: string): Promise<AuthResult> => {
    try {
      const { access, refresh } = await authApi.loginWithGoogle(idToken);
      await finalizeApiLogin(access, refresh);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Google sign-in failed.") };
    }
  };

  const loginWithGithub = async (code: string): Promise<AuthResult> => {
    try {
      const { access, refresh } = await authApi.loginWithGithub(code);
      await finalizeApiLogin(access, refresh);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "GitHub sign-in failed.") };
    }
  };

  const logout = async () => {
    // No /auth/logout/ route on the backend (JWT is stateless):
    // tokens are simply cleared locally.
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    setUser(null);
  };

  const deleteAccount = async (password?: string): Promise<AuthResult> => {
    try {
      await authApi.deleteAccount(password);
      // Clear the local session immediately so ProtectedRoute redirects
      // to the login page without waiting for another render cycle.
      localStorage.removeItem(ACCESS_TOKEN_KEY);
      localStorage.removeItem(REFRESH_TOKEN_KEY);
      setUser(null);
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Could not delete the account.") };
    }
  };

  const updateProfile = async (
    updates: Partial<Pick<AuthUser, "fullName" | "company" | "role" | "avatar">>,
    avatarFile?: File | null
  ) => {
    try {
      // Avatar is a FileField on the backend — send as multipart/form-data.
      // Strip any base64 avatar string from JSON to avoid silent ignores.
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { avatar: _avatar, ...textUpdates } = updates;
      const updatedUser = await authApi.updateProfile(textUpdates, avatarFile);
      setUser(normalizeUser(updatedUser));
    } catch (err) {
      console.error("Failed to update profile", err);
    }
  };

  // ----- Email change (verification required before it takes effect) -----
  const requestEmailChange = async (newEmail: string): Promise<AuthResult> => {
    const trimmed = newEmail.trim();
    if (!trimmed) return { success: false, error: "Please enter an email address." };

    try {
      await authApi.requestEmailChange(trimmed);
      setUser((prev) => (prev ? { ...prev, pendingEmail: trimmed } : prev));
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Could not start the email change.") };
    }
  };

  const confirmEmailChange = async (code: string): Promise<AuthResult> => {
    try {
      const updatedUser = await authApi.confirmEmailChange(code.trim());
      setUser(normalizeUser(updatedUser));
      return { success: true };
    } catch (err: unknown) {
      return { success: false, error: getErrorMessage(err, "Invalid or expired code.") };
    }
  };

  // No "preferences" model on the backend yet — kept in localStorage,
  // scoped per browser rather than per account.
  const updatePreferences = async (prefs: Partial<UserPreferences>) => {
    setUser((prev) => {
      if (!prev) return prev;
      const updated = {
        ...prev,
        preferences: { ...(prev.preferences ?? DEFAULT_PREFERENCES), ...prefs },
      };
      saveLocalPreferences(updated.preferences as UserPreferences);
      return updated;
    });
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthenticated,
        login,
        signup,
        verifyEmail,
        resendVerification,
        forgotPassword,
        resetPassword,
        changePassword,
        loginWithGoogle,
        loginWithGithub,
        logout,
        deleteAccount,
        updateProfile,
        updatePreferences,
        requestEmailChange,
        confirmEmailChange,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

// ===================== Custom Hook =====================
export const useAuth = (): AuthContextType => {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an <AuthProvider>");
  }
  return ctx;
};
