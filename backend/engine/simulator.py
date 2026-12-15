import secrets
from dataclasses import dataclass
from typing import Callable, Mapping, Optional, Sequence, Union

import numpy as np

from engine.outcome_model import (
    NUM_CLASSES,
    OUTCOME_CLASSES,
    OUTCOME_TO_IDX,
    PHASE_TO_ID,
    BayesianMatchupModel,
    GBDTStateModel,
    OutcomeModel,
    get_outcome_model,
)
from engine.state import MAX_BOWLER_LEGAL_BALLS, MAX_INNINGS_LEGAL_BALLS, MatchState, get_phase
from models import Delivery, db

# Run values by outcome class index in OUTCOME_CLASSES:
# ("dot", "1", "2", "3", "4", "6", "wicket", "wide", "no-ball")
_OUTCOME_RUNS = np.array([0, 1, 2, 3, 4, 6, 0, 1, 1], dtype=np.int64)
_DOT_IDX = OUTCOME_TO_IDX["dot"]
_ONE_IDX = OUTCOME_TO_IDX["1"]
_THREE_IDX = OUTCOME_TO_IDX["3"]
_WICKET_IDX = OUTCOME_TO_IDX["wicket"]
_WIDE_IDX = OUTCOME_TO_IDX["wide"]
_NOBALL_IDX = OUTCOME_TO_IDX["no-ball"]

PredictFn = Callable[[MatchState, str, str], dict[str, float]]
BowlerPlan = Union[Sequence[str], Mapping[int, str]]


@dataclass(frozen=True)
class SimulationResult:
    """Distribution summary of Monte Carlo simulated runs, wickets, and win probability."""

    n_sims: int
    seed: int
    overs_simulated: int
    runs_mean: float
    runs_std: float
    runs_quantiles: dict[str, float]
    runs_histogram: dict[int, int]
    wickets_mean: float
    wickets_std: float
    wickets_quantiles: dict[str, float]
    wickets_histogram: dict[int, int]
    total_score_mean: float
    win_prob: Optional[float]

    def to_dict(self) -> dict:
        return {
            "n_sims": self.n_sims,
            "seed": self.seed,
            "overs_simulated": self.overs_simulated,
            "runs_mean": self.runs_mean,
            "runs_std": self.runs_std,
            "runs_quantiles": self.runs_quantiles,
            "runs_histogram": self.runs_histogram,
            "wickets_mean": self.wickets_mean,
            "wickets_std": self.wickets_std,
            "wickets_quantiles": self.wickets_quantiles,
            "wickets_histogram": self.wickets_histogram,
            "total_score_mean": self.total_score_mean,
            "win_prob": self.win_prob,
        }


def _resolve_seed(seed: Optional[int]) -> int:
    if seed is not None:
        return int(seed)
    return int(secrets.randbits(32))


def _summarize_samples(
    runs: np.ndarray,
    wickets: np.ndarray,
    n_sims: int,
    seed: int,
    overs_simulated: int,
    initial_score: int,
    final_scores: np.ndarray,
    innings: int,
    target: Optional[int],
) -> SimulationResult:
    q_levels = [10, 25, 50, 75, 90]
    q_names = ["p10", "p25", "p50", "p75", "p90"]

    r_vals, r_cnts = np.unique(runs, return_counts=True)
    w_vals, w_cnts = np.unique(wickets, return_counts=True)

    r_quants = np.percentile(runs, q_levels)
    w_quants = np.percentile(wickets, q_levels)

    win_prob: Optional[float] = None
    if innings == 2 and target is not None:
        win_prob = float(np.mean(final_scores >= target))

    return SimulationResult(
        n_sims=n_sims,
        seed=seed,
        overs_simulated=overs_simulated,
        runs_mean=float(np.mean(runs)),
        runs_std=float(np.std(runs)),
        runs_quantiles={k: float(v) for k, v in zip(q_names, r_quants)},
        runs_histogram={int(k): int(v) for k, v in zip(r_vals, r_cnts)},
        wickets_mean=float(np.mean(wickets)),
        wickets_std=float(np.std(wickets)),
        wickets_quantiles={k: float(v) for k, v in zip(q_names, w_quants)},
        wickets_histogram={int(k): int(v) for k, v in zip(w_vals, w_cnts)},
        total_score_mean=float(initial_score + np.mean(runs)),
        win_prob=win_prob,
    )


