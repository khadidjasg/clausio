import { api } from "./axios";
import { AuthUser, SignUpData } from "../types";

/**
 * Auth API — mirrors backend/apps/accounts routes exactly.
 * No /auth/logout/ or /auth/preferences/ endpoints exist server-side:
 * logout is client-side (token deletion), preferences stay in localStorage.
 */

export interface TokenPair {
  access: string;
  refresh: string;
}

export interface RegisterResponse {
  fullName: string;
  email: string;
  company?: string;
}

export interface SocialAuthResponse extends TokenPair {
  user: AuthUser;
  created: boolean;
}

export const authApi = {
  /** Classic email/password login. Does NOT return the user. */
  async login(credentials: {
    email: string;
    password: string;
    rememberMe?: boolean;
  }): Promise<TokenPair> {
    const response = await api.post<TokenPair>("/auth/login/", credentials);
    return response.data;
  },

  /** Registration. Does NOT auto-login: a verification email is sent. */
  async signup(data: SignUpData): Promise<RegisterResponse> {
    const response = await api.post<RegisterResponse>("/auth/register/", data);
    return response.data;
  },

  /** Confirms the account with the email code (valid for 5 minutes). */
  async verifyEmail(email: string, code: string): Promise<{ detail: string; email: string }> {
    const response = await api.post("/auth/verify-email/", { email, code });
    return response.data;
  },

  /** Resends a new code if the account exists and is not yet verified. */
  async resendVerification(email: string): Promise<{ detail: string }> {
    const response = await api.post("/auth/resend-verification/", { email });
    return response.data;
  },

  /** Requests a password reset code to be sent. */
  async forgotPassword(email: string): Promise<{ detail: string }> {
    const response = await api.post("/auth/forgot-password/", { email });
    return response.data;
  },

  /** Resets the password using the received email code. */
  async resetPassword(payload: {
    email: string;
    code: string;
    newPassword: string;
    confirmNewPassword: string;
  }): Promise<{ detail: string }> {
    const response = await api.post("/auth/reset-password/", payload);
    return response.data;
  },

  /** Changes the password for a logged-in user (unlike forgotPassword/resetPassword for logged-out users).
   * Returns 400 for Google/GitHub accounts (no local password). */
  async changePassword(payload: {
    currentPassword: string;
    newPassword: string;
    confirmNewPassword: string;
  }): Promise<{ detail: string }> {
    const response = await api.post("/auth/change-password/", payload);
    return response.data;
  },

  /** Login/registration via Google. id_token = credential returned by Google Identity Services. */
  async loginWithGoogle(idToken: string): Promise<SocialAuthResponse> {
    const response = await api.post<SocialAuthResponse>("/auth/google/", {
      id_token: idToken,
    });
    return response.data;
  },

  /**
   * Login/registration via GitHub. code = OAuth callback code from GitHub.
   * Dedicated 35s timeout: backend sequentially calls GitHub API up to 3 times
   * (code exchange → profile → emails), each with its own 10s server timeout.
   * Prevents premature client timeout that would burn the single-use code.
   */
  async loginWithGithub(code: string): Promise<SocialAuthResponse> {
    const response = await api.post<SocialAuthResponse>(
      "/auth/github/",
      { code },
      { timeout: 35000 }
    );
    return response.data;
  },

  /** Fetches the currently logged-in user's profile (via token). */
  async getCurrentUser(): Promise<AuthUser> {
    const response = await api.get<AuthUser>("/auth/me/");
    return response.data;
  },

  /** Updates the profile (name, company, etc). Email is NOT editable here — read-only on the backend; use requestEmailChange/confirmEmailChange instead.
   * If provided, avatarFile is sent as multipart/form-data (real file; backend User.avatar is a FileField) — NOT base64 JSON, which the backend silently ignores. */
  async updateProfile(
    updates: Partial<Pick<AuthUser, "fullName" | "company" | "role">>,
    avatarFile?: File | null
  ): Promise<AuthUser> {
    if (avatarFile !== undefined) {
      const formData = new FormData();
      Object.entries(updates).forEach(([key, value]) => {
        if (value !== undefined) formData.append(key, value);
      });
      if (avatarFile) {
        formData.append("avatar", avatarFile);
      } else {
        // avatarFile === null → user explicitly removed their photo.
        formData.append("avatar", "");
      }
      const response = await api.patch<AuthUser>("/auth/me/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return response.data;
    }

    const response = await api.patch<AuthUser>("/auth/me/", updates);
    return response.data;
  },

  /**
   * Initiates an email change: sends a code to the NEW address.
   * user.email is NOT updated until confirmEmailChange() is called with the correct code.
   */
  async requestEmailChange(newEmail: string): Promise<{ detail: string }> {
    const response = await api.post("/auth/change-email/", { newEmail });
    return response.data;
  },

  /** Confirms the email change with the received code (valid for 5 minutes) and returns the updated user. */
  async confirmEmailChange(code: string): Promise<AuthUser> {
    const response = await api.post<AuthUser>("/auth/confirm-email-change/", { code });
    return response.data;
  },

  /**
   * Permanently deletes the authenticated account and everything owned by
   * it (clients, projects, specifications, activity, billing history...).
   * Irreversible.
   *
   * `password` is required for local (email/password) accounts as a
   * confirmation step, matching changePassword() above. It is optional and
   * ignored for OAuth accounts (Google/GitHub), which have no local
   * password to check -- see DeleteAccountSerializer on the backend.
   */
  async deleteAccount(password?: string): Promise<void> {
    await api.delete("/auth/delete-account/", { data: { password } });
  },
};
