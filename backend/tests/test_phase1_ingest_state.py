import json
from pathlib import Path

import pytest
from flask import Flask

from engine.ingest import CorruptMatchFileError, ingest_directory, ingest_file
from engine.state import MatchState, build_state
from models import Delivery, Match, Player, db, ensure_schema_columns


@pytest.fixture()
def app_session():
    """Provide an isolated in-memory SQLite Flask-SQLAlchemy session per test."""
    test_app = Flask(__name__)
    test_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    test_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(test_app)

    with test_app.app_context():
        db.create_all()
        ensure_schema_columns(db.engine)
        yield db.session
        db.session.remove()
        db.drop_all()


def _make_match(session, code="IPL-TEST-1", cricsheet_id="999001", source="engine") -> Match:
    match = Match(
        code=code,
        season="2024",
        competition="IPL",
        match_date="2024-04-01",
        venue="Test Stadium",
        home_team="Chennai Super Kings",
        away_team="Mumbai Indians",
        home_short="CSK",
        away_short="MI",
        focus_team="Chennai Super Kings",
        captain="N/A",
        home_score="0/0 (0.0)",
        away_score="0/0 (0.0)",
        result_summary="CSK won",
        pitch_conditions="Test pitch",
        cricsheet_id=cricsheet_id,
        source=source,
    )
    session.add(match)
    session.flush()
    return match