def get_batting_order(match_id: int, innings: int, session=None) -> list[str]:
    """Extract chronological batting order from Delivery rows for (match_id, innings)."""
    sess = session or db.session
    rows = (
        sess.query(Delivery.batter, Delivery.non_striker)
        .filter(Delivery.match_id == match_id, Delivery.innings == innings)
        .order_by(Delivery.over.asc(), Delivery.ball.asc())
        .all()
    )
    order: list[str] = []
    seen: set[str] = set()
    for bat, nst in rows:
        for name in (bat, nst):
            if name and name not in seen:
                seen.add(name)
                order.append(name)
    return order


def resolve_lineup_from_state(
    state: MatchState,
    batting_order: Optional[Sequence[str]] = None,
    session=None,
) -> list[str]:
    """Build active + remaining batting lineup [striker, non_striker, incoming_1, ...].

    Skips already-dismissed batters consistent with state.wickets and pads up to
    11 - state.wickets slots so 10-wicket collapses can always be simulated.
    """
    base_order: list[str] = []
    if batting_order is not None:
        for name in batting_order:
            if name and name not in base_order:
                base_order.append(str(name))
    else:
        try:
            db_order = get_batting_order(state.match_id, state.innings, session=session)
            for name in db_order:
                if name and name not in base_order:
                    base_order.append(name)
        except RuntimeError:
            # Outside Flask app context (e.g., pure unit tests with synthetic MatchState)
            pass

    crease = [str(b) for b in state.batters_at_crease if b]
    for b in crease:
        if b not in base_order:
            base_order.append(b)

    # Pad to 11 batters minimum
    pad_idx = 1
    while len(base_order) < 11:
        cand = f"Batter_{pad_idx}"
        pad_idx += 1
        if cand not in base_order:
            base_order.append(cand)

    crease_set = set(crease)
    non_crease = [b for b in base_order if b not in crease_set]
    # The first `state.wickets` batters not currently at the crease have already been dismissed
    remaining = non_crease[min(state.wickets, len(non_crease)) :]

    if len(crease) >= 2:
        lineup = [crease[0], crease[1]] + remaining
    elif len(crease) == 1:
        # Immediately after a wicket before the new batter faces a ball
        incoming = remaining[0] if remaining else "Batter_Fallback"
        rest = remaining[1:] if len(remaining) > 1 else []
        lineup = [incoming, crease[0]] + rest
    else:
        # Ball 0 of innings
        lineup = [base_order[0], base_order[1]] + base_order[2:]

    needed = max(2, 11 - state.wickets)
    while len(lineup) < needed:
        cand = f"Batter_{pad_idx}"
        pad_idx += 1
        if cand not in lineup:
            lineup.append(cand)

    return lineup


def _prob_dict_to_vec(p_dict: dict[str, float]) -> np.ndarray:
    vec = np.array([float(p_dict[c]) for c in OUTCOME_CLASSES], dtype=np.float64)
    vec = np.where(np.isfinite(vec), vec, 1e-12)
    vec = np.clip(vec, 1e-12, None)
    return vec / vec.sum()


