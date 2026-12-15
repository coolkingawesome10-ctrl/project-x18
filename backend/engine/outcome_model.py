import argparse
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import log_loss

from engine.state import MAX_BOWLER_LEGAL_BALLS, MAX_INNINGS_LEGAL_BALLS, MatchState, get_phase, is_legal_delivery
from models import Delivery, Match, db

OUTCOME_CLASSES: tuple[str, ...] = (
    "dot",
    "1",
    "2",
    "3",
    "4",
    "6",
    "wicket",
    "wide",
    "no-ball",
)
OUTCOME_TO_IDX: dict[str, int] = {name: idx for idx, name in enumerate(OUTCOME_CLASSES)}
NUM_CLASSES: int = len(OUTCOME_CLASSES)

PHASE_TO_ID: dict[str, int] = {
    "Powerplay": 0,
    "Middle Overs": 1,
    "Death Overs": 2,
}

STATE_FEATURE_NAMES: tuple[str, ...] = (
    "innings",
    "over",
    "ball_in_over",
    "score",
    "wickets",
    "wickets_in_hand",
    "balls_left",
    "overs_completed",
    "phase_id",
    "is_chasing",
    "runs_required",
    "current_run_rate",
    "required_run_rate",
    "bowler_legal_balls_bowled",
    "bowler_quota_remaining",
)

MODEL_VERSION = "x18-outcome-v1.0.0"
DEFAULT_ARTIFACT_PATH = Path(__file__).resolve().parent / "artifacts" / "outcome_model_v1.pkl"

_CACHED_MODEL: Optional["OutcomeModel"] = None


def classify_delivery(
    runs_batter: int,
    runs_extras: int,
    extras_type: Optional[str],
    is_wicket: bool,
    wicket_kind: Optional[str],
) -> str:
    """Map a raw delivery row into one of the 9 canonical outcome classes."""
    if is_wicket and wicket_kind != "retired hurt":
        return "wicket"

    if extras_type:
        parts = {p.strip() for p in extras_type.split(",") if p.strip()}
        if "wides" in parts:
            return "wide"
        if "noballs" in parts:
            return "no-ball"

    total_runs = int(runs_batter or 0) + int(runs_extras or 0)
    if total_runs <= 0:
        return "dot"
    if total_runs == 1:
        return "1"
    if total_runs == 2:
        return "2"
    if total_runs == 3:
        return "3"
    if total_runs in (4, 5):
        return "4"
    return "6"


def _normalize_probs(vec: np.ndarray) -> np.ndarray:
    """Clip numerical noise, replace non-finite values, and normalize to sum to 1.0."""
    arr = np.asarray(vec, dtype=np.float64)
    if arr.shape != (NUM_CLASSES,) or not np.all(np.isfinite(arr)):
        return np.full(NUM_CLASSES, 1.0 / NUM_CLASSES, dtype=np.float64)
    arr = np.clip(arr, 1e-12, None)
    total = float(arr.sum())
    if total <= 0.0 or not np.isfinite(total):
        return np.full(NUM_CLASSES, 1.0 / NUM_CLASSES, dtype=np.float64)
    return arr / total


def _normalize_matrix(mat: np.ndarray) -> np.ndarray:
    """Row-wise clip and normalize probability matrix."""
    arr = np.asarray(mat, dtype=np.float64)
    arr = np.where(np.isfinite(arr), arr, 1e-12)
    arr = np.clip(arr, 1e-12, None)
    row_sums = arr.sum(axis=1, keepdims=True)
    row_sums = np.where(row_sums > 0.0, row_sums, 1.0)
    return arr / row_sums


