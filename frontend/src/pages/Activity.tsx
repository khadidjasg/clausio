import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { COLORS } from "../layouts/AuthLayout";
import DashboardLayout from "../layouts/Dashboardlayout ";
import PageBanner from "../components/Pagebanner ";
import { useData } from "../context/DataContext";
import { RecentActivity } from "../types";

/* ---------- Icons ---------- */
const IconSearch = () => (
  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke={COLORS.textMuted} strokeWidth="1.8">
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.3-4.3" strokeLinecap="round" />
  </svg>
);

const IconSparklesSm = ({ color }: { color: string }) => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="1.8">
    <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1" strokeLinecap="round" />
  </svg>
);

const IconUsers = ({ color }: { color: string }) => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="1.8">
    <circle cx="9" cy="8" r="3.2" />
    <path d="M2.5 20c0-3.4 2.9-5.8 6.5-5.8s6.5 2.4 6.5 5.8" strokeLinecap="round" />
  </svg>
);

const IconPdf = ({ color }: { color: string }) => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="1.8">
    <path d="M6 2h9l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z" strokeLinejoin="round" />
    <path d="M9 13h6M9 17h4" strokeLinecap="round" />
  </svg>
);

const IconClock = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke={COLORS.textMuted} strokeWidth="1.8">
    <circle cx="12" cy="12" r="9" />
    <path d="M12 7v5l3.5 2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/* ---------- Visuals per source ---------- */
const ACTIVITY_VISUALS: Record<RecentActivity["source"], { icon: React.ReactNode; iconBg: string }> = {
  AI: { icon: <IconSparklesSm color={COLORS.sand} />, iconBg: `${COLORS.sand}22` },
  Upload: { icon: <IconPdf color="#16A34A" />, iconBg: "#16A34A1A" },
  Manual: { icon: <IconUsers color={COLORS.coral} />, iconBg: `${COLORS.coral}1A` },
};

type SourceFilter = "All" | RecentActivity["source"];
const FILTERS: SourceFilter[] = ["All", "AI", "Manual", "Upload"];

/* ---------- Page ---------- */
const Activity: React.FC = () => {
  const navigate = useNavigate();
  const { recentActivity, markActivityAsSeen } = useData();

  // Clears the notification dot on the bell once the user lands here.
  useEffect(() => {
    markActivityAsSeen();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [recentActivity]);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<SourceFilter>("All");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return recentActivity.filter((a) => {
      const matchesFilter = filter === "All" || a.source === filter;
      const matchesQuery =
        !q ||
        a.title.toLowerCase().includes(q) ||
        a.description.toLowerCase().includes(q);
      return matchesFilter && matchesQuery;
    });
  }, [recentActivity, query, filter]);

  // Groups activities by date (e.g. "2026-08-05") for chronological display.
  const grouped = useMemo(() => {
    const map = new Map<string, RecentActivity[]>();
    filtered.forEach((a) => {
      const key = a.date || "Unknown";
      if (!map.has(key)) map.set(key, []);
      map.get(key)!.push(a);
    });
    return Array.from(map.entries());
  }, [filtered]);

  const formatDateLabel = (dateStr: string) => {
    if (!dateStr || dateStr === "Unknown") return "Earlier";
    const today = new Date().toISOString().slice(0, 10);
    const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
    if (dateStr === today) return "Today";
    if (dateStr === yesterday) return "Yesterday";
    try {
      return new Date(dateStr).toLocaleDateString("en-US", {
        weekday: "long",
        month: "long",
        day: "numeric",
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <DashboardLayout active="dashboard">
      <PageBanner
        badgeIcon={<span>✦</span>}
        badgeLabel="Workspace feed"
        title="Activity"
        subtitle="Everything that happened across your projects, clients and documents."
        action={
          <button
            onClick={() => navigate("/dashboard")}
            className="w-10 h-10 rounded-full flex items-center justify-center text-lg font-bold text-white shadow-lg hover:shadow-2xl hover:scale-110 active:scale-95 transition-all duration-300"
            style={{ background: COLORS.primary }}
            aria-label="Back to dashboard"
            title="Back to dashboard"
          >
            ←
          </button>
        }
      />

      {/* Search + filters */}
      <div className="flex flex-col md:flex-row md:items-center gap-3 mb-6">
        <div
          className="flex items-center gap-2.5 flex-1 max-w-md rounded-full px-4 py-2.5 border bg-white/70"
          style={{ borderColor: "#E5E9EC" }}
        >
          <IconSearch />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search activity..."
            className="flex-1 bg-transparent outline-none text-[14px]"
            style={{ color: COLORS.text }}
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className="rounded-full px-3.5 py-1.5 text-[13px] font-medium border transition-all"
              style={{
                borderColor: filter === f ? COLORS.primary : "#E5E9EC",
                background: filter === f ? `${COLORS.primary}12` : "white",
                color: filter === f ? COLORS.primary : COLORS.textMuted,
              }}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {/* Feed */}
      <div className="rounded-2xl border bg-white/80 backdrop-blur-sm p-6" style={{ borderColor: "rgba(233,237,240,0.6)" }}>
        {grouped.length === 0 ? (
          <div className="py-16 text-center">
            <div
              className="w-14 h-14 rounded-full flex items-center justify-center mx-auto mb-4"
              style={{ background: `${COLORS.primary}12` }}
            >
              <IconClock />
            </div>
            <p className="text-sm font-medium" style={{ color: COLORS.text }}>
              {recentActivity.length === 0 ? "No activity yet" : "No activity matches your search"}
            </p>
            <p className="text-sm mt-1" style={{ color: COLORS.textMuted }}>
              {recentActivity.length === 0
                ? "Actions across your workspace will show up here."
                : "Try a different keyword or filter."}
            </p>
          </div>
        ) : (
          <div className="space-y-8">
            {grouped.map(([date, items]) => (
              <div key={date}>
                <h3 className="text-[12.5px] font-semibold uppercase tracking-wider mb-4" style={{ color: COLORS.textMuted }}>
                  {formatDateLabel(date)}
                </h3>
                <div className="space-y-5">
                  {items.map((a) => {
                    const visuals = ACTIVITY_VISUALS[a.source];
                    return (
                      <div key={a.id} className="flex items-start gap-3 group transition-all hover:translate-x-1">
                        <div
                          className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 transition-transform group-hover:scale-110"
                          style={{ background: visuals?.iconBg }}
                        >
                          {visuals?.icon}
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-3">
                            <div className="text-[14px] font-medium" style={{ color: COLORS.text }}>
                              {a.title}
                            </div>
                            <span
                              className="text-[11px] font-medium rounded-full px-2 py-0.5 shrink-0"
                              style={{ background: "#F1F3F5", color: COLORS.textMuted }}
                            >
                              {a.source}
                            </span>
                          </div>
                          <div className="text-[13px] truncate" style={{ color: COLORS.textMuted }}>
                            {a.description}
                          </div>
                          <div className="text-[12px] mt-0.5" style={{ color: "#9AA5AB" }}>
                            {a.time}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};

export default Activity;
