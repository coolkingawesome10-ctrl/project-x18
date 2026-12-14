import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  ChevronRight,
  Download,
  FileSpreadsheet,
  FileText,
  Gauge,
  Save,
  Sparkles,
  Target,
} from "lucide-react";
import { api, ROLES } from "../api";
import { ScorePill } from "../components/ScoreBadges";

export default function PostMatchReport({
  matchId,
  matchesList,
  role,
  onSelectMatch,
  onOpenDecision,
}) {
  const [report, setReport] = useState(null);
  const [summaryText, setSummaryText] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [error, setError] = useState("");

  const roleInfo = ROLES[role] || ROLES.Analyst;

  useEffect(() => {
    if (!matchId) return;
    let active = true;
    setLoading(true);
    setError("");
    setSaveMessage("");
    api
      .getPostMatchReport(matchId)
      .then((res) => {
        if (active) {
          setReport(res);
          setSummaryText(res.executive_summary || "");
        }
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
  }, [matchId]);

  const handleSaveSummary = async () => {
    if (!summaryText.trim()) return;
    setSaving(true);
    setSaveMessage("");
    try {
      const res = await api.updatePostMatchReport(
        matchId,
        {
          executive_summary: summaryText.trim(),
          updated_by: `${roleInfo.userName} (${roleInfo.label})`,
        },
        role
      );
      setReport((prev) => ({
        ...prev,
        executive_summary: res.executive_summary,
        executive_updated_by: res.executive_updated_by,
        executive_updated_at: res.executive_updated_at,
      }));
      setSaveMessage("Executive summary saved.");
    } catch (err) {
      setSaveMessage(err.message);
    } finally {
      setSaving(false);
    }
  };

  const match = report?.match;
  const topDecisions = report?.top_decisions || [];

  return (
    <div className="space-y-6">
      {/* Header & Actions */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Post-Match Report
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            30-minute coaching panel debrief: top influential calls, separated ratings, and exportable PDF brief.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Select Match Report"
            value={matchId || ""}
            onChange={(e) => onSelectMatch(Number(e.target.value))}
            className="px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg text-slate-800 focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
          >
            {matchesList.map((m) => (
              <option key={m.id} value={m.id}>
                {m.code} · {m.home_short} vs {m.away_short} ({m.season})
              </option>
            ))}
          </select>

          {match && (
            <>
              <a
                href={api.csvExportUrl({ match_id: match.id })}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg text-slate-700 hover:bg-slate-50 transition"
              >
                <Download className="w-3.5 h-3.5 text-slate-500" />
                <span>CSV</span>
              </a>
              <a
                href={api.excelExportUrl({ match_id: match.id })}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-xs font-semibold bg-white border border-slate-200 rounded-lg text-slate-700 hover:bg-slate-50 transition"
              >
                <FileSpreadsheet className="w-3.5 h-3.5 text-slate-500" />
                <span>Excel</span>
              </a>
              <a
                href={api.pdfReportUrl(match.id)}
                className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 transition shadow-sm"
              >
                <FileText className="w-3.5 h-3.5" />
                <span>Download PDF</span>
              </a>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
          {error}
        </div>
      )}

      {/* Overall Match Scores */}
      {match && (
        <>
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 pb-4 border-b border-slate-100">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  {match.code} · {match.competition} · {match.match_date}
                </div>
                <h2 className="text-lg font-bold text-slate-900 mt-0.5">
                  {match.home_team} ({match.home_score}) vs {match.away_team} ({match.away_score})
                </h2>
              </div>
              <div className="text-right">
                <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#0F172A] text-white">
                  {match.result_summary}
                </span>
                <div className="text-xs text-slate-500 mt-1">
                  Captain: <strong className="text-slate-700">{match.captain}</strong>
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 pt-4">
              <div className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200">
                <div className="flex items-center justify-between text-xs font-semibold text-emerald-800">
                  <span>Overall Decision Quality</span>
                  <CheckCircle2 className="w-4 h-4 text-[#16A34A]" />
                </div>
                <div className="text-3xl font-bold text-[#16A34A] mt-2">
                  {match.avg_decision_score}
                  <span className="text-xs font-normal text-emerald-700"> / 100</span>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-sky-50/60 border border-sky-200">
                <div className="flex items-center justify-between text-xs font-semibold text-sky-800">
                  <span>Overall Execution Quality</span>
                  <Target className="w-4 h-4 text-sky-600" />
                </div>
                <div className="text-3xl font-bold text-slate-900 mt-2">
                  {match.avg_execution_score}
                  <span className="text-xs font-normal text-sky-700"> / 100</span>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-violet-50/60 border border-violet-200">
                <div className="flex items-center justify-between text-xs font-semibold text-violet-800">
                  <span>Net Match Luck</span>
                  <Sparkles className="w-4 h-4 text-violet-600" />
                </div>
                <div className="text-3xl font-bold text-slate-900 mt-2">
                  {match.avg_luck_score > 0 ? "+" : ""}
                  {match.avg_luck_score}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                  <span>Model Confidence</span>
                  <Gauge className="w-4 h-4 text-slate-600" />
                </div>
                <div className="text-3xl font-bold text-slate-900 mt-2">
                  {match.avg_confidence_score}%
                </div>
              </div>
            </div>
          </div>

          {/* Editable Executive Summary */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-bold text-slate-900">
                  Executive Summary (Coaching Panel Debrief)
                </h2>
                <p className="text-xs text-slate-500">
                  Last updated by <strong>{report.executive_updated_by}</strong>
                  {report.executive_updated_at
                    ? ` · ${new Date(report.executive_updated_at).toLocaleString()}`
                    : ""}
                </p>
              </div>

              <button
                onClick={handleSaveSummary}
                disabled={!roleInfo.canWrite || saving}
                className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 disabled:opacity-50 transition shadow-sm"
              >
                <Save className="w-3.5 h-3.5" />
                <span>{saving ? "Saving..." : "Save Summary"}</span>
              </button>
            </div>

            <textarea
              rows={4}
              value={summaryText}
              onChange={(e) => setSummaryText(e.target.value)}
              disabled={!roleInfo.canWrite}
              className="w-full px-4 py-3 text-sm bg-slate-50 border border-slate-200 rounded-xl leading-relaxed focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] disabled:opacity-70"
            />
            {!roleInfo.canWrite && (
              <p className="text-xs text-slate-500">
                Viewer role is read-only. Switch to Coach, Analyst, or Admin in the sidebar to edit and save.
              </p>
            )}
            {saveMessage && (
              <p className="text-xs font-semibold text-[#16A34A]">{saveMessage}</p>
            )}
          </div>

          {/* Top 5 Influential Decisions */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200">
              <h2 className="text-sm font-bold text-slate-900">
                Top {topDecisions.length} Influential Decisions
              </h2>
              <p className="text-xs text-slate-500">
                Ranked by win-probability swing — showing why process and result often diverge
              </p>
            </div>

            <div className="divide-y divide-slate-100">
              {loading ? (
                <div className="p-8 text-center text-sm text-slate-400">
                  Loading influential decisions...
                </div>
              ) : (
                topDecisions.map((d, idx) => (
                  <div
                    key={d.id}
                    className="p-5 hover:bg-slate-50/70 transition flex flex-col lg:flex-row lg:items-center justify-between gap-4"
                  >
                    <div className="space-y-1.5 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="w-6 h-6 rounded-full bg-[#0F172A] text-white text-xs font-bold inline-flex items-center justify-center">
                          {idx + 1}
                        </span>
                        <span className="text-xs font-semibold text-slate-500">
                          Over {d.over_num} · {d.phase} · {d.decision_type}
                        </span>
                        <span className="text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                          Win Prob Swing: {d.win_prob_swing > 0 ? "+" : ""}
                          {d.win_prob_swing}%
                        </span>
                      </div>
                      <h3 className="text-sm font-bold text-slate-900">{d.title}</h3>
                      <p className="text-xs text-slate-500">
                        <strong>Traditional View:</strong> {d.traditional_view}
                      </p>
                      <p className="text-xs text-emerald-800 bg-emerald-50/70 border border-emerald-100 px-3 py-1.5 rounded-lg inline-block">
                        <strong>Lesson:</strong> {d.lesson}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2.5 shrink-0">
                      <div className="text-center px-2">
                        <div className="text-[10px] uppercase text-slate-400 mb-1">
                          Decision
                        </div>
                        <ScorePill score={d.decision_score} type="decision" />
                      </div>
                      <div className="text-center px-2">
                        <div className="text-[10px] uppercase text-slate-400 mb-1">
                          Execution
                        </div>
                        <ScorePill score={d.execution_score} type="execution" />
                      </div>
                      <div className="text-center px-2">
                        <div className="text-[10px] uppercase text-slate-400 mb-1">
                          Luck
                        </div>
                        <ScorePill score={d.luck_score} type="luck" />
                      </div>
                      <button
                        onClick={() => onOpenDecision(d.id)}
                        className="inline-flex items-center gap-1 px-3 py-2 text-xs font-semibold bg-slate-100 hover:bg-slate-200 text-slate-800 rounded-lg transition ml-2"
                      >
                        <span>Autopsy</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