def _compute_step_probabilities(
    active_indices: np.ndarray,
    innings: int,
    over_num: int,
    delivery_in_over: int,
    score: np.ndarray,
    wickets: np.ndarray,
    balls_left: np.ndarray,
    target: Optional[int],
    striker_idx: np.ndarray,
    bowler_balls: np.ndarray,
    bowler: str,
    lineup: list[str],
    model: Optional[OutcomeModel],
    predict_fn: Optional[PredictFn],
) -> np.ndarray:
    """Compute (k_active, 9) probability matrix for all active sims at the current delivery."""
    k = active_indices.size
    phase = get_phase(over_num)
    phase_id = float(PHASE_TO_ID[phase])

    # Fast vectorized path for saved/provided OutcomeModel backed by GBDTStateModel
    if predict_fn is None and model is not None and isinstance(model.active_model, GBDTStateModel):
        sc = score[active_indices].astype(np.float64)
        wk = wickets[active_indices].astype(np.float64)
        bl = balls_left[active_indices].astype(np.float64)
        bb = bowler_balls[active_indices].astype(np.float64)

        overs_done = (MAX_INNINGS_LEGAL_BALLS - bl) / 6.0
        is_chasing = 1.0 if (innings == 2 and target is not None) else 0.0
        if is_chasing and target is not None:
            runs_req = np.maximum(0.0, float(target) - sc)
            rrr = runs_req / np.maximum(1.0 / 6.0, bl / 6.0)
        else:
            runs_req = np.zeros(k, dtype=np.float64)
            rrr = np.zeros(k, dtype=np.float64)
        crr = sc / np.maximum(1.0 / 6.0, overs_done)

        X = np.empty((k, 15), dtype=np.float64)
        X[:, 0] = float(innings)
        X[:, 1] = float(over_num)
        X[:, 2] = float(min(delivery_in_over, 10))
        X[:, 3] = sc
        X[:, 4] = wk
        X[:, 5] = np.maximum(0.0, 10.0 - wk)
        X[:, 6] = bl
        X[:, 7] = overs_done
        X[:, 8] = phase_id
        X[:, 9] = is_chasing
        X[:, 10] = runs_req
        X[:, 11] = crr
        X[:, 12] = rrr
        X[:, 13] = bb
        X[:, 14] = np.maximum(0.0, float(MAX_BOWLER_LEGAL_BALLS) - bb)

        uniq_X, inv = np.unique(X, axis=0, return_inverse=True)
        uniq_probs = model.active_model.predict_proba_features(uniq_X)
        return uniq_probs[inv]

    # Fast lookup path for BayesianMatchupModel (depends only on phase, striker, bowler)
    if predict_fn is None and model is not None and isinstance(model.active_model, BayesianMatchupModel):
        s_idx = striker_idx[active_indices]
        uniq_s, inv = np.unique(s_idx, return_inverse=True)
        uniq_probs = np.empty((uniq_s.size, NUM_CLASSES), dtype=np.float64)
        dummy_state = MatchState(
            match_id=0,
            innings=innings,
            over=over_num,
            ball=delivery_in_over,
            score=0,
            wickets=0,
            balls_left=MAX_INNINGS_LEGAL_BALLS,
            target=target,
            batters_at_crease=(),
            overs_bowled={},
            legal_balls_per_bowler={},
            last_over_bowler=None,
            phase=phase,
        )
        for pos, bat_i in enumerate(uniq_s):
            uniq_probs[pos] = _prob_dict_to_vec(
                model.predict_probs(dummy_state, lineup[int(bat_i)], bowler)
            )
        return uniq_probs[inv]

    # Generic path (custom predict_fn or other model): deduplicate identical state keys
    fn: PredictFn = predict_fn if predict_fn is not None else model.predict_probs  # type: ignore[union-attr]
    sc_arr = score[active_indices]
    wk_arr = wickets[active_indices]
    bl_arr = balls_left[active_indices]
    si_arr = striker_idx[active_indices]
    bb_arr = bowler_balls[active_indices]

    keys = np.column_stack([sc_arr, wk_arr, bl_arr, si_arr, bb_arr])
    uniq_keys, inv = np.unique(keys, axis=0, return_inverse=True)
    uniq_probs = np.empty((uniq_keys.shape[0], NUM_CLASSES), dtype=np.float64)

    for pos, (s_val, w_val, bl_val, bat_i, bb_val) in enumerate(uniq_keys):
        sim_state = MatchState(
            match_id=0,
            innings=innings,
            over=over_num,
            ball=delivery_in_over,
            score=int(s_val),
            wickets=int(w_val),
            balls_left=int(bl_val),
            target=target,
            batters_at_crease=(lineup[int(bat_i)],),
            overs_bowled={},
            legal_balls_per_bowler={bowler: int(bb_val)},
            last_over_bowler=None,
            phase=phase,
        )
        uniq_probs[pos] = _prob_dict_to_vec(fn(sim_state, lineup[int(bat_i)], bowler))

    return uniq_probs[inv]


