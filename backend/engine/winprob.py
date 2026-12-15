import argparse
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from engine.outcome_model import PHASE_TO_ID, split_by_season
from engine.state import MAX_INNINGS_LEGAL_BALLS, MatchState, get_phase, is_legal_delivery
from models import Delivery, Match, db

WINPROB_FEATURE_NAMES: tuple[str, ...] = (
    "runs_required",
    "balls_left",
    "wickets_in_hand",
    "required_run_rate",
    "innings",
    "phase_id",
    "batting_team_strength",
)

WINPROB_VERSION = "x18-winprob-v1.0.0"
DEFAULT_WINPROB_ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "winprob_model_v1.pkl"
DEFAULT_CALIBRATION_PNG = Path(__file__).resolve().parent / "reports" / "winprob_calibration.png"

_CACHED_WINPROB_MODEL: Optional["WinProbModel"] = None


def _compute_rrr(runs_required: float, balls_left: float) -> float:
    if runs_required <= 0.0:
        return 0.0
    overs_left = max(1.0 / 6.0, balls_left / 6.0)
    return float(min(60.0, runs_required / overs_left))


def _infer_chasing_team_and_label(match: Match, inn2_rows: list[Any]) -> tuple[str, Optional[int]]:
    """Determine chasing team name and binary win label (1=chase won, 0=chase lost, None=exclude)."""
    res = (match.result_summary or "").lower()
    if "no result" in res or "abandoned" in res or "unavailable" in res or "tie" in res:
        return match.away_team, None

    # Identify chasing team from score/winner text or team names
    if "wickets" in res and "won" in res:
        winner = match.result_summary.split(" won")[0].strip()
        return winner, 1
    if "runs" in res and "won" in res:
        winner = match.result_summary.split(" won")[0].strip()
        chasing = match.away_team if winner == match.home_team else match.home_team
        return chasing, 0

    return match.away_team, None


def build_winprob_dataframe(session=None, source: str = "engine") -> pd.DataFrame:
    """Build innings-2 chase dataset with strictly pre-delivery features and zero-leakage team strength."""
    sess = session or db.session
    matches: list[Match] = (
        sess.query(Match)
        .filter(Match.source == source)
        .order_by(Match.match_date.asc(), Match.id.asc())
        .all()
    )
    if not matches:
        return pd.DataFrame()

    all_deliveries = (
        sess.query(
            Delivery.match_id,
            Delivery.innings,
            Delivery.over,
            Delivery.ball,
            Delivery.runs_batter,
            Delivery.runs_extras,
            Delivery.extras_type,
            Delivery.is_wicket,
            Delivery.wicket_kind,
        )
        .join(Match, Delivery.match_id == Match.id)
        .filter(Match.source == source, Delivery.innings.in_([1, 2]))
        .order_by(Delivery.match_id.asc(), Delivery.innings.asc(), Delivery.over.asc(), Delivery.ball.asc())
        .all()
    )

    by_match_inn: dict[tuple[int, int], list[Any]] = {}
    for d in all_deliveries:
        by_match_inn.setdefault((d.match_id, d.innings), []).append(d)

    # Expanding-window historical team batting strength (win rate in prior matches only -> zero leakage)
    prior_wins: dict[str, int] = {}
    prior_games: dict[str, int] = {}
    prior_alpha = 8.0

    records: list[dict[str, Any]] = []
    for m in matches:
        inn1 = by_match_inn.get((m.id, 1), [])
        inn2 = by_match_inn.get((m.id, 2), [])
        if not inn1 or not inn2:
            continue

        chasing_team, chase_won = _infer_chasing_team_and_label(m, inn2)
        if chase_won is None:
            continue

        # Team strength proxy strictly from matches chronologically BEFORE match `m`
        g_prior = prior_games.get(chasing_team, 0)
        w_prior = prior_wins.get(chasing_team, 0)
        team_strength = float((w_prior + prior_alpha * 0.5) / (g_prior + prior_alpha))

        inn1_total = sum((d.runs_batter or 0) + (d.runs_extras or 0) for d in inn1)
        target = inn1_total + 1

        score = 0
        wickets = 0
        legal_balls = 0

        for d in inn2:
            balls_left = max(0, MAX_INNINGS_LEGAL_BALLS - legal_balls)
            runs_required = float(max(0, target - score))
            wickets_in_hand = float(max(0, 10 - wickets))
            rrr = _compute_rrr(runs_required, float(balls_left))
            phase = get_phase(d.over)

            records.append(
                {
                    "match_id": m.id,
                    "season": str(m.season),
                    "match_date": m.match_date,
                    "batting_team": chasing_team,
                    "runs_required": runs_required,
                    "balls_left": float(balls_left),
                    "wickets_in_hand": wickets_in_hand,
                    "required_run_rate": rrr,
                    "innings": 2.0,
                    "phase": phase,
                    "phase_id": float(PHASE_TO_ID[phase]),
                    "batting_team_strength": team_strength,
                    "chase_won": int(chase_won),
                }
            )

            score += int(d.runs_batter or 0) + int(d.runs_extras or 0)
            if d.is_wicket and d.wicket_kind != "retired hurt":
                wickets += 1
            if is_legal_delivery(d.extras_type):
                legal_balls += 1

        # Update expanding historical record AFTER recording match m's states
        winner_name = (m.result_summary or "").split(" won")[0].strip() if " won" in (m.result_summary or "") else ""
        for t in (m.home_team, m.away_team):
            prior_games[t] = prior_games.get(t, 0) + 1
            if winner_name and t == winner_name:
                prior_wins[t] = prior_wins.get(t, 0) + 1

    return pd.DataFrame.from_records(records)


