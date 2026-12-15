import os
from datetime import datetime, timezone

from exports import (
    generate_decisions_csv,
    generate_decisions_excel,
    generate_post_match_pdf,
)
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from models import (
    CoachNote,
    Decision,
    LearningAction,
    Match,
    SeasonMemoryPattern,
    db,
<<<<<<< HEAD
    ensure_schema_columns,
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7
)
from seed import seed_database

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "project_x18.db")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

CORS(app)
db.init_app(app)


def init_db():
    with app.app_context():
        db.create_all()
<<<<<<< HEAD
        ensure_schema_columns(db.engine)
=======
>>>>>>> e8991c3d1dfe1170deb5d862847e9b64447e16e7
        seed_database()


def _is_all(val):
    return not val or val.strip().lower() in ("all", "all seasons", "all teams", "all competitions")


def _filter_matches_query(season=None, team=None, competition=None, q=None):
    query = Match.query
    if not _is_all(season):
        query = query.filter(Match.season == season.strip())
    if not _is_all(competition):
        query = query.filter(Match.competition == competition.strip())
    if not _is_all(team):
        t = team.strip()
        query = query.filter(
            (Match.focus_team == t) | (Match.home_team == t) | (Match.away_team == t)
        )
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            (Match.code.ilike(like))
            | (Match.home_team.ilike(like))
            | (Match.away_team.ilike(like))
            | (Match.captain.ilike(like))
            | (Match.venue.ilike(like))
        )
    return query.order_by(Match.match_date.desc())


def _require_write_role():
    role = (
        request.headers.get("X-User-Role")
        or (request.get_json(silent=True) or {}).get("role")
        or (request.get_json(silent=True) or {}).get("author_role")
        or (request.get_json(silent=True) or {}).get("override_role")
        or "Analyst"
    )
    if role.strip().lower() == "viewer":
        return False, role
    return True, role


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "Project X18 Decision Score API"})


@app.route("/api/filters", methods=["GET"])
def get_filters():
    matches = Match.query.all()
    seasons = sorted({m.season for m in matches}, reverse=True)
    competitions = sorted({m.competition for m in matches})
    teams = sorted(
        {m.focus_team for m in matches}
        | {m.home_team for m in matches}
        | {m.away_team for m in matches}
    )
    return jsonify(
        {
            "seasons": seasons,
            "teams": teams,
            "competitions": competitions,
        }
    )


@app.route("/api/overview", methods=["GET"])
def get_overview():
    season = request.args.get("season")
    team = request.args.get("team")
    competition = request.args.get("competition")
    q = request.args.get("q")

    matches = _filter_matches_query(season, team, competition, q).all()
    match_ids = [m.id for m in matches]
    decisions = (
        Decision.query.filter(Decision.match_id.in_(match_ids)).all()
        if match_ids
        else []
    )

    total_decs = len(decisions)
    avg_dec = round(sum(d.decision_score for d in decisions) / total_decs, 1) if total_decs else 0.0
    avg_exe = round(sum(d.execution_score for d in decisions) / total_decs, 1) if total_decs else 0.0
    avg_luck = round(sum(d.luck_score for d in decisions) / total_decs, 1) if total_decs else 0.0
    avg_conf = round(sum(d.confidence_score for d in decisions) / total_decs, 1) if total_decs else 0.0
    high_conf_pct = (
        round(
            sum(1 for d in decisions if d.confidence_label == "High") * 100.0 / total_decs,
            1,
        )
        if total_decs
        else 0.0
    )
    override_count = sum(1 for d in decisions if d.is_overridden)

    # Chronological trend for Decision vs Execution line chart
    chrono_matches = sorted(matches, key=lambda m: m.match_date)
    trend_series = []
    for m in chrono_matches:
        ms = m.to_summary_dict()
        trend_series.append(
            {
                "match_id": m.id,
                "label": f"{m.home_short}v{m.away_short} ({m.match_date[5:]})",
                "code": m.code,
                "decision_score": ms["avg_decision_score"],
                "execution_score": ms["avg_execution_score"],
                "luck_score": ms["avg_luck_score"],
            }
        )

    # Season comparison bar chart (respects team & competition filters, shows all seasons for comparison)
    season_matches = _filter_matches_query(None, team, competition, None).all()
    by_season = {}
    for m in season_matches:
        bucket = by_season.setdefault(
            m.season, {"decisions": [], "matches": 0}
        )
        bucket["matches"] += 1
        bucket["decisions"].extend(m.decisions)

    season_comparison = []
    for yr in sorted(by_season.keys()):
        decs = by_season[yr]["decisions"]
        cnt = len(decs)
        season_comparison.append(
            {
                "season": yr,
                "matches": by_season[yr]["matches"],
                "decision_count": cnt,
                "avg_decision_score": round(sum(d.decision_score for d in decs) / cnt, 1) if cnt else 0.0,
                "avg_execution_score": round(sum(d.execution_score for d in decs) / cnt, 1) if cnt else 0.0,
                "avg_luck_score": round(sum(d.luck_score for d in decs) / cnt, 1) if cnt else 0.0,
            }
        )

    return jsonify(
        {
            "kpis": {
                "avg_decision_score": avg_dec,
                "avg_execution_score": avg_exe,
                "avg_luck_score": avg_luck,
                "avg_confidence_score": avg_conf,
                "decisions_rated": total_decs,
                "matches_count": len(matches),
                "high_confidence_pct": high_conf_pct,
                "override_count": override_count,
            },
            "trend_series": trend_series,
            "season_comparison": season_comparison,
            "recent_matches": [m.to_summary_dict() for m in matches],
        }
    )