def _simulate_over_step(
    rng: np.random.Generator,
    active: np.ndarray,
    innings: int,
    over_num: int,
    start_delivery_in_over: int,
    legal_balls_this_over: int,
    score: np.ndarray,
    wickets: np.ndarray,
    balls_left: np.ndarray,
    target: Optional[int],
    striker_idx: np.ndarray,
    non_striker_idx: np.ndarray,
    next_idx: np.ndarray,
    bowler_balls: np.ndarray,
    bowler: str,
    lineup: list[str],
    model: Optional[OutcomeModel],
    predict_fn: Optional[PredictFn],
    max_deliveries_per_over: int = 30,
) -> None:
    """Mutate simulation trajectory arrays in-place across one over."""
    over_rem = np.where(active, legal_balls_this_over, 0)
    delivery_idx = start_delivery_in_over

    for _ in range(max_deliveries_per_over):
        step_mask = active & (over_rem > 0)
        if not np.any(step_mask):
            break

        active_idx = np.flatnonzero(step_mask)
        prob_mat = _compute_step_probabilities(
            active_indices=active_idx,
            innings=innings,
            over_num=over_num,
            delivery_in_over=delivery_idx,
            score=score,
            wickets=wickets,
            balls_left=balls_left,
            target=target,
            striker_idx=striker_idx,
            bowler_balls=bowler_balls,
            bowler=bowler,
            lineup=lineup,
            model=model,
            predict_fn=predict_fn,
        )

        # Vectorized multinomial sampling across all active trajectories
        u = rng.random(active_idx.size)
        cdf = np.cumsum(prob_mat, axis=1)
        cdf[:, -1] = 1.0
        outcomes = (u[:, None] > cdf).sum(axis=1)

        # Runs scored
        score[active_idx] += _OUTCOME_RUNS[outcomes]

        # Legal ball vs wide/no-ball (extras add a ball by not decrementing over_rem/balls_left)
        is_legal = (outcomes != _WIDE_IDX) & (outcomes != _NOBALL_IDX)
        legal_idx = active_idx[is_legal]
        if legal_idx.size > 0:
            balls_left[legal_idx] -= 1
            over_rem[legal_idx] -= 1
            bowler_balls[legal_idx] += 1

        # Strike rotation on 1 or 3 runs
        odd_runs = (outcomes == _ONE_IDX) | (outcomes == _THREE_IDX)
        odd_idx = active_idx[odd_runs]
        if odd_idx.size > 0:
            tmp = striker_idx[odd_idx].copy()
            striker_idx[odd_idx] = non_striker_idx[odd_idx]
            non_striker_idx[odd_idx] = tmp

        # Wickets bring in the next batter in the real batting order
        is_wkt = outcomes == _WICKET_IDX
        wkt_idx = active_idx[is_wkt]
        if wkt_idx.size > 0:
            wickets[wkt_idx] += 1
            not_all_out = wickets[wkt_idx] < 10
            surv_idx = wkt_idx[not_all_out]
            if surv_idx.size > 0:
                striker_idx[surv_idx] = next_idx[surv_idx]
                next_idx[surv_idx] += 1
            all_out_idx = wkt_idx[~not_all_out]
            if all_out_idx.size > 0:
                active[all_out_idx] = False

        # Target & innings-end checks
        if innings == 2 and target is not None:
            chased = active & (score >= target)
            if np.any(chased):
                active[chased] = False
        active &= (balls_left > 0) & (wickets < 10)
        delivery_idx += 1

    # End of over swaps strike for all continuing trajectories
    if np.any(active):
        tmp = striker_idx[active].copy()
        striker_idx[active] = non_striker_idx[active]
        non_striker_idx[active] = tmp