def state_to_features(state: MatchState, bowler: str) -> np.ndarray:
    """Extract strictly pre-delivery numeric feature vector from MatchState."""
    overs_completed = (MAX_INNINGS_LEGAL_BALLS - state.balls_left) / 6.0
    is_chasing = 1.0 if state.innings == 2 and state.target is not None else 0.0
    runs_required = (
        float(max(0, state.target - state.score))
        if is_chasing and state.target is not None
        else 0.0
    )
    crr = float(state.score) / max(1.0 / 6.0, overs_completed)
    rrr = (
        runs_required / max(1.0 / 6.0, float(state.balls_left) / 6.0)
        if is_chasing
        else 0.0
    )
    bowler_balls = float(state.legal_balls_per_bowler.get(bowler, 0))
    bowler_quota_left = float(max(0, MAX_BOWLER_LEGAL_BALLS - int(bowler_balls)))

    return np.array(
        [
            float(state.innings),
            float(state.over),
            float(min(state.ball, 10)),
            float(state.score),
            float(state.wickets),
            float(max(0, 10 - state.wickets)),
            float(state.balls_left),
            float(overs_completed),
            float(PHASE_TO_ID.get(state.phase, 1)),
            is_chasing,
            runs_required,
            crr,
            rrr,
            bowler_balls,
            bowler_quota_left,
        ],
        dtype=np.float64,
    )


def build_delivery_dataframe(session=None, source: str = "engine") -> pd.DataFrame:
    """Build delivery-level modeling DataFrame with strictly pre-delivery state features."""
    sess = session or db.session
    rows = (
        sess.query(
            Delivery.match_id,
            Match.season,
            Match.match_date,
            Delivery.innings,
            Delivery.over,
            Delivery.ball,
            Delivery.batter,
            Delivery.bowler,
            Delivery.runs_batter,
            Delivery.runs_extras,
            Delivery.extras_type,
            Delivery.is_wicket,
            Delivery.wicket_kind,
        )
        .join(Match, Delivery.match_id == Match.id)
        .filter(Match.source == source, Delivery.innings.in_([1, 2]))
        .order_by(
            Match.match_date.asc(),
            Delivery.match_id.asc(),
            Delivery.innings.asc(),
            Delivery.over.asc(),
            Delivery.ball.asc(),
        )
        .all()
    )

    if not rows:
        return pd.DataFrame()

    # Compute first-innings totals per match for second-innings target
    inn1_totals: dict[int, int] = {}
    for r in rows:
        if r.innings == 1:
            inn1_totals[r.match_id] = (
                inn1_totals.get(r.match_id, 0) + int(r.runs_batter or 0) + int(r.runs_extras or 0)
            )

    records: list[dict[str, Any]] = []
    cur_key: Optional[tuple[int, int]] = None
    score = 0
    wickets = 0
    legal_balls = 0
    bowler_legal_balls: dict[str, int] = {}

    for r in rows:
        key = (r.match_id, r.innings)
        if key != cur_key:
            cur_key = key
            score = 0
            wickets = 0
            legal_balls = 0
            bowler_legal_balls = {}

        balls_left = max(0, MAX_INNINGS_LEGAL_BALLS - legal_balls)
        overs_completed = (MAX_INNINGS_LEGAL_BALLS - balls_left) / 6.0
        target = (inn1_totals[r.match_id] + 1) if (r.innings == 2 and r.match_id in inn1_totals) else None
        is_chasing = 1.0 if r.innings == 2 and target is not None else 0.0
        runs_required = float(max(0, target - score)) if (is_chasing and target is not None) else 0.0
        crr = float(score) / max(1.0 / 6.0, overs_completed)
        rrr = runs_required / max(1.0 / 6.0, float(balls_left) / 6.0) if is_chasing else 0.0

        b_balls = bowler_legal_balls.get(r.bowler, 0)
        b_quota_left = max(0, MAX_BOWLER_LEGAL_BALLS - b_balls)
        phase = get_phase(r.over)
        outcome = classify_delivery(
            r.runs_batter, r.runs_extras, r.extras_type, r.is_wicket, r.wicket_kind
        )

        # Record strictly PRE-delivery state before applying current delivery's result
        records.append(
            {
                "match_id": r.match_id,
                "season": str(r.season),
                "match_date": r.match_date,
                "innings": float(r.innings),
                "over": float(r.over),
                "ball_in_over": float(min(r.ball, 10)),
                "batter": r.batter,
                "bowler": r.bowler,
                "phase": phase,
                "phase_id": float(PHASE_TO_ID[phase]),
                "score": float(score),
                "wickets": float(wickets),
                "wickets_in_hand": float(max(0, 10 - wickets)),
                "balls_left": float(balls_left),
                "overs_completed": float(overs_completed),
                "is_chasing": is_chasing,
                "runs_required": runs_required,
                "current_run_rate": crr,
                "required_run_rate": rrr,
                "bowler_legal_balls_bowled": float(b_balls),
                "bowler_quota_remaining": float(b_quota_left),
                "outcome": outcome,
                "outcome_idx": OUTCOME_TO_IDX[outcome],
            }
        )

        # Advance state after recording
        score += int(r.runs_batter or 0) + int(r.runs_extras or 0)
        if r.is_wicket and r.wicket_kind != "retired hurt":
            wickets += 1
        if is_legal_delivery(r.extras_type):
            legal_balls += 1
            if r.bowler:
                bowler_legal_balls[r.bowler] = b_balls + 1

    return pd.DataFrame.from_records(records)


