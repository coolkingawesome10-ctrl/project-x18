import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Edit3,
  Film,
  Gauge,
  MessageSquarePlus,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import { api, ROLES } from "../api";
import {
  confidenceBadgeClass,
  DecisionStatusLabel,
  ExecutionStatusLabel,
  ScorePill,
} from "../components/ScoreBadges";

export default function DecisionDetail({
  decisionId,
  role,
  onBackToMatch,
  onOpenMatch,
}) {
  const [decision, setDecision] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Video clip placeholder interactive state
  const [playing, setPlaying] = useState(false);
  const [selectedBall, setSelectedBall] = useState(null);

  // Coach Notes state
  const [noteText, setNoteText] = useState("");
  const [noteSubmitting, setNoteSubmitting] = useState(false);
  const [noteFeedback, setNoteFeedback] = useState("");

  // Override Modal state
  const [overrideOpen, setOverrideOpen] = useState(false);
  const [overrideScore, setOverrideScore] = useState(78);
  const [overrideReason, setOverrideReason] = useState("");
  const [overrideSubmitting, setOverrideSubmitting] = useState(false);
  const [overrideError, setOverrideError] = useState("");

  const roleInfo = ROLES[role] || ROLES.Analyst;

  useEffect(() => {
    if (!decisionId) return;
    let active = true;
    setLoading(true);
    setError("");
    api
      .getDecisionDetail(decisionId)
      .then((res) => {
        if (active) {
          setDecision(res.decision);
          setOverrideScore(res.decision.decision_score);
          setOverrideReason(res.decision.override_reason || "");
          setSelectedBall(res.decision.deliveries?.[0]?.ball_number || null);
          setPlaying(false);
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
  }, [decisionId]);

  const handleNoteSubmit = async (e) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setNoteSubmitting(true);
    setNoteFeedback("");
    try {
      const res = await api.addCoachNote(
        decision.id,
        {
          author_name: roleInfo.userName,
          author_role: roleInfo.label,
          note_text: noteText.trim(),
        },
        role
      );
      setDecision(res.decision);
      setNoteText("");
      setNoteFeedback("Coach note saved.");
    } catch (err) {
      setNoteFeedback(err.message);
    } finally {
      setNoteSubmitting(false);
    }
  };

  const handleOverrideSubmit = async (e) => {
    e.preventDefault();
    setOverrideSubmitting(true);
    setOverrideError("");
    try {
      const res = await api.overrideDecision(
        decision.id,
        {
          decision_score: Number(overrideScore),
          override_reason: overrideReason.trim(),
          override_by: roleInfo.userName,
          override_role: roleInfo.label,
        },
        role
      );
      setDecision(res.decision);
      setOverrideOpen(false);
    } catch (err) {
      setOverrideError(err.message);
    } finally {
      setOverrideSubmitting(false);
    }
  };

  const handleResetOverride = async () => {
    try {
      const res = await api.resetOverride(decision.id, role);
      setDecision(res.decision);
      setOverrideScore(res.decision.decision_score);
      setOverrideReason("");
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-sm text-slate-500">
        Loading decision autopsy...
      </div>
    );
  }

  if (error || !decision) {
    return (
      <div className="p-5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
        {error || "Decision not found."}
      </div>
    );
  }

  const deliveries = decision.deliveries || [];
  const alternatives = decision.alternatives || [];
  const notes = decision.notes || [];

  return (
    <div className="space-y-6">
      {/* Top Navigation & Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <button
            onClick={() => onBackToMatch(decision.match_id)}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-[#16A34A] mb-2 transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>
              Back to Match Review ({decision.match.code} · {decision.match.home_short} vs{" "}
              {decision.match.away_short})
            </span>
          </button>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#0F172A] text-white">
              Over {decision.over_num} ({decision.ball_ref})
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-700">
              {decision.phase} · {decision.decision_type}
            </span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 mt-1.5">
            {decision.title}
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Actor: <strong className="text-slate-700">{decision.actor}</strong> · Actual Outcome:{" "}
            <strong className="text-slate-700">{decision.actual_outcome}</strong>
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          {roleInfo.canWrite && (
            <button
              onClick={() => {
                setOverrideScore(decision.decision_score);
                setOverrideReason(decision.override_reason || "");
                setOverrideError("");
                setOverrideOpen(true);
              }}
              className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 transition shadow-sm"
            >
              <Edit3 className="w-3.5 h-3.5" />
              <span>Override Decision Score</span>
            </button>
          )}
        </div>
      </div>

      {/* Traditional View vs X18 Separation Banner */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center shrink-0 mt-0.5">
            <AlertTriangle className="w-4 h-4" />
          </div>
          <div>
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
              Result-Biased Traditional Review
            </div>
            <div className="text-sm font-medium text-slate-800">
              {decision.traditional_view}
            </div>
          </div>
        </div>
        <div className="md:text-right border-t md:border-t-0 pt-2 md:pt-0 border-slate-100">
          <div className="text-[11px] font-bold uppercase tracking-wider text-[#16A34A]">
            X18 Evidence Verdict
          </div>
          <div className="text-sm font-semibold text-slate-900">
            {DecisionStatusLabel(decision.decision_score)} ·{" "}
            {ExecutionStatusLabel(decision.execution_score)} · {decision.luck_label} Luck
          </div>
        </div>
      </div>

      {/* Override Audit Banner (if overridden) */}
      {decision.is_overridden && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <ShieldAlert className="w-4 h-4 text-amber-700 mt-0.5 shrink-0" />
            <div className="text-xs text-amber-900">
              <div className="font-bold">
                Coach/Analyst Override Active: {decision.original_decision_score} →{" "}
                {decision.decision_score}/100
              </div>
              <div className="mt-0.5">
                <strong>Context:</strong> {decision.override_reason} —{" "}
                <span className="opacity-80">
                  by {decision.override_by} ({decision.override_role})
                </span>
              </div>
            </div>
          </div>
          {roleInfo.canWrite && (
            <button
              onClick={handleResetOverride}
              className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-semibold bg-white border border-amber-300 text-amber-900 rounded-lg hover:bg-amber-100 transition shrink-0"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Restore Model Score ({decision.original_decision_score})</span>
            </button>
          )}
        </div>
      )}

      {/* 4 Separate Score Cards */}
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
              {decision.decision_score}
            </span>
            <span className="text-xs text-slate-400">/ 100</span>
            {decision.is_overridden && (
              <span className="text-[11px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full">
                Model: {decision.original_decision_score}
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            {DecisionStatusLabel(decision.decision_score)} (pre-decision only)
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
              {decision.execution_score}
            </span>
            <span className="text-xs text-slate-400">/ 100</span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            {ExecutionStatusLabel(decision.execution_score)} vs stated plan
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Luck
            </span>
            <span className="w-8 h-8 rounded-lg bg-violet-50 text-violet-600 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900">
              {decision.luck_score > 0 ? "+" : ""}
              {decision.luck_score}
            </span>
            <span className="text-xs font-semibold text-violet-700 bg-violet-50 px-2 py-0.5 rounded-full">
              {decision.luck_label}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            Uncontrolled edges, drops & miscues
          </p>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Confidence
            </span>
            <span className="w-8 h-8 rounded-lg bg-slate-100 text-slate-700 flex items-center justify-center">
              <Gauge className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-slate-900">
              {decision.confidence_score}%
            </span>
            <span
              className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${confidenceBadgeClass(
                decision.confidence_label
              )}`}
            >
              {decision.confidence_label}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1.5">
            Honest uncertainty & sample strength
          </p>
        </div>
      </div>

      {/* Pre-Decision Explanation & Video Clip Placeholder */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Frozen Situation & Pre-Decision Explanation */}
        <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <h2 className="text-sm font-bold text-slate-900">
                Pre-Decision Snapshot & Explanation
              </h2>
              <p className="text-xs text-slate-500">
                Frozen at the moment the call was made — zero hindsight data used
              </p>
            </div>
            <span className="text-xs font-semibold text-slate-600 bg-slate-100 px-2.5 py-1 rounded-md">
              Win Prob Swing: {decision.win_prob_swing > 0 ? "+" : ""}
              {decision.win_prob_swing}%
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
              <div className="text-slate-400 font-semibold uppercase text-[10px]">
                Match State Before Call
              </div>
              <div className="font-semibold text-slate-900 mt-0.5">
                {decision.situation_score}
              </div>
              <div className="text-slate-600 mt-0.5">{decision.situation_need}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
              <div className="text-slate-400 font-semibold uppercase text-[10px]">
                Batters at Crease
              </div>
              <div className="font-semibold text-slate-900 mt-0.5">
                {decision.batters_at_crease}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-100 sm:col-span-2">
              <div className="text-slate-400 font-semibold uppercase text-[10px]">
                Available Options at That Moment
              </div>
              <div className="font-medium text-slate-800 mt-0.5">
                {decision.available_bowlers}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-emerald-50/70 border border-emerald-200 sm:col-span-2">
              <div className="text-emerald-800 font-bold uppercase text-[10px]">
                Team's Stated Plan
              </div>
              <div className="font-semibold text-emerald-950 mt-0.5">
                "{decision.stated_plan}"
              </div>
            </div>
          </div>

          <div className="space-y-2 pt-1">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Why This Decision Score?
            </h3>
            <p className="text-sm text-slate-700 leading-relaxed">
              {decision.pre_decision_explanation}
            </p>
          </div>

          <div className="p-3.5 rounded-lg bg-slate-900 text-slate-100 text-xs leading-relaxed">
            <span className="font-bold text-emerald-400 uppercase tracking-wider mr-1.5">
              Lesson & Next Action:
            </span>
            {decision.lesson}
          </div>
        </div>

        {/* Video Clip Placeholder */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <Film className="w-4 h-4 text-[#16A34A]" />
                <span>Linked Video Clip</span>
              </h2>
              <span className="text-[11px] font-medium text-slate-500">
                {decision.video_duration}
              </span>
            </div>

            <div className="rounded-xl bg-[#0F172A] text-white p-4 aspect-video flex flex-col justify-between relative overflow-hidden border border-slate-800">
              <div className="flex items-center justify-between text-[11px] text-slate-300">
                <span className="px-2 py-0.5 rounded bg-slate-800 font-mono">
                  {selectedBall ? `Ball ${selectedBall}` : decision.ball_ref}
                </span>
                <span className="text-emerald-400 font-semibold">
                  {playing ? "PLAYING PREVIEW" : "CLIP READY"}
                </span>
              </div>

              <div className="text-center my-3">
                <button
                  onClick={() => setPlaying((p) => !p)}
                  className="w-12 h-12 rounded-full bg-[#16A34A] hover:bg-emerald-500 text-white inline-flex items-center justify-center shadow-lg transition"
                  aria-label={playing ? "Pause clip preview" : "Play clip preview"}
                >
                  {playing ? (
                    <Pause className="w-5 h-5" />
                  ) : (
                    <Play className="w-5 h-5 ml-0.5" />
                  )}
                </button>
                <div className="text-xs font-semibold text-white mt-2.5">
                  {decision.video_clip_title}
                </div>
                <div className="text-[11px] text-slate-400 mt-0.5">
                  {decision.video_timestamps}
                </div>
              </div>

              <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                <div
                  className={`h-full bg-[#16A34A] transition-all duration-500 ${
                    playing ? "w-2/3" : "w-1/3"
                  }`}
                />
              </div>
            </div>
          </div>

          <div className="mt-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-2">
              Jump to Delivery Marker
            </div>
            <div className="flex flex-wrap gap-1.5">
              {deliveries.map((dlv) => (
                <button
                  key={dlv.id}
                  onClick={() => {
                    setSelectedBall(dlv.ball_number);
                    setPlaying(true);
                  }}
                  className={`px-2.5 py-1 rounded-md text-xs font-semibold border transition ${
                    selectedBall === dlv.ball_number
                      ? "bg-[#16A34A] border-[#16A34A] text-white"
                      : "bg-slate-50 border-slate-200 text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {dlv.ball_number}
                </button>
              ))}
            </div>
            <p className="text-[11px] text-slate-400 mt-2">
              Simulated video timeline linked to tagged ball-by-ball deliveries.
            </p>
          </div>
        </div>
      </div>

      {/* Realistic Alternatives Comparison List */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <div className="mb-4">
          <h2 className="text-sm font-bold text-slate-900">
            Realistic Alternatives Comparison (Simulated Pre-Decision)
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Only bowlers/options genuinely available and fit at that moment are simulated
          </p>
        </div>

        <div className="space-y-3">
          {alternatives.map((alt) => (
            <div
              key={alt.id}
              className={`rounded-xl p-4 border flex flex-col md:flex-row md:items-center justify-between gap-4 ${
                alt.is_chosen
                  ? "bg-emerald-50/50 border-emerald-300"
                  : "bg-slate-50/70 border-slate-200"
              }`}
            >
              <div className="space-y-1 flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-slate-900">
                    {alt.option_name}
                  </span>
                  {alt.is_chosen && (
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#16A34A] text-white">
                      CHOSEN CALL
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-600">{alt.matchup_note}</p>
              </div>

              <div className="flex flex-wrap items-center gap-5 shrink-0 text-xs">
                <div>
                  <div className="text-slate-400">Exp. Runs</div>
                  <div className="font-bold text-slate-900 text-sm">
                    {alt.expected_runs}
                  </div>
                </div>
                <div>
                  <div className="text-slate-400">Sim Win Prob</div>
                  <div className="font-bold text-slate-900 text-sm">
                    {alt.win_prob_pct}%
                  </div>
                </div>
                <div className="w-32">
                  <div className="flex justify-between mb-1">
                    <span className="text-slate-400">Option Rating</span>
                    <span className="font-bold text-slate-900">
                      {alt.projected_score}/100
                    </span>
                  </div>
                  <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        alt.is_chosen ? "bg-[#16A34A]" : "bg-slate-500"
                      }`}
                      style={{ width: `${alt.projected_score}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Ball-by-Ball Execution & Luck Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-bold text-slate-900">
            Ball-by-Ball Execution & Luck Breakdown
          </h2>
          <p className="text-xs text-slate-500">
            Separates whether deliveries hit the stated plan from edges, miscues, and luck events
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <th className="py-3 px-4">Ball</th>
                <th className="py-3 px-4">Matchup</th>
                <th className="py-3 px-4">Planned Delivery</th>
                <th className="py-3 px-4">Actual Line & Length</th>
                <th className="py-3 px-4">Speed</th>
                <th className="py-3 px-4">Result</th>
                <th className="py-3 px-4">Execution</th>
                <th className="py-3 px-4">Luck Event</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {deliveries.map((dlv) => (
                <tr
                  key={dlv.id}
                  className={
                    selectedBall === dlv.ball_number ? "bg-emerald-50/40" : ""
                  }
                >
                  <td className="py-3 px-4 font-bold text-slate-900">
                    {dlv.ball_number}
                  </td>
                  <td className="py-3 px-4 text-slate-700">
                    {dlv.bowler} → {dlv.batter}
                  </td>
                  <td className="py-3 px-4 text-slate-600">{dlv.planned_delivery}</td>
                  <td className="py-3 px-4 font-medium text-slate-800">
                    {dlv.actual_line_length}
                  </td>
                  <td className="py-3 px-4 text-slate-600">{dlv.speed_kph} kph</td>
                  <td className="py-3 px-4 font-bold text-slate-900">
                    {dlv.is_wicket ? "WICKET" : `${dlv.runs_conceded} run${dlv.runs_conceded === 1 ? "" : "s"}`}
                  </td>
                  <td className="py-3 px-4">
                    <ScorePill
                      score={dlv.execution_rating}
                      type="execution"
                      label={dlv.execution_verdict}
                    />
                  </td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-2">
                      <ScorePill score={dlv.luck_delta} type="luck" />
                      <span className="text-slate-600">{dlv.luck_event}</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Coach Notes Form & Thread */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <MessageSquarePlus className="w-4 h-4 text-[#16A34A]" />
              <span>Coach & Analyst Notes</span>
            </h2>
            <p className="text-xs text-slate-500">
              Capture dressing-room reasoning, bowler fitness context, and drill follow-ups
            </p>
          </div>
          <span className="text-xs font-semibold text-slate-500">
            {notes.length} {notes.length === 1 ? "note" : "notes"}
          </span>
        </div>

        <form onSubmit={handleNoteSubmit} className="space-y-2.5">
          <textarea
            rows={3}
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            disabled={!roleInfo.canWrite || noteSubmitting}
            placeholder={
              roleInfo.canWrite
                ? `Add note as ${roleInfo.userName} (${roleInfo.label})...`
                : "Viewer role is read-only. Switch to Coach, Analyst, or Admin in the sidebar to add notes."
            }
            className="w-full px-3.5 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30 focus:border-[#16A34A] disabled:opacity-60"
          />
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500">{noteFeedback}</span>
            <button
              type="submit"
              disabled={!roleInfo.canWrite || noteSubmitting || !noteText.trim()}
              className="px-4 py-2 text-xs font-semibold bg-[#16A34A] text-white rounded-lg hover:bg-emerald-700 disabled:opacity-50 transition"
            >
              {noteSubmitting ? "Saving..." : "Save Coach Note"}
            </button>
          </div>
        </form>

        <div className="space-y-2.5 pt-2 border-t border-slate-100">
          {notes.map((n) => (
            <div
              key={n.id}
              className="p-3.5 rounded-lg bg-slate-50 border border-slate-100"
            >
              <div className="flex items-center justify-between text-xs mb-1">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-slate-900">{n.author_name}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-100 text-emerald-800">
                    {n.author_role}
                  </span>
                </div>
                <span className="text-[11px] text-slate-400">
                  {new Date(n.created_at).toLocaleString()}
                </span>
              </div>
              <p className="text-sm text-slate-700">{n.note_text}</p>
            </div>
          ))}
          {notes.length === 0 && (
            <p className="text-xs text-slate-400">No coach notes added for this decision yet.</p>
          )}
        </div>
      </div>

      {/* Score Override Modal */}
      {overrideOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Coach / Analyst Score Override
                </h3>
                <p className="text-xs text-slate-500">
                  Add dressing-room or fitness context the model cannot see
                </p>
              </div>
              <button
                onClick={() => setOverrideOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleOverrideSubmit} className="space-y-4">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between text-xs">
                <span className="text-slate-600">Original Model Score</span>
                <span className="font-bold text-slate-900">
                  {decision.original_decision_score} / 100
                </span>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Adjusted Decision Quality Score (0–100):{" "}
                  <span className="text-[#16A34A] font-bold">{overrideScore}</span>
                </label>
                <div className="flex items-center gap-3">
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={overrideScore}
                    onChange={(e) => setOverrideScore(Number(e.target.value))}
                    className="flex-1 accent-[#16A34A]"
                  />
                  <input
                    type="number"
                    min={0}
                    max={100}
                    value={overrideScore}
                    onChange={(e) => setOverrideScore(Number(e.target.value))}
                    className="w-20 px-2.5 py-1.5 text-sm font-bold border border-slate-200 rounded-lg text-center"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Override Context / Reasoning (Required)
                </label>
                <textarea
                  rows={3}
                  required
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="e.g., Deshpande was carrying a side tightness, making Pathirana the only fit death pace option..."
                  className="w-full px-3 py-2 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#16A34A]/30"
                />
              </div>

              {overrideError && (
                <div className="text-xs text-rose-600 font-medium">{overrideError}</div>
              )}

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => setOverrideOpen(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-600 bg-slate-100 rounded-lg hover:bg-slate-200"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={overrideSubmitting}
                  className="px-4 py-2 text-xs font-semibold text-white bg-[#16A34A] rounded-lg hover:bg-emerald-700 disabled:opacity-50"
                >
                  {overrideSubmitting ? "Applying..." : "Apply Override"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
