import React from "react";
import { COLORS } from "../layouts/AuthLayout";

interface PageBannerProps {
  badgeIcon?: React.ReactNode;
  badgeLabel?: string;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}

/** Reusable page header with optional badge, title, subtitle and action slot. */
const PageBanner: React.FC<PageBannerProps> = ({
                                                 badgeIcon,
                                                 badgeLabel,
                                                 title,
                                                 subtitle,
                                                 action,
                                               }) => {
  return (
    <div className="mb-4 sm:mb-6">
      {badgeLabel && (
        <div
          className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1 rounded-full text-[11px] sm:text-xs font-semibold mb-2 sm:mb-3"
          style={{ background: `${COLORS.primary}12`, color: COLORS.primary }}
        >
          {badgeIcon}
          {badgeLabel}
        </div>
      )}

      <div className="flex items-start justify-between flex-wrap gap-3 sm:gap-4">
        <div className="min-w-0 flex-1">
          <h1 className="text-xl sm:text-2xl md:text-3xl font-bold" style={{ color: COLORS.dark }}>
            {title}
          </h1>
          {subtitle && (
            <p className="text-sm mt-1 max-w-2xl" style={{ color: COLORS.textMuted }}>
              {subtitle}
            </p>
          )}
        </div>

        {action && <div className="flex-shrink-0">{action}</div>}
      </div>
    </div>
  );
};

export default PageBanner;
