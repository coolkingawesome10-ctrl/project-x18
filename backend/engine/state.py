from dataclasses import dataclass
from typing import Optional

from models import Delivery, db

NON_LEGAL_EXTRAS = {"wides", "noballs"}
MAX_INNINGS_LEGAL_BALLS = 120
MAX_BOWLER_LEGAL_BALLS = 24


def is_legal_delivery(extras_type: Optional[str]) -> bool:
    """Return True if a delivery counts as a legal ball (not a wide or no-ball)."""
    if not extras_type:
        return True
    parts = {p.strip() for p in extras_type.split(",") if p.strip()}
    return not bool(parts & NON_LEGAL_EXTRAS)


def balls_to_overs(legal_balls: int) -> float:
    """Convert legal balls bowled into cricket overs notation (e.g., 9 -> 1.3, 24 -> 4.0)."""
    return round((legal_balls // 6) + (legal_balls % 6) * 0.1, 1)


def get_phase(over: int) -> str:
    """Return T20 match phase for 0-indexed over number."""
    if over < 0:
        raise ValueError(f"Over must be >= 0, got {over}")
    if over <= 5:
        return "Powerplay"
    if over <= 14:
        return "Middle Overs"
    return "Death Overs"


@dataclass(frozen=True)
class MatchState:
    """Exact pre-decision match state reconstructed without future-ball leakage."""

    match_id: int
    innings: int
    over: int
    ball: int
    score: int
    wickets: int
    balls_left: int
    target: Optional[int]
    batters_at_crease: tuple[str, ...]
    overs_bowled: dict[str, float]
    legal_balls_per_bowler: dict[str, int]
    last_over_bowler: Optional[str]
    phase: str

    def legal_balls_remaining_for(self, bowler: str, max_overs: int = 4) -> int:
        """Return remaining legal balls in a bowler's quota."""
        bowled = self.legal_balls_per_bowler.get(bowler, 0)
        return max(0, max_overs * 6 - bowled)

    def can_bowl_next_over(self, bowler: str, max_overs: int = 4) -> bool:
        """Return True if bowler has quota remaining and did not bowl the previous over."""
        if self.last_over_bowler is not None and bowler == self.last_over_bowler:
            return False
        return self.legal_balls_remaining_for(bowler, max_overs=max_overs) > 0


def build_state(
    match_id: int,
    innings: int,
    over: int,
    ball: int,
    session=None,
) -> MatchState:
    """Build pre-decision MatchState using strictly deliveries prior to (over, ball).

    Super-over innings (innings > 2) are excluded.
    """
    if innings not in (1, 2):
        raise ValueError(f"Only regulation innings 1 and 2 are supported (got innings={innings}).")
    if over < 0 or ball < 0:
        raise ValueError(f"over and ball must be non-negative (got over={over}, ball={ball}).")

    sess = session or db.session

    prior: list[Delivery] = (
        sess.query(Delivery)
        .filter(
            Delivery.match_id == match_id,
            Delivery.innings == innings,
            (Delivery.over < over) | ((Delivery.over == over) & (Delivery.ball < ball)),
        )
        .order_by(Delivery.over.asc(), Delivery.ball.asc())
        .all()
    )

    score = 0
    wickets = 0
    legal_balls_bowled = 0
    legal_balls_per_bowler: dict[str, int] = {}

    for d in prior:
        score += (d.runs_batter or 0) + (d.runs_extras or 0)
        if d.is_wicket and d.wicket_kind != "retired hurt":
            wickets += 1

        legal = is_legal_delivery(d.extras_type)
        if d.bowler and d.bowler not in legal_balls_per_bowler:
            legal_balls_per_bowler[d.bowler] = 0
        if legal:
            legal_balls_bowled += 1
            if d.bowler:
                legal_balls_per_bowler[d.bowler] += 1

    balls_left = max(0, MAX_INNINGS_LEGAL_BALLS - legal_balls_bowled)

    target: Optional[int] = None
    if innings == 2:
        inn1_rows = (
            sess.query(Delivery.runs_batter, Delivery.runs_extras)
            .filter(Delivery.match_id == match_id, Delivery.innings == 1)
            .all()
        )
        if inn1_rows:
            inn1_total = sum((r_bat or 0) + (r_ext or 0) for r_bat, r_ext in inn1_rows)
            target = inn1_total + 1

    batters_at_crease: tuple[str, ...] = ()
    if prior:
        last = prior[-1]
        crease: list[str] = []
        for b in (last.batter, last.non_striker):
            if b and b not in crease:
                crease.append(b)
        if last.is_wicket:
            dismissed = last.player_out or last.batter
            crease = [b for b in crease if b != dismissed]
        batters_at_crease = tuple(crease)

    overs_bowled = {
        bowler: balls_to_overs(b_count)
        for bowler, b_count in legal_balls_per_bowler.items()
    }

    last_over_bowler: Optional[str] = None
    if over > 0:
        prev_over_deliveries = [d for d in prior if d.over == over - 1 and d.bowler]
        if prev_over_deliveries:
            last_over_bowler = prev_over_deliveries[-1].bowler

    return MatchState(
        match_id=match_id,
        innings=innings,
        over=over,
        ball=ball,
        score=score,
        wickets=wickets,
        balls_left=balls_left,
        target=target,
        batters_at_crease=batters_at_crease,
        overs_bowled=overs_bowled,
        legal_balls_per_bowler=legal_balls_per_bowler,
        last_over_bowler=last_over_bowler,
        phase=get_phase(over),
    )
