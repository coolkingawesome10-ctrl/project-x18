import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from models import Delivery, Match, Player, db, ensure_schema_columns

TEAM_SHORT_MAP = {
    "Chennai Super Kings": "CSK",
    "Deccan Chargers": "DCH",
    "Delhi Capitals": "DC",
    "Delhi Daredevils": "DD",
    "Gujarat Lions": "GL",
    "Gujarat Titans": "GT",
    "Kings XI Punjab": "KXIP",
    "Kochi Tuskers Kerala": "KTK",
    "Kolkata Knight Riders": "KKR",
    "Lucknow Super Giants": "LSG",
    "Mumbai Indians": "MI",
    "Pune Warriors": "PW",
    "Punjab Kings": "PBKS",
    "Rajasthan Royals": "RR",
    "Rising Pune Supergiant": "RPS",
    "Rising Pune Supergiants": "RPS",
    "Royal Challengers Bangalore": "RCB",
    "Royal Challengers Bengaluru": "RCB",
    "Sunrisers Hyderabad": "SRH",
}

NON_LEGAL_EXTRAS = {"wides", "noballs"}


class CorruptMatchFileError(ValueError):
    """Raised when a Cricsheet JSON file is unreadable or structurally corrupt."""


@dataclass
class ValidationReport:
    """Summary counts of ingested records and data-quality checks."""

    files_processed: int = 0
    matches_ingested: int = 0
    matches_skipped_existing: int = 0
    deliveries_ingested: int = 0
    players_upserted: int = 0
    super_over_innings_skipped: int = 0
    duplicate_deliveries: int = 0
    missing_fields: int = 0
    bowlers_exceeding_4_overs: int = 0
    innings_non_120_legal_balls: int = 0
    innings_over_120_legal_balls: int = 0
    bowler_quota_details: list[dict] = field(default_factory=list)
    innings_ball_details: list[dict] = field(default_factory=list)
    missing_field_details: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "files_processed": self.files_processed,
            "matches_ingested": self.matches_ingested,
            "matches_skipped_existing": self.matches_skipped_existing,
            "deliveries_ingested": self.deliveries_ingested,
            "players_upserted": self.players_upserted,
            "super_over_innings_skipped": self.super_over_innings_skipped,
            "duplicate_deliveries": self.duplicate_deliveries,
            "missing_fields": self.missing_fields,
            "bowlers_exceeding_4_overs": self.bowlers_exceeding_4_overs,
            "innings_non_120_legal_balls": self.innings_non_120_legal_balls,
            "innings_over_120_legal_balls": self.innings_over_120_legal_balls,
        }

    def format_summary(self) -> str:
        lines = [
            "=== Cricsheet Ingestion Validation Report ===",
            f"Files processed             : {self.files_processed}",
            f"Matches ingested            : {self.matches_ingested}",
            f"Matches skipped (existing)  : {self.matches_skipped_existing}",
            f"Deliveries ingested         : {self.deliveries_ingested}",
            f"Players upserted            : {self.players_upserted}",
            f"Super-over innings skipped  : {self.super_over_innings_skipped}",
            f"Duplicate deliveries        : {self.duplicate_deliveries}",
            f"Missing fields              : {self.missing_fields}",
            f"Bowlers exceeding 4 overs   : {self.bowlers_exceeding_4_overs}",
            f"Innings != 120 legal balls  : {self.innings_non_120_legal_balls} "
            f"(>120: {self.innings_over_120_legal_balls})",
        ]
        return "\n".join(lines)

    def print_summary(self) -> None:
        print(self.format_summary())


def _team_short(team_name: str) -> str:
    if team_name in TEAM_SHORT_MAP:
        return TEAM_SHORT_MAP[team_name]
    letters = "".join(w[0] for w in team_name.split() if w)[:4].upper()
    return letters or "UNK"


def _format_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def _is_legal_extras(extras_type: Optional[str]) -> bool:
    if not extras_type:
        return True
    parts = {p.strip() for p in extras_type.split(",") if p.strip()}
    return not bool(parts & NON_LEGAL_EXTRAS)


