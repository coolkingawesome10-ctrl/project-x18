from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
<<<<<<< HEAD
from sqlalchemy import text
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class Match(db.Model):
    __tablename__ = "matches"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    season = db.Column(db.String(16), nullable=False)
    competition = db.Column(db.String(64), nullable=False)
    match_date = db.Column(db.String(32), nullable=False)
    venue = db.Column(db.String(120), nullable=False)
    home_team = db.Column(db.String(80), nullable=False)
    away_team = db.Column(db.String(80), nullable=False)
    home_short = db.Column(db.String(10), nullable=False)
    away_short = db.Column(db.String(10), nullable=False)
    focus_team = db.Column(db.String(80), nullable=False)
    captain = db.Column(db.String(80), nullable=False)
    home_score = db.Column(db.String(40), nullable=False)
    away_score = db.Column(db.String(40), nullable=False)
    result_summary = db.Column(db.String(120), nullable=False)
    pitch_conditions = db.Column(db.String(200), nullable=False)
    executive_summary = db.Column(db.Text, nullable=False, default="")
    executive_updated_by = db.Column(db.String(80), nullable=False, default="System Analyst")
    executive_updated_at = db.Column(db.DateTime, nullable=False, default=utcnow)
<<<<<<< HEAD
    cricsheet_id = db.Column(db.String(40), unique=True, nullable=True)
    source = db.Column(db.String(16), nullable=False, default="seed")
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7

    decisions = db.relationship(
        "Decision", backref="match", lazy=True, cascade="all, delete-orphan"
    )
<<<<<<< HEAD
    raw_deliveries = db.relationship(
        "Delivery", backref="match", lazy=True, cascade="all, delete-orphan"
    )
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7

    def to_summary_dict(self):
        decisions = self.decisions
        count = len(decisions)
        avg_dec = round(sum(d.decision_score for d in decisions) / count, 1) if count else 0.0
        avg_exe = round(sum(d.execution_score for d in decisions) / count, 1) if count else 0.0
        avg_luck = round(sum(d.luck_score for d in decisions) / count, 1) if count else 0.0
        avg_conf = round(sum(d.confidence_score for d in decisions) / count, 1) if count else 0.0
        return {
            "id": self.id,
            "code": self.code,
            "season": self.season,
            "competition": self.competition,
            "match_date": self.match_date,
            "venue": self.venue,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "home_short": self.home_short,
            "away_short": self.away_short,
            "focus_team": self.focus_team,
            "captain": self.captain,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "result_summary": self.result_summary,
            "pitch_conditions": self.pitch_conditions,
            "decision_count": count,
            "avg_decision_score": avg_dec,
            "avg_execution_score": avg_exe,
            "avg_luck_score": avg_luck,
            "avg_confidence_score": avg_conf,
        }


