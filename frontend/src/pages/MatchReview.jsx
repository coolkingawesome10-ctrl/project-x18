import React, { useEffect, useState } from "react";
import {
  ArrowUpDown,
  Calendar,
  ChevronRight,
  FileText,
  Filter,
  MapPin,
  Search,
  User,
} from "lucide-react";
import { api } from "../api";
import { confidenceBadgeClass, ScorePill } from "../components/ScoreBadges";

export default function MatchReview({
  matchId,
  matchesList,
  onSelectMatch,
  onOpenDecision,
  onOpenReport,
}) {
  const [phaseFilter, setPhaseFilter] = useState("All");
  const [typeFilter, setTypeFilter] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState("over_num");
  const [sortDir, setSortDir] = useState("asc");

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!matchId) return;
    let active = true;
    setLoading(true);
    setError("");
    api
      .getMatchReview(matchId, {
        phase: phaseFilter,
        decision_type: typeFilter,
        sort_by: sortBy,
        sort_dir: sortDir,
        q: searchQuery,
      })
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [matchId, phaseFilter, typeFilter, sortBy, sortDir, searchQuery]);

  const handleSort = (column) => {
    if (sortBy === column) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortBy(column);
      setSortDir(column === "over_num" ? "asc" : "desc");
    }
  };

  const match = data?.match;
  const phases = data?.phases || [];
  const decisions = data?.decisions || [];
  const decisionTypes = data?.decision_types || [];

  return (
    <div className="space-y-6">
      {/* Header & Match Selector */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Match Review
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Inspect phase-by-phase process quality and click any rated moment for full autopsy.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Select Match"
            value={matchId || ""}
            onChange={(e) => {
              setPhaseFilter("All");
              setTypeFilter("All");
              onSelectMatch(Number(e.target.value));
            }}
            className="px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg text-slate-800 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
          >
            {matchesList.map((m) => (
              <option key={m.id} value={m.id}>
                {m.code} · {m.home_short} vs {m.away_short} ({m.season})
              </option>
            ))}
          </select>

          {match && (
            <button
              onClick={() => onOpenReport(match.id)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 transition shadow-sm"
            >
              <FileText className="w-3.5 h-3.5" />
              <span>Post-Match Report</span>
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* Match Scorecard Header Card */}
      {match && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
            <div className="space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#0F172A] text-white">
                  {match.code}
                </span>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                  {match.competition} · {match.season}
                </span>
                <span className="text-xs font-medium text-slate-600">
                  {match.result_summary}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-4 pt-1">
                <div>
                  <span className="text-lg font-bold text-slate-900">
                    {match.home_team}
                  </span>
                  <span className="ml-2 text-base font-semibold text-slate-700">
                    {match.home_score}
                  </span>
                </div>
                <span className="text-xs font-bold uppercase text-slate-400">vs</span>
                <div>
                  <span className="text-lg font-bold text-slate-900">
                    {match.away_team}
                  </span>
                  <span className="ml-2 text-base font-semibold text-slate-700">
                    {match.away_score}
                  </span>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 pt-1">
                <span className="inline-flex items-center gap-1">
                  <User className="w-3.5 h-3.5" />
                  Captain: <strong className="text-slate-700">{match.captain}</strong> ({match.focus_team})
                </span>
                <span className="inline-flex items-center gap-1">
                  <MapPin className="w-3.5 h-3.5" />
                  {match.venue}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5" />
                  {match.match_date}
                </span>
              </div>
              <p className="text-xs text-slate-500">
                <strong className="text-slate-600">Conditions:</strong> {match.pitch_conditions}
              </p>
            </div>

            {/* Match Aggregate Separated Scores */}
            <div className="grid grid-cols-3 gap-3 shrink-0">
              <div className="px-4 py-3 rounded-xl bg-emerald-50/70 border border-emerald-200 text-center">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-800">
                  Decision
                </div>
                <div className="text-2xl font-bold text-[#16A34A] mt-0.5">
                  {match.avg_decision_score}
                </div>
                <div className="text-[10px] text-emerald-700">/ 100 avg</div>
              </div>
              <div className="px-4 py-3 rounded-xl bg-sky-50/70 border border-sky-200 text-center">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-800">
                  Execution
                </div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">
                  {match.avg_execution_score}
                </div>
                <div className="text-[10px] text-sky-700">/ 100 avg</div>
              </div>
              <div className="px-4 py-3 rounded-xl bg-slate-50 border border-slate-200 text-center">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-600">
                  Net Luck
                </div>
                <div className="text-2xl font-bold text-slate-900 mt-0.5">
                  {match.avg_luck_score > 0 ? "+" : ""}
                  {match.avg_luck_score}
                </div>
                <div className="text-[10px] text-slate-500">index</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Clickable Phase Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {phases.map((ph) => {
          const isSelected = phaseFilter === ph.phase;
          return (
            <button
              key={ph.phase}
              onClick={() =>
                setPhaseFilter((prev) => (prev === ph.phase ? "All" : ph.phase))
              }
              className={`text-left rounded-xl p-4 border transition-all ${
                isSelected
                  ? "bg-white border-[#16A34A] ring-2 ring-[#16A34A]/20 shadow-sm"
                  : "bg-white border-slate-200 hover:border-slate-300 shadow-sm"
              }`}
            >
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm font-bold text-slate-900">{ph.phase}</div>
                  <div className="text-xs text-slate-500">{ph.overs_label}</div>
                </div>
                <span
                  className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                    isSelected
                      ? "bg-[#16A34A] text-white"
                      : "bg-slate-100 text-slate-700"
                  }`}
                >
                  {ph.count} {ph.count === 1 ? "decision" : "decisions"}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-2 mt-4 pt-3 border-t border-slate-100 text-xs">
                <div>
                  <div className="text-slate-400">Decision</div>
                  <div className="font-bold text-[#16A34A] text-sm mt-0.5">
                    {ph.count ? ph.avg_decision_score : "—"}
                  </div>
                </div>
                <div>
                  <div className="text-slate-400">Execution</div>
                  <div className="font-bold text-slate-900 text-sm mt-0.5">
                    {ph.count ? ph.avg_execution_score : "—"}
                  </div>
                </div>
                <div>
                  <div className="text-slate-400">Luck</div>
                  <div className="font-bold text-slate-700 text-sm mt-0.5">
                    {ph.count ? `${ph.avg_luck_score > 0 ? "+" : ""}${ph.avg_luck_score}` : "—"}
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Filterable & Sortable Key Decisions Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-bold text-slate-900">Key Decisions</h2>
            {phaseFilter !== "All" && (
              <button
                onClick={() => setPhaseFilter("All")}
                className="px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-[#16A34A] border border-emerald-200 hover:bg-emerald-100"
              >
                {phaseFilter} ✕
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter by bowler, plan, title..."
                className="pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
              />
            </div>

            <div className="flex items-center gap-1.5">
              <Filter className="w-3.5 h-3.5 text-slate-400" />
              <select
                aria-label="Decision Type Filter"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="px-2.5 py-1.5 text-xs bg-white border border-slate-200 rounded-lg text-slate-700"
              >
                <option value="All">All Types</option>
                {decisionTypes.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">
                  <button
                    onClick={() => handleSort("over_num")}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    <span>Over</span>
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="py-3 px-4">Decision & Plan</th>
                <th className="py-3 px-4">Traditional View</th>
                <th className="py-3 px-4">
                  <button
                    onClick={() => handleSort("decision_score")}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    <span>Decision</span>
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button
                    onClick={() => handleSort("execution_score")}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    <span>Execution</span>
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button
                    onClick={() => handleSort("luck_score")}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    <span>Luck</span>
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="py-3 px-4">
                  <button
                    onClick={() => handleSort("confidence_score")}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                  >
                    <span>Confidence</span>
                    <ArrowUpDown className="w-3 h-3" />
                  </button>
                </th>
                <th className="py-3 px-4 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {decisions.map((d) => (
                <tr
                  key={d.id}
                  onClick={() => onOpenDecision(d.id)}
                  className="hover:bg-emerald-50/40 cursor-pointer transition-colors"
                >
                  <td className="py-3.5 px-4 whitespace-nowrap">
                    <div className="font-bold text-slate-900">Over {d.over_num}</div>
                    <div className="text-[11px] text-slate-500">{d.phase}</div>
                  </td>
                  <td className="py-3.5 px-4 max-w-xs">
                    <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                      <span>{d.title}</span>
                      {d.is_overridden && (
                        <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-amber-50 text-amber-700 border border-amber-200 rounded">
                          Override
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5 line-clamp-1">
                      {d.decision_type} · {d.actor}
                    </div>
                  </td>
                  <td className="py-3.5 px-4 max-w-xs text-xs text-slate-600">
                    {d.traditional_view}
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={d.decision_score} type="decision" />
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={d.execution_score} type="execution" />
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill
                      score={d.luck_score}
                      type="luck"
                      label={d.luck_label}
                    />
                  </td>
                  <td className="py-3.5 px-4">
                    <span
                      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${confidenceBadgeClass(
                        d.confidence_label
                      )}`}
                    >
                      {d.confidence_score}% · {d.confidence_label}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#16A34A]">
                      <span>Open</span>
                      <ChevronRight className="w-4 h-4" />
                    </span>
                  </td>
                </tr>
              ))}
              {!loading && decisions.length === 0 && (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-sm text-slate-400">
                    No decisions match the active phase or search filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