def _format_outcome(outcome: dict) -> str:
    if not isinstance(outcome, dict) or not outcome:
        return "Result unavailable"
    winner = outcome.get("winner")
    by = outcome.get("by") or {}
    if winner and isinstance(by, dict):
        if "runs" in by:
            return f"{winner} won by {by['runs']} runs"
        if "wickets" in by:
            return f"{winner} won by {by['wickets']} wickets"
        return f"{winner} won"
    result = outcome.get("result")
    if result:
        return str(result).capitalize()
    return "Result unavailable"


def _load_and_validate_structure(filepath: Path) -> dict:
    try:
        raw_text = filepath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CorruptMatchFileError(f"Failed to read {filepath}: {exc}") from exc

    if not raw_text.strip():
        raise CorruptMatchFileError(f"Empty match file: {filepath}")

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise CorruptMatchFileError(f"Invalid JSON in {filepath}: {exc}") from exc

    if not isinstance(data, dict):
        raise CorruptMatchFileError(f"Root JSON must be an object in {filepath}")

    info = data.get("info")
    innings = data.get("innings")
    if not isinstance(info, dict):
        raise CorruptMatchFileError(f"Missing or invalid 'info' object in {filepath}")
    if not isinstance(innings, list):
        raise CorruptMatchFileError(f"Missing or invalid 'innings' list in {filepath}")

    for idx, inn in enumerate(innings):
        if not isinstance(inn, dict):
            raise CorruptMatchFileError(f"Innings[{idx}] must be an object in {filepath}")
        overs = inn.get("overs")
        if overs is None:
            # Abandoned/forfeited innings may omit overs only if declared/absent; treat non-list as corrupt
            raise CorruptMatchFileError(f"Innings[{idx}] missing 'overs' list in {filepath}")
        if not isinstance(overs, list):
            raise CorruptMatchFileError(f"Innings[{idx}].overs must be a list in {filepath}")
        for o_idx, ov in enumerate(overs):
            if not isinstance(ov, dict):
                raise CorruptMatchFileError(
                    f"Innings[{idx}].overs[{o_idx}] must be an object in {filepath}"
                )
            if not isinstance(ov.get("over"), int) or ov.get("over") < 0:
                raise CorruptMatchFileError(
                    f"Innings[{idx}].overs[{o_idx}] missing valid integer 'over' in {filepath}"
                )
            deliveries = ov.get("deliveries")
            if not isinstance(deliveries, list):
                raise CorruptMatchFileError(
                    f"Innings[{idx}].overs[{o_idx}] missing 'deliveries' list in {filepath}"
                )
            for d_idx, dl in enumerate(deliveries):
                if not isinstance(dl, dict):
                    raise CorruptMatchFileError(
                        f"Delivery [{idx}][{o_idx}][{d_idx}] must be an object in {filepath}"
                    )

    return data


def _upsert_players(info: dict, player_cache: dict[str, Player], session) -> int:
    """Insert or update Player rows from info.players and info.registry.people."""
    upserted = 0
    registry_people = (info.get("registry") or {}).get("people") or {}
    players_by_team = info.get("players") or {}

    team_lookup: dict[str, str] = {}
    if isinstance(players_by_team, dict):
        for team_name, names in players_by_team.items():
            if isinstance(names, list):
                for name in names:
                    if isinstance(name, str) and name.strip():
                        team_lookup[name.strip()] = team_name

    all_names = set(team_lookup.keys())
    if isinstance(registry_people, dict):
        all_names.update(
            k.strip() for k in registry_people.keys() if isinstance(k, str) and k.strip()
        )

    for name in sorted(all_names):
        reg_id = registry_people.get(name) if isinstance(registry_people, dict) else None
        team_name = team_lookup.get(name)

        player = player_cache.get(name)
        if player is None:
            player = session.query(Player).filter_by(name=name).first()
            if player is not None:
                player_cache[name] = player

        if player is None:
            if reg_id:
                existing_by_reg = session.query(Player).filter_by(cricsheet_registry_id=reg_id).first()
                if existing_by_reg is not None:
                    player = existing_by_reg
                    player_cache[name] = player

        if player is None:
            player = Player(
                name=name,
                cricsheet_registry_id=reg_id,
                team=team_name,
            )
            session.add(player)
            player_cache[name] = player
            upserted += 1
        else:
            changed = False
            if reg_id and not player.cricsheet_registry_id:
                player.cricsheet_registry_id = reg_id
                changed = True
            if team_name and player.team != team_name:
                player.team = team_name
                changed = True
            if changed:
                upserted += 1

    return upserted


