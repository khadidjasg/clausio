import { api } from "./axios";
import { ActiveContract, DocumentSection } from "../context/EditorContext";

/**
 * Editor API service — axios-only, no React state.
 * Handles active contract/draft editing, document sections, and AI generation.
 */

export const editorApi = {
  // ===================== Active Contract / Draft =====================

  /** Fetches the active contract or draft from the server. */
  async getActiveContract(): Promise<ActiveContract | null> {
    const response = await api.get<ActiveContract | null>("/editor/active/");
    return response.data;
  },

  /** Saves or updates the full active contract on the server. */
  async saveActiveContract(contract: ActiveContract): Promise<ActiveContract> {
    const response = await api.put<ActiveContract>("/editor/active/", contract);
    return response.data;
  },

  /** Applies a partial update to the active contract. */
  async updateActiveContract(
    updates: Partial<ActiveContract>
  ): Promise<ActiveContract> {
    const response = await api.patch<ActiveContract>("/editor/active/", updates);
    return response.data;
  },

  /** Resets / clears the active contract on the server. */
  async clearActiveContract(): Promise<void> {
    await api.delete("/editor/active/");
  },

  // ===================== Document Sections =====================

  /** Updates only the active contract's section list. */
  async updateSections(sections: DocumentSection[]): Promise<DocumentSection[]> {
    const response = await api.put<DocumentSection[]>(
      "/editor/active/sections/",
      { sections }
    );
    return response.data;
  },

  /** Adds a new section to the document. */
  async addSection(section: Omit<DocumentSection, "id">): Promise<DocumentSection> {
    const response = await api.post<DocumentSection>(
      "/editor/active/sections/",
      section
    );
    return response.data;
  },

  /** Deletes a specific section by ID. */
  async deleteSection(sectionId: string): Promise<void> {
    await api.delete(`/editor/active/sections/${sectionId}/`);
  },

  // ===================== AI Generation =====================

  /** Sends request parameters to the AI generator and returns the structured contract. */
  async generateContractWithAi(promptData: {
    prompt: string;
    language: string;
    clientName?: string;
    projectName?: string;
  }): Promise<ActiveContract> {
    const response = await api.post<ActiveContract>(
      "/editor/generate/",
      promptData
    );
    return response.data;
  },

  // ===================== Images (rich editor) =====================

  /** Uploads an image from the editor toolbar and returns its permanent URL
   * for direct insertion into the section HTML. */
  async uploadImage(file: File): Promise<{ url: string }> {
    const formData = new FormData();
    formData.append("image", file);
    const response = await api.post<{ url: string }>(
      "/editor/active/upload-image/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    return response.data;
  },
};
