import React from "react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import Footer, { CONTACT_EMAIL } from "../components/Footer";

const COLORS = {
  primary: "#4F84A9",
  text: "#1F2937",
  textMuted: "#6B7280",
  dark: "#2c4a5e",
  bg: "#F8FAFC",
};

const LAST_UPDATED = "August 5, 2026";

const SECTIONS: { title: string; body: React.ReactNode }[] = [
  {
    title: "1. What This Policy Covers",
    body: (
      <p>
        This Privacy Policy explains what data Clausio collects when you use the platform, how we
        use it, and the choices you have. It applies to the website, dashboard and any related
        apps.
      </p>
    ),
  },
  {
    title: "2. Information We Collect",
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>Account information: name, email address, company, and password (stored securely).</li>
        <li>Workspace content: clients, projects, conversations you import, and the specifications or documents you generate.</li>
        <li>Usage data: pages visited and actions taken in the app, used to keep the product reliable.</li>
        <li>Billing information, handled by our payment provider — Clausio does not store full card numbers.</li>
      </ul>
    ),
  },
  {
    title: "3. How We Use Your Information",
    body: (
      <ul className="list-disc pl-5 space-y-1.5">
        <li>To provide and improve the core features: generating specifications, managing clients and projects, exporting documents.</li>
        <li>To communicate with you about your account, such as email verification or password resets.</li>
        <li>To keep the platform secure and prevent abuse.</li>
      </ul>
    ),
  },
  {
    title: "4. AI Processing",
    body: (
      <p>
        When you ask Clausio to generate or improve a specification, the relevant conversation or
        text is sent to our AI processing service in order to produce the result. We don't use your
        private workspace content to train models for other customers.
      </p>
    ),
  },
  {
    title: "5. Sharing of Information",
    body: (
      <p>
        We don't sell your personal data. We only share information with service providers that
        help us run Clausio (such as hosting, email delivery, and AI processing), and only to the
        extent needed to provide the service, or when required by law.
      </p>
    ),
  },
  {
    title: "6. Data Retention",
    body: (
      <p>
        We keep your account and workspace data for as long as your account is active. If you
        delete your account, we remove or anonymize your personal data within a reasonable period,
        except where we need to keep it for legal or security reasons.
      </p>
    ),
  },
  {
    title: "7. Your Choices",
    body: (
      <p>
        You can review and update your account information from your Profile and Settings pages at
        any time, and you can request deletion of your account by contacting us.
      </p>
    ),
  },
  {
    title: "8. Security",
    body: (
      <p>
        We use industry-standard measures — such as encrypted connections and access controls — to
        protect your data. No method of transmission or storage is 100% secure, but we work to keep
        your information safe.
      </p>
    ),
  },
  {
    title: "9. Changes to This Policy",
    body: (
      <p>
        We may update this Privacy Policy from time to time. If we make material changes, we'll
        update the date below and, where appropriate, let you know in the app.
      </p>
    ),
  },
  {
    title: "10. Contact",
    body: (
      <p>
        Questions about this Privacy Policy or your data? Reach us at{" "}
        <a href={`mailto:${CONTACT_EMAIL}`} className="font-medium underline" style={{ color: COLORS.primary }}>
          {CONTACT_EMAIL}
        </a>
        .
      </p>
    ),
  },
];

const Privacy: React.FC = () => {
  return (
    <div className="min-h-screen font-sans" style={{ backgroundColor: COLORS.bg, color: COLORS.text }}>
      <Navbar transparent={false} />

      <main className="max-w-3xl mx-auto px-6 lg:px-10 py-16">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-medium mb-6"
          style={{ color: COLORS.primary }}
          aria-label="Back to home"
        >
          ←
        </Link>

        <h1 className="text-3xl md:text-4xl font-bold" style={{ color: COLORS.dark }}>
          Privacy Policy
        </h1>
        <p className="text-sm mt-2" style={{ color: COLORS.textMuted }}>
          Last updated: {LAST_UPDATED}
        </p>

        <div className="mt-10 space-y-8">
          {SECTIONS.map((s) => (
            <section key={s.title}>
              <h2 className="text-lg font-semibold mb-2" style={{ color: COLORS.text }}>
                {s.title}
              </h2>
              <div className="text-[15px] leading-relaxed" style={{ color: COLORS.textMuted }}>
                {s.body}
              </div>
            </section>
          ))}
        </div>
      </main>

      <Footer />
    </div>
  );
};

export default Privacy;