def _ensure_player_by_name(name: str, player_cache: dict[str, Player], session) -> int:
    if not name or name in player_cache:
        return 0
    player = session.query(Player).filter_by(name=name).first()
    if player is not None:
        player_cache[name] = player
        return 0
    player = Player(name=name)
    session.add(player)
    player_cache[name] = player
    return 1


def ingest_file(
    filepath: str | Path,
    session=None,
    report: Optional[ValidationReport] = None,
    player_cache: Optional[dict[str, Player]] = None,
) -> Optional[Match]:
    """Parse one Cricsheet IPL JSON file into Match, Player, and Delivery tables."""
    path = Path(filepath)
    sess = session or db.session
    rep = report if report is not None else ValidationReport()
    cache = player_cache if player_cache is not None else {}

    rep.files_processed += 1
    data = _load_and_validate_structure(path)
    info = data["info"]
    cricsheet_id = path.stem

    existing = sess.query(Match).filter_by(cricsheet_id=cricsheet_id).first()
    if existing is not None:
        rep.matches_skipped_existing += 1
        return existing

    # Check match-level metadata fields
    dates = info.get("dates")
    if not isinstance(dates, list) or not dates or not isinstance(dates[0], str):
        rep.missing_fields += 1
        rep.missing_field_details.append(f"{cricsheet_id}: info.dates")
        match_date = "1970-01-01"
    else:
        match_date = dates[0]

    teams = info.get("teams")
    if not isinstance(teams, list) or len(teams) < 2:
        rep.missing_fields += 1
        rep.missing_field_details.append(f"{cricsheet_id}: info.teams")
        home_team = teams[0] if isinstance(teams, list) and teams else "Unknown Home"
        away_team = "Unknown Away"
    else:
        home_team = str(teams[0])
        away_team = str(teams[1])

    venue = info.get("venue") or info.get("city")
    if not venue:
        rep.missing_fields += 1
        rep.missing_field_details.append(f"{cricsheet_id}: info.venue")
        venue = "Unknown Venue"
    else:
        venue = str(venue)

    raw_season = info.get("season")
    if raw_season is None or str(raw_season).strip() == "":
        rep.missing_fields += 1
        rep.missing_field_details.append(f"{cricsheet_id}: info.season")
        season = match_date[:4]
    else:
        season = str(raw_season).strip()

    event_name = (info.get("event") or {}).get("name") or "IPL"
    competition = "IPL" if "indian premier league" in str(event_name).lower() else str(event_name)
    outcome = info.get("outcome") or {}
    focus_team = outcome.get("winner") or home_team

    # Upsert players from registry / squad list
    rep.players_upserted += _upsert_players(info, cache, sess)

    # Parse innings and compute scorecard summaries before inserting Match
    delivery_rows: list[Delivery] = []
    team_score_strings: dict[str, str] = {}
    reg_innings_num = 0

    for inn in data["innings"]:
        if inn.get("super_over"):
            rep.super_over_innings_skipped += 1
            continue

        reg_innings_num += 1
        if reg_innings_num > 2:
            # Defensive guard against unflagged extra innings (super overs)
            rep.super_over_innings_skipped += 1
            continue

        batting_team = str(inn.get("team") or "")
        if not batting_team:
            rep.missing_fields += 1
            rep.missing_field_details.append(f"{cricsheet_id}: innings[{reg_innings_num}].team")

        seen_slots: set[tuple[int, int, int]] = set()
        bowler_legal_balls: dict[str, int] = {}
        innings_legal_balls = 0
        innings_runs = 0
        innings_wickets = 0

        for ov in inn["overs"]:
            over_num = ov["over"]
            for seq_idx, dl in enumerate(ov["deliveries"]):
                ball_num = dl.get("ball") if isinstance(dl.get("ball"), int) else seq_idx
                slot = (reg_innings_num, over_num, ball_num)
                if slot in seen_slots:
                    rep.duplicate_deliveries += 1
                    continue
                seen_slots.add(slot)

                batter = dl.get("batter")
                bowler = dl.get("bowler")
                non_striker = dl.get("non_striker")
                runs_obj = dl.get("runs")

                if not batter:
                    rep.missing_fields += 1
                    rep.missing_field_details.append(f"{cricsheet_id}: {slot} batter")
                    batter = ""
                if not bowler:
                    rep.missing_fields += 1
                    rep.missing_field_details.append(f"{cricsheet_id}: {slot} bowler")
                    bowler = ""
                if not non_striker:
                    rep.missing_fields += 1
                    rep.missing_field_details.append(f"{cricsheet_id}: {slot} non_striker")
                    non_striker = ""

                if not isinstance(runs_obj, dict):
                    rep.missing_fields += 1
                    rep.missing_field_details.append(f"{cricsheet_id}: {slot} runs")
                    runs_batter = 0
                    runs_extras = 0
                else:
                    if "batter" not in runs_obj:
                        rep.missing_fields += 1
                        rep.missing_field_details.append(f"{cricsheet_id}: {slot} runs.batter")
                    if "extras" not in runs_obj:
                        rep.missing_fields += 1
                        rep.missing_field_details.append(f"{cricsheet_id}: {slot} runs.extras")
                    runs_batter = int(runs_obj.get("batter", 0) or 0)
                    runs_extras = int(runs_obj.get("extras", 0) or 0)

                extras_obj = dl.get("extras")
                if isinstance(extras_obj, dict) and extras_obj:
                    extras_type = ",".join(sorted(str(k) for k in extras_obj.keys()))
                else:
                    extras_type = None

                wickets_list = dl.get("wickets")
                is_wicket = bool(isinstance(wickets_list, list) and len(wickets_list) > 0)
                wicket_kind = None
                player_out = None
                if is_wicket:
                    w0 = wickets_list[0] if isinstance(wickets_list[0], dict) else {}
                    wicket_kind = w0.get("kind")
                    player_out = w0.get("player_out")

                for pname in (batter, bowler, non_striker):
                    if pname:
                        rep.players_upserted += _ensure_player_by_name(pname, cache, sess)

                innings_runs += runs_batter + runs_extras
                if is_wicket and wicket_kind != "retired hurt":
                    innings_wickets += 1

                if _is_legal_extras(extras_type):
                    innings_legal_balls += 1
                    if bowler:
                        bowler_legal_balls[bowler] = bowler_legal_balls.get(bowler, 0) + 1

                delivery_rows.append(
                    Delivery(
                        innings=reg_innings_num,
                        over=over_num,
                        ball=ball_num,
                        batter=batter,
                        bowler=bowler,
                        non_striker=non_striker,
                        runs_batter=runs_batter,
                        runs_extras=runs_extras,
                        extras_type=extras_type,
                        is_wicket=is_wicket,
                        wicket_kind=wicket_kind,
                        player_out=player_out,
                    )
                )

        if batting_team:
            team_score_strings[batting_team] = (
                f"{innings_runs}/{innings_wickets} ({_format_overs(innings_legal_balls)})"
            )

        for b_name, b_balls in bowler_legal_balls.items():
            if b_balls > 24:
                rep.bowlers_exceeding_4_overs += 1
                rep.bowler_quota_details.append(
                    {
                        "cricsheet_id": cricsheet_id,
                        "innings": reg_innings_num,
                        "bowler": b_name,
                        "legal_balls": b_balls,
                    }
                )

        if innings_legal_balls != 120:
            rep.innings_non_120_legal_balls += 1
            if innings_legal_balls > 120:
                rep.innings_over_120_legal_balls += 1
            rep.innings_ball_details.append(
                {
                    "cricsheet_id": cricsheet_id,
                    "innings": reg_innings_num,
                    "legal_balls": innings_legal_balls,
                }
            )

    match_code = f"IPL-{season}-{cricsheet_id}"
    # Avoid code collision if a seeded match ever shares a code
    if sess.query(Match).filter_by(code=match_code).first() is not None:
        match_code = f"CS-{cricsheet_id}"

    match = Match(
        code=match_code,
        season=season,
        competition=competition,
        match_date=match_date,
        venue=venue,
        home_team=home_team,
        away_team=away_team,
        home_short=_team_short(home_team),
        away_short=_team_short(away_team),
        focus_team=focus_team,
        captain="N/A",
        home_score=team_score_strings.get(home_team, "0/0 (0.0)"),
        away_score=team_score_strings.get(away_team, "0/0 (0.0)"),
        result_summary=_format_outcome(outcome),
        pitch_conditions=f"Venue: {venue}",
        executive_summary="",
        executive_updated_by="Project X18 Engine",
        cricsheet_id=cricsheet_id,
        source="engine",
    )
    sess.add(match)
    sess.flush()

    for row in delivery_rows:
        row.match_id = match.id
    sess.add_all(delivery_rows)

    rep.matches_ingested += 1
    rep.deliveries_ingested += len(delivery_rows)
    return match