def _validate_single_over_rules(state: MatchState, bowler: str, need_balls: int) -> None:
    if state.innings not in (1, 2):
        raise ValueError(f"Unsupported innings={state.innings}; expected 1 or 2.")
    if not bowler or not str(bowler).strip():
        raise ValueError("Bowler name must be non-empty.")
    if state.last_over_bowler is not None and bowler == state.last_over_bowler:
        raise ValueError(
            f"Bowler '{bowler}' cannot bowl consecutive overs (bowled over {state.over - 1})."
        )
    quota_left = state.legal_balls_remaining_for(bowler, max_overs=4)
    if quota_left <= 0 or quota_left < need_balls:
        raise ValueError(
            f"Bowler '{bowler}' exceeds 4-over cap (remaining legal balls: {quota_left}, needed: {need_balls})."
        )


def _normalize_and_validate_plan(
    state: MatchState, bowler_plan: BowlerPlan
) -> tuple[list[str], list[int]]:
    if state.balls_left <= 0 or state.wickets >= 10:
        return [], []
    if state.innings == 2 and state.target is not None and state.score >= state.target:
        return [], []

    first_over_balls = state.balls_left % 6 or 6
    first_over_balls = min(first_over_balls, state.balls_left)
    rem_balls = state.balls_left - first_over_balls
    full_overs_after = rem_balls // 6
    num_overs = 1 + full_overs_after
    over_ball_counts = [first_over_balls] + [6] * full_overs_after

    if isinstance(bowler_plan, Mapping):
        plan: list[str] = []
        for offset in range(num_overs):
            ov = state.over + offset
            if ov not in bowler_plan:
                raise ValueError(f"bowler_plan mapping missing over {ov}.")
            plan.append(str(bowler_plan[ov]))
    else:
        if len(bowler_plan) < num_overs:
            raise ValueError(
                f"bowler_plan needs at least {num_overs} overs for {state.balls_left} balls left, "
                f"got {len(bowler_plan)}."
            )
        plan = [str(b) for b in bowler_plan[:num_overs]]

    prev_bowler = state.last_over_bowler
    ball_counts = dict(state.legal_balls_per_bowler)

    for idx, (bowler, n_balls) in enumerate(zip(plan, over_ball_counts)):
        if not bowler or not bowler.strip():
            raise ValueError(f"Empty bowler name at plan index {idx}.")
        if prev_bowler is not None and bowler == prev_bowler:
            raise ValueError(
                f"Consecutive overs violation for '{bowler}' at over {state.over + idx}."
            )
        new_total = ball_counts.get(bowler, 0) + n_balls
        if new_total > MAX_BOWLER_LEGAL_BALLS:
            raise ValueError(
                f"4-over cap violation for '{bowler}': {new_total} legal balls > {MAX_BOWLER_LEGAL_BALLS}."
            )
        ball_counts[bowler] = new_total
        prev_bowler = bowler

    return plan, over_ball_counts


def simulate_over(
    state: MatchState,
    bowler: str,
    n: int = 5000,
    seed: Optional[int] = None,
    batting_order: Optional[Sequence[str]] = None,
    model: Optional[OutcomeModel] = None,
    predict_fn: Optional[PredictFn] = None,
    session=None,
) -> SimulationResult:
    """Monte Carlo simulate the current/next over bowled by `bowler`."""
    if n <= 0:
        raise ValueError(f"n must be positive, got {n}")

    used_seed = _resolve_seed(seed)
    rng = np.random.default_rng(used_seed)

    already_finished = (
        state.balls_left <= 0
        or state.wickets >= 10
        or (state.innings == 2 and state.target is not None and state.score >= state.target)
    )
    if already_finished:
        zeros = np.zeros(n, dtype=np.int64)
        final_scores = np.full(n, state.score, dtype=np.int64)
        return _summarize_samples(
            zeros, zeros, n, used_seed, 0, state.score, final_scores, state.innings, state.target
        )

    need_balls = min(state.balls_left % 6 or 6, state.balls_left)
    _validate_single_over_rules(state, bowler, need_balls)

    active_model = None if predict_fn is not None else get_outcome_model(model=model)
    lineup = resolve_lineup_from_state(state, batting_order=batting_order, session=session)

    score = np.full(n, state.score, dtype=np.int64)
    wickets = np.full(n, state.wickets, dtype=np.int64)
    balls_left = np.full(n, state.balls_left, dtype=np.int64)
    striker_idx = np.zeros(n, dtype=np.int64)
    non_striker_idx = np.ones(n, dtype=np.int64)
    next_idx = np.full(n, 2, dtype=np.int64)
    bowler_balls = np.full(n, state.legal_balls_per_bowler.get(bowler, 0), dtype=np.int64)
    active = np.ones(n, dtype=bool)

    _simulate_over_step(
        rng=rng,
        active=active,
        innings=state.innings,
        over_num=state.over,
        start_delivery_in_over=state.ball,
        legal_balls_this_over=need_balls,
        score=score,
        wickets=wickets,
        balls_left=balls_left,
        target=state.target,
        striker_idx=striker_idx,
        non_striker_idx=non_striker_idx,
        next_idx=next_idx,
        bowler_balls=bowler_balls,
        bowler=bowler,
        lineup=lineup,
        model=active_model,
        predict_fn=predict_fn,
    )

    runs_scored = score - state.score
    wickets_lost = wickets - state.wickets
    return _summarize_samples(
        runs_scored,
        wickets_lost,
        n,
        used_seed,
        1,
        state.score,
        score,
        state.innings,
        state.target,
    )