def split_by_season(
    df: pd.DataFrame, test_seasons: Optional[list[str]] = None
) -> tuple[pd.DataFrame, pd.DataFrame, list[str], list[str]]:
    """Split DataFrame strictly by season (and match), never by ball."""
    if df.empty:
        raise ValueError("Cannot split an empty delivery DataFrame.")

    seasons = sorted(df["season"].astype(str).unique().tolist())
    if len(seasons) < 2:
        raise ValueError(f"Need at least 2 distinct seasons to split train/test, got {seasons}.")

    if test_seasons is None:
        # Hold out the latest ~30% of seasons (at least 1 season)
        n_test = max(1, len(seasons) // 3)
        chosen_test = seasons[-n_test:]
    else:
        chosen_test = [str(s) for s in test_seasons]

    chosen_test_set = set(chosen_test)
    train_df = df[~df["season"].isin(chosen_test_set)].copy()
    test_df = df[df["season"].isin(chosen_test_set)].copy()

    if train_df.empty or test_df.empty:
        raise ValueError(
            f"Season split produced empty split (train={len(train_df)}, test={len(test_df)}, "
            f"seasons={seasons}, test_seasons={chosen_test})."
        )

    assert set(train_df["season"]).isdisjoint(set(test_df["season"])), "Season overlap detected!"
    assert set(train_df["match_id"]).isdisjoint(set(test_df["match_id"])), "Match leakage detected!"

    train_seasons = sorted(train_df["season"].unique().tolist())
    actual_test_seasons = sorted(test_df["season"].unique().tolist())
    return train_df, test_df, train_seasons, actual_test_seasons


class LeagueAverageModel:
    """Simple league-average-only baseline across the 9 outcome classes."""

    def __init__(self, smoothing: float = 1.0):
        self.smoothing = smoothing
        self.probs_ = np.full(NUM_CLASSES, 1.0 / NUM_CLASSES, dtype=np.float64)

    def fit(self, df: pd.DataFrame) -> "LeagueAverageModel":
        counts = np.bincount(df["outcome_idx"].to_numpy(dtype=int), minlength=NUM_CLASSES).astype(
            np.float64
        )
        counts += self.smoothing
        self.probs_ = _normalize_probs(counts / counts.sum())
        return self

    def predict_proba_df(self, df: pd.DataFrame) -> np.ndarray:
        return np.tile(self.probs_, (len(df), 1))

    def predict_probs(self, state: MatchState, batter: str, bowler: str) -> dict[str, float]:
        return {cls: float(self.probs_[i]) for i, cls in enumerate(OUTCOME_CLASSES)}


class BayesianMatchupModel:
    """Phase-aware Bayesian bowler + batter matchup model with type-vs-type fallback."""

    def __init__(
        self,
        alpha_league: float = 1.0,
        alpha_type: float = 40.0,
        alpha_player: float = 45.0,
        min_type_samples: int = 24,
        fallback_k: float = 24.0,
        damping: float = 0.75,
    ):
        self.alpha_league = alpha_league
        self.alpha_type = alpha_type
        self.alpha_player = alpha_player
        self.min_type_samples = min_type_samples
        self.fallback_k = fallback_k
        self.damping = damping

        self.global_prior_: np.ndarray = np.full(NUM_CLASSES, 1.0 / NUM_CLASSES, dtype=np.float64)
        self.phase_priors_: dict[str, np.ndarray] = {}
        self.bowler_types_: dict[str, str] = {}
        self.batter_types_: dict[str, str] = {}
        self.type_matchup_probs_: dict[tuple[str, str, str], np.ndarray] = {}
        self.bowler_phase_probs_: dict[tuple[str, str], np.ndarray] = {}
        self.batter_phase_probs_: dict[tuple[str, str], np.ndarray] = {}
        self.bowler_phase_counts_: dict[tuple[str, str], int] = {}
        self.batter_phase_counts_: dict[tuple[str, str], int] = {}

    @staticmethod
    def _counts_vec(sub_df: pd.DataFrame) -> np.ndarray:
        return np.bincount(sub_df["outcome_idx"].to_numpy(dtype=int), minlength=NUM_CLASSES).astype(
            np.float64
        )

    def _infer_bowler_types(self, df: pd.DataFrame) -> dict[str, str]:
        types: dict[str, str] = {}
        for bowler, grp in df.groupby("bowler"):
            n = len(grp)
            if n < self.min_type_samples:
                types[str(bowler)] = "unknown"
                continue
            pp_share = float((grp["phase"] == "Powerplay").mean())
            mid_share = float((grp["phase"] == "Middle Overs").mean())
            death_share = float((grp["phase"] == "Death Overs").mean())
            if death_share >= 0.35:
                types[str(bowler)] = "death_specialist"
            elif mid_share >= 0.55:
                types[str(bowler)] = "middle_overs_bowler"
            elif pp_share >= 0.45:
                types[str(bowler)] = "powerplay_bowler"
            else:
                types[str(bowler)] = "all_phase_bowler"
        return types

    def _infer_batter_types(self, df: pd.DataFrame) -> dict[str, str]:
        types: dict[str, str] = {}
        boundary_idx = (OUTCOME_TO_IDX["4"], OUTCOME_TO_IDX["6"])
        run_weights = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 6.0, 0.0, 0.0, 0.0], dtype=np.float64)
        for batter, grp in df.groupby("batter"):
            n = len(grp)
            if n < self.min_type_samples:
                types[str(batter)] = "unknown"
                continue
            counts = self._counts_vec(grp)
            legal_n = max(1.0, float(n - counts[OUTCOME_TO_IDX["wide"]]))
            sr = 100.0 * float((counts * run_weights).sum()) / legal_n
            boundary_rate = float(counts[boundary_idx[0]] + counts[boundary_idx[1]]) / legal_n
            if sr < 120.0 and boundary_rate < 0.14:
                types[str(batter)] = "anchor"
            elif sr >= 142.0 or boundary_rate >= 0.20:
                types[str(batter)] = "aggressor"
            else:
                types[str(batter)] = "accumulator"
        return types

    def fit(self, df: pd.DataFrame) -> "BayesianMatchupModel":
        global_counts = self._counts_vec(df) + self.alpha_league
        self.global_prior_ = _normalize_probs(global_counts / global_counts.sum())

        self.phase_priors_ = {}
        for phase in PHASE_TO_ID:
            sub = df[df["phase"] == phase]
            if sub.empty:
                self.phase_priors_[phase] = self.global_prior_.copy()
            else:
                c = self._counts_vec(sub) + self.alpha_league * self.global_prior_
                self.phase_priors_[phase] = _normalize_probs(c / c.sum())

        self.bowler_types_ = self._infer_bowler_types(df)
        self.batter_types_ = self._infer_batter_types(df)

        work = df[["phase", "bowler", "batter", "outcome_idx"]].copy()
        work["bowler_type"] = work["bowler"].map(lambda b: self.bowler_types_.get(str(b), "unknown"))
        work["batter_type"] = work["batter"].map(lambda b: self.batter_types_.get(str(b), "unknown"))

        self.type_matchup_probs_ = {}
        for (phase, b_type, bat_type), grp in work.groupby(["phase", "bowler_type", "batter_type"]):
            prior = self.phase_priors_.get(str(phase), self.global_prior_)
            c = self._counts_vec(grp)
            n = float(len(grp))
            self.type_matchup_probs_[(str(phase), str(b_type), str(bat_type))] = _normalize_probs(
                (c + self.alpha_type * prior) / (n + self.alpha_type)
            )

        self.bowler_phase_probs_ = {}
        self.bowler_phase_counts_ = {}
        for (bowler, phase), grp in work.groupby(["bowler", "phase"]):
            prior = self.phase_priors_.get(str(phase), self.global_prior_)
            c = self._counts_vec(grp)
            n = int(len(grp))
            self.bowler_phase_counts_[(str(bowler), str(phase))] = n
            self.bowler_phase_probs_[(str(bowler), str(phase))] = _normalize_probs(
                (c + self.alpha_player * prior) / (float(n) + self.alpha_player)
            )

        self.batter_phase_probs_ = {}
        self.batter_phase_counts_ = {}
        for (batter, phase), grp in work.groupby(["batter", "phase"]):
            prior = self.phase_priors_.get(str(phase), self.global_prior_)
            c = self._counts_vec(grp)
            n = int(len(grp))
            self.batter_phase_counts_[(str(batter), str(phase))] = n
            self.batter_phase_probs_[(str(batter), str(phase))] = _normalize_probs(
                (c + self.alpha_player * prior) / (float(n) + self.alpha_player)
            )

        return self

    def _predict_single_vector(self, phase: str, batter: str, bowler: str) -> np.ndarray:
        league_p = self.phase_priors_.get(phase, self.global_prior_)
        b_type = self.bowler_types_.get(bowler, "unknown")
        bat_type = self.batter_types_.get(batter, "unknown")

        type_p = self.type_matchup_probs_.get((phase, b_type, bat_type), league_p)

        n_b = self.bowler_phase_counts_.get((bowler, phase), 0)
        n_bat = self.batter_phase_counts_.get((batter, phase), 0)

        p_b = self.bowler_phase_probs_.get((bowler, phase), league_p)
        p_bat = self.batter_phase_probs_.get((batter, phase), league_p)

        # Generalized Log5 combining bowler and batter phase tendencies around league prior
        ratio_b = np.power(np.clip(p_b / league_p, 1e-6, 1e6), self.damping)
        ratio_bat = np.power(np.clip(p_bat / league_p, 1e-6, 1e6), self.damping)
        ind_p = _normalize_probs(type_p * ratio_b * ratio_bat)

        # Fall back smoothly toward bowler_type vs batter_type when sample size is small
        min_n = float(min(n_b, n_bat))
        max_n = float(max(n_b, n_bat))
        eff_n = 0.7 * min_n + 0.3 * max_n
        w_ind = eff_n / (eff_n + self.fallback_k) if eff_n > 0.0 else 0.0

        return _normalize_probs(w_ind * ind_p + (1.0 - w_ind) * type_p)

    def predict_proba_df(self, df: pd.DataFrame) -> np.ndarray:
        out = np.empty((len(df), NUM_CLASSES), dtype=np.float64)
        phases = df["phase"].tolist()
        batters = df["batter"].tolist()
        bowlers = df["bowler"].tolist()
        cache: dict[tuple[str, str, str], np.ndarray] = {}

        for i, (ph, bat, bwl) in enumerate(zip(phases, batters, bowlers)):
            key = (str(ph), str(bat), str(bwl))
            vec = cache.get(key)
            if vec is None:
                vec = self._predict_single_vector(*key)
                cache[key] = vec
            out[i] = vec
        return out

    def predict_probs(self, state: MatchState, batter: str, bowler: str) -> dict[str, float]:
        vec = self._predict_single_vector(state.phase, str(batter), str(bowler))
        return {cls: float(vec[i]) for i, cls in enumerate(OUTCOME_CLASSES)}


