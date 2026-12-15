import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  BrainCircuit,
  ClipboardCheck,
  FileText,
  LayoutDashboard,
  Search,
  ShieldCheck,
  Sparkles,
  UserCog,
} from "lucide-react";
import { api, ROLES } from "../api";

const NAV_ITEMS = [
  { id: "overview", label: "Overview Dashboard", icon: LayoutDashboard },
  { id: "match-review", label: "Match Review", icon: ClipboardCheck },
  { id: "post-match", label: "Post-Match Report", icon: FileText },
  { id: "memory", label: "Season Decision Memory", icon: BrainCircuit },
];

export default function Layout({
  activeTab,
  onNavigate,
  onOpenMatch,
  onOpenDecision,
  role,
  onRoleChange,
  children,
}) {
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResults, setSearchResults] = useState(null);
  const [searchOpen, setSearchOpen] = useState(false);
  const searchBoxRef = useRef(null);
  const roleInfo = ROLES[role] || ROLES.Analyst;

  useEffect(() => {
    const trimmed = searchTerm.trim();
    if (!trimmed) {
      setSearchResults(null);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.search(trimmed);
        setSearchResults(res);
        setSearchOpen(true);
      } catch {
        // ignore search errors while typing
      }
    }, 220);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  useEffect(() => {
    const onClickOutside = (e) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(e.target)) {
        setSearchOpen(false);
      }
    };
    document.addEventListener("mousedown", onClickOutside);
    return () => document.removeEventListener("mousedown", onClickOutside);
  }, []);

  return (
    <div className="min-h-screen flex bg-[#F8FAFC] text-slate-900">
      {/* Left Sidebar (#0F172A) */}
      <aside className="w-64 bg-[#0F172A] text-slate-100 flex flex-col shrink-0 border-r border-slate-800 sticky top-0 h-screen">
        {/* Brand Header */}
        <div className="px-5 py-5 border-b border-slate-800/80">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-[#16A34A] flex items-center justify-center shadow-sm">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-white">
                Project X18
              </div>
              <div className="text-[11px] font-medium text-emerald-400">
                The Decision Score
              </div>
            </div>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          <div className="px-3 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Analytics Modules
          </div>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive =
              activeTab === item.id ||
              (activeTab === "decision-detail" && item.id === "match-review");
            return (
              <button
                key={item.id}
                onClick={() => onNavigate(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#16A34A] text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}

          {/* Featured Case Study Shortcut */}
          <div className="pt-5">
            <div className="px-3 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Worked Example
            </div>
            <button
              onClick={() => onOpenDecision(1)}
              className={`w-full text-left px-3 py-2.5 rounded-lg border transition-colors ${
                activeTab === "decision-detail"
                  ? "bg-slate-800 border-emerald-500/70 text-white"
                  : "bg-slate-900/70 border-slate-800 text-slate-300 hover:border-slate-700 hover:text-white"
              }`}
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                <Sparkles className="w-3.5 h-3.5" />
                <span>18th Over · Pathirana</span>
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5 leading-snug">
                Dec 78 · Exe 35 · Luck -18
              </div>
            </button>
          </div>
        </nav>

        {/* Demo Role Switcher */}
        <div className="p-3.5 border-t border-slate-800 bg-slate-950/50">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2 px-1">
            <UserCog className="w-3.5 h-3.5 text-emerald-400" />
            <span>Demo Role Switcher</span>
          </div>
          <div className="grid grid-cols-2 gap-1.5">
            {Object.keys(ROLES).map((rKey) => {
              const selected = role === rKey;
              return (
                <button
                  key={rKey}
                  onClick={() => onRoleChange(rKey)}
                  className={`px-2.5 py-1.5 rounded-md text-xs font-medium transition-colors border ${
                    selected
                      ? "bg-[#16A34A] border-[#16A34A] text-white"
                      : "bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`}
                >
                  {rKey}
                </button>
              );
            })}
          </div>
          <p className="text-[11px] text-slate-400 mt-2 px-1 leading-snug">
            {roleInfo.description}
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top White Bar */}
        <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          {/* Search Input */}
          <div className="relative flex-1 max-w-md" ref={searchBoxRef}>
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              onFocus={() => searchResults && setSearchOpen(true)}
              placeholder="Search matches, captains, bowlers, or decisions..."
              className="w-full pl-9 pr-4 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] transition"
            />
            {searchOpen && searchResults && (
              <div className="absolute left-0 right-0 mt-1.5 bg-white border border-slate-200 rounded-xl shadow-lg overflow-hidden z-50 max-h-80 overflow-y-auto">
                {searchResults.matches.length === 0 &&
                searchResults.decisions.length === 0 ? (
                  <div className="px-4 py-3 text-xs text-slate-500">
                    No matching fixtures or decisions found.
                  </div>
                ) : (
                  <>
                    {searchResults.matches.length > 0 && (
                      <div>
                        <div className="px-3 py-1.5 bg-slate-50 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                          Matches
                        </div>
                        {searchResults.matches.map((m) => (
                          <button
                            key={m.id}
                            onClick={() => {
                              setSearchOpen(false);
                              setSearchTerm("");
                              onOpenMatch(m.id);
                            }}
                            className="w-full text-left px-3 py-2 hover:bg-emerald-50/60 flex items-center justify-between border-b border-slate-100 last:border-0"
                          >
                            <div>
                              <div className="text-xs font-semibold text-slate-900">
                                {m.code} · {m.home_short} vs {m.away_short}
                              </div>
                              <div className="text-[11px] text-slate-500">
                                {m.captain} · {m.result_summary}
                              </div>
                            </div>
                            <span className="text-xs font-semibold text-[#16A34A]">
                              Dec {m.avg_decision_score}
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                    {searchResults.decisions.length > 0 && (
                      <div>
                        <div className="px-3 py-1.5 bg-slate-50 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                          Decisions
                        </div>
                        {searchResults.decisions.map((d) => (
                          <button
                            key={d.id}
                            onClick={() => {
                              setSearchOpen(false);
                              setSearchTerm("");
                              onOpenDecision(d.id);
                            }}
                            className="w-full text-left px-3 py-2 hover:bg-emerald-50/60 flex items-center justify-between border-b border-slate-100 last:border-0"
                          >
                            <div className="pr-3">
                              <div className="text-xs font-semibold text-slate-900 line-clamp-1">
                                {d.title}
                              </div>
                              <div className="text-[11px] text-slate-500">
                                {d.match_code} · Over {d.over_num} · {d.phase}
                              </div>
                            </div>
                            <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full shrink-0">
                              Dec {d.decision_score}
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                  </>
                )}
              </div>
            )}
          </div>

          {/* Motto Badge */}
          <div className="hidden lg:flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
            <ShieldCheck className="w-4 h-4 text-[#16A34A]" />
            <span>Judge the decision, not the result</span>
          </div>

          {/* Active User Info */}
          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <div className="text-xs font-semibold text-slate-900">
                {roleInfo.userName}
              </div>
              <div className="text-[11px] text-slate-500 flex items-center justify-end gap-1.5">
                <span>{roleInfo.title}</span>
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-semibold ${
                    roleInfo.canWrite
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-slate-200 text-slate-700"
                  }`}
                >
                  {roleInfo.label}
                </span>
              </div>
            </div>
            <div className="w-9 h-9 rounded-full bg-[#0F172A] text-white text-xs font-bold flex items-center justify-center border-2 border-[#16A34A]">
              {roleInfo.initials}
            </div>
          </div>
        </header>

        {/* Main Scrollable Canvas */}
        <main className="flex-1 p-6 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
