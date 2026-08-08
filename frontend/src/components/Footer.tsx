import React from "react";
import { Link } from "react-router-dom";

const logoImg = "/src/assets/logo.jpg";

// eslint-disable-next-line react-refresh/only-export-components
export const COLORS = {
  bg: "#F8FAFC",
  primary: "#4F84A9",
  secondary: "#9FB0BC",
  coral: "#F98782",
  sand: "#E2B291",
  beige: "#E7CFA2",
  text: "#1F2937",
  textMuted: "#6B7280",
  dark: "#2c4a5e",
};

export interface FooterProps {
  logo?: string;
  companyName?: string;
  year?: number;
  links?: Array<{ label: string; href: string }>;
}

/* ---------- Icons ---------- */
const IconMail = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <rect x="2" y="4" width="20" height="16" rx="2" strokeLinejoin="round" />
    <path d="M2 7l10 6 10-6" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export const CONTACT_EMAIL = "clausio.ai.01@gmail.com";

const Footer: React.FC<FooterProps> = ({
                                         logo = logoImg,
                                         companyName = "Clausio",
                                         year = new Date().getFullYear(),
                                         links = [
                                           { label: "Features", href: "#features" },
                                           { label: "How it Works", href: "#how-it-works" },
                                           { label: "About", href: "#about" },
                                         ],
                                       }) => {
  return (
    <footer
      className="border-t"
      style={{
        background: `linear-gradient(180deg, #FBFCFD 0%, #F1F5F8 100%)`,
        borderColor: "rgba(233,237,240,0.4)",
      }}
    >
      <style>{`
        .footer-logo {
          transition: transform 0.5s ease;
        }
        .footer-logo:hover {
          transform: rotate(-5deg) scale(1.05);
        }

        .footer-link {
          transition: all 0.2s ease;
          display: block;
          border-radius: 8px;
          padding: 6px 10px;
          margin: 0 -10px;
        }
        .footer-link:hover {
          color: ${COLORS.primary} !important;
          background: ${COLORS.primary}08;
        }

        .footer-divider {
          background: linear-gradient(90deg, transparent, ${COLORS.primary}20, transparent);
          height: 1px;
        }

        .contact-static {
          transition: all 0.3s ease;
          border: 1.5px solid #e2e8f0;
          background: rgba(255,255,255,0.8);
          backdrop-filter: blur(4px);
          padding: 12px 14px;
          border-radius: 12px;
          font-size: 14px;
          width: 100%;
        }
        .contact-static:hover {
          border-color: ${COLORS.primary};
          background: white;
          transform: translateY(-2px);
          box-shadow: 0 8px 24px rgba(79,132,169,0.12);
        }

        .footer-bottom-link {
          transition: color 0.2s ease;
        }
        .footer-bottom-link:hover {
          color: ${COLORS.primary} !important;
        }
      `}</style>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 pt-12 sm:pt-16 pb-4">
        {/* Main Footer Grid */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 md:gap-8">
          {/* Company Info */}
          <div className="md:col-span-5">
            <div className="flex items-center gap-3 mb-4">
              <img
                src={logo}
                alt={`${companyName} logo`}
                className="w-10 h-10 sm:w-12 sm:h-12 rounded-full object-cover footer-logo shadow-sm"
                style={{ boxShadow: `0 4px 12px ${COLORS.primary}20` }}
              />
              <div>
                <span className="text-lg sm:text-xl font-semibold" style={{ color: COLORS.dark }}>
                  {companyName}
                </span>
              </div>
            </div>
            <p className="text-[14px] sm:text-[14.5px] max-w-sm leading-relaxed" style={{ color: COLORS.textMuted }}>
              AI-powered project documentation for freelancers, agencies and product teams.
              Transform conversations into professional specifications instantly.
            </p>
          </div>

          {/* Quick Links */}
          <div className="md:col-span-4">
            <h4 className="font-semibold text-sm uppercase tracking-wider mb-3 sm:mb-4" style={{ color: COLORS.text }}>
              Quick Links
            </h4>
            <div className="flex flex-col gap-1">
              {links.map((link) => (
                <a
                  key={link.label}
                  href={link.href}
                  className="footer-link text-[14px]"
                  style={{ color: COLORS.textMuted }}
                >
                  {link.label}
                </a>
              ))}
            </div>
          </div>

          {/* Contact */}
          <div className="md:col-span-3">
            <h4 className="font-semibold text-sm uppercase tracking-wider mb-3 sm:mb-4" style={{ color: COLORS.text }}>
              Contact Us
            </h4>
            <a
              href={`mailto:${CONTACT_EMAIL}`}
              className="contact-static flex items-center gap-3"
              style={{ color: COLORS.text }}
            >
              <span
                className="w-9 h-9 rounded-full flex items-center justify-center shrink-0"
                style={{ background: `${COLORS.primary}14`, color: COLORS.primary }}
              >
                <IconMail />
              </span>
              <span className="min-w-0">
                <span className="block text-[12px]" style={{ color: COLORS.textMuted }}>
                  Any question? Email us
                </span>
                <span className="block text-[13.5px] font-medium truncate">
                  {CONTACT_EMAIL}
                </span>
              </span>
            </a>
          </div>
        </div>

        {/* Divider */}
        <div className="footer-divider my-6 sm:my-8" />

        {/* Bottom Bar */}
        <div className="flex flex-col sm:flex-row justify-between items-center gap-3 sm:gap-4 text-xs sm:text-sm">
          <span style={{ color: "#8a949b" }}>
            © {year} {companyName}. All rights reserved.
          </span>
          <span className="flex items-center gap-3 sm:gap-4 text-xs" style={{ color: "#8a949b" }}>
            <Link to="/privacy" className="footer-bottom-link">Privacy Policy</Link>
            <span>·</span>
            <Link to="/terms" className="footer-bottom-link">Terms of Service</Link>
          </span>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