def _write_json(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _legal_over_deliveries(batter="Batter A", non_striker="Batter B", bowler="Bowler 1", runs=1):
    return [
        {
            "batter": batter,
            "bowler": bowler,
            "non_striker": non_striker,
            "runs": {"batter": runs, "extras": 0, "total": runs},
        }
        for _ in range(6)
    ]


def test_state_at_ball_0(app_session):
    match = _make_match(app_session)
    # Seed innings 1 total = 15 (over 0: 6x2=12, over 1 ball 0: 3)
    for b in range(6):
        app_session.add(
            Delivery(
                match_id=match.id,
                innings=1,
                over=0,
                ball=b,
                batter="A",
                bowler="B1",
                non_striker="B",
                runs_batter=2,
                runs_extras=0,
            )
        )
    app_session.add(
        Delivery(
            match_id=match.id,
            innings=1,
            over=1,
            ball=0,
            batter="A",
            bowler="B2",
            non_striker="B",
            runs_batter=3,
            runs_extras=0,
        )
    )
    # Innings 2 ball 0 exists in DB; build_state at (0, 0) must NOT leak it
    app_session.add(
        Delivery(
            match_id=match.id,
            innings=2,
            over=0,
            ball=0,
            batter="C",
            bowler="B3",
            non_striker="D",
            runs_batter=6,
            runs_extras=0,
        )
    )
    app_session.commit()

    s1 = build_state(match.id, innings=1, over=0, ball=0, session=app_session)
    assert isinstance(s1, MatchState)
    assert s1.score == 0
    assert s1.wickets == 0
    assert s1.balls_left == 120
    assert s1.target is None
    assert s1.batters_at_crease == ()
    assert s1.overs_bowled == {}
    assert s1.last_over_bowler is None
    assert s1.phase == "Powerplay"

    s2 = build_state(match.id, innings=2, over=0, ball=0, session=app_session)
    assert s2.score == 0
    assert s2.wickets == 0
    assert s2.balls_left == 120
    assert s2.target == 16
    assert s2.batters_at_crease == ()
    assert s2.overs_bowled == {}
    assert s2.last_over_bowler is None
    assert s2.phase == "Powerplay"


def test_state_after_wicket(app_session):
    match = _make_match(app_session)
    app_session.add_all(
        [
            Delivery(
                match_id=match.id,
                innings=1,
                over=0,
                ball=0,
                batter="R Gaikwad",
                bowler="JJ Bumrah",
                non_striker="DP Conway",
                runs_batter=0,
                runs_extras=0,
                is_wicket=True,
                wicket_kind="bowled",
                player_out="R Gaikwad",
            ),
            # Ball 1 should NOT leak into state at (0, 1)
            Delivery(
                match_id=match.id,
                innings=1,
                over=0,
                ball=1,
                batter="AM Rahane",
                bowler="JJ Bumrah",
                non_striker="DP Conway",
                runs_batter=4,
                runs_extras=0,
            ),
        ]
    )
    app_session.commit()

    state = build_state(match.id, innings=1, over=0, ball=1, session=app_session)
    assert state.score == 0
    assert state.wickets == 1
    assert state.balls_left == 119
    assert state.batters_at_crease == ("DP Conway",)
    assert state.overs_bowled["JJ Bumrah"] == 0.1

    # Verify non-striker run-out and retired hurt handling
    match2 = _make_match(app_session, code="IPL-TEST-2", cricsheet_id="999002")
    app_session.add_all(
        [
            Delivery(
                match_id=match2.id,
                innings=1,
                over=0,
                ball=0,
                batter="Batter 1",
                bowler="Bowler 1",
                non_striker="Batter 2",
                runs_batter=1,
                runs_extras=0,
                is_wicket=True,
                wicket_kind="run out",
                player_out="Batter 2",
            ),
            Delivery(
                match_id=match2.id,
                innings=1,
                over=0,
                ball=1,
                batter="Batter 1",
                bowler="Bowler 1",
                non_striker="Batter 3",
                runs_batter=0,
                runs_extras=0,
                is_wicket=True,
                wicket_kind="retired hurt",
                player_out="Batter 1",
            ),
        ]
    )
    app_session.commit()

    after_runout = build_state(match2.id, innings=1, over=0, ball=1, session=app_session)
    assert after_runout.wickets == 1
    assert after_runout.batters_at_crease == ("Batter 1",)

    after_retired_hurt = build_state(match2.id, innings=1, over=0, ball=2, session=app_session)
    assert after_retired_hurt.wickets == 1  # retired hurt is NOT a team wicket
    assert after_retired_hurt.batters_at_crease == ("Batter 3",)
    assert after_retired_hurt.balls_left == 118


def test_state_after_wide(app_session):
    match = _make_match(app_session)
    app_session.add_all(
        [
            Delivery(
                match_id=match.id,
                innings=1,
                over=0,
                ball=0,
                batter="V Kohli",
                bowler="TA Boult",
                non_striker="F du Plessis",
                runs_batter=0,
                runs_extras=5,
                extras_type="wides",
                is_wicket=False,
            ),
            Delivery(
                match_id=match.id,
                innings=1,
                over=0,
                ball=1,
                batter="V Kohli",
                bowler="TA Boult",
                non_striker="F du Plessis",
                runs_batter=1,
                runs_extras=1,
                extras_type="noballs",
                is_wicket=False,
            ),
        ]
    )
    app_session.commit()

    after_wide = build_state(match.id, innings=1, over=0, ball=1, session=app_session)
    assert after_wide.score == 5
    assert after_wide.balls_left == 120
    assert after_wide.overs_bowled["TA Boult"] == 0.0
    assert after_wide.legal_balls_per_bowler["TA Boult"] == 0
    assert after_wide.batters_at_crease == ("V Kohli", "F du Plessis")

    after_noball = build_state(match.id, innings=1, over=0, ball=2, session=app_session)
    assert after_noball.score == 7
    assert after_noball.balls_left == 120
    assert after_noball.overs_bowled["TA Boult"] == 0.0


def test_super_over_excluded(app_session, tmp_path):
    payload = {
        "meta": {"data_version": "1.1.0"},
        "info": {
            "season": "2020/21",
            "dates": ["2020-10-18"],
            "venue": "Dubai International Cricket Stadium",
            "teams": ["Mumbai Indians", "Kings XI Punjab"],
            "event": {"name": "Indian Premier League"},
            "outcome": {"winner": "Kings XI Punjab", "eliminator": "Kings XI Punjab"},
            "players": {
                "Mumbai Indians": ["Q de Kock", "RG Sharma", "JJ Bumrah"],
                "Kings XI Punjab": ["KL Rahul", "MA Agarwal", "Mohammed Shami"],
            },
            "registry": {
                "people": {
                    "Q de Kock": "id1",
                    "RG Sharma": "id2",
                    "JJ Bumrah": "id3",
                    "KL Rahul": "id4",
                    "MA Agarwal": "id5",
                    "Mohammed Shami": "id6",
                }
            },
        },
        "innings": [
            {
                "team": "Mumbai Indians",
                "overs": [{"over": 0, "deliveries": _legal_over_deliveries("Q de Kock", "RG Sharma", "Mohammed Shami", 2)}],
            },
            {
                "team": "Kings XI Punjab",
                "overs": [{"over": 0, "deliveries": _legal_over_deliveries("KL Rahul", "MA Agarwal", "JJ Bumrah", 2)}],
            },
            {
                "team": "Kings XI Punjab",
                "super_over": True,
                "overs": [{"over": 0, "deliveries": _legal_over_deliveries("KL Rahul", "MA Agarwal", "JJ Bumrah", 1)}],
            },
            {
                "team": "Mumbai Indians",
                "super_over": True,
                "overs": [{"over": 0, "deliveries": _legal_over_deliveries("Q de Kock", "RG Sharma", "Mohammed Shami", 1)}],
            },
        ],
    }
    json_path = _write_json(tmp_path / "1216517_test.json", payload)

    report = ingest_directory(tmp_path, session=app_session, commit=True)
    assert report.matches_ingested == 1
    assert report.super_over_innings_skipped == 2
    assert report.deliveries_ingested == 12

    match = app_session.query(Match).filter_by(cricsheet_id="1216517_test").one()
    assert match.source == "engine"
    innings_values = {
        row[0] for row in app_session.query(Delivery.innings).filter_by(match_id=match.id).all()
    }
    assert innings_values == {1, 2}

    # Even if a super over row existed in DB, build_state rejects innings > 2
    with pytest.raises(ValueError):
        build_state(match.id, innings=3, over=0, ball=0, session=app_session)

    # Second innings target must equal innings 1 runs + 1 (12 + 1 = 13), ignoring super over
    s2 = build_state(match.id, innings=2, over=0, ball=0, session=app_session)
    assert s2.target == 13
    # JJ Bumrah bowled 0 legal balls before innings 2 (super over excluded)
    assert s2.overs_bowled == {}


def test_bowler_quota_correct(app_session, tmp_path):
    match = _make_match(app_session)
    # Bowler A bowls overs 0, 2, 4, 6 (4 legal overs = 24 balls) + 2 wides in over 6
    # Bowler B bowls overs 1, 3, 5 (3 legal overs = 18 balls)
    deliveries = []
    for ov in [0, 2, 4]:
        for b in range(6):
            deliveries.append(
                Delivery(
                    match_id=match.id,
                    innings=1,
                    over=ov,
                    ball=b,
                    batter="Bat1",
                    bowler="Bowler A",
                    non_striker="Bat2",
                    runs_batter=1,
                    runs_extras=0,
                )
            )
    for ov in [1, 3, 5]:
        for b in range(6):
            deliveries.append(
                Delivery(
                    match_id=match.id,
                    innings=1,
                    over=ov,
                    ball=b,
                    batter="Bat1",
                    bowler="Bowler B",
                    non_striker="Bat2",
                    runs_batter=1,
                    runs_extras=0,
                )
            )
    # Over 6: 2 wides + 6 legal balls by Bowler A = 8 deliveries, 6 legal balls
    for b in range(2):
        deliveries.append(
            Delivery(
                match_id=match.id,
                innings=1,
                over=6,
                ball=b,
                batter="Bat1",
                bowler="Bowler A",
                non_striker="Bat2",
                runs_batter=0,
                runs_extras=1,
                extras_type="wides",
            )
        )
    for b in range(2, 8):
        deliveries.append(
            Delivery(
                match_id=match.id,
                innings=1,
                over=6,
                ball=b,
                batter="Bat1",
                bowler="Bowler A",
                non_striker="Bat2",
                runs_batter=0,
                runs_extras=0,
            )
        )
    app_session.add_all(deliveries)
    app_session.commit()

    # Start of over 7 (Middle Overs)
    s7 = build_state(match.id, innings=1, over=7, ball=0, session=app_session)
    assert s7.phase == "Middle Overs"
    assert s7.last_over_bowler == "Bowler A"
    assert s7.overs_bowled["Bowler A"] == 4.0
    assert s7.legal_balls_per_bowler["Bowler A"] == 24
    assert s7.legal_balls_remaining_for("Bowler A") == 0
    assert s7.can_bowl_next_over("Bowler A") is False
    assert s7.overs_bowled["Bowler B"] == 3.0
    assert s7.legal_balls_remaining_for("Bowler B") == 6
    assert s7.can_bowl_next_over("Bowler B") is True

    # Start of over 6: Bowler B bowled over 5 -> cannot bowl consecutive over despite having quota
    s6 = build_state(match.id, innings=1, over=6, ball=0, session=app_session)
    assert s6.last_over_bowler == "Bowler B"
    assert s6.can_bowl_next_over("Bowler B") is False
    assert s6.can_bowl_next_over("Bowler A") is True

    # Death overs check
    s16 = build_state(match.id, innings=1, over=16, ball=0, session=app_session)
    assert s16.phase == "Death Overs"

    # Validation report flags a bowler exceeding 4 overs (>24 legal balls)
    bad_overs = [
        {"over": i, "deliveries": _legal_over_deliveries(bowler="Overworked Bowler")}
        for i in range(5)
    ]
    bad_payload = {
        "info": {
            "season": "2024",
            "dates": ["2024-04-02"],
            "venue": "Test Ground",
            "teams": ["CSK", "MI"],
        },
        "innings": [{"team": "CSK", "overs": bad_overs}],
    }
    bad_path = _write_json(tmp_path / "quota_violation.json", bad_payload)
    rep = ingest_directory(tmp_path, session=app_session, commit=True)
    assert rep.bowlers_exceeding_4_overs == 1
    assert rep.innings_non_120_legal_balls == 1


def test_ingest_validation_corrupt_and_duplicates(app_session, tmp_path):
    # Corrupt JSON file fails loudly
    corrupt_path = tmp_path / "corrupt.json"
    corrupt_path.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(CorruptMatchFileError):
        ingest_file(corrupt_path, session=app_session)

    # Missing top-level innings fails loudly
    missing_innings = _write_json(tmp_path / "no_innings.json", {"info": {"teams": ["A", "B"]}})
    with pytest.raises(CorruptMatchFileError):
        ingest_file(missing_innings, session=app_session)

    # Valid JSON with duplicate delivery slot (repeated over block) and missing venue/non_striker
    dup_payload = {
        "info": {
            "season": "2024",
            "dates": ["2024-04-05"],
            "teams": ["Chennai Super Kings", "Mumbai Indians"],
        },
        "innings": [
            {
                "team": "Chennai Super Kings",
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {"batter": "A", "bowler": "B", "runs": {"batter": 1, "extras": 0}},
                        ],
                    },
                    {
                        "over": 0,
                        "deliveries": [
                            {"batter": "A", "bowler": "B", "non_striker": "C", "runs": {"batter": 1, "extras": 0}},
                        ],
                    },
                ],
            }
        ],
    }
    dup_path = _write_json(tmp_path / "dup_missing.json", dup_payload)
    match = _make_match(app_session, code="SEED-1", cricsheet_id=None, source="seed")
    assert match.source == "seed"
    assert "source" not in match.to_summary_dict()  # API response shape unchanged

    from engine.ingest import ValidationReport

    report = ValidationReport()
    ingested = ingest_file(dup_path, session=app_session, report=report)
    app_session.commit()

    assert ingested.source == "engine"
    assert report.duplicate_deliveries == 1
    assert report.missing_fields >= 2  # venue + non_striker
    assert report.innings_non_120_legal_balls == 1
    assert "Duplicate deliveries" in report.format_summary()
    assert app_session.query(Player).count() >= 2
