import time

import numpy as np
import pytest

from app import app
from engine.outcome_model import OUTCOME_CLASSES, get_outcome_model
from engine.simulator import simulate_over, simulate_rest
from engine.state import MatchState, build_state
from models import Delivery, Match


def _base_state(
    innings: int = 1,
    over: int = 10,
    ball: int = 0,
    score: int = 80,
    wickets: int = 2,
    balls_left: int = 60,
    target: int | None = None,
    batters_at_crease: tuple[str, ...] = ("Batter_A", "Batter_B"),
    legal_balls_per_bowler: dict[str, int] | None = None,
    last_over_bowler: str | None = "Bowler_Prev",
    phase: str = "Middle Overs",
) -> MatchState:
    lpb = legal_balls_per_bowler or {"Bowler_Prev": 12, "Bowler_1": 6, "Bowler_2": 6}
    return MatchState(
        match_id=1,
        innings=innings,
        over=over,
        ball=ball,
        score=score,
        wickets=wickets,
        balls_left=balls_left,
        target=target,
        batters_at_crease=batters_at_crease,
        overs_bowled={k: round((v // 6) + (v % 6) * 0.1, 1) for k, v in lpb.items()},
        legal_balls_per_bowler=lpb,
        last_over_bowler=last_over_bowler,
        phase=phase,
    )


def _one_hot_probs(chosen: str) -> dict[str, float]:
    return {c: (1.0 if c == chosen else 0.0) for c in OUTCOME_CLASSES}


def test_seeded_determinism():
    state = _base_state()
    model = get_outcome_model()

    r1 = simulate_over(state, "Bowler_1", n=1000, seed=42, model=model)
    r2 = simulate_over(state, "Bowler_1", n=1000, seed=42, model=model)
    assert r1.seed == 42
    assert r1.runs_mean == r2.runs_mean
    assert r1.runs_quantiles == r2.runs_quantiles
    assert r1.runs_histogram == r2.runs_histogram
    assert r1.wickets_histogram == r2.wickets_histogram

    # Auto-generated seed is recorded and reproduces identically
    r_auto = simulate_over(state, "Bowler_1", n=500, seed=None, model=model)
    r_replay = simulate_over(state, "Bowler_1", n=500, seed=r_auto.seed, model=model)
    assert r_auto.runs_histogram == r_replay.runs_histogram

    # simulate_rest determinism
    state_end = _base_state(over=17, balls_left=18, phase="Death Overs", innings=2, target=190, score=155)
    plan = ["Bowler_1", "Bowler_2", "Bowler_1"]
    sr1 = simulate_rest(state_end, plan, n=400, seed=99, model=model)
    sr2 = simulate_rest(state_end, plan, n=400, seed=99, model=model)
    assert sr1.runs_histogram == sr2.runs_histogram
    assert sr1.win_prob == sr2.win_prob


def test_quota_and_consecutive_rules_enforced():
    state = _base_state(
        over=17,
        balls_left=18,
        last_over_bowler="Bowler_Prev",
        legal_balls_per_bowler={"Bowler_Prev": 18, "Bowler_Maxed": 24, "Bowler_1": 18, "Bowler_2": 18},
        phase="Death Overs",
    )
    model = get_outcome_model()

    # Consecutive overs banned
    with pytest.raises(ValueError, match="consecutive"):
        simulate_over(state, "Bowler_Prev", n=10, seed=1, model=model)

    # 4-over cap (24 legal balls) banned
    with pytest.raises(ValueError, match="4-over cap"):
        simulate_over(state, "Bowler_Maxed", n=10, seed=1, model=model)

    # simulate_rest rejects consecutive bowlers in plan
    with pytest.raises(ValueError, match="Consecutive"):
        simulate_rest(state, ["Bowler_1", "Bowler_1", "Bowler_2"], n=10, seed=1, model=model)

    # simulate_rest rejects exceeding 4-over cap across remaining overs
    with pytest.raises(ValueError, match="4-over cap"):
        simulate_rest(state, ["Bowler_1", "Bowler_2", "Bowler_1"], n=10, seed=1, model=model)

    # Valid mapping plan works
    valid_plan = {17: "Bowler_1", 18: "Bowler_Prev", 19: "Bowler_2"}
    res = simulate_rest(state, valid_plan, n=50, seed=1, model=model)
    assert res.overs_simulated == 3


def test_wides_noballs_add_ball_and_runs():
    state = _base_state(over=5, ball=0, balls_left=90, legal_balls_per_bowler={"B1": 0})
    seen_balls = []

    def fn(st: MatchState, batter: str, bowler: str) -> dict[str, float]:
        seen_balls.append(st.ball)
        if st.ball == 0:
            return _one_hot_probs("wide")
        if st.ball == 1:
            return _one_hot_probs("no-ball")
        return _one_hot_probs("1")

    res = simulate_over(state, "B1", n=25, seed=123, predict_fn=fn)
    # 1 wide + 1 no-ball + 6 legal singles = 8 total deliveries, 8 runs, 0 wickets
    assert res.runs_histogram == {8: 25}
    assert res.wickets_histogram == {0: 25}
    assert sorted(set(seen_balls)) == list(range(8))


def test_wickets_bring_next_batter_and_all_out():
    order = ["Op1", "Op2", "No3", "No4", "No5", "No6", "No7", "No8", "No9", "No10", "No11"]
    state = _base_state(
        over=4,
        ball=0,
        wickets=1,
        balls_left=96,
        batters_at_crease=("Op2", "No3"),
        legal_balls_per_bowler={"B1": 0},
    )
    striker_seq = []

    def fn(st: MatchState, batter: str, bowler: str) -> dict[str, float]:
        striker_seq.append((st.ball, batter))
        if st.ball == 0:
            return _one_hot_probs("wicket")  # Op2 out -> Op1 already skipped, No4 comes in
        return _one_hot_probs("dot")

    res = simulate_over(state, "B1", n=10, seed=7, batting_order=order, predict_fn=fn)
    assert res.wickets_histogram == {1: 10}
    assert (0, "Op2") in striker_seq
    assert (1, "No4") in striker_seq

    # 9 wickets down: 1 more wicket ends innings immediately
    state_9 = _base_state(wickets=9, balls_left=24, batters_at_crease=("No10", "No11"), legal_balls_per_bowler={"B1": 0})
    res_9 = simulate_over(
        state_9, "B1", n=20, seed=7, batting_order=order, predict_fn=lambda s, bat, bwl: _one_hot_probs("wicket")
    )
    assert res_9.wickets_histogram == {1: 20}
    assert res_9.runs_histogram == {0: 20}


def test_strike_rotation_and_end_of_over_swap():
    order = ["Bat1", "Bat2", "Bat3"]
    state = _base_state(
        over=10,
        ball=0,
        wickets=0,
        balls_left=12,
        batters_at_crease=("Bat1", "Bat2"),
        legal_balls_per_bowler={"B1": 0, "B2": 0},
        last_over_bowler=None,
    )
    observed = []

    def fn(st: MatchState, batter: str, bowler: str) -> dict[str, float]:
        observed.append((st.over, st.ball, batter))
        # Ball 0 of over 10: single -> swaps Bat1/Bat2 so Bat2 faces ball 1..5 (all dots)
        if st.over == 10 and st.ball == 0:
            return _one_hot_probs("1")
        return _one_hot_probs("dot")

    res = simulate_rest(state, ["B1", "B2"], n=5, seed=11, batting_order=order, predict_fn=fn)
    assert res.runs_histogram == {1: 5}
    assert (10, 0, "Bat1") in observed
    assert (10, 1, "Bat2") in observed
    assert (10, 5, "Bat2") in observed
    # End of over 10 swaps strike back to Bat1 for over 11 ball 0
    assert (11, 0, "Bat1") in observed


def test_target_ends_innings_in_chase():
    state = _base_state(
        innings=2,
        over=18,
        ball=0,
        score=176,
        target=180,
        balls_left=12,
        legal_balls_per_bowler={"B1": 0},
        phase="Death Overs",
    )
    res = simulate_over(
        state,
        "B1",
        n=50,
        seed=5,
        predict_fn=lambda s, bat, bwl: _one_hot_probs("4"),
    )
    # Stops immediately after 1st boundary (176 + 4 = 180 >= target)
    assert res.runs_histogram == {4: 50}
    assert res.total_score_mean == 180.0
    assert res.win_prob == 1.0


def test_performance_5000_sims_under_2s():
    state = _base_state(over=17, balls_left=18, innings=2, score=150, target=185, phase="Death Overs")
    model = get_outcome_model()

    t0 = time.perf_counter()
    res = simulate_over(state, "Bowler_1", n=5000, seed=42, model=model)
    elapsed = time.perf_counter() - t0

    assert res.n_sims == 5000
    assert sum(res.runs_histogram.values()) == 5000
    assert elapsed < 2.0


def test_simulated_mean_matches_heldout_phase_mean():
    model = get_outcome_model()
    with app.app_context():
        heldout_matches = (
            Match.query.filter(Match.source == "engine", Match.season.in_(["2025", "2026"]))
            .order_by(Match.id.asc())
            .all()
        )
        assert len(heldout_matches) >= 50

        sim_means = []
        actual_means = []
        # Evaluate Middle Overs (over 10, 0-indexed) across held-out 2025-2026 seasons
        for m in heldout_matches:
            ov_deliveries = Delivery.query.filter_by(match_id=m.id, innings=1, over=10).all()
            legal_cnt = sum(
                1
                for d in ov_deliveries
                if not d.extras_type or ("wides" not in d.extras_type and "noballs" not in d.extras_type)
            )
            if legal_cnt < 6:
                continue
            d0 = min(ov_deliveries, key=lambda d: d.ball)
            st = build_state(m.id, innings=1, over=10, ball=0)
            res = simulate_over(st, d0.bowler, n=300, seed=1000 + m.id, model=model)
            sim_means.append(res.runs_mean)
            actual_means.append(sum((d.runs_batter or 0) + (d.runs_extras or 0) for d in ov_deliveries))

        assert len(actual_means) >= 50
        diff = abs(float(np.mean(sim_means)) - float(np.mean(actual_means)))
        assert diff <= 1.5, f"Simulated mean {np.mean(sim_means):.2f} vs actual {np.mean(actual_means):.2f}"
