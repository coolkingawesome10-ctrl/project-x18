import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ClipboardList,
  Filter,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import { api, ROLES } from "../api";
import { ScorePill } from "../components/ScoreBadges";

export default function SeasonDecisionMemory({
  filters,
  filterOptions,
  onFilterChange,
  role,
}) {
  const [memory, setMemory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingId, setUpdatingId] = useState(null);

  const roleInfo = ROLES[role] || ROLES.Analyst;

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .getSeasonMemory(filters)
      .then((res) => {
        if (active) setMemory(res);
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
  }, [filters.season, filters.team, filters.competition]);

  const handleStatusChange = async (actionId, newStatus) => {
    setUpdatingId(actionId);
    try {
      const res = await api.updateLearningAction(actionId, newStatus, role);
      setMemory((prev) => ({
        ...prev,
        learning_actions: prev.learning_actions.map((a) =>
          a.id === actionId ? res.action : a
        ),
      }));
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdatingId(null);
    }
  };

  const captains = memory?.captains || [];
  const strengths = memory?.strengths || [];
  const weaknesses = memory?.weaknesses || [];
  const actions = memory?.learning_actions || [];

  return (
    <div className="space-y-6">
      {/* Header & Filters */}
      <div className="flex flex-col xl:flex-row xl:items-center xl:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Season Decision Memory
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Cumulative record across matches — turning single-game lessons into recurring team intelligence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-500 mr-1">
            <Filter className="w-3.5 h-3.5" />
            <span>Filters:</span>
          </div>

          <select
            aria-label="Memory Season Filter"
            value={filters.season}
            onChange={(e) => onFilterChange({ ...filters, season: e.target.value })}
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700"
          >
            <option value="All">All Seasons</option>
            {filterOptions.seasons.map((s) => (
              <option key={s} value={s}>
                Season {s}
              </option>
            ))}
          </select>

          <select
            aria-label="Memory Team Filter"
            value={filters.team}
            onChange={(e) => onFilterChange({ ...filters, team: e.target.value })}
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700"
          >
            <option value="All">All Teams</option>
            {filterOptions.teams.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <select
            aria-label="Memory Competition Filter"
            value={filters.competition}
            onChange={(e) =>
              onFilterChange({ ...filters, competition: e.target.value })
            }
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700"
          >
            <option value="All">All Competitions</option>
            {filterOptions.competitions.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* Captain Performance Comparison Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-[#16A34A]" />
              <span>Captain Performance Comparison</span>
            </h2>
            <p className="text-xs text-slate-500">
              Evaluated on pre-decision quality rather than match wins alone
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Captain</th>
                <th className="py-3 px-4">Team</th>
                <th className="py-3 px-4">Matches</th>
                <th className="py-3 px-4">Decisions</th>
                <th className="py-3 px-4">Avg Decision</th>
                <th className="py-3 px-4">Avg Execution</th>
                <th className="py-3 px-4">Process–Exe Gap</th>
                <th className="py-3 px-4">Net Luck</th>
                <th className="py-3 px-4">Strongest Phase</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {captains.map((c) => (
                <tr key={`${c.captain}-${c.team}`} className="hover:bg-slate-50">
                  <td className="py-3.5 px-4 font-bold text-slate-900">
                    {c.captain}
                  </td>
                  <td className="py-3.5 px-4 text-xs text-slate-600">{c.team}</td>
                  <td className="py-3.5 px-4 text-xs font-semibold text-slate-800">
                    {c.matches}
                  </td>
                  <td className="py-3.5 px-4 text-xs font-semibold text-slate-800">
                    {c.decisions_rated}
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={c.avg_decision_score} type="decision" />
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={c.avg_execution_score} type="execution" />
                  </td>
                  <td className="py-3.5 px-4 text-xs font-semibold text-slate-700">
                    {c.process_execution_gap > 0 ? "+" : ""}
                    {c.process_execution_gap}
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={c.avg_luck_score} type="luck" />
                  </td>
                  <td className="py-3.5 px-4">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-[#16A34A] border border-emerald-200">
                      {c.best_phase}
                    </span>
                  </td>
                </tr>
              ))}
              {!loading && captains.length === 0 && (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-sm text-slate-400">
                    No captain records match the current filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recurring Strengths and Weaknesses Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Strengths */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-[#16A34A]" />
            <span>Recurring Strengths</span>
          </h2>
          {strengths.map((s) => (
            <div
              key={s.id}
              className="bg-white rounded-xl border border-emerald-200 p-4 shadow-sm space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-[#16A34A] border border-emerald-200">
                    {s.phase}
                  </span>
                  <span className="text-xs text-slate-500">
                    {s.team} · {s.season}
                  </span>
                </div>
                <span className="text-[11px] font-semibold text-slate-500">
                  n = {s.sample_size} calls
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-900">{s.title}</h3>
              <p className="text-xs text-slate-600 leading-relaxed">{s.description}</p>
              <div className="flex items-center gap-3 pt-1">
                <ScorePill score={s.avg_decision_score} type="decision" />
                <ScorePill score={s.avg_execution_score} type="execution" />
              </div>
            </div>
          ))}
          {!loading && strengths.length === 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6 text-center text-xs text-slate-400">
              No recurring strength patterns for selected filters.
            </div>
          )}
        </div>

        {/* Weaknesses */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span>Recurring Weaknesses & Execution Gaps</span>
          </h2>
          {weaknesses.map((w) => (
            <div
              key={w.id}
              className="bg-white rounded-xl border border-amber-200 p-4 shadow-sm space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                    {w.phase}
                  </span>
                  <span className="text-xs text-slate-500">
                    {w.team} · {w.season}
                  </span>
                </div>
                <span className="text-[11px] font-semibold text-slate-500">
                  n = {w.sample_size} calls
                </span>
              </div>
              <h3 className="text-sm font-bold text-slate-900">{w.title}</h3>
              <p className="text-xs text-slate-600 leading-relaxed">{w.description}</p>
              <div className="flex items-center gap-3 pt-1">
                <ScorePill score={w.avg_decision_score} type="decision" />
                <ScorePill score={w.avg_execution_score} type="execution" />
              </div>
            </div>
          ))}
          {!loading && weaknesses.length === 0 && (
            <div className="bg-white rounded-xl border border-slate-200 p-6 text-center text-xs text-slate-400">
              No recurring weakness patterns for selected filters.
            </div>
          )}
        </div>
      </div>

      {/* Training & Learning Actions */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-[#16A34A]" />
              <span>Training & Feed-Forward Learning Actions</span>
            </h2>
            <p className="text-xs text-slate-500">
              Closing the loop from match autopsy to net practice drills and tactical triggers
            </p>
          </div>
        </div>

        <div className="divide-y divide-slate-100">
          {actions.map((act) => (
            <div
              key={act.id}
              className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4 hover:bg-slate-50/70"
            >
              <div className="space-y-1.5 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                      act.priority === "High"
                        ? "bg-rose-50 text-rose-700 border border-rose-200"
                        : act.priority === "Medium"
                        ? "bg-amber-50 text-amber-700 border border-amber-200"
                        : "bg-slate-100 text-slate-700 border border-slate-200"
                    }`}
                  >
                    {act.priority} Priority
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-700">
                    {act.focus_area}
                  </span>
                  <span className="text-xs text-slate-500">
                    {act.team} · {act.season}
                  </span>
                </div>

                <h3 className="text-sm font-bold text-slate-900">
                  {act.action_title}
                </h3>
                <p className="text-xs text-slate-600 leading-relaxed">
                  {act.drill_description}
                </p>
                <div className="text-[11px] text-slate-500">
                  Owner: <strong className="text-slate-700">{act.owner}</strong>
                </div>
              </div>

              <div className="flex items-center gap-2.5 shrink-0">
                {act.status === "Completed" && (
                  <CheckCircle2 className="w-4 h-4 text-[#16A34A]" />
                )}
                <select
                  aria-label={`Status for ${act.action_title}`}
                  value={act.status}
                  disabled={!roleInfo.canWrite || updatingId === act.id}
                  onChange={(e) => handleStatusChange(act.id, e.target.value)}
                  className={`px-3 py-1.5 text-xs font-semibold rounded-lg border focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 ${
                    act.status === "Completed"
                      ? "bg-emerald-50 border-emerald-200 text-[#16A34A]"
                      : act.status === "In Progress"
                      ? "bg-sky-50 border-sky-200 text-sky-700"
                      : "bg-slate-50 border-slate-200 text-slate-700"
                  }`}
                >
                  <option value="Scheduled">Scheduled</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Completed">Completed</option>
                </select>
              </div>
            </div>
          ))}
          {!loading && actions.length === 0 && (
            <div className="p-8 text-center text-sm text-slate-400">
              No training actions match the selected filters.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