class GBDTStateModel:
    """Scikit-learn GradientBoostingClassifier trained on pre-delivery state features."""

    def __init__(
        self,
        n_estimators: int = 80,
        learning_rate: float = 0.08,
        max_depth: int = 3,
        subsample: float = 0.7,
        random_state: int = 42,
    ):
        self.clf = GradientBoostingClassifier(
            n_estimators=n_estimators,
            learning_rate=learning_rate,
            max_depth=max_depth,
            subsample=subsample,
            random_state=random_state,
        )
        self.present_classes_: np.ndarray = np.arange(NUM_CLASSES)

    def fit(self, df: pd.DataFrame) -> "GBDTStateModel":
        X = df[list(STATE_FEATURE_NAMES)].to_numpy(dtype=np.float64)
        y = df["outcome_idx"].to_numpy(dtype=int)
        self.clf.fit(X, y)
        self.present_classes_ = np.asarray(self.clf.classes_, dtype=int)
        return self

    def _align_proba(self, raw_proba: np.ndarray) -> np.ndarray:
        if len(self.present_classes_) == NUM_CLASSES and np.array_equal(
            self.present_classes_, np.arange(NUM_CLASSES)
        ):
            return _normalize_matrix(raw_proba)
        aligned = np.full((raw_proba.shape[0], NUM_CLASSES), 1e-9, dtype=np.float64)
        for col_idx, cls_idx in enumerate(self.present_classes_):
            aligned[:, int(cls_idx)] = raw_proba[:, col_idx]
        return _normalize_matrix(aligned)

    def predict_proba_df(self, df: pd.DataFrame) -> np.ndarray:
        X = df[list(STATE_FEATURE_NAMES)].to_numpy(dtype=np.float64)
        return self._align_proba(self.clf.predict_proba(X))

    def predict_probs(self, state: MatchState, batter: str, bowler: str) -> dict[str, float]:
        feat = state_to_features(state, str(bowler)).reshape(1, -1)
        vec = self._align_proba(self.clf.predict_proba(feat))[0]
        return {cls: float(vec[i]) for i, cls in enumerate(OUTCOME_CLASSES)}

    def predict_proba_features(self, X: np.ndarray) -> np.ndarray:
        return self._align_proba(self.clf.predict_proba(X))