@app.route("/api/matches", methods=["GET"])
def list_matches():
    season = request.args.get("season")
    team = request.args.get("team")
    competition = request.args.get("competition")
    q = request.args.get("q")
    matches = _filter_matches_query(season, team, competition, q).all()
    return jsonify({"matches": [m.to_summary_dict() for m in matches]})


@app.route("/api/matches/<int:match_id>", methods=["GET"])
def get_match_review(match_id):
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "Match not found"}), 404

    phase_filter = request.args.get("phase")
    decision_type = request.args.get("decision_type")
    sort_by = request.args.get("sort_by", "over_num")
    sort_dir = request.args.get("sort_dir", "asc")
    q = request.args.get("q")

    all_decisions = list(match.decisions)

    # Phase breakdown across all decisions in match
    phase_order = ["Powerplay", "Middle Overs", "Death Overs"]
    phases = []
    for p in phase_order:
        p_decs = [d for d in all_decisions if d.phase == p]
        cnt = len(p_decs)
        phases.append(
            {
                "phase": p,
                "overs_label": "Overs 1-6" if p == "Powerplay" else ("Overs 7-15" if p == "Middle Overs" else "Overs 16-20"),
                "count": cnt,
                "avg_decision_score": round(sum(d.decision_score for d in p_decs) / cnt, 1) if cnt else 0.0,
                "avg_execution_score": round(sum(d.execution_score for d in p_decs) / cnt, 1) if cnt else 0.0,
                "avg_luck_score": round(sum(d.luck_score for d in p_decs) / cnt, 1) if cnt else 0.0,
            }
        )

    filtered = all_decisions
    if phase_filter and phase_filter != "All":
        filtered = [d for d in filtered if d.phase == phase_filter]
    if decision_type and decision_type != "All":
        filtered = [d for d in filtered if d.decision_type == decision_type]
    if q and q.strip():
        ql = q.strip().lower()
        filtered = [
            d
            for d in filtered
            if ql in d.title.lower()
            or ql in d.actor.lower()
            or ql in d.decision_type.lower()
            or ql in d.stated_plan.lower()
        ]

    sort_key_map = {
        "over_num": lambda d: d.over_num,
        "decision_score": lambda d: d.decision_score,
        "execution_score": lambda d: d.execution_score,
        "luck_score": lambda d: d.luck_score,
        "confidence_score": lambda d: d.confidence_score,
        "impact": lambda d: abs(d.win_prob_swing),
    }
    key_fn = sort_key_map.get(sort_by, sort_key_map["over_num"])
    filtered.sort(key=key_fn, reverse=(sort_dir.lower() == "desc"))

    decision_types = sorted({d.decision_type for d in all_decisions})

    return jsonify(
        {
            "match": match.to_summary_dict(),
            "phases": phases,
            "decision_types": decision_types,
            "decisions": [d.to_row_dict() for d in filtered],
        }
    )


@app.route("/api/decisions/<int:decision_id>", methods=["GET"])
def get_decision_detail(decision_id):
    dec = db.session.get(Decision, decision_id)
    if not dec:
        return jsonify({"error": "Decision not found"}), 404
    return jsonify({"decision": dec.to_detail_dict()})


@app.route("/api/decisions/<int:decision_id>/notes", methods=["POST"])
def add_coach_note(decision_id):
    allowed, role = _require_write_role()
    if not allowed:
        return jsonify({"error": "Viewer role is read-only. Switch to Coach, Analyst, or Admin to post notes."}), 403

    dec = db.session.get(Decision, decision_id)
    if not dec:
        return jsonify({"error": "Decision not found"}), 404

    payload = request.get_json(silent=True) or {}
    note_text = (payload.get("note_text") or "").strip()
    author_name = (payload.get("author_name") or "Coaching Panel").strip()
    author_role = (payload.get("author_role") or role).strip()

    if not note_text:
        return jsonify({"error": "Note text is required"}), 400

    note = CoachNote(
        decision_id=dec.id,
        author_name=author_name,
        author_role=author_role,
        note_text=note_text,
    )
    db.session.add(note)
    db.session.commit()
    return jsonify({"note": note.to_dict(), "decision": dec.to_detail_dict()}), 201


