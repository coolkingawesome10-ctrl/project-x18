import math

import numpy as np
import pandas as pd
import pytest
from flask import Flask

from engine.outcome_model import (
    MODEL_VERSION,
    OUTCOME_CLASSES,
    OUTCOME_TO_IDX,
    PHASE_TO_ID,
    BayesianMatchupModel,
    GBDTStateModel,
    LeagueAverageModel,
    OutcomeModel,
    build_delivery_dataframe,
    classify_delivery,
    predict_probs,
    split_by_season,
    train_and_select_model,
)
from engine.state import MatchState, build_state, get_phase
from models import Delivery, Match, db, ensure_schema_columns


def _make_synthetic_dataset(n_matches_per_season: int = 12) -> pd.DataFrame:
    """Create a realistic multi-season ball-by-ball DataFrame with clear signal across states & players."""
    rng = np.random.default_rng(123)
    rows = []
    seasons = ["2022", "2023", "2024", "2025"]
    match_id = 1

    # Distinct archetypes for batters and bowlers
    batters = {
        "Aggressor_A": {"type": "aggressor", "six_boost": 0.10, "dot_drop": -0.08},
        "Anchor_B": {"type": "anchor", "six_boost": -0.02, "dot_drop": 0.06},
    }
    bowlers = {
        "Death_X": {"type": "death", "wicket_boost": 0.03},
        "Middle_Y": {"type": "middle", "wicket_boost": 0.01},
    }

    for season in seasons:
        for _ in range(n_matches_per_season):
            for innings in (1, 2):
                score = 0
                wickets = 0
                target = 165 if innings == 2 else None
                for over in range(20):
                    phase = get_phase(over)
                    phase_id = PHASE_TO_ID[phase]
                    bowler = "Death_X" if phase == "Death Overs" else "Middle_Y"
                    for ball in range(6):
                        batter = "Aggressor_A" if phase != "Middle Overs" else "Anchor_B"
                        balls_left = 120 - (over * 6 + ball)
                        is_chasing = 1.0 if innings == 2 else 0.0
                        runs_req = float(max(0, (target or 0) - score)) if is_chasing else 0.0
                        overs_done = (120 - balls_left) / 6.0
                        crr = score / max(1.0 / 6.0, overs_done)
                        rrr = runs_req / max(1.0 / 6.0, balls_left / 6.0) if is_chasing else 0.0

                        # State & matchup dependent probabilities so models learn genuine signal
                        p_dot = 0.36 - 0.06 * phase_id + batters[batter]["dot_drop"]
                        p_6 = 0.05 + 0.04 * phase_id + batters[batter]["six_boost"]
                        p_4 = 0.12 + 0.02 * phase_id
                        p_wkt = 0.04 + 0.02 * phase_id + bowlers[bowler]["wicket_boost"]
                        p_wide = 0.03
                        p_nb = 0.005
                        p_2 = 0.06
                        p_3 = 0.005
                        p_1 = max(0.05, 1.0 - (p_dot + p_2 + p_3 + p_4 + p_6 + p_wkt + p_wide + p_nb))
                        probs = np.array([p_dot, p_1, p_2, p_3, p_4, p_6, p_wkt, p_wide, p_nb])
                        probs = np.clip(probs, 1e-4, None)
                        probs /= probs.sum()

                        outcome_idx = int(rng.choice(len(OUTCOME_CLASSES), p=probs))
                        outcome = OUTCOME_CLASSES[outcome_idx]

                        rows.append(
                            {
                                "match_id": match_id,
                                "season": season,
                                "match_date": f"{season}-04-01",
                                "innings": float(innings),
                                "over": float(over),
                                "ball_in_over": float(ball),
                                "batter": batter,
                                "bowler": bowler,
                                "phase": phase,
                                "phase_id": float(phase_id),
                                "score": float(score),
                                "wickets": float(wickets),
                                "wickets_in_hand": float(10 - wickets),
                                "balls_left": float(balls_left),
                                "overs_completed": float(overs_done),
                                "is_chasing": is_chasing,
                                "runs_required": runs_req,
                                "current_run_rate": crr,
                                "required_run_rate": rrr,
                                "bowler_legal_balls_bowled": float((over % 4) * 6 + ball),
                                "bowler_quota_remaining": float(24 - ((over % 4) * 6 + ball)),
                                "outcome": outcome,
                                "outcome_idx": outcome_idx,
                            }
                        )

                        if outcome in ("1", "2", "3", "4", "6"):
                            score += int(outcome)
                        elif outcome in ("wide", "no-ball"):
                            score += 1
                        elif outcome == "wicket":
                            wickets = min(10, wickets + 1)
            match_id += 1
    return pd.DataFrame.from_records(rows)


