import React from "react";

export function decisionBadgeClass(score) {
  if (score >= 75) return "bg-emerald-50 text-emerald-700 border-emerald-200";
  if (score >= 55) return "bg-amber-50 text-amber-700 border-amber-200";
  return "bg-rose-50 text-rose-700 border-rose-200";
}

export function executionBadgeClass(score) {
  if (score >= 75) return "bg-sky-50 text-sky-700 border-sky-200";
  if (score >= 55) return "bg-amber-50 text-amber-700 border-amber-200";
  return "bg-rose-50 text-rose-700 border-rose-200";
}

export function luckBadgeClass(score) {
  if (score > 5) return "bg-teal-50 text-teal-700 border-teal-200";
  if (score < -5) return "bg-violet-50 text-violet-700 border-violet-200";
  return "bg-slate-100 text-slate-700 border-slate-200";
}

export function confidenceBadgeClass(label) {
  if (label === "High") return "bg-emerald-50 text-emerald-700 border-emerald-200";
  if (label === "Medium") return "bg-amber-50 text-amber-700 border-amber-200";
  return "bg-slate-100 text-slate-600 border-slate-200";
}

export function ScorePill({ score, suffix = "/100", type = "decision", label }) {
  const cls =
    type === "decision"
      ? decisionBadgeClass(score)
      : type === "execution"
      ? executionBadgeClass(score)
      : luckBadgeClass(score);

  const formatted =
    type === "luck" ? `${score > 0 ? "+" : ""}${score}` : `${score}${suffix}`;

  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}
    >
      <span>{formatted}</span>
      {label ? <span className="font-normal opacity-85">· {label}</span> : null}
    </span>
  );
}

export function DecisionStatusLabel(score) {
  if (score >= 80) return "Strong Process";
  if (score >= 70) return "Good Process";
  if (score >= 55) return "Marginal / Close";
  return "Process Flaw";
}

export function ExecutionStatusLabel(score) {
  if (score >= 80) return "Clinical Execution";
  if (score >= 65) return "Solid Execution";
  if (score >= 50) return "Mixed Execution";
  return "Poor Execution";
}