@app.route("/api/decisions/<int:decision_id>/override", methods=["POST"])
def override_decision_score(decision_id):
    allowed, role = _require_write_role()
    if not allowed:
        return jsonify({"error": "Viewer role cannot override scores. Switch to Coach, Analyst, or Admin."}), 403

    dec = db.session.get(Decision, decision_id)
    if not dec:
        return jsonify({"error": "Decision not found"}), 404

    payload = request.get_json(silent=True) or {}
    try:
        new_score = int(payload.get("decision_score"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid integer decision_score (0-100) is required"}), 400

    if new_score < 0 or new_score > 100:
        return jsonify({"error": "decision_score must be between 0 and 100"}), 400

    reason = (payload.get("override_reason") or "").strip()
    if not reason:
        return jsonify({"error": "Override reason / hidden context is required"}), 400

    dec.decision_score = new_score
    dec.is_overridden = True
    dec.override_reason = reason
    dec.override_by = (payload.get("override_by") or "Head Coach").strip()
    dec.override_role = (payload.get("override_role") or role).strip()
    dec.override_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"decision": dec.to_detail_dict()})


@app.route("/api/decisions/<int:decision_id>/reset-override", methods=["POST"])
def reset_decision_override(decision_id):
    allowed, _ = _require_write_role()
    if not allowed:
        return jsonify({"error": "Viewer role cannot reset overrides."}), 403

    dec = db.session.get(Decision, decision_id)
    if not dec:
        return jsonify({"error": "Decision not found"}), 404

    dec.decision_score = dec.original_decision_score
    dec.is_overridden = False
    dec.override_reason = ""
    dec.override_by = ""
    dec.override_role = ""
    dec.override_at = None
    db.session.commit()
    return jsonify({"decision": dec.to_detail_dict()})


@app.route("/api/matches/<int:match_id>/report", methods=["GET"])
def get_post_match_report(match_id):
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "Match not found"}), 404

    top_decisions = sorted(
        match.decisions,
        key=lambda d: abs(d.win_prob_swing),
        reverse=True,
    )[:5]

    return jsonify(
        {
            "match": match.to_summary_dict(),
            "executive_summary": match.executive_summary,
            "executive_updated_by": match.executive_updated_by,
            "executive_updated_at": match.executive_updated_at.isoformat() if match.executive_updated_at else None,
            "top_decisions": [d.to_row_dict() for d in top_decisions],
        }
    )


@app.route("/api/matches/<int:match_id>/report", methods=["PUT"])
def update_post_match_report(match_id):
    allowed, role = _require_write_role()
    if not allowed:
        return jsonify({"error": "Viewer role cannot edit the post-match summary."}), 403

    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "Match not found"}), 404

    payload = request.get_json(silent=True) or {}
    summary = (payload.get("executive_summary") or "").strip()
    if not summary:
        return jsonify({"error": "Executive summary cannot be empty"}), 400

    match.executive_summary = summary
    match.executive_updated_by = (payload.get("updated_by") or f"{role} User").strip()
    match.executive_updated_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify(
        {
            "match": match.to_summary_dict(),
            "executive_summary": match.executive_summary,
            "executive_updated_by": match.executive_updated_by,
            "executive_updated_at": match.executive_updated_at.isoformat(),
        }
    )


