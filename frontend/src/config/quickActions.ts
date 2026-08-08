// Static list of dashboard shortcut buttons. Not mock/demo data -- these
// are real, permanent navigation entries, independent of any backend data.
import { QuickAction } from "../types";

export const quickActionsList: QuickAction[] = [
  {
    id: "qa-new-project",
    title: "New Project",
    description: "Start a new project from scratch",
    icon: "folder",
    route: "/projects/new",
  },
  {
    id: "qa-upload-file",
    title: "Upload File",
    description: "Upload a conversation or document",
    icon: "uploadCloud",
    route: "/ai-contract-generator",
  },
  {
    id: "qa-ai-assistant",
    title: "Ask AI Assistant",
    description: "Generate a spec with AI",
    icon: "sparkles",
    route: "/ai-contract-generator",
  },
  {
    id: "qa-add-client",
    title: "Add Client",
    description: "Create a new client profile",
    icon: "users",
    route: "/clients/new",
  },
];