class Decision(db.Model):
    __tablename__ = "decisions"

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("matches.id"), nullable=False)
    over_num = db.Column(db.Integer, nullable=False)
    ball_ref = db.Column(db.String(32), nullable=False)
    phase = db.Column(db.String(32), nullable=False)
    decision_type = db.Column(db.String(64), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    actor = db.Column(db.String(120), nullable=False)
    traditional_view = db.Column(db.String(200), nullable=False)
    actual_outcome = db.Column(db.String(160), nullable=False)
    win_prob_swing = db.Column(db.Float, nullable=False, default=0.0)
    impact_rank = db.Column(db.Integer, nullable=False, default=1)

    decision_score = db.Column(db.Integer, nullable=False)
    original_decision_score = db.Column(db.Integer, nullable=False)
    execution_score = db.Column(db.Integer, nullable=False)
    luck_score = db.Column(db.Integer, nullable=False)
    luck_label = db.Column(db.String(40), nullable=False)
    confidence_score = db.Column(db.Integer, nullable=False)
    confidence_label = db.Column(db.String(24), nullable=False)

    situation_score = db.Column(db.String(80), nullable=False)
    situation_need = db.Column(db.String(120), nullable=False)
    batters_at_crease = db.Column(db.String(160), nullable=False)
    available_bowlers = db.Column(db.String(220), nullable=False)
    stated_plan = db.Column(db.String(240), nullable=False)
    pre_decision_explanation = db.Column(db.Text, nullable=False)
    lesson = db.Column(db.Text, nullable=False)

    video_clip_title = db.Column(db.String(140), nullable=False)
    video_duration = db.Column(db.String(20), nullable=False)
    video_timestamps = db.Column(db.String(100), nullable=False)

    is_overridden = db.Column(db.Boolean, nullable=False, default=False)
    override_reason = db.Column(db.Text, nullable=False, default="")
    override_by = db.Column(db.String(80), nullable=False, default="")
    override_role = db.Column(db.String(40), nullable=False, default="")
    override_at = db.Column(db.DateTime, nullable=True)

    alternatives = db.relationship(
        "DecisionAlternative",
        backref="decision",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="DecisionAlternative.projected_score.desc()",
    )
    deliveries = db.relationship(
        "DeliveryExecution",
        backref="decision",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="DeliveryExecution.id.asc()",
    )
    notes = db.relationship(
        "CoachNote",
        backref="decision",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="CoachNote.created_at.desc()",
    )

    def to_row_dict(self):
        return {
            "id": self.id,
            "match_id": self.match_id,
            "over_num": self.over_num,
            "ball_ref": self.ball_ref,
            "phase": self.phase,
            "decision_type": self.decision_type,
            "title": self.title,
            "actor": self.actor,
            "traditional_view": self.traditional_view,
            "actual_outcome": self.actual_outcome,
            "win_prob_swing": self.win_prob_swing,
            "impact_rank": self.impact_rank,
            "decision_score": self.decision_score,
            "original_decision_score": self.original_decision_score,
            "execution_score": self.execution_score,
            "luck_score": self.luck_score,
            "luck_label": self.luck_label,
            "confidence_score": self.confidence_score,
            "confidence_label": self.confidence_label,
            "stated_plan": self.stated_plan,
            "lesson": self.lesson,
            "is_overridden": self.is_overridden,
            "override_reason": self.override_reason,
            "override_by": self.override_by,
            "override_role": self.override_role,
        }

    def to_detail_dict(self):
        data = self.to_row_dict()
        data.update(
            {
                "match": self.match.to_summary_dict(),
                "situation_score": self.situation_score,
                "situation_need": self.situation_need,
                "batters_at_crease": self.batters_at_crease,
                "available_bowlers": self.available_bowlers,
                "pre_decision_explanation": self.pre_decision_explanation,
                "video_clip_title": self.video_clip_title,
                "video_duration": self.video_duration,
                "video_timestamps": self.video_timestamps,
                "override_at": self.override_at.isoformat() if self.override_at else None,
                "alternatives": [a.to_dict() for a in self.alternatives],
                "deliveries": [d.to_dict() for d in self.deliveries],
                "notes": [n.to_dict() for n in self.notes],
            }
        )
        return data


class DecisionAlternative(db.Model):
    __tablename__ = "decision_alternatives"

    id = db.Column(db.Integer, primary_key=True)
    decision_id = db.Column(db.Integer, db.ForeignKey("decisions.id"), nullable=False)
    option_name = db.Column(db.String(120), nullable=False)
    is_chosen = db.Column(db.Boolean, nullable=False, default=False)
    expected_runs = db.Column(db.Float, nullable=False)
    win_prob_pct = db.Column(db.Float, nullable=False)
    projected_score = db.Column(db.Integer, nullable=False)
    matchup_note = db.Column(db.String(220), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "option_name": self.option_name,
            "is_chosen": self.is_chosen,
            "expected_runs": self.expected_runs,
            "win_prob_pct": self.win_prob_pct,
            "projected_score": self.projected_score,
            "matchup_note": self.matchup_note,
        }


class DeliveryExecution(db.Model):
    __tablename__ = "delivery_executions"

    id = db.Column(db.Integer, primary_key=True)
    decision_id = db.Column(db.Integer, db.ForeignKey("decisions.id"), nullable=False)
    ball_number = db.Column(db.String(16), nullable=False)
    bowler = db.Column(db.String(80), nullable=False)
    batter = db.Column(db.String(80), nullable=False)
    planned_delivery = db.Column(db.String(120), nullable=False)
    actual_line_length = db.Column(db.String(140), nullable=False)
    speed_kph = db.Column(db.Float, nullable=False)
    runs_conceded = db.Column(db.Integer, nullable=False)
    is_wicket = db.Column(db.Boolean, nullable=False, default=False)
    execution_rating = db.Column(db.Integer, nullable=False)
    execution_verdict = db.Column(db.String(40), nullable=False)
    luck_event = db.Column(db.String(160), nullable=False)
    luck_delta = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "ball_number": self.ball_number,
            "bowler": self.bowler,
            "batter": self.batter,
            "planned_delivery": self.planned_delivery,
            "actual_line_length": self.actual_line_length,
            "speed_kph": self.speed_kph,
            "runs_conceded": self.runs_conceded,
            "is_wicket": self.is_wicket,
            "execution_rating": self.execution_rating,
            "execution_verdict": self.execution_verdict,
            "luck_event": self.luck_event,
            "luck_delta": self.luck_delta,
        }


