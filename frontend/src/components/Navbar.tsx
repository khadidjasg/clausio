import React, { useState, useRef, useEffect } from "react";
import { Link } from "react-router-dom";
import Button from "./Button";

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

export interface NavLink {
  label: string;
  href: string;
  onClick?: (e: React.MouseEvent<HTMLAnchorElement>) => void;
}

export interface NavbarProps {
  logo?: string;
  navLinks?: NavLink[];
  showAuthButtons?: boolean;
  onSignIn?: () => void;
  onSignUp?: () => void;
  className?: string;
  transparent?: boolean;
}

const Navbar: React.FC<NavbarProps> = ({
                                         logo = "/logo.jpg",
                                         navLinks = [
                                           { label: "Features", href: "#features" },
                                           { label: "How it Works", href: "#how-it-works" },
                                           { label: "Pricing", href: "#pricing" },
                                         ],
                                         showAuthButtons = true,
                                         onSignIn,
                                         onSignUp,
                                         className = "",
                                         transparent = false,
                                       }) => {
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const mobileMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isMobileMenuOpen) return;
    const handleClickOutside = (event: MouseEvent) => {
      if (mobileMenuRef.current && !mobileMenuRef.current.contains(event.target as Node)) {
        setIsMobileMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [isMobileMenuOpen]);

  return (
    <header
      className={`sticky top-0 z-50 border-b ${
        transparent ? "bg-transparent" : "glass"
      } ${className}`}
      style={{
        borderColor: transparent ? "transparent" : "rgba(159,176,188,0.18)",
        background: transparent ? "transparent" : "rgba(255,255,255,0.72)",
        backdropFilter: transparent ? "none" : "blur(20px) saturate(180%)",
        WebkitBackdropFilter: transparent ? "none" : "blur(20px) saturate(180%)",
        boxShadow: transparent ? "none" : "0 4px 30px rgba(44,74,94,0.04)",
      }}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 h-16 sm:h-20 flex items-center justify-between relative">
        {/* Logo */}
        <Link to="/" className="flex items-center gap-2.5 sm:gap-3 group">
          <img
            src={logo}
            alt="Clausio logo"
            className="w-10 h-10 sm:w-11 sm:h-11 md:w-12 md:h-12 rounded-full object-cover transition-all duration-500 group-hover:scale-105 group-hover:shadow-lg"
            style={{
              boxShadow: `0 2px 12px ${COLORS.primary}18`,
            }}
          />
          <span
            className="font-serif text-lg sm:text-xl font-semibold hidden sm:block tracking-tight"
            style={{ color: COLORS.dark }}
          >
            Clausio
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-6 lg:gap-9">
          {navLinks.map((link) => (
            <a
              key={link.label}
              href={link.href}
              onClick={link.onClick}
              className="relative text-[13px] lg:text-[14px] font-medium tracking-wide transition-colors duration-300 py-1.5"
              style={{ color: COLORS.textMuted }}
              onMouseEnter={(e) => (e.currentTarget.style.color = COLORS.dark)}
              onMouseLeave={(e) => (e.currentTarget.style.color = COLORS.textMuted)}
            >
              {link.label}
              <span
                className="absolute bottom-0 left-1/2 -translate-x-1/2 h-[2px] w-0 rounded-full transition-all duration-300 ease-out group-hover:w-full"
                style={{ background: `linear-gradient(90deg, ${COLORS.primary}, ${COLORS.coral})` }}
              />
            </a>
          ))}
        </nav>

        {/* Desktop Auth Buttons */}
        {showAuthButtons && (
          <div className="hidden md:flex items-center gap-2 sm:gap-3">
            <Link to="/signin">
              <Button
                variant="outline"
                size="sm"
                className="border-[#d0d8de] hover:border-[#b0bcc4] hover:bg-[#f4f7f9] transition-all duration-300 shadow-sm hover:shadow-md"
                onClick={onSignIn}
              >
                Sign In
              </Button>
            </Link>
            <Link to="/signup">
              <Button
                variant="primary"
                size="sm"
                className="shadow-md shadow-[#4F84A9]/20 hover:shadow-lg hover:shadow-[#4F84A9]/30 transition-all duration-300"
                onClick={onSignUp}
              >
                Sign Up
              </Button>
            </Link>
          </div>
        )}

        {/* Mobile Burger */}
        <button
          className="md:hidden flex flex-col items-center justify-center w-10 h-10 rounded-full hover:bg-black/5 transition-colors"
          onClick={() => setIsMobileMenuOpen((v) => !v)}
          aria-label="Toggle menu"
        >
          <span
            className={`block w-5 h-0.5 rounded-full transition-all duration-300 ${isMobileMenuOpen ? "rotate-45 translate-y-[5px]" : ""}`}
            style={{ background: COLORS.dark }}
          />
          <span
            className={`block w-5 h-0.5 rounded-full my-1 transition-all duration-300 ${isMobileMenuOpen ? "opacity-0" : ""}`}
            style={{ background: COLORS.dark }}
          />
          <span
            className={`block w-5 h-0.5 rounded-full transition-all duration-300 ${isMobileMenuOpen ? "-rotate-45 -translate-y-[5px]" : ""}`}
            style={{ background: COLORS.dark }}
          />
        </button>
      </div>

      {/* Mobile Menu Dropdown */}
      {isMobileMenuOpen && (
        <div
          ref={mobileMenuRef}
          className="md:hidden absolute top-full left-0 right-0 border-b shadow-lg"
          style={{
            background: "rgba(255,255,255,0.97)",
            backdropFilter: "blur(20px)",
            WebkitBackdropFilter: "blur(20px)",
            borderColor: "rgba(233,237,240,0.5)",
          }}
        >
          <nav className="flex flex-col px-4 py-3 gap-1">
            {navLinks.map((link) => (
              <a
                key={link.label}
                href={link.href}
                onClick={(e) => {
                  setIsMobileMenuOpen(false);
                  link.onClick?.(e);
                }}
                className="block px-3 py-2.5 rounded-xl text-[15px] font-medium transition-colors"
                style={{ color: COLORS.textMuted }}
                onMouseEnter={(e) => (e.currentTarget.style.color = COLORS.dark)}
                onMouseLeave={(e) => (e.currentTarget.style.color = COLORS.textMuted)}
              >
                {link.label}
              </a>
            ))}
            {showAuthButtons && (
              <div className="flex flex-col gap-2 mt-2 pt-2 border-t" style={{ borderColor: "#E5E9EC" }}>
                <Link to="/signin" onClick={() => setIsMobileMenuOpen(false)}>
                  <Button variant="outline" size="md" className="w-full" onClick={onSignIn}>
                    Sign In
                  </Button>
                </Link>
                <Link to="/signup" onClick={() => setIsMobileMenuOpen(false)}>
                  <Button variant="primary" size="md" className="w-full" onClick={onSignUp}>
                    Sign Up
                  </Button>
                </Link>
              </div>
            )}
          </nav>
        </div>
      )}
    </header>
  );
};

export default Navbar;
