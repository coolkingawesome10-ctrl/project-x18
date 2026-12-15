import React, { useEffect, useState } from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler,
} from "chart.js";
import { Line, Bar } from "react-chartjs-2";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Filter,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { api } from "../api";
import { ScorePill } from "../components/ScoreBadges";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

export default function OverviewDashboard({
  filters,
  filterOptions,
  onFilterChange,
  onOpenMatch,
  onOpenReport,
  onOpenDecision,
}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .getOverview(filters)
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
  }, [filters.season, filters.team, filters.competition]);

  const kpis = data?.kpis || {
    avg_decision_score: 0,
    avg_execution_score: 0,
    avg_luck_score: 0,
    avg_confidence_score: 0,
    decisions_rated: 0,
    matches_count: 0,
    high_confidence_pct: 0,
    override_count: 0,
  };

  const trend = data?.trend_series || [];
  const lineData = {
    labels: trend.map((t) => t.label),
    datasets: [
      {
        label: "Decision Quality (/100)",
        data: trend.map((t) => t.decision_score),
        borderColor: "#16A34A",
        backgroundColor: "rgba(22, 163, 74, 0.12)",
        fill: true,
        tension: 0.35,
        pointRadius: 4,
        pointHoverRadius: 6,
      },
      {
        label: "Execution Quality (/100)",
        data: trend.map((t) => t.execution_score),
        borderColor: "#0284C7",
        backgroundColor: "rgba(2, 132, 199, 0.06)",
        fill: false,
        tension: 0.35,
        pointRadius: 4,
        pointHoverRadius: 6,
      },
    ],
  };

  const lineOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { position: "top", labels: { boxWidth: 12, font: { size: 12 } } },
      tooltip: {
        callbacks: {
          afterBody: (items) => {
            const idx = items?.[0]?.dataIndex;
            if (idx !== undefined && trend[idx]) {
              const lk = trend[idx].luck_score;
              return `Net Luck Index: ${lk > 0 ? "+" : ""}${lk}`;
            }
            return "";
          },
        },
      },
    },
    scales: {
      y: { min: 30, max: 100, grid: { color: "#F1F5F9" } },
      x: { grid: { display: false } },
    },
  };

  const seasons = data?.season_comparison || [];
  const barData = {
    labels: seasons.map((s) => `Season ${s.season}`),
    datasets: [
      {
        label: "Avg Decision Quality",
        data: seasons.map((s) => s.avg_decision_score),
        backgroundColor: "#16A34A",
        borderRadius: 6,
      },
      {
        label: "Avg Execution Quality",
        data: seasons.map((s) => s.avg_execution_score),
        backgroundColor: "#0F172A",
        borderRadius: 6,
      },
    ],
  };

  const barOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { position: "top", labels: { boxWidth: 12, font: { size: 12 } } },
    },
    scales: {
      y: { min: 0, max: 100, grid: { color: "#F1F5F9" } },
      x: { grid: { display: false } },
    },
  };

  return (
    <div className="space-y-6">
      {/* Page Header & Filters */}
      <div className="flex flex-col xl:flex-row xl:items-center xl:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Overview Dashboard
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Pre-decision process ratings separated from execution adherence and uncontrolled luck.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-500 mr-1">
            <Filter className="w-3.5 h-3.5" />
            <span>Filters:</span>
          </div>

          <select
            aria-label="Season Filter"
            value={filters.season}
            onChange={(e) => onFilterChange({ ...filters, season: e.target.value })}
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
          >
            <option value="All">All Seasons</option>
            {filterOptions.seasons.map((s) => (
              <option key={s} value={s}>
                Season {s}
              </option>
            ))}
          </select>

          <select
            aria-label="Team Filter"
            value={filters.team}
            onChange={(e) => onFilterChange({ ...filters, team: e.target.value })}
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
          >
            <option value="All">All Teams</option>
            {filterOptions.teams.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <select
            aria-label="Competition Filter"
            value={filters.competition}
            onChange={(e) => onFilterChange({ ...filters, competition: e.target.value })}
            className="px-3 py-2 text-xs font-medium bg-white border border-slate-200 rounded-lg text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
          >
            <option value="All">All Competitions</option>
            {filterOptions.competitions.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <a
            href={api.csvExportUrl(filters)}
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg text-slate-700 hover:bg-slate-50 transition"
          >
            <Download className="w-3.5 h-3.5 text-slate-500" />
            <span>CSV</span>
          </a>

          <a
            href={api.excelExportUrl(filters)}
            className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 transition shadow-sm"
          >
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>Excel</span>
          </a>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* 4 Separate KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Decision Quality
            </span>
            <span className="w-8 h-8 rounded-lg bg-emerald-50 text-[#16A34A] flex items-center justify-center">
              <CheckCircle2 className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-[#16A34A]">
              {loading ? "—" : kpis.avg_decision_score}
            </span>
            <span className="text-xs font-medium text-slate-400">/ 100</span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            Pre-decision process vs realistic alternatives
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Execution Quality
            </span>
            <span className="w-8 h-8 rounded-lg bg-sky-50 text-sky-600 flex items-center justify-center">
              <Target className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900">
              {loading ? "—" : kpis.avg_execution_score}
            </span>
            <span className="text-xs font-medium text-slate-400">/ 100</span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            Delivery line, length & plan adherence
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Net Luck Index
            </span>
            <span className="w-8 h-8 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900">
              {loading
                ? "—"
                : `${kpis.avg_luck_score > 0 ? "+" : ""}${kpis.avg_luck_score}`}
            </span>
            <span className="text-xs font-medium text-slate-400">scale -50..+50</span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            Edges, drops & uncontrolled variance
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Decisions Rated
            </span>
            <span className="w-8 h-8 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
              <Award className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900">
              {loading ? "—" : kpis.decisions_rated}
            </span>
            <span className="text-xs font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
              {kpis.matches_count} matches
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            {kpis.high_confidence_pct}% High-confidence · {kpis.override_count} coach overrides
          </p>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-[#16A34A]" />
                <span>Decision Quality vs. Execution Quality Across Matches</span>
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Spotting matches where good tactics were let down by execution (or vice versa)
              </p>
            </div>
            <button
              onClick={() => onOpenDecision(1)}
              className="text-xs font-semibold text-[#16A34A] hover:underline flex items-center gap-1"
            >
              <span>Inspect 18th Over Pathirana</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="h-64">
            {trend.length > 0 ? (
              <Line data={lineData} options={lineOptions} />
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                No match data matches the selected filters.
              </div>
            )}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="mb-4">
            <h2 className="text-sm font-bold text-slate-900">
              Season Comparison
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Multi-season process vs execution trajectory
            </p>
          </div>
          <div className="h-64">
            {seasons.length > 0 ? (
              <Bar data={barData} options={barOptions} />
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                No season comparison data.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Matches Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Recent Rated Matches</h2>
            <p className="text-xs text-slate-500">
              Click any fixture to review phase cards and decision-by-decision breakdowns
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Match</th>
                <th className="py-3 px-4">Competition</th>
                <th className="py-3 px-4">Captain</th>
                <th className="py-3 px-4">Result</th>
                <th className="py-3 px-4">Decision</th>
                <th className="py-3 px-4">Execution</th>
                <th className="py-3 px-4">Luck</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-sm">
              {(data?.recent_matches || []).map((m) => (
                <tr
                  key={m.id}
                  onClick={() => onOpenMatch(m.id)}
                  className="hover:bg-emerald-50/40 cursor-pointer transition-colors"
                >
                  <td className="py-3.5 px-4">
                    <div className="font-semibold text-slate-900">
                      {m.home_short} vs {m.away_short}
                    </div>
                    <div className="text-xs text-slate-500">
                      {m.code} · {m.match_date}
                    </div>
                  </td>
                  <td className="py-3.5 px-4 text-xs text-slate-600">
                    <div>{m.competition}</div>
                    <div className="text-slate-400">Season {m.season}</div>
                  </td>
                  <td className="py-3.5 px-4">
                    <div className="font-medium text-slate-800">{m.captain}</div>
                    <div className="text-xs text-slate-500">{m.focus_team}</div>
                  </td>
                  <td className="py-3.5 px-4 text-xs font-medium text-slate-700">
                    <div>{m.result_summary}</div>
                    <div className="text-slate-400">
                      {m.home_score} / {m.away_score}
                    </div>
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={m.avg_decision_score} type="decision" />
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={m.avg_execution_score} type="execution" />
                  </td>
                  <td className="py-3.5 px-4">
                    <ScorePill score={m.avg_luck_score} type="luck" />
                  </td>
                  <td
                    className="py-3.5 px-4 text-right space-x-2"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      onClick={() => onOpenMatch(m.id)}
                      className="px-2.5 py-1.5 text-xs font-semibold rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 transition"
                    >
                      Review
                    </button>
                    <button
                      onClick={() => onOpenReport(m.id)}
                      className="px-2.5 py-1.5 text-xs font-semibold rounded-lg bg-emerald-50 text-[#16A34A] hover:bg-emerald-100 transition"
                    >
                      Report
                    </button>
                  </td>
                </tr>
              ))}
              {!loading && (data?.recent_matches || []).length === 0 && (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-sm text-slate-400">
                    No matches match the current filters.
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