def ingest_directory(
    data_dir: str | Path,
    limit: Optional[int] = None,
    session=None,
    commit: bool = True,
    seasons: Optional[set[str]] = None,
) -> ValidationReport:
    """Ingest Cricsheet IPL JSON files from a directory and return a ValidationReport."""
    directory = Path(data_dir)
    if not directory.exists() or not directory.is_dir():
        raise FileNotFoundError(f"Cricsheet data directory does not exist: {directory}")

    all_files: list[Path] = sorted(directory.glob("*.json"))
    if seasons is not None:
        filtered: list[Path] = []
        for fp in all_files:
            data = _load_and_validate_structure(fp)
            s = str((data["info"].get("season") or "")).strip()
            if s in seasons:
                filtered.append(fp)
        all_files = filtered

    files: Iterable[Path] = all_files[:limit] if limit is not None and limit > 0 else all_files

    sess = session or db.session
    report = ValidationReport()
    player_cache: dict[str, Player] = {}

    for filepath in files:
        ingest_file(filepath, session=sess, report=report, player_cache=player_cache)

    if commit:
        sess.commit()
    return report


def main():
    parser = argparse.ArgumentParser(description="Ingest Cricsheet IPL JSON matches into SQLite.")
    parser.add_argument(
        "--dir",
        default=str(Path(__file__).resolve().parents[1] / "data" / "cricsheet"),
        help="Directory containing Cricsheet IPL JSON files.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of match JSON files to ingest (0 for all, default: 50).",
    )
    parser.add_argument(
        "--seasons",
        default="",
        help="Optional comma-separated list of seasons to ingest (e.g., 2021,2022,2023,2024,2025,2026).",
    )
    args = parser.parse_args()
    seasons_set = (
        {s.strip() for s in args.seasons.split(",") if s.strip()} if args.seasons.strip() else None
    )

    from app import app, init_db

    init_db()
    with app.app_context():
        ensure_schema_columns(db.engine)
        report = ingest_directory(
            args.dir,
            limit=args.limit,
            session=db.session,
            commit=True,
            seasons=seasons_set,
        )
        report.print_summary()


if __name__ == "__main__":
    main()