def compute_team_strength_map(train_df: pd.DataFrame, prior_alpha: float = 8.0) -> dict[str, float]:
    """Compute Bayesian-smoothed team strength lookup strictly from training matches."""
    if train_df.empty or "batting_team" not in train_df.columns:
        return {}
    match_outcomes = train_df.drop_duplicates(subset=["match_id"])[["batting_team", "chase_won"]]
    strengths: dict[str, float] = {}
    for team, grp in match_outcomes.groupby("batting_team"):
        n = float(len(grp))
        wins = float(grp["chase_won"].sum())
        strengths[str(team)] = float((wins + prior_alpha * 0.5) / (n + prior_alpha))
    return strengths


def state_to_winprob_features(
    state: MatchState,
    team_strength: float = 0.5,
) -> np.ndarray:
    """Extract strictly pre-delivery feature vector from MatchState."""
    runs_req = float(max(0, (state.target or 0) - state.score)) if state.target is not None else 0.0
    balls_left = float(max(0, state.balls_left))
    wickets_in_hand = float(max(0, 10 - state.wickets))
    rrr = _compute_rrr(runs_req, balls_left) if state.innings == 2 and state.target is not None else 0.0
    phase_id = float(PHASE_TO_ID.get(state.phase, 1))
    return np.array(
        [
            runs_req,
            balls_left,
            wickets_in_hand,
            rrr,
            float(state.innings),
            phase_id,
            float(team_strength),
        ],
        dtype=np.float64,
    )