def _sample_state(phase: str = "Death Overs", over: int = 17) -> MatchState:
    return MatchState(
        match_id=1,
        innings=2,
        over=over,
        ball=0,
        score=142,
        wickets=4,
        balls_left=18,
        target=180,
        batters_at_crease=("Aggressor_A", "Anchor_B"),
        overs_bowled={"Death_X": 3.0},
        legal_balls_per_bowler={"Death_X": 18},
        last_over_bowler="Middle_Y",
        phase=phase,
    )


def test_probabilities_sum_to_one_and_valid(tmp_path):
    df = _make_synthetic_dataset(n_matches_per_season=10)
    bundle = train_and_select_model(
        df,
        test_seasons=["2025"],
        save_path=tmp_path / "model.pkl",
        gbdt_params={"n_estimators": 20, "max_depth": 2},
    )
    state = _sample_state()

    probs = bundle.predict_probs(state, "Aggressor_A", "Death_X")
    assert tuple(probs.keys()) == OUTCOME_CLASSES
    assert all(isinstance(v, float) and math.isfinite(v) and 0.0 <= v <= 1.0 for v in probs.values())
    assert sum(probs.values()) == pytest.approx(1.0, abs=1e-9)

    # Also test module-level predict_probs
    probs2 = predict_probs(state, "Aggressor_A", "Death_X", model=bundle)
    assert probs2 == probs


def test_unseen_players_no_nan(tmp_path):
    df = _make_synthetic_dataset(n_matches_per_season=8)
    train_df, _, _, _ = split_by_season(df, test_seasons=["2025"])

    bayes = BayesianMatchupModel().fit(train_df)
    gbdt = GBDTStateModel(n_estimators=15, max_depth=2).fit(train_df)
    state = _sample_state(phase="Middle Overs", over=10)

    for model in (bayes, gbdt):
        probs = model.predict_probs(state, "Brand New Batter", "Brand New Bowler")
        assert set(probs.keys()) == set(OUTCOME_CLASSES)
        assert all(math.isfinite(v) and not math.isnan(v) and v > 0.0 for v in probs.values())
        assert sum(probs.values()) == pytest.approx(1.0, abs=1e-9)


def test_small_sample_falls_back_to_type_matchup():
    df = _make_synthetic_dataset(n_matches_per_season=8)
    # Add a new bowler with only 2 balls in Death Overs (below min_type_samples)
    # whose raw observed outcome is 100% "6", and ensure smoothing/fallback prevents extreme spikes
    small_rows = df.iloc[:2].copy()
    small_rows["bowler"] = "TinySampleBowler"
    small_rows["phase"] = "Death Overs"
    small_rows["outcome"] = "6"
    small_rows["outcome_idx"] = OUTCOME_TO_IDX["6"]
    aug = pd.concat([df[df["season"] != "2025"], small_rows], ignore_index=True)

    bayes = BayesianMatchupModel(fallback_k=30.0).fit(aug)
    state = _sample_state(phase="Death Overs", over=17)
    probs = bayes.predict_probs(state, "Aggressor_A", "TinySampleBowler")

    assert sum(probs.values()) == pytest.approx(1.0, abs=1e-9)
    # Because of fallback to bowler_type ("unknown") vs batter_type ("aggressor"), p("6") stays realistic (< 0.4)
    assert probs["6"] < 0.40


