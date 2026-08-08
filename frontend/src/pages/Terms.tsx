// pages/Terms.tsx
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
    title: "1. Acceptance of Terms",
    body: (
      <p>
        By creating an account or using Clausio in any way, you agree to be bound by these Terms
        of Service. If you do not agree, please do not use the platform.
      </p>
    ),
  },
  {
    title: "2. What Clausio Does",
    body: (
      <p>
        Clausio helps freelancers, agencies and product teams turn client conversations into
        structured project specifications, contracts and exportable documents using AI-assisted
        tools. Generated content is a starting point and should be reviewed before being sent to a
        client or used for any legal or contractual purpose.
      </p>
    ),
  },
  {
    title: "3. Your Account",
    body: (
      <p>
        You're responsible for keeping your login credentials secure and for all activity that
        happens under your account. Let us know right away if you suspect unauthorized access.
      </p>
    ),
  },
  {
    title: "4. Your Content",
    body: (
      <p>
        You keep ownership of the client conversations, documents and data you upload or create in
        Clausio. You're responsible for having the right to upload that content, and you grant us
        the permission needed to process it in order to provide the service (for example,
        generating a specification from a WhatsApp export).
      </p>
    ),
  },
  {
    title: "5. Acceptable Use",
    body: (
      <p>
        Please don't use Clausio to store or generate unlawful content, to try to access other
        users' data, to reverse-engineer or disrupt the platform, or to resell the service without
        our written agreement.
      </p>
    ),
  },
  {
    title: "6. Subscriptions & Billing",
    body: (
      <p>
        Some features require a paid plan. Prices, limits and billing cycles are shown on the
        Upgrade page before you subscribe. You can change or cancel your plan at any time from your
        account settings.
      </p>
    ),
  },
  {
    title: "7. Service Availability",
    body: (
      <p>
        We aim to keep Clausio reliable, but we don't guarantee uninterrupted availability. Features
        that rely on third-party AI providers may occasionally be slower or temporarily unavailable.
      </p>
    ),
  },
  {
    title: "8. Termination",
    body: (
      <p>
        You may stop using Clausio and close your account at any time. We may suspend or terminate
        accounts that violate these Terms or put the platform or other users at risk.
      </p>
    ),
  },
  {
    title: "9. Changes to These Terms",
    body: (
      <p>
        We may update these Terms from time to time. If we make material changes, we'll update the
        date below and, where appropriate, let you know in the app.
      </p>
    ),
  },
  {
    title: "10. Contact",
    body: (
      <p>
        Questions about these Terms? Reach us at{" "}
        <a href={`mailto:${CONTACT_EMAIL}`} className="font-medium underline" style={{ color: COLORS.primary }}>
          {CONTACT_EMAIL}
        </a>
        .
      </p>
    ),
  },
];

const Terms: React.FC = () => {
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
          Terms of Service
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

export default Terms;