def evaluate_predictions(
    y_true_idx: np.ndarray, y_prob: np.ndarray, n_bins: int = 10
) -> dict[str, Any]:
    """Compute multi-class log-loss, Brier score, ECE, and per-class calibration."""
    y_true = np.asarray(y_true_idx, dtype=int)
    probs = _normalize_matrix(y_prob)

    nll = float(log_loss(y_true, probs, labels=list(range(NUM_CLASSES))))
    y_onehot = np.eye(NUM_CLASSES, dtype=np.float64)[y_true]
    brier = float(np.mean(np.sum((y_onehot - probs) ** 2, axis=1)))

    # Expected Calibration Error across all (sample, class) probability entries
    flat_probs = probs.ravel()
    flat_true = y_onehot.ravel()
    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    total_entries = float(flat_probs.size)
    for b in range(n_bins):
        lo, hi = bin_edges[b], bin_edges[b + 1]
        if b == n_bins - 1:
            mask = (flat_probs >= lo) & (flat_probs <= hi)
        else:
            mask = (flat_probs >= lo) & (flat_probs < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            avg_conf = float(flat_probs[mask].mean())
            avg_acc = float(flat_true[mask].mean())
            ece += (cnt / total_entries) * abs(avg_acc - avg_conf)

    per_class = {}
    for idx, cls_name in enumerate(OUTCOME_CLASSES):
        pred_mean = float(probs[:, idx].mean())
        actual_rate = float(y_onehot[:, idx].mean())
        per_class[cls_name] = {
            "pred_mean": pred_mean,
            "actual_rate": actual_rate,
            "abs_diff": abs(pred_mean - actual_rate),
        }

    return {
        "log_loss": nll,
        "brier_score": brier,
        "ece": float(ece),
        "per_class_calibration": per_class,
    }


@dataclass
class OutcomeModel:
    """Versioned wrapper exposing the selected best delivery-outcome probability model."""

    version: str
    selected_model_name: str
    active_model: Any
    train_seasons: list[str]
    test_seasons: list[str]
    metrics_table: list[dict[str, Any]]
    calibration_details: dict[str, Any]

    def predict_probs(self, state: MatchState, batter: str, bowler: str) -> dict[str, float]:
        raw = self.active_model.predict_probs(state, batter, bowler)
        vec = _normalize_probs(np.array([raw[c] for c in OUTCOME_CLASSES], dtype=np.float64))
        return {cls: float(vec[i]) for i, cls in enumerate(OUTCOME_CLASSES)}

    def save(self, path: str | Path = DEFAULT_ARTIFACT_PATH) -> Path:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("wb") as fh:
            pickle.dump(self, fh)
        return out_path

    @classmethod
    def load(cls, path: str | Path = DEFAULT_ARTIFACT_PATH) -> "OutcomeModel":
        in_path = Path(path)

        class _CompatUnpickler(pickle.Unpickler):
            def find_class(self, module, name):
                if module == "__main__":
                    module = "engine.outcome_model"
                return super().find_class(module, name)

        with in_path.open("rb") as fh:
            obj = _CompatUnpickler(fh).load()
        if not isinstance(obj, cls):
            raise TypeError(f"Expected OutcomeModel in {in_path}, got {type(obj)}")
        return obj


def train_and_select_model(
    df: pd.DataFrame,
    test_seasons: Optional[list[str]] = None,
    version: str = MODEL_VERSION,
    save_path: Optional[str | Path] = DEFAULT_ARTIFACT_PATH,
    gbdt_params: Optional[dict[str, Any]] = None,
) -> OutcomeModel:
    """Train baseline + GBDT models on train seasons, evaluate on held-out seasons, keep best."""
    train_df, test_df, train_seasons, actual_test_seasons = split_by_season(
        df, test_seasons=test_seasons
    )
    y_test = test_df["outcome_idx"].to_numpy(dtype=int)

    league_model = LeagueAverageModel().fit(train_df)
    league_eval = evaluate_predictions(y_test, league_model.predict_proba_df(test_df))

    bayesian_model = BayesianMatchupModel().fit(train_df)
    bayesian_eval = evaluate_predictions(y_test, bayesian_model.predict_proba_df(test_df))

    gbdt_kwargs = gbdt_params or {}
    gbdt_model = GBDTStateModel(**gbdt_kwargs).fit(train_df)
    gbdt_eval = evaluate_predictions(y_test, gbdt_model.predict_proba_df(test_df))

    candidates = [
        ("league_avg", league_model, league_eval),
        ("bayesian_matchup", bayesian_model, bayesian_eval),
        ("gbdt_state", gbdt_model, gbdt_eval),
    ]

    metrics_table = [
        {
            "model": name,
            "log_loss": ev["log_loss"],
            "brier_score": ev["brier_score"],
            "ece": ev["ece"],
            "train_balls": len(train_df),
            "test_balls": len(test_df),
        }
        for name, _, ev in candidates
    ]

    # Select between bayesian_matchup and gbdt_state by lowest held-out log-loss
    if bayesian_eval["log_loss"] <= gbdt_eval["log_loss"]:
        selected_name, active_model, active_eval = "bayesian_matchup", bayesian_model, bayesian_eval
    else:
        selected_name, active_model, active_eval = "gbdt_state", gbdt_model, gbdt_eval

    bundle = OutcomeModel(
        version=version,
        selected_model_name=selected_name,
        active_model=active_model,
        train_seasons=train_seasons,
        test_seasons=actual_test_seasons,
        metrics_table=metrics_table,
        calibration_details=active_eval["per_class_calibration"],
    )

    if save_path is not None:
        bundle.save(save_path)

    global _CACHED_MODEL
    _CACHED_MODEL = bundle
    return bundle


def get_outcome_model(
    model: Optional[OutcomeModel] = None,
    artifact_path: str | Path = DEFAULT_ARTIFACT_PATH,
) -> OutcomeModel:
    """Return provided OutcomeModel or lazily load the saved versioned artifact."""
    global _CACHED_MODEL
    if model is not None:
        return model
    if _CACHED_MODEL is None:
        _CACHED_MODEL = OutcomeModel.load(artifact_path)
    return _CACHED_MODEL


def predict_probs(
    state: MatchState,
    batter: str,
    bowler: str,
    model: Optional[OutcomeModel] = None,
    artifact_path: str | Path = DEFAULT_ARTIFACT_PATH,
) -> dict[str, float]:
    """Unified probability interface across the 9 outcome classes."""
    active = get_outcome_model(model=model, artifact_path=artifact_path)
    return active.predict_probs(state, batter, bowler)


def format_results_table(model: OutcomeModel) -> str:
    """Format held-out season comparison and calibration check into a concise table."""
    lines = [
        f"Outcome Model Version : {model.version}",
        f"Train Seasons         : {', '.join(model.train_seasons)}",
        f"Test Seasons (heldout): {', '.join(model.test_seasons)}",
        f"Selected Active Model : {model.selected_model_name}",
        "",
        f"{'Model':<20} {'Log-Loss':>10} {'Brier':>10} {'ECE':>10} {'Train N':>10} {'Test N':>10}",
        "-" * 74,
    ]
    for row in model.metrics_table:
        marker = " *" if row["model"] == model.selected_model_name else ""
        lines.append(
            f"{row['model'] + marker:<20} "
            f"{row['log_loss']:>10.5f} "
            f"{row['brier_score']:>10.5f} "
            f"{row['ece']:>10.5f} "
            f"{row['train_balls']:>10d} "
            f"{row['test_balls']:>10d}"
        )

    lines.extend(
        [
            "",
            f"Calibration Check ({model.selected_model_name} on held-out seasons):",
            f"{'Outcome':<10} {'Pred Mean':>12} {'Actual Rate':>12} {'|Diff|':>10}",
            "-" * 48,
        ]
    )
    for cls_name in OUTCOME_CLASSES:
        c = model.calibration_details[cls_name]
        lines.append(
            f"{cls_name:<10} {c['pred_mean']:>12.4f} {c['actual_rate']:>12.4f} {c['abs_diff']:>10.4f}"
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate Project X18 outcome models.")
    parser.add_argument(
        "--test-seasons",
        default="2025,2026",
        help="Comma-separated held-out test seasons (default: 2025,2026).",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_ARTIFACT_PATH),
        help="Output artifact path for saved OutcomeModel.",
    )
    args = parser.parse_args()
    test_seasons = [s.strip() for s in args.test_seasons.split(",") if s.strip()]

    from app import app

    with app.app_context():
        df = build_delivery_dataframe(session=db.session)
        model = train_and_select_model(
            df,
            test_seasons=test_seasons or None,
            save_path=args.out,
        )
        print(format_results_table(model))
        print(f"\nSaved model artifact to: {args.out}")


if __name__ == "__main__":
    from engine.outcome_model import main as _engine_main

    _engine_main()