def test_beats_league_average_and_season_split_disjoint(tmp_path):
    df = _make_synthetic_dataset(n_matches_per_season=12)
    train_df, test_df, train_seasons, test_seasons = split_by_season(df, test_seasons=["2025"])

    assert set(train_seasons).isdisjoint(set(test_seasons))
    assert set(train_df["match_id"]).isdisjoint(set(test_df["match_id"]))

    bundle = train_and_select_model(
        df,
        test_seasons=["2025"],
        save_path=tmp_path / "model.pkl",
        gbdt_params={"n_estimators": 30, "max_depth": 3},
    )
    by_name = {row["model"]: row for row in bundle.metrics_table}
    selected_loss = by_name[bundle.selected_model_name]["log_loss"]
    league_loss = by_name["league_avg"]["log_loss"]

    assert selected_loss < league_loss


def test_build_delivery_dataframe_matches_build_state_no_leakage():
    test_app = Flask(__name__)
    test_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    test_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(test_app)

    with test_app.app_context():
        db.create_all()
        ensure_schema_columns(db.engine)
        m = Match(
            code="IPL-PARITY-1",
            season="2024",
            competition="IPL",
            match_date="2024-04-10",
            venue="Test Ground",
            home_team="CSK",
            away_team="MI",
            home_short="CSK",
            away_short="MI",
            focus_team="CSK",
            captain="N/A",
            home_score="10/1 (1.0)",
            away_score="6/0 (0.2)",
            result_summary="In progress",
            pitch_conditions="Test",
            cricsheet_id="parity1",
            source="engine",
        )
        db.session.add(m)
        db.session.flush()

        deliveries = [
            Delivery(match_id=m.id, innings=1, over=0, ball=0, batter="A", bowler="B1", non_striker="B", runs_batter=4, runs_extras=0),
            Delivery(match_id=m.id, innings=1, over=0, ball=1, batter="A", bowler="B1", non_striker="B", runs_batter=0, runs_extras=1, extras_type="wides"),
            Delivery(match_id=m.id, innings=1, over=0, ball=2, batter="A", bowler="B1", non_striker="B", runs_batter=0, runs_extras=0, is_wicket=True, wicket_kind="bowled", player_out="A"),
            Delivery(match_id=m.id, innings=2, over=0, ball=0, batter="C", bowler="B2", non_striker="D", runs_batter=6, runs_extras=0),
            Delivery(match_id=m.id, innings=2, over=0, ball=1, batter="C", bowler="B2", non_striker="D", runs_batter=1, runs_extras=1, extras_type="noballs"),
        ]
        db.session.add_all(deliveries)
        db.session.commit()

        df = build_delivery_dataframe(session=db.session)
        assert len(df) == len(deliveries)

        for _, row in df.iterrows():
            st = build_state(
                int(row["match_id"]),
                int(row["innings"]),
                int(row["over"]),
                int(row["ball_in_over"]),
                session=db.session,
            )
            assert row["score"] == st.score
            assert row["wickets"] == st.wickets
            assert row["balls_left"] == st.balls_left
            assert row["bowler_legal_balls_bowled"] == st.legal_balls_per_bowler.get(row["bowler"], 0)
            assert row["phase"] == st.phase

        assert classify_delivery(0, 1, "wides", False, None) == "wide"
        assert classify_delivery(1, 1, "noballs", False, None) == "no-ball"
        assert classify_delivery(0, 0, None, True, "caught") == "wicket"
        assert classify_delivery(0, 0, None, True, "retired hurt") == "dot"


def test_save_and_load_preserves_version_and_predictions(tmp_path):
    df = _make_synthetic_dataset(n_matches_per_season=8)
    artifact = tmp_path / "outcome_model_test.pkl"
    bundle = train_and_select_model(
        df,
        test_seasons=["2025"],
        version=MODEL_VERSION,
        save_path=artifact,
        gbdt_params={"n_estimators": 15, "max_depth": 2},
    )
    loaded = OutcomeModel.load(artifact)
    state = _sample_state()

    assert loaded.version == MODEL_VERSION
    assert loaded.selected_model_name == bundle.selected_model_name
    assert loaded.predict_probs(state, "Aggressor_A", "Death_X") == bundle.predict_probs(
        state, "Aggressor_A", "Death_X"
    )