class CoachNote(db.Model):
    __tablename__ = "coach_notes"

    id = db.Column(db.Integer, primary_key=True)
    decision_id = db.Column(db.Integer, db.ForeignKey("decisions.id"), nullable=False)
    author_name = db.Column(db.String(80), nullable=False)
    author_role = db.Column(db.String(40), nullable=False)
    note_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "decision_id": self.decision_id,
            "author_name": self.author_name,
            "author_role": self.author_role,
            "note_text": self.note_text,
            "created_at": self.created_at.isoformat(),
        }


class SeasonMemoryPattern(db.Model):
    __tablename__ = "season_memory_patterns"

    id = db.Column(db.Integer, primary_key=True)
    season = db.Column(db.String(16), nullable=False)
    team = db.Column(db.String(80), nullable=False)
    competition = db.Column(db.String(64), nullable=False)
    category = db.Column(db.String(24), nullable=False)  # Strength | Weakness
    phase = db.Column(db.String(32), nullable=False)
    title = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=False)
    avg_decision_score = db.Column(db.Float, nullable=False)
    avg_execution_score = db.Column(db.Float, nullable=False)
    sample_size = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "season": self.season,
            "team": self.team,
            "competition": self.competition,
            "category": self.category,
            "phase": self.phase,
            "title": self.title,
            "description": self.description,
            "avg_decision_score": self.avg_decision_score,
            "avg_execution_score": self.avg_execution_score,
            "sample_size": self.sample_size,
        }


class LearningAction(db.Model):
    __tablename__ = "learning_actions"

    id = db.Column(db.Integer, primary_key=True)
    season = db.Column(db.String(16), nullable=False)
    team = db.Column(db.String(80), nullable=False)
    competition = db.Column(db.String(64), nullable=False)
    focus_area = db.Column(db.String(64), nullable=False)
    action_title = db.Column(db.String(160), nullable=False)
    drill_description = db.Column(db.Text, nullable=False)
    owner = db.Column(db.String(80), nullable=False)
    priority = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(32), nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "season": self.season,
            "team": self.team,
            "competition": self.competition,
            "focus_area": self.focus_area,
            "action_title": self.action_title,
            "drill_description": self.drill_description,
            "owner": self.owner,
            "priority": self.priority,
            "status": self.status,
        }
<<<<<<< HEAD


class Player(db.Model):
    """Canonical player record populated from Cricsheet registry and squads."""

    __tablename__ = "players"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    cricsheet_registry_id = db.Column(db.String(32), unique=True, nullable=True)
    team = db.Column(db.String(80), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "cricsheet_registry_id": self.cricsheet_registry_id,
            "team": self.team,
        }


class Delivery(db.Model):
    """Ball-by-ball delivery record parsed from Cricsheet IPL JSON."""

    __tablename__ = "deliveries"
    __table_args__ = (
        db.UniqueConstraint(
            "match_id", "innings", "over", "ball", name="uq_delivery_slot"
        ),
        db.Index("ix_delivery_state_lookup", "match_id", "innings", "over", "ball"),
    )

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey("matches.id"), nullable=False, index=True)
    innings = db.Column(db.Integer, nullable=False)
    over = db.Column(db.Integer, nullable=False)
    ball = db.Column(db.Integer, nullable=False)
    batter = db.Column(db.String(120), nullable=False)
    bowler = db.Column(db.String(120), nullable=False)
    non_striker = db.Column(db.String(120), nullable=False)
    runs_batter = db.Column(db.Integer, nullable=False, default=0)
    runs_extras = db.Column(db.Integer, nullable=False, default=0)
    extras_type = db.Column(db.String(40), nullable=True)
    is_wicket = db.Column(db.Boolean, nullable=False, default=False)
    wicket_kind = db.Column(db.String(40), nullable=True)
    player_out = db.Column(db.String(120), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "match_id": self.match_id,
            "innings": self.innings,
            "over": self.over,
            "ball": self.ball,
            "batter": self.batter,
            "bowler": self.bowler,
            "non_striker": self.non_striker,
            "runs_batter": self.runs_batter,
            "runs_extras": self.runs_extras,
            "extras_type": self.extras_type,
            "is_wicket": self.is_wicket,
            "wicket_kind": self.wicket_kind,
            "player_out": self.player_out,
        }


def ensure_schema_columns(engine=None):
    """Idempotently add Phase 1 columns to an existing SQLite matches table."""
    target_engine = engine or db.engine
    with target_engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(matches)")).fetchall()
        }
        if not cols:
            return
        if "cricsheet_id" not in cols:
            conn.execute(text("ALTER TABLE matches ADD COLUMN cricsheet_id VARCHAR(40)"))
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_matches_cricsheet_id "
                    "ON matches (cricsheet_id)"
                )
            )
        if "source" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE matches ADD COLUMN source VARCHAR(16) NOT NULL DEFAULT 'seed'"
                )
            )
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7