def simulate_rest(
    state: MatchState,
    bowler_plan: BowlerPlan,
    n: int = 5000,
    seed: Optional[int] = None,
    batting_order: Optional[Sequence[str]] = None,
    model: Optional[OutcomeModel] = None,
    predict_fn: Optional[PredictFn] = None,
    session=None,
) -> SimulationResult:
    """Monte Carlo simulate the remainder of the innings under `bowler_plan`."""
    if n <= 0:
        raise ValueError(f"n must be positive, got {n}")

    used_seed = _resolve_seed(seed)
    rng = np.random.default_rng(used_seed)

    plan, over_ball_counts = _normalize_and_validate_plan(state, bowler_plan)
    if not plan:
        zeros = np.zeros(n, dtype=np.int64)
        final_scores = np.full(n, state.score, dtype=np.int64)
        return _summarize_samples(
            zeros, zeros, n, used_seed, 0, state.score, final_scores, state.innings, state.target
        )

    active_model = None if predict_fn is not None else get_outcome_model(model=model)
    lineup = resolve_lineup_from_state(state, batting_order=batting_order, session=session)

    score = np.full(n, state.score, dtype=np.int64)
    wickets = np.full(n, state.wickets, dtype=np.int64)
    balls_left = np.full(n, state.balls_left, dtype=np.int64)
    striker_idx = np.zeros(n, dtype=np.int64)
    non_striker_idx = np.ones(n, dtype=np.int64)
    next_idx = np.full(n, 2, dtype=np.int64)
    active = np.ones(n, dtype=bool)

    bowler_balls_map: dict[str, np.ndarray] = {
        b: np.full(n, state.legal_balls_per_bowler.get(b, 0), dtype=np.int64)
        for b in set(plan)
    }

    for offset, (bowler, need_balls) in enumerate(zip(plan, over_ball_counts)):
        if not np.any(active):
            break
        over_num = state.over + offset
        start_ball = state.ball if offset == 0 else 0
        _simulate_over_step(
            rng=rng,
            active=active,
            innings=state.innings,
            over_num=over_num,
            start_delivery_in_over=start_ball,
            legal_balls_this_over=need_balls,
            score=score,
            wickets=wickets,
            balls_left=balls_left,
            target=state.target,
            striker_idx=striker_idx,
            non_striker_idx=non_striker_idx,
            next_idx=next_idx,
            bowler_balls=bowler_balls_map[bowler],
            bowler=bowler,
            lineup=lineup,
            model=active_model,
            predict_fn=predict_fn,
        )

    runs_scored = score - state.score
    wickets_lost = wickets - state.wickets
    return _summarize_samples(
        runs_scored,
        wickets_lost,
        n,
        used_seed,
        len(plan),
        state.score,
        score,
        state.innings,
        state.target,
    )