@app.route("/api/memory", methods=["GET"])
def get_season_memory():
    season = request.args.get("season")
    team = request.args.get("team")
    competition = request.args.get("competition")

    matches = _filter_matches_query(season, team, competition, None).all()

    # Aggregate Captain Performance Comparison from matching decisions
    captain_map = {}
    for m in matches:
        cap = m.captain
        entry = captain_map.setdefault(
            cap,
            {
                "captain": cap,
                "team": m.focus_team,
                "matches": 0,
                "decisions": [],
                "phase_scores": {},
            },
        )
        entry["matches"] += 1
        entry["decisions"].extend(m.decisions)
        for d in m.decisions:
            entry["phase_scores"].setdefault(d.phase, []).append(d.decision_score)

    captains = []
    for cap, data in captain_map.items():
        decs = data["decisions"]
        cnt = len(decs)
        avg_dec = round(sum(d.decision_score for d in decs) / cnt, 1) if cnt else 0.0
        avg_exe = round(sum(d.execution_score for d in decs) / cnt, 1) if cnt else 0.0
        avg_luck = round(sum(d.luck_score for d in decs) / cnt, 1) if cnt else 0.0
        best_phase = "N/A"
        best_val = -1
        for ph, vals in data["phase_scores"].items():
            mean_v = sum(vals) / len(vals)
            if mean_v > best_val:
                best_val = mean_v
                best_phase = ph
        captains.append(
            {
                "captain": cap,
                "team": data["team"],
                "matches": data["matches"],
                "decisions_rated": cnt,
                "avg_decision_score": avg_dec,
                "avg_execution_score": avg_exe,
                "avg_luck_score": avg_luck,
                "process_execution_gap": round(avg_dec - avg_exe, 1),
                "best_phase": best_phase,
            }
        )
    captains.sort(key=lambda c: c["avg_decision_score"], reverse=True)

    pat_q = SeasonMemoryPattern.query
    act_q = LearningAction.query
    if not _is_all(season):
        pat_q = pat_q.filter(SeasonMemoryPattern.season == season.strip())
        act_q = act_q.filter(LearningAction.season == season.strip())
    if not _is_all(team):
        pat_q = pat_q.filter(SeasonMemoryPattern.team == team.strip())
        act_q = act_q.filter(LearningAction.team == team.strip())
    if not _is_all(competition):
        pat_q = pat_q.filter(SeasonMemoryPattern.competition == competition.strip())
        act_q = act_q.filter(LearningAction.competition == competition.strip())

    patterns = [p.to_dict() for p in pat_q.all()]
    strengths = [p for p in patterns if p["category"] == "Strength"]
    weaknesses = [p for p in patterns if p["category"] == "Weakness"]
    learning_actions = [a.to_dict() for a in act_q.all()]

    return jsonify(
        {
            "captains": captains,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "learning_actions": learning_actions,
        }
    )


@app.route("/api/learning-actions/<int:action_id>", methods=["PATCH"])
def update_learning_action(action_id):
    allowed, _ = _require_write_role()
    if not allowed:
        return jsonify({"error": "Viewer role cannot update learning action status."}), 403

    action = db.session.get(LearningAction, action_id)
    if not action:
        return jsonify({"error": "Learning action not found"}), 404

    payload = request.get_json(silent=True) or {}
    new_status = payload.get("status")
    if new_status not in ("In Progress", "Scheduled", "Completed"):
        return jsonify({"error": "Invalid status"}), 400

    action.status = new_status
    db.session.commit()
    return jsonify({"action": action.to_dict()})


@app.route("/api/search", methods=["GET"])
def global_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"matches": [], "decisions": []})

    like = f"%{q}%"
    matches = (
        Match.query.filter(
            (Match.code.ilike(like))
            | (Match.home_team.ilike(like))
            | (Match.away_team.ilike(like))
            | (Match.captain.ilike(like))
        )
        .limit(5)
        .all()
    )
    decisions = (
        Decision.query.filter(
            (Decision.title.ilike(like))
            | (Decision.actor.ilike(like))
            | (Decision.lesson.ilike(like))
            | (Decision.phase.ilike(like))
        )
        .limit(8)
        .all()
    )
    return jsonify(
        {
            "matches": [m.to_summary_dict() for m in matches],
            "decisions": [
                {**d.to_row_dict(), "match_code": d.match.code} for d in decisions
            ],
        }
    )


# ----------------------------------------------------------------------
# EXPORT ENDPOINTS (CSV, Excel, PDF)
# ----------------------------------------------------------------------
def _get_export_decisions():
    match_id = request.args.get("match_id", type=int)
    if match_id:
        match = db.session.get(Match, match_id)
        return list(match.decisions) if match else []

    season = request.args.get("season")
    team = request.args.get("team")
    competition = request.args.get("competition")
    matches = _filter_matches_query(season, team, competition, None).all()
    m_ids = [m.id for m in matches]
    if not m_ids:
        return []
    return (
        Decision.query.filter(Decision.match_id.in_(m_ids))
        .order_by(Decision.match_id.asc(), Decision.over_num.asc())
        .all()
    )


@app.route("/api/export/decisions.csv", methods=["GET"])
def export_decisions_csv():
    decisions = _get_export_decisions()
    buf = generate_decisions_csv(decisions)
    return send_file(
        buf,
        mimetype="text/csv",
        as_attachment=True,
        download_name="project_x18_decisions.csv",
    )


@app.route("/api/export/decisions.xlsx", methods=["GET"])
def export_decisions_excel():
    decisions = _get_export_decisions()
    buf = generate_decisions_excel(decisions)
    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="project_x18_decisions.xlsx",
    )


@app.route("/api/matches/<int:match_id>/report/pdf", methods=["GET"])
def export_match_report_pdf(match_id):
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "Match not found"}), 404

    top_decisions = sorted(
        match.decisions,
        key=lambda d: abs(d.win_prob_swing),
        reverse=True,
    )[:5]
    buf = generate_post_match_pdf(match, top_decisions)
    return send_file(
        buf,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"Project_X18_Report_{match.code}.pdf",
    )


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
else:
    init_db()
