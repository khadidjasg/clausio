// Domain types for subscription plans, billing and system settings.

export interface PlanFeature {
  label: string;
  included: boolean;
  tooltip?: string;
}

export interface Plan {
  id: string;
  name: string;
  price: number;
  currency: string;
  period: string;
  description: string;
  features: PlanFeature[];
  popular?: boolean;
  icon: string; // icon name for mapping
  limits: {
    projects: number | "unlimited";
    teamMembers: number | "unlimited";
    aiGenerations: number | "unlimited";
    storage: string;
    support: "email" | "priority" | "24/7";
  };
}

export type BillingCycle = "monthly" | "yearly";

export interface UserSubscription {
  planId: string;
  status: "active" | "inactive" | "cancelled" | "expired";
  startDate: Date;
  endDate: Date;
  billingCycle: BillingCycle;
  autoRenew: boolean;
  paymentMethod?: string;
}

export interface SystemSettings {
  maintenanceMode: boolean;
  version: string;
  lastUpdated: Date;
  features: {
    aiGeneration: boolean;
    documentEditor: boolean;
    teamCollaboration: boolean;
    analytics: boolean;
  };
}

export interface BillingRecord {
  id: string;
  date: Date;
  amount: number;
  currency: string;
  status: "paid" | "pending" | "failed" | "refunded";
  plan: string;
  description: string;
  invoiceUrl?: string;
}