def compute_calibration_bins(
    y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10
) -> list[dict[str, Any]]:
    """Compute 10-bin calibration summary on [0.0, 1.0]."""
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.clip(np.asarray(y_prob, dtype=np.float64), 0.0, 1.0)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins: list[dict[str, Any]] = []

    for i in range(n_bins):
        lo, hi = float(edges[i]), float(edges[i + 1])
        if i == n_bins - 1:
            mask = (yp >= lo) & (yp <= hi)
        else:
            mask = (yp >= lo) & (yp < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            pred_mean = float(yp[mask].mean())
            actual_rate = float(yt[mask].mean())
            abs_err = abs(actual_rate - pred_mean)
        else:
            pred_mean = (lo + hi) / 2.0
            actual_rate = float("nan")
            abs_err = 0.0

        bins.append(
            {
                "bin_index": i,
                "bin_low": lo,
                "bin_high": hi,
                "count": cnt,
                "mean_pred": pred_mean,
                "actual_rate": actual_rate,
                "abs_error": abs_err,
            }
        )
    return bins


def evaluate_winprob_predictions(y_true: np.ndarray, y_prob: np.ndarray) -> dict[str, Any]:
    """Compute Brier score, log-loss, and 10-bin calibration statistics."""
    yt = np.asarray(y_true, dtype=int)
    yp = np.clip(np.asarray(y_prob, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    bins = compute_calibration_bins(yt, yp, n_bins=10)
    populated = [b for b in bins if b["count"] > 0]
    max_bin_error = max((b["abs_error"] for b in populated), default=0.0)
    return {
        "brier_score": float(brier_score_loss(yt, yp)),
        "log_loss": float(log_loss(yt, yp, labels=[0, 1])),
        "max_bin_error": float(max_bin_error),
        "calibration_bins": bins,
    }


def save_calibration_png(
    model_results: dict[str, dict[str, Any]],
    selected_name: str,
    out_path: str | Path = DEFAULT_CALIBRATION_PNG,
) -> Path:
    """Render 10-bin reliability diagram PNG using Pillow (no matplotlib dependency)."""
    target_path = Path(out_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    width, height = 840, 620
    margin_l, margin_r, margin_t, margin_b = 80, 40, 70, 80
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b

    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    def to_xy(px: float, py: float) -> tuple[int, int]:
        x = int(round(margin_l + px * plot_w))
        y = int(round(margin_t + (1.0 - py) * plot_h))
        return x, y

    # Gridlines & axes
    for tick in np.linspace(0.0, 1.0, 11):
        x0, y0 = to_xy(float(tick), 0.0)
        x1, y1 = to_xy(float(tick), 1.0)
        draw.line([(x0, y0), (x1, y1)], fill=(235, 238, 242), width=1)
        gx0, gy0 = to_xy(0.0, float(tick))
        gx1, gy1 = to_xy(1.0, float(tick))
        draw.line([(gx0, gy0), (gx1, gy1)], fill=(235, 238, 242), width=1)
        draw.text((x0 - 10, margin_t + plot_h + 10), f"{tick:.1f}", fill=(71, 85, 105))
        draw.text((margin_l - 38, gy0 - 6), f"{tick:.1f}", fill=(71, 85, 105))

    # Plot border
    draw.rectangle(
        [(margin_l, margin_t), (margin_l + plot_w, margin_t + plot_h)],
        outline=(51, 65, 85),
        width=2,
    )

    # Perfect calibration diagonal
    draw.line([to_xy(0.0, 0.0), to_xy(1.0, 1.0)], fill=(148, 163, 184), width=2)

    palette = {
        "logistic_regression": (37, 99, 235),
        "gradient_boosting": (22, 163, 74),
    }

    legend_y = margin_t + 16
    for name, res in model_results.items():
        color = palette.get(name, (220, 38, 38))
        pts = [
            to_xy(b["mean_pred"], b["actual_rate"])
            for b in res["calibration_bins"]
            if b["count"] > 0 and not np.isnan(b["actual_rate"])
        ]
        if len(pts) >= 2:
            draw.line(pts, fill=color, width=3)
        for px, py in pts:
            draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=color, outline=(255, 255, 255))

        star = " [SELECTED]" if name == selected_name else ""
        label = (
            f"{name}{star}: Brier={res['brier_score']:.4f}, "
            f"LogLoss={res['log_loss']:.4f}, MaxBinErr={res['max_bin_error']*100:.1f}pp"
        )
        draw.rectangle([(margin_l + 18, legend_y), (margin_l + 32, legend_y + 10)], fill=color)
        draw.text((margin_l + 40, legend_y - 1), label, fill=(15, 23, 42))
        legend_y += 22

    # Titles and axis labels
    draw.text(
        (margin_l, 22),
        "Project X18 Win Probability Calibration (10 Bins - Held-Out IPL Chases)",
        fill=(15, 23, 42),
    )
    draw.text((margin_l + plot_w // 2 - 80, height - 35), "Mean Predicted Win Prob", fill=(30, 41, 59))
    draw.text((14, margin_t - 24), "Actual Win Rate", fill=(30, 41, 59))

    img.save(target_path, format="PNG")
    return target_path


@dataclass
class WinProbModel:
    """Versioned win-probability model wrapping the selected classifier."""

    version: str
    selected_model_name: str
    estimator: Any
    train_seasons: list[str]
    test_seasons: list[str]
    team_strengths: dict[str, float]
    metrics_table: list[dict[str, Any]]
    calibration_bins: list[dict[str, Any]]

    def _lookup_strength(self, batting_team: Optional[str]) -> float:
        if batting_team and batting_team in self.team_strengths:
            return float(self.team_strengths[batting_team])
        return 0.5

    def predict_win_prob(
        self, state: MatchState, batting_team: Optional[str] = None
    ) -> float:
        if state.innings == 2 and state.target is not None:
            if state.score >= state.target:
                return 1.0
            if state.wickets >= 10 or state.balls_left <= 0:
                return 0.0

        strength = self._lookup_strength(batting_team)
        feats = state_to_winprob_features(state, team_strength=strength).reshape(1, -1)
        prob = float(self.estimator.predict_proba(feats)[0, 1])
        return float(np.clip(prob, 0.0, 1.0))

    def save(self, path: str | Path = DEFAULT_WINPROB_ARTIFACT) -> Path:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("wb") as fh:
            pickle.dump(self, fh)
        return out_path

    @classmethod
    def load(cls, path: str | Path = DEFAULT_WINPROB_ARTIFACT) -> "WinProbModel":
        in_path = Path(path)

        class _CompatUnpickler(pickle.Unpickler):
            def find_class(self, module, name):
                if module == "__main__":
                    module = "engine.winprob"
                return super().find_class(module, name)

        with in_path.open("rb") as fh:
            obj = _CompatUnpickler(fh).load()
        if not isinstance(obj, cls):
            raise TypeError(f"Expected WinProbModel in {in_path}, got {type(obj)}")
        return obj


def train_winprob_models(
    df: pd.DataFrame,
    test_seasons: Optional[list[str]] = None,
    version: str = WINPROB_VERSION,
    artifact_path: Optional[str | Path] = DEFAULT_WINPROB_ARTIFACT,
    calibration_png_path: Optional[str | Path] = DEFAULT_CALIBRATION_PNG,
    gbdt_params: Optional[dict[str, Any]] = None,
) -> WinProbModel:
    """Train LogisticRegression and GradientBoostingClassifier on innings-2 chases, keep better."""
    train_df, test_df, train_seasons, actual_test_seasons = split_by_season(
        df, test_seasons=test_seasons
    )

    X_train = train_df[list(WINPROB_FEATURE_NAMES)].to_numpy(dtype=np.float64)
    y_train = train_df["chase_won"].to_numpy(dtype=int)
    X_test = test_df[list(WINPROB_FEATURE_NAMES)].to_numpy(dtype=np.float64)
    y_test = test_df["chase_won"].to_numpy(dtype=int)

    logreg = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=42)),
        ]
    )
    logreg.fit(X_train, y_train)
    logreg_probs = logreg.predict_proba(X_test)[:, 1]
    logreg_eval = evaluate_winprob_predictions(y_test, logreg_probs)

    gbdt_kwargs = gbdt_params or {
        "n_estimators": 80,
        "learning_rate": 0.05,
        "max_depth": 3,
        "subsample": 0.8,
        "random_state": 42,
    }
    gbdt = GradientBoostingClassifier(**gbdt_kwargs)
    gbdt.fit(X_train, y_train)
    gbdt_probs = gbdt.predict_proba(X_test)[:, 1]
    gbdt_eval = evaluate_winprob_predictions(y_test, gbdt_probs)

    results = {
        "logistic_regression": logreg_eval,
        "gradient_boosting": gbdt_eval,
    }
    metrics_table = [
        {
            "model": "logistic_regression",
            "brier_score": logreg_eval["brier_score"],
            "log_loss": logreg_eval["log_loss"],
            "max_bin_error": logreg_eval["max_bin_error"],
            "train_rows": len(train_df),
            "test_rows": len(test_df),
        },
        {
            "model": "gradient_boosting",
            "brier_score": gbdt_eval["brier_score"],
            "log_loss": gbdt_eval["log_loss"],
            "max_bin_error": gbdt_eval["max_bin_error"],
            "train_rows": len(train_df),
            "test_rows": len(test_df),
        },
    ]

    # Select better model by held-out log-loss (breaking ties by Brier score)
    if (logreg_eval["log_loss"], logreg_eval["brier_score"]) <= (
        gbdt_eval["log_loss"],
        gbdt_eval["brier_score"],
    ):
        selected_name, selected_est, selected_eval = "logistic_regression", logreg, logreg_eval
    else:
        selected_name, selected_est, selected_eval = "gradient_boosting", gbdt, gbdt_eval

    if calibration_png_path is not None:
        save_calibration_png(results, selected_name, out_path=calibration_png_path)

    bundle = WinProbModel(
        version=version,
        selected_model_name=selected_name,
        estimator=selected_est,
        train_seasons=train_seasons,
        test_seasons=actual_test_seasons,
        team_strengths=compute_team_strength_map(train_df),
        metrics_table=metrics_table,
        calibration_bins=selected_eval["calibration_bins"],
    )

    if artifact_path is not None:
        bundle.save(artifact_path)

    global _CACHED_WINPROB_MODEL
    _CACHED_WINPROB_MODEL = bundle
    return bundle


def get_winprob_model(
    model: Optional[WinProbModel] = None,
    artifact_path: str | Path = DEFAULT_WINPROB_ARTIFACT,
) -> WinProbModel:
    """Return provided WinProbModel or lazily load the saved artifact."""
    global _CACHED_WINPROB_MODEL
    if model is not None:
        return model
    if _CACHED_WINPROB_MODEL is None:
        _CACHED_WINPROB_MODEL = WinProbModel.load(artifact_path)
    return _CACHED_WINPROB_MODEL


def win_prob(
    state: MatchState,
    batting_team: Optional[str] = None,
    model: Optional[WinProbModel] = None,
    artifact_path: str | Path = DEFAULT_WINPROB_ARTIFACT,
) -> float:
    """Return chasing team win probability in [0.0, 1.0] for pre-decision MatchState."""
    active = get_winprob_model(model=model, artifact_path=artifact_path)
    return active.predict_win_prob(state, batting_team=batting_team)


def win_prob_after_over(
    state: MatchState,
    over_result: Any,
    batting_team: Optional[str] = None,
    model: Optional[WinProbModel] = None,
    artifact_path: str | Path = DEFAULT_WINPROB_ARTIFACT,
) -> float:
    """Compute win probability after an over result (SimulationResult or summary dict)."""
    active = get_winprob_model(model=model, artifact_path=artifact_path)
    default_balls = min(state.balls_left, state.balls_left % 6 or 6)

    # Handle SimulationResult (weighted expectation across simulated runs distribution)
    if hasattr(over_result, "runs_histogram") and hasattr(over_result, "wickets_mean"):
        if state.innings == 2 and over_result.win_prob is not None and state.balls_left <= default_balls:
            return float(over_result.win_prob)

        next_balls_left = max(0, state.balls_left - default_balls)
        next_over = min(19, state.over + 1)
        next_wickets = min(10, state.wickets + int(round(over_result.wickets_mean)))
        total_cnt = max(1, sum(over_result.runs_histogram.values()))
        weighted_wp = 0.0
        for runs_val, cnt in over_result.runs_histogram.items():
            next_state = MatchState(
                match_id=state.match_id,
                innings=state.innings,
                over=next_over,
                ball=0,
                score=state.score + int(runs_val),
                wickets=next_wickets,
                balls_left=next_balls_left,
                target=state.target,
                batters_at_crease=state.batters_at_crease,
                overs_bowled=state.overs_bowled,
                legal_balls_per_bowler=state.legal_balls_per_bowler,
                last_over_bowler=state.last_over_bowler,
                phase=get_phase(next_over),
            )
            weighted_wp += (cnt / total_cnt) * active.predict_win_prob(
                next_state, batting_team=batting_team
            )
        return float(np.clip(weighted_wp, 0.0, 1.0))

    if isinstance(over_result, Mapping):
        runs = int(over_result.get("runs", over_result.get("runs_scored", 0)))
        wickets_lost = int(over_result.get("wickets", over_result.get("wickets_lost", 0)))
        legal_balls = int(over_result.get("legal_balls", default_balls))
    else:
        raise TypeError(f"Unsupported over_result type: {type(over_result)}")

    next_over = min(19, state.over + 1)
    next_state = MatchState(
        match_id=state.match_id,
        innings=state.innings,
        over=next_over,
        ball=0,
        score=state.score + runs,
        wickets=min(10, state.wickets + wickets_lost),
        balls_left=max(0, state.balls_left - legal_balls),
        target=state.target,
        batters_at_crease=state.batters_at_crease,
        overs_bowled=state.overs_bowled,
        legal_balls_per_bowler=state.legal_balls_per_bowler,
        last_over_bowler=state.last_over_bowler,
        phase=get_phase(next_over),
    )
    return active.predict_win_prob(next_state, batting_team=batting_team)


def format_winprob_report(model: WinProbModel) -> str:
    lines = [
        f"WinProb Model Version : {model.version}",
        f"Train Seasons         : {', '.join(model.train_seasons)}",
        f"Test Seasons (heldout): {', '.join(model.test_seasons)}",
        f"Selected Active Model : {model.selected_model_name}",
        "",
        f"{'Model':<22} {'Brier':>10} {'Log-Loss':>10} {'MaxBinErr':>12} {'Train N':>10} {'Test N':>10}",
        "-" * 78,
    ]
    for row in model.metrics_table:
        marker = " *" if row["model"] == model.selected_model_name else ""
        lines.append(
            f"{row['model'] + marker:<22} "
            f"{row['brier_score']:>10.5f} "
            f"{row['log_loss']:>10.5f} "
            f"{row['max_bin_error'] * 100:>10.2f}pp "
            f"{row['train_rows']:>10d} "
            f"{row['test_rows']:>10d}"
        )

    lines.extend(
        [
            "",
            f"10-Bin Calibration Curve ({model.selected_model_name}):",
            f"{'Bin':<13} {'Count':>8} {'Pred Mean':>11} {'Actual Rate':>12} {'|Diff| (pp)':>12}",
            "-" * 60,
        ]
    )
    for b in model.calibration_bins:
        rng_label = f"[{b['bin_low']:.1f}, {b['bin_high']:.1f}]"
        act_str = f"{b['actual_rate']:.4f}" if not np.isnan(b["actual_rate"]) else "   N/A"
        lines.append(
            f"{rng_label:<13} {b['count']:>8d} {b['mean_pred']:>11.4f} {act_str:>12} {b['abs_error'] * 100:>11.2f}"
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate Project X18 win probability model.")
    parser.add_argument("--test-seasons", default="2025,2026")
    parser.add_argument("--artifact", default=str(DEFAULT_WINPROB_ARTIFACT))
    parser.add_argument("--png", default=str(DEFAULT_CALIBRATION_PNG))
    args = parser.parse_args()
    test_seasons = [s.strip() for s in args.test_seasons.split(",") if s.strip()]

    from app import app

    with app.app_context():
        df = build_winprob_dataframe(session=db.session)
        model = train_winprob_models(
            df,
            test_seasons=test_seasons or None,
            artifact_path=args.artifact,
            calibration_png_path=args.png,
        )
        print(format_winprob_report(model))
        print(f"\nSaved WinProb artifact to: {args.artifact}")
        print(f"Saved calibration PNG to: {args.png}")


if __name__ == "__main__":
    from engine.winprob import main as _winprob_main

    _winprob_main()
