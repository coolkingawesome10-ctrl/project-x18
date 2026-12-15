from models import (
    CoachNote,
    Decision,
    DecisionAlternative,
    DeliveryExecution,
    LearningAction,
    Match,
    SeasonMemoryPattern,
    db,
)


def seed_database():
    if Match.query.first() is not None:
        return

    # ------------------------------------------------------------------
    # MATCHES (IPL & State T20 across 2024, 2025, 2026)
    # ------------------------------------------------------------------
    m1 = Match(
        code="IPL-2026-M18",
        season="2026",
        competition="IPL",
        match_date="2026-04-12",
        venue="MA Chidambaram Stadium, Chennai",
        home_team="Chennai Super Kings",
        away_team="Mumbai Indians",
        home_short="CSK",
        away_short="MI",
        focus_team="Chennai Super Kings",
        captain="Ruturaj Gaikwad",
        home_score="198/5 (20.0)",
        away_score="194/7 (20.0)",
        result_summary="CSK won by 4 runs",
        pitch_conditions="Dry surface with grip early; light dew after over 14; 68m square boundaries.",
        executive_summary=(
            "CSK defended 198 through disciplined pre-decision process (74.8 avg Decision Quality), "
            "even though death-over execution dipped under dew (54.3 avg Execution Quality). "
            "The pivotal 18th over by Matheesha Pathirana conceded 20 runs, which traditional reviews "
            "would blame on the bowling change. X18 isolates the truth: choosing Pathirana was a strong "
            "process call (78/100) backed by death matchup data, undermined by 4 short-of-length misses "
            "(35/100 execution) and a thick outside-edge boundary (-18 luck). Keep trusting the matchup; "
            "prioritise wide-yorker release-point drills before the next home game."
        ),
        executive_updated_by="Stephen Fleming (Head Coach)",
    )

    m2 = Match(
        code="IPL-2026-M11",
        season="2026",
        competition="IPL",
        match_date="2026-04-05",
        venue="Wankhede Stadium, Mumbai",
        home_team="Mumbai Indians",
        away_team="Royal Challengers Bengaluru",
        home_short="MI",
        away_short="RCB",
        focus_team="Mumbai Indians",
        captain="Hardik Pandya",
        home_score="214/6 (20.0)",
        away_score="210/8 (20.0)",
        result_summary="MI won by 4 runs",
        pitch_conditions="True batting deck, heavy evening dew, 63m straight boundaries.",
        executive_summary=(
            "MI escaped with a 4-run win despite mixed tactical calls (64.2 Decision Quality) rescued by "
            "elite individual execution from Jasprit Bumrah (87/100) and +14 net luck in the middle overs. "
            "Bringing spin against set right-handers in over 13 scored poorly (41/100) and escaped punishment "
            "only via a mistimed top edge caught at deep midwicket."
        ),
        executive_updated_by="Kieron Pollard (Lead Analyst)",
    )

    m3 = Match(
        code="IPL-2026-M04",
        season="2026",
        competition="IPL",
        match_date="2026-03-28",
        venue="Sawai Mansingh Stadium, Jaipur",
        home_team="Rajasthan Royals",
        away_team="Chennai Super Kings",
        home_short="RR",
        away_short="CSK",
        focus_team="Rajasthan Royals",
        captain="Sanju Samson",
        home_score="182/6 (20.0)",
        away_score="175/8 (20.0)",
        result_summary="RR won by 7 runs",
        pitch_conditions="Two-paced red-soil surface, variable bounce, dry outfield.",
        executive_summary=(
            "Sanju Samson's proactive middle-over field settings and spin-pace alternation drove an 80.5 "
            "Decision Quality match rating. Even when Boult conceded 14 in over 19 off two inside edges, "
            "process stayed intact."
        ),
        executive_updated_by="Rahul Dravid (Director of Cricket)",
    )

    m4 = Match(
        code="IPL-2025-M54",
        season="2025",
        competition="IPL",
        match_date="2025-05-09",
        venue="M. Chinnaswamy Stadium, Bengaluru",
        home_team="Royal Challengers Bengaluru",
        away_team="Chennai Super Kings",
        home_short="RCB",
        away_short="CSK",
        focus_team="Chennai Super Kings",
        captain="Ruturaj Gaikwad",
        home_score="206/5 (20.0)",
        away_score="201/7 (20.0)",
        result_summary="RCB won by 5 runs",
        pitch_conditions="Flat batter-friendly pitch, short boundaries, 72% humidity.",
        executive_summary=(
            "CSK lost by 5 runs, yet Decision Quality (76.0) outperformed the season average. "
            "Holding Ravindra Jadeja back for over 16 against left-handers cost 19 runs via poor execution "
            "rather than poor planning, while an unlucky umpire's call LBW shifted 9.2% win probability."
        ),
        executive_updated_by="A. Sundararajan (Performance Analyst)",
    )

    m5 = Match(
        code="IPL-2025-M31",
        season="2025",
        competition="IPL",
        match_date="2025-04-19",
        venue="Wankhede Stadium, Mumbai",
        home_team="Mumbai Indians",
        away_team="Rajasthan Royals",
        home_short="MI",
        away_short="RR",
        focus_team="Mumbai Indians",
        captain="Hardik Pandya",
        home_score="189/7 (20.0)",
        away_score="191/4 (19.2)",
        result_summary="RR won by 6 wickets",
        pitch_conditions="Good pace and carry early; skidded on cleanly under lights.",
        executive_summary=(
            "Result reflected process breakdown in middle overs: delaying Bumrah until over 15 allowed "
            "RR's set batters to control tempo (Decision Quality 56.5). Execution was solid (73.0), proving "
            "the issue was tactical sequencing, not bowler skill."
        ),
        executive_updated_by="Mahela Jayawardene (Head Coach)",
    )

    m6 = Match(
        code="STT-2025-QF2",
        season="2025",
        competition="State T20 Trophy",
        match_date="2025-11-18",
        venue="MA Chidambaram Stadium, Chennai",
        home_team="Chennai Super Kings",
        away_team="Royal Challengers Bengaluru",
        home_short="CSK",
        away_short="RCB",
        focus_team="Chennai Super Kings",
        captain="Ruturaj Gaikwad",
        home_score="176/6 (20.0)",
        away_score="162/9 (20.0)",
        result_summary="CSK won by 14 runs",
        pitch_conditions="Gripping surface, low bounce, daytime heat.",
        executive_summary=(
            "Strong tactical alignment across all three phases (79.2 Decision Quality, 77.5 Execution). "
            "Middle-over boundary riders saved an estimated 14 runs against sweep-heavy batters."
        ),
        executive_updated_by="L. Balaji (Bowling Coach)",
    )

    m7 = Match(
        code="IPL-2024-M42",
        season="2024",
        competition="IPL",
        match_date="2024-04-28",
        venue="MA Chidambaram Stadium, Chennai",
        home_team="Chennai Super Kings",
        away_team="Rajasthan Royals",
        home_short="CSK",
        away_short="RR",
        focus_team="Chennai Super Kings",
        captain="Ruturaj Gaikwad",
        home_score="188/4 (20.0)",
        away_score="184/6 (20.0)",
        result_summary="CSK won by 4 runs",
        pitch_conditions="Slowish surface with slight turn; minimal dew.",
        executive_summary=(
            "2024 baseline benchmark: solid Powerplay aggression (71.0) and disciplined death bowling "
            "(70.5), though middle-over field placements left singles too open."
        ),
        executive_updated_by="System Analyst",
    )

    db.session.add_all([m1, m2, m3, m4, m5, m6, m7])
    db.session.flush()

    # Helper to insert decision + alternatives + deliveries + notes
    def add_decision(match, data, alternatives, deliveries, notes=None):
        dec = Decision(match_id=match.id, **data)
        db.session.add(dec)
        db.session.flush()
        for alt in alternatives:
            db.session.add(DecisionAlternative(decision_id=dec.id, **alt))
        for dlv in deliveries:
            db.session.add(DeliveryExecution(decision_id=dec.id, **dlv))
        for nt in (notes or []):
            db.session.add(CoachNote(decision_id=dec.id, **nt))
        return dec

    # ------------------------------------------------------------------
    # MATCH 1 (IPL-2026-M18: CSK vs MI) — INCLUDES PATHIRANA WORKED EXAMPLE
    # ------------------------------------------------------------------
    add_decision(
        m1,
        dict(
            over_num=18,
            ball_ref="18.1 - 18.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="18th Over: Choose Matheesha Pathirana at Death",
            actor="Ruturaj Gaikwad -> M. Pathirana",
            traditional_view="Conceded 20 runs — Traditional review: 'Bad over, bad decision'",
            actual_outcome="20 runs conceded, 0 wickets (MI moved to 180/4)",
            win_prob_swing=-14.6,
            impact_rank=1,
            decision_score=78,
            original_decision_score=78,
            execution_score=35,
            luck_score=-18,
            luck_label="Slightly Unfavourable",
            confidence_score=84,
            confidence_label="High",
            situation_score="160/4 after 17.0 overs",
            situation_need="Opposition needs 38 runs from the last 18 balls",
            batters_at_crease="Hardik Pandya 34*(16) & Tilak Varma 41*(24)",
            available_bowlers="Matheesha Pathirana (1 over left), Tushar Deshpande (1 over left), Ravindra Jadeja (1 over left)",
            stated_plan="Wide yorkers outside off-stump; deep point, long-on, and third man back.",
            pre_decision_explanation=(
                "Good choice (78/100). At 17.0 overs with MI needing 38 off 18, Matheesha Pathirana held the "
                "strongest career matchup against Hardik Pandya (6.9 economy, 42% false-shot rate on wide yorkers) "
                "and the best death-over numbers among available bowlers. Simulations show Bowler B (Tushar Deshpande) "
                "and Bowler C (Ravindra Jadeja) would likely have conceded 3.4 to 4.7 more expected runs in this over."
            ),
            lesson="Keep trusting this choice in similar situations. Work on Pathirana's death-over yorker accuracy in training.",
            video_clip_title="CSK vs MI — Over 18 (Pathirana Death Over)",
            video_duration="01:48",
            video_timestamps="17.6 -> 18.6 | 6 deliveries tagged",
        ),
        alternatives=[
            dict(
                option_name="Matheesha Pathirana (Chosen)",
                is_chosen=True,
                expected_runs=9.4,
                win_prob_pct=61.5,
                projected_score=78,
                matchup_note="Best death economy (8.2) and strongest wide-yorker record vs Hardik Pandya.",
            ),
            dict(
                option_name="Tushar Deshpande",
                is_chosen=False,
                expected_runs=12.8,
                win_prob_pct=53.2,
                projected_score=54,
                matchup_note="Higher boundary risk against pace-hitters in dew conditions (death ER 11.4).",
            ),
            dict(
                option_name="Ravindra Jadeja",
                is_chosen=False,
                expected_runs=14.1,
                win_prob_pct=49.8,
                projected_score=42,
                matchup_note="Favourable arc for Tilak Varma (left-hander) to target 68m leg-side boundary.",
            ),
        ],
        deliveries=[
            dict(
                ball_number="18.1",
                bowler="M. Pathirana",
                batter="H. Pandya",
                planned_delivery="Wide yorker (off)",
                actual_line_length="Short of a length, outside off",
                speed_kph=144.2,
                runs_conceded=6,
                is_wicket=False,
                execution_rating=25,
                execution_verdict="Missed Length",
                luck_event="Clean strike over deep extra cover",
                luck_delta=0,
            ),
            dict(
                ball_number="18.2",
                bowler="M. Pathirana",
                batter="H. Pandya",
                planned_delivery="Wide yorker (off)",
                actual_line_length="Wide yorker, right in blockhole",
                speed_kph=146.0,
                runs_conceded=1,
                is_wicket=False,
                execution_rating=88,
                execution_verdict="Executed",
                luck_event="Squeezed cleanly to sweeper cover",
                luck_delta=0,
            ),
            dict(
                ball_number="18.3",
                bowler="M. Pathirana",
                batter="T. Varma",
                planned_delivery="Wide yorker (off-side to LHB)",
                actual_line_length="Short of a length, middle-leg",
                speed_kph=142.8,
                runs_conceded=4,
                is_wicket=False,
                execution_rating=22,
                execution_verdict="Missed Length",
                luck_event="Pulled firmly into gap at deep square",
                luck_delta=0,
            ),
            dict(
                ball_number="18.4",
                bowler="M. Pathirana",
                batter="T. Varma",
                planned_delivery="Wide yorker (off-side to LHB)",
                actual_line_length="Low full toss, wide outside off",
                speed_kph=145.1,
                runs_conceded=4,
                is_wicket=False,
                execution_rating=45,
                execution_verdict="Missed Length",
                luck_event="Thick outside edge flies past short third for four",
                luck_delta=-15,
            ),
            dict(
                ball_number="18.5",
                bowler="M. Pathirana",
                batter="T. Varma",
                planned_delivery="Wide yorker (off-side to LHB)",
                actual_line_length="Short of a length, off stump",
                speed_kph=143.5,
                runs_conceded=4,
                is_wicket=False,
                execution_rating=20,
                execution_verdict="Missed Length",
                luck_event="Uppercut over backward point; slight miscue beats fielder",
                luck_delta=-3,
            ),
            dict(
                ball_number="18.6",
                bowler="M. Pathirana",
                batter="T. Varma",
                planned_delivery="Wide yorker (off-side to LHB)",
                actual_line_length="Pinpoint yorker, base of off stump",
                speed_kph=147.4,
                runs_conceded=1,
                is_wicket=False,
                execution_rating=92,
                execution_verdict="Executed",
                luck_event="Jammed out to long-on; normal outcome",
                luck_delta=0,
            ),
        ],
        notes=[
            dict(
                author_name="L. Balaji",
                author_role="Coach",
                note_text="Agreed with X18 score: Pathirana was 100% the right call here. Wet ball caused him to drag back length on 18.1, 18.3, and 18.5.",
            ),
            dict(
                author_name="A. Sundararajan",
                author_role="Analyst",
                note_text="Simulation shows if 4 of 6 balls hit the wide yorker zone as planned, expected runs drop from 20 to 8.9.",
            ),
        ],
    )

    add_decision(
        m1,
        dict(
            over_num=2,
            ball_ref="2.1 - 2.6",
            phase="Powerplay",
            decision_type="Bowling Change",
            title="2nd Over: New-Ball Swing with Deepak Chahar",
            actor="Ruturaj Gaikwad -> D. Chahar",
            traditional_view="Took 1/6 — Praised as great captaincy",
            actual_outcome="6 runs conceded, 1 wicket (Rohit Sharma caught at mid-off)",
            win_prob_swing=8.4,
            impact_rank=2,
            decision_score=86,
            original_decision_score=86,
            execution_score=84,
            luck_score=4,
            luck_label="Neutral",
            confidence_score=89,
            confidence_label="High",
            situation_score="8/0 after 1.0 over",
            situation_need="Restrict MI Powerplay scoring under early seam movement",
            batters_at_crease="Rohit Sharma 5*(4) & Ishan Kishan 3*(2)",
            available_bowlers="Deepak Chahar (4 overs), Khaleel Ahmed (3 overs), Ravindra Jadeja (4 overs)",
            stated_plan="Attack stumps with outswing to Rohit; slip + mid-off inside ring.",
            pre_decision_explanation=(
                "Optimal call (86/100). Chahar's first-two-over swing differential (+1.3 deg) creates top-edge "
                "and mid-off miscue probability 18% higher than spin or pace-off alternatives."
            ),
            lesson="Continue pairing Chahar with new-ball slip/mid-off trap in Powerplay overs 1-3.",
            video_clip_title="CSK vs MI — Over 2 (Chahar Powerplay Strike)",
            video_duration="01:15",
            video_timestamps="1.6 -> 2.6 | Wicket at 2.4",
        ),
        alternatives=[
            dict(option_name="Deepak Chahar (Chosen)", is_chosen=True, expected_runs=6.2, win_prob_pct=55.8, projected_score=86, matchup_note="Highest Powerplay swing index vs Rohit."),
            dict(option_name="Khaleel Ahmed", is_chosen=False, expected_runs=7.8, win_prob_pct=52.1, projected_score=68, matchup_note="Better angle to Kishan, lower threat to Rohit."),
            dict(option_name="Ravindra Jadeja", is_chosen=False, expected_runs=9.1, win_prob_pct=48.9, projected_score=51, matchup_note="Too flat with hard new ball."),
        ],
        deliveries=[
            dict(ball_number="2.1", bowler="D. Chahar", batter="R. Sharma", planned_delivery="Full outswinger, 4th stump", actual_line_length="Full, 4th stump swinging away", speed_kph=131.4, runs_conceded=0, is_wicket=False, execution_rating=88, execution_verdict="Executed", luck_event="Beaten outside edge", luck_delta=2),
            dict(ball_number="2.4", bowler="D. Chahar", batter="R. Sharma", planned_delivery="Back-of-length seam, hold line", actual_line_length="Good length, off stump", speed_kph=132.1, runs_conceded=0, is_wicket=True, execution_rating=86, execution_verdict="Executed", luck_event="Mistimed loft caught cleanly at mid-off", luck_delta=2),
            dict(ball_number="2.6", bowler="D. Chahar", batter="I. Kishan", planned_delivery="In-angling yorker", actual_line_length="Full, middle-leg", speed_kph=130.8, runs_conceded=1, is_wicket=False, execution_rating=78, execution_verdict="Executed", luck_event="Worked to mid-on", luck_delta=0),
        ],
    )

    add_decision(
        m1,
        dict(
            over_num=11,
            ball_ref="11.1 - 11.6",
            phase="Middle Overs",
            decision_type="Field Placement",
            title="11th Over: Catching Midwicket vs Suryakumar Yadav",
            actor="Ruturaj Gaikwad (Field Setting)",
            traditional_view="Conceded 12 runs — 'Too aggressive with field up'",
            actual_outcome="12 runs conceded, 0 wickets",
            win_prob_swing=-6.1,
            impact_rank=4,
            decision_score=69,
            original_decision_score=69,
            execution_score=64,
            luck_score=-8,
            luck_label="Slightly Unfavourable",
            confidence_score=62,
            confidence_label="Medium",
            situation_score="94/2 after 10.0 overs",
            situation_need="Prevent Surya from rotating strike easily into death overs",
            batters_at_crease="Suryakumar Yadav 22*(14) & Tilak Varma 15*(11)",
            available_bowlers="Noor Ahmad (3 overs left), Ravindra Jadeja (2 overs left)",
            stated_plan="Bowler bowls slower leg-breaks outside leg; keep deep square and fine leg back, invite sweep into gap.",
            pre_decision_explanation=(
                "Reasonable tactical gamble (69/100) with medium confidence (62%). Pushing a catcher up at short "
                "midwicket traded ~2.1 expected runs for a 14% higher wicket chance. Alternatives were very close in EV."
            ),
            lesson="Close call: when Surya is under 20 balls faced, keeping one boundary rider deeper reduces variance.",
            video_clip_title="CSK vs MI — Over 11 (Middle-Over Ring Trap)",
            video_duration="01:12",
            video_timestamps="10.6 -> 11.6 | Field shift at 11.2",
        ),
        alternatives=[
            dict(option_name="Aggressive Catching Midwicket (Chosen)", is_chosen=True, expected_runs=8.4, win_prob_pct=57.2, projected_score=69, matchup_note="Maximises false-shot wicket conversion."),
            dict(option_name="Standard 5-Boundary Containment", is_chosen=False, expected_runs=7.9, win_prob_pct=57.6, projected_score=72, matchup_note="Marginally safer expected runs; lower wicket upside."),
        ],
        deliveries=[
            dict(ball_number="11.2", bowler="N. Ahmad", batter="S. Yadav", planned_delivery="Wrong'un on middle", actual_line_length="Shortish, middle stump", speed_kph=89.5, runs_conceded=4, is_wicket=False, execution_rating=48, execution_verdict="Missed Length", luck_event="Pulled through vacant midwicket", luck_delta=-4),
            dict(ball_number="11.5", bowler="N. Ahmad", batter="S. Yadav", planned_delivery="Flighted wide outside off", actual_line_length="Full outside off", speed_kph=86.2, runs_conceded=4, is_wicket=False, execution_rating=76, execution_verdict="Executed", luck_event="Inside-out loft lands 1m inside rope", luck_delta=-4),
        ],
    )

    add_decision(
        m1,
        dict(
            over_num=14,
            ball_ref="14.3",
            phase="Middle Overs",
            decision_type="DRS Review",
            title="14.3: Retain DRS Review on LBW Shout vs Tilak",
            actor="Ruturaj Gaikwad & MS Dhoni",
            traditional_view="Did not review — Ball-tracking later showed Umpire's Call",
            actual_outcome="Review retained; batter stayed not out",
            win_prob_swing=4.2,
            impact_rank=5,
            decision_score=82,
            original_decision_score=82,
            execution_score=80,
            luck_score=0,
            luck_label="Neutral",
            confidence_score=78,
            confidence_label="High",
            situation_score="118/3 after 13.2 overs",
            situation_need="Preserve 1 remaining review for death overs",
            batters_at_crease="Tilak Varma 28*(19) & Hardik Pandya 4*(3)",
            available_bowlers="Ravindra Jadeja bowling around the wicket",
            stated_plan="Only burn last review on high-certainty front-pad plumb calls.",
            pre_decision_explanation=(
                "High-discipline decision (82/100). Angle from around the wicket suggested impact outside off or "
                "skimming leg; retaining the last review for overs 17-20 preserves +3.8% win expectancy."
            ),
            lesson="Review discipline in overs 12-16 remains a core team strength.",
            video_clip_title="CSK vs MI — 14.3 DRS Call",
            video_duration="00:44",
            video_timestamps="14.3 | Umpire's Call Check",
        ),
        alternatives=[
            dict(option_name="Do Not Review (Chosen)", is_chosen=True, expected_runs=0.0, win_prob_pct=59.1, projected_score=82, matchup_note="Only ~18% overturn probability; keeps review intact."),
            dict(option_name="Take Speculative Review", is_chosen=False, expected_runs=0.0, win_prob_pct=55.3, projected_score=58, matchup_note="High chance of losing final review before death phase."),
        ],
        deliveries=[
            dict(ball_number="14.3", bowler="R. Jadeja", batter="T. Varma", planned_delivery="Arm ball at stumps", actual_line_length="Good length, middle-leg", speed_kph=94.8, runs_conceded=0, is_wicket=False, execution_rating=80, execution_verdict="Executed", luck_event="Umpire's call clipping leg stump", luck_delta=0),
        ],
    )

    add_decision(
        m1,
        dict(
            over_num=20,
            ball_ref="20.1 - 20.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="20th Over: Defend 12 with Tushar Deshpande (Slower Balls)",
            actor="Ruturaj Gaikwad -> T. Deshpande",
            traditional_view="Defended 12 runs — 'Heroic clutch over'",
            actual_outcome="7 runs conceded, 2 wickets — CSK won by 4 runs",
            win_prob_swing=16.5,
            impact_rank=3,
            decision_score=72,
            original_decision_score=72,
            execution_score=81,
            luck_score=9,
            luck_label="Favourable",
            confidence_score=74,
            confidence_label="Medium",
            situation_score="187/5 after 19.0 overs",
            situation_need="Defend 12 runs from final 6 balls",
            batters_at_crease="Tilak Varma 51*(30) & Tim David 7*(4)",
            available_bowlers="Tushar Deshpande (1 over left), Ravindra Jadeja (1 over left)",
            stated_plan="Into-the-pitch cutters wide of off-stump; protect straight boundary.",
            pre_decision_explanation=(
                "Best available option (72/100) after Pathirana finished his quota. Pace-off cutters into the dry "
                "Chennai surface beat Jadeja's left-arm spin against right-hand finisher Tim David."
            ),
            lesson="Slower-ball into-the-pitch plan is the highest-percentage play with 10-15 runs to defend.",
            video_clip_title="CSK vs MI — Final Over Defence",
            video_duration="02:04",
            video_timestamps="19.6 -> 20.6 | Match Winner",
        ),
        alternatives=[
            dict(option_name="Tushar Deshpande (Chosen)", is_chosen=True, expected_runs=9.6, win_prob_pct=64.0, projected_score=72, matchup_note="Cutters grip dry pitch well."),
            dict(option_name="Ravindra Jadeja", is_chosen=False, expected_runs=11.4, win_prob_pct=53.5, projected_score=48, matchup_note="High six-hit probability vs Tim David."),
        ],
        deliveries=[
            dict(ball_number="20.1", bowler="T. Deshpande", batter="T. David", planned_delivery="Wide off-cutter", actual_line_length="Back of length, wide off", speed_kph=116.4, runs_conceded=0, is_wicket=True, execution_rating=86, execution_verdict="Executed", luck_event="Spliced straight to long-off", luck_delta=4),
            dict(ball_number="20.4", bowler="T. Deshpande", batter="T. Varma", planned_delivery="Slower bumper", actual_line_length="Chest-high slower ball", speed_kph=118.0, runs_conceded=2, is_wicket=False, execution_rating=78, execution_verdict="Executed", luck_event="Swung away, just short of deep midwicket", luck_delta=5),
        ],
    )

    add_decision(
        m1,
        dict(
            over_num=5,
            ball_ref="5.1 - 5.6",
            phase="Powerplay",
            decision_type="Batting Order",
            title="Promote Shivam Dube vs Spin Entry (1st Innings, Over 5)",
            actor="Ruturaj Gaikwad (Batting Order)",
            traditional_view="Scored 14(7) — 'Inspired aggressive move'",
            actual_outcome="14 runs off 7 balls before boundary catch",
            win_prob_swing=5.8,
            impact_rank=6,
            decision_score=75,
            original_decision_score=75,
            execution_score=79,
            luck_score=6,
            luck_label="Favourable",
            confidence_score=77,
            confidence_label="High",
            situation_score="46/1 after 4.4 overs (CSK batting)",
            situation_need="Counter MI's early leg-spin introduction inside Powerplay",
            batters_at_crease="Ruturaj Gaikwad 24*(15)",
            available_bowlers="MI introduced Piyush Chawla (leg-spin) in over 5",
            stated_plan="Send Dube at #3 to target straight 70m boundary against spin with only 2 outside.",
            pre_decision_explanation=(
                "Strong matchup call (75/100). Dube's strike rate vs leg-spin inside overs 5-10 is 178 vs "
                "Ravindra's 124, justifying breaking standard RHB-LHB batting template."
            ),
            lesson="Early spin-hitter promotion adds +4.2 expected runs per Powerplay entry.",
            video_clip_title="CSK vs MI — Over 5 Batting Promotion",
            video_duration="01:10",
            video_timestamps="4.5 -> 5.6",
        ),
        alternatives=[
            dict(option_name="Promote Shivam Dube #3 (Chosen)", is_chosen=True, expected_runs=11.8, win_prob_pct=58.0, projected_score=75, matchup_note="Elite spin matchup in Powerplay."),
            dict(option_name="Hold Dube, Send Daryl Mitchell", is_chosen=False, expected_runs=8.9, win_prob_pct=53.5, projected_score=61, matchup_note="Lower boundary rate against leg-spin."),
        ],
        deliveries=[
            dict(ball_number="5.2", bowler="P. Chawla", batter="S. Dube", planned_delivery="Attack slot vs leg-spin", actual_line_length="Tossed up on middle", speed_kph=83.1, runs_conceded=6, is_wicket=False, execution_rating=84, execution_verdict="Executed", luck_event="Clean arc over sightscreen", luck_delta=0),
            dict(ball_number="5.5", bowler="P. Chawla", batter="S. Dube", planned_delivery="Hold shape, hit straight", actual_line_length="Shorter googly", speed_kph=85.0, runs_conceded=4, is_wicket=False, execution_rating=74, execution_verdict="Executed", luck_event="Top edge clears short fine leg", luck_delta=6),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 2 (IPL-2026-M11: MI vs RCB)
    # ------------------------------------------------------------------
    add_decision(
        m2,
        dict(
            over_num=13,
            ball_ref="13.1 - 13.6",
            phase="Middle Overs",
            decision_type="Bowling Change",
            title="13th Over: Bowl Off-Spin to Set Virat Kohli & Patidar",
            actor="Hardik Pandya -> Off-Spin Option",
            traditional_view="Took 1/7 — Praised as 'brave captaincy'",
            actual_outcome="7 runs conceded, 1 wicket (top-edged slog sweep)",
            win_prob_swing=11.2,
            impact_rank=1,
            decision_score=41,
            original_decision_score=41,
            execution_score=58,
            luck_score=28,
            luck_label="Highly Favourable",
            confidence_score=86,
            confidence_label="High",
            situation_score="126/2 after 12.0 overs",
            situation_need="Contain RCB surge with 63m boundaries & wet ball",
            batters_at_crease="Virat Kohli 58*(34) & Rajat Patidar 29*(14)",
            available_bowlers="Jasprit Bumrah (3 overs left), Gerald Coetzee (2 overs left), Off-Spinner (2 overs left)",
            stated_plan="Bowl flat outside off with deep midwicket and long-on back.",
            pre_decision_explanation=(
                "Wrong decision, lucky outcome (41/100). Patidar strikes at 194 vs right-arm off-spin at Wankhede. "
                "Simulations favoured Coetzee's hard-length pace (76/100) by +7.1% win probability. A mistimed top edge "
                "from a half-tracker produced a fortunate wicket (+28 luck)."
            ),
            lesson="Do not reinforce this matchup because of the wicket; avoid off-spin vs Patidar in dew.",
            video_clip_title="MI vs RCB — Over 13 Lucky Break",
            video_duration="01:28",
            video_timestamps="12.6 -> 13.6",
        ),
        alternatives=[
            dict(option_name="Gerald Coetzee (Hard Length)", is_chosen=False, expected_runs=8.8, win_prob_pct=52.6, projected_score=76, matchup_note="Best pace-bounce matchup vs Patidar."),
            dict(option_name="Jasprit Bumrah (Early Attack)", is_chosen=False, expected_runs=7.2, win_prob_pct=54.1, projected_score=74, matchup_note="High wicket probability to break partnership."),
            dict(option_name="Off-Spin Option (Chosen)", is_chosen=True, expected_runs=13.4, win_prob_pct=45.5, projected_score=41, matchup_note="Unfavourable matchup; Patidar hits 6s at 21% rate."),
        ],
        deliveries=[
            dict(ball_number="13.2", bowler="Off-Spinner", batter="R. Patidar", planned_delivery="Flat wide outside off", actual_line_length="Half-tracker on middle", speed_kph=88.0, runs_conceded=0, is_wicket=True, execution_rating=32, execution_verdict="Missed Length", luck_event="Ball sticks slightly; top-edge lands in deep midwicket's hands", luck_delta=28),
        ],
    )

    add_decision(
        m2,
        dict(
            over_num=19,
            ball_ref="19.1 - 19.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="19th Over: Jasprit Bumrah Wide-Line Attack",
            actor="Hardik Pandya -> J. Bumrah",
            traditional_view="Conceded 5 runs, 2 wickets — 'Masterclass'",
            actual_outcome="5 runs conceded, 2 wickets",
            win_prob_swing=15.4,
            impact_rank=2,
            decision_score=91,
            original_decision_score=91,
            execution_score=89,
            luck_score=3,
            luck_label="Neutral",
            confidence_score=93,
            confidence_label="High",
            situation_score="191/5 after 18.0 overs",
            situation_need="Defend 24 runs from last 12 balls",
            batters_at_crease="Dinesh Karthik 24*(11) & Mahipal Lomror 11*(6)",
            available_bowlers="Jasprit Bumrah (1 over left), Hardik Pandya (1 over left)",
            stated_plan="Dipping yorkers at stumps + sharp bouncer surprise on ball 4.",
            pre_decision_explanation="Clear best decision (91/100) backed by elite execution (89/100).",
            lesson="Standard benchmark for 19th-over pace execution.",
            video_clip_title="MI vs RCB — Over 19 Bumrah",
            video_duration="01:32",
            video_timestamps="18.6 -> 19.6",
        ),
        alternatives=[
            dict(option_name="Jasprit Bumrah (Chosen)", is_chosen=True, expected_runs=6.5, win_prob_pct=71.2, projected_score=91, matchup_note="League-best death economy."),
            dict(option_name="Hardik Pandya", is_chosen=False, expected_runs=13.2, win_prob_pct=56.0, projected_score=46, matchup_note="High risk under Wankhede dew."),
        ],
        deliveries=[
            dict(ball_number="19.1", bowler="J. Bumrah", batter="D. Karthik", planned_delivery="Stump yorker", actual_line_length="Full yorker on off", speed_kph=143.6, runs_conceded=0, is_wicket=True, execution_rating=94, execution_verdict="Executed", luck_event="Clean bowled", luck_delta=3),
        ],
    )

    add_decision(
        m2,
        dict(
            over_num=4,
            ball_ref="4.1 - 4.6",
            phase="Powerplay",
            decision_type="Field Placement",
            title="4th Over: Slip & Deep Point Split vs Virat Kohli",
            actor="Hardik Pandya (Field Setting)",
            traditional_view="Conceded 11 runs — Neutral review",
            actual_outcome="11 runs conceded",
            win_prob_swing=-3.4,
            impact_rank=3,
            decision_score=64,
            original_decision_score=64,
            execution_score=70,
            luck_score=-4,
            luck_label="Neutral",
            confidence_score=66,
            confidence_label="Medium",
            situation_score="31/0 after 3.0 overs",
            situation_need="Control Kohli's square-of-wicket boundaries",
            batters_at_crease="Virat Kohli 18*(11) & Faf du Plessis 12*(7)",
            available_bowlers="Nuwan Thushara bowling over 4",
            stated_plan="Bowl 4th-stump length; protect point boundary.",
            pre_decision_explanation="Reasonable setup (64/100) with modest uncertainty given flat pitch.",
            lesson="Keep third man finer when bowling wide off-stump.",
            video_clip_title="MI vs RCB — Over 4 Field Setup",
            video_duration="00:58",
            video_timestamps="3.6 -> 4.6",
        ),
        alternatives=[
            dict(option_name="Deep Point + Fine Third (Chosen)", is_chosen=True, expected_runs=9.4, win_prob_pct=49.8, projected_score=64, matchup_note="Balanced boundary protection."),
            dict(option_name="Attacking Two Slips", is_chosen=False, expected_runs=10.6, win_prob_pct=48.7, projected_score=58, matchup_note="Limited seam movement on Wankhede deck."),
        ],
        deliveries=[
            dict(ball_number="4.3", bowler="N. Thushara", batter="V. Kohli", planned_delivery="4th stump length", actual_line_length="Wide half-volley", speed_kph=136.0, runs_conceded=4, is_wicket=False, execution_rating=62, execution_verdict="Missed Length", luck_event="Driven past cover", luck_delta=-4),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 3 (IPL-2026-M04: RR vs CSK)
    # ------------------------------------------------------------------
    add_decision(
        m3,
        dict(
            over_num=9,
            ball_ref="9.1 - 9.6",
            phase="Middle Overs",
            decision_type="Bowling Change",
            title="9th Over: Yuzvendra Chahal Wide Outside Off vs Dube",
            actor="Sanju Samson -> Y. Chahal",
            traditional_view="Conceded 6 runs, 1 wicket — 'Smart plan'",
            actual_outcome="6 runs conceded, 1 wicket",
            win_prob_swing=9.6,
            impact_rank=1,
            decision_score=85,
            original_decision_score=85,
            execution_score=82,
            luck_score=5,
            luck_label="Favourable",
            confidence_score=82,
            confidence_label="High",
            situation_score="72/2 after 8.0 overs",
            situation_need="Deny spin-hitter Shivam Dube hitting arc",
            batters_at_crease="Shivam Dube 4*(3) & Ruturaj Gaikwad 36*(26)",
            available_bowlers="Y. Chahal (4 overs), R. Ashwin (3 overs), S. Sharma (3 overs)",
            stated_plan="Bowl wide outside off-stump (wide guideline line) with deep extra cover back.",
            pre_decision_explanation="High-value tactical call (85/100). Forcing Dube to reach away from his arc cuts six rate by 54%.",
            lesson="Continue wide-off leg-spin plan vs Dube across venues.",
            video_clip_title="RR vs CSK — Over 9 Chahal vs Dube",
            video_duration="01:18",
            video_timestamps="8.6 -> 9.6",
        ),
        alternatives=[
            dict(option_name="Y. Chahal Wide-Off Plan (Chosen)", is_chosen=True, expected_runs=6.8, win_prob_pct=58.4, projected_score=85, matchup_note="Controls arc effectively."),
            dict(option_name="R. Ashwin Off-Spin", is_chosen=False, expected_runs=10.2, win_prob_pct=51.1, projected_score=56, matchup_note="Angles into Dube's hitting zone."),
        ],
        deliveries=[
            dict(ball_number="9.4", bowler="Y. Chahal", batter="S. Dube", planned_delivery="Wide outside off leg-break", actual_line_length="Wide outside off, good length", speed_kph=84.4, runs_conceded=0, is_wicket=True, execution_rating=90, execution_verdict="Executed", luck_event="Sliced catch to deep cover", luck_delta=5),
        ],
    )

    add_decision(
        m3,
        dict(
            over_num=19,
            ball_ref="19.1 - 19.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="19th Over: Trent Boult Cross-Seam Into Pitch",
            actor="Sanju Samson -> T. Boult",
            traditional_view="Conceded 14 runs — 'Boult shouldn't bowl death'",
            actual_outcome="14 runs conceded, 0 wickets",
            win_prob_swing=-5.9,
            impact_rank=2,
            decision_score=76,
            original_decision_score=76,
            execution_score=68,
            luck_score=-14,
            luck_label="Slightly Unfavourable",
            confidence_score=75,
            confidence_label="High",
            situation_score="154/6 after 18.0 overs",
            situation_need="Defend 28 from last 12 balls",
            batters_at_crease="MS Dhoni 18*(9) & Ravindra Jadeja 22*(14)",
            available_bowlers="Trent Boult (1 over left), Sandeep Sharma (1 over left)",
            stated_plan="Cross-seam cutters into pitch on two-paced surface, fine leg up.",
            pre_decision_explanation="Sound call (76/100) saving Sandeep Sharma for over 20. Two inside-edge boundaries drove 8 of the 14 runs.",
            lesson="Trust Boult at 19th when surface grips; edges should not distort selection.",
            video_clip_title="RR vs CSK — Over 19 Boult",
            video_duration="01:25",
            video_timestamps="18.6 -> 19.6",
        ),
        alternatives=[
            dict(option_name="Trent Boult Over 19 / Sandeep Over 20 (Chosen)", is_chosen=True, expected_runs=9.8, win_prob_pct=63.2, projected_score=76, matchup_note="Best 2-over pairing."),
            dict(option_name="Sandeep Over 19 / Boult Over 20", is_chosen=False, expected_runs=11.1, win_prob_pct=59.0, projected_score=62, matchup_note="Leaves Boult exposed in final over."),
        ],
        deliveries=[
            dict(ball_number="19.3", bowler="T. Boult", batter="R. Jadeja", planned_delivery="Cross-seam middle-off", actual_line_length="Good length, middle", speed_kph=131.5, runs_conceded=4, is_wicket=False, execution_rating=74, execution_verdict="Executed", luck_event="Thick inside edge past keeper", luck_delta=-14),
        ],
    )

    add_decision(
        m3,
        dict(
            over_num=3,
            ball_ref="3.1 - 3.6",
            phase="Powerplay",
            decision_type="Field Placement",
            title="3rd Over: Catching Cover + Deep Fine Leg vs Gaikwad",
            actor="Sanju Samson (Field Setting)",
            traditional_view="Conceded 5 runs — Good tight over",
            actual_outcome="5 runs conceded",
            win_prob_swing=4.1,
            impact_rank=3,
            decision_score=80,
            original_decision_score=80,
            execution_score=82,
            luck_score=0,
            luck_label="Neutral",
            confidence_score=79,
            confidence_label="High",
            situation_score="18/1 after 2.0 overs",
            situation_need="Restrict Gaikwad cover-drive boundary release",
            batters_at_crease="Ruturaj Gaikwad 11*(8) & Rachin Ravindra 6*(4)",
            available_bowlers="Sandeep Sharma bowling over 3",
            stated_plan="Inswingers attacking pads with deep square/fine protection.",
            pre_decision_explanation="Well-calibrated Powerplay ring setup (80/100).",
            lesson="Maintain deep square + catching cover split vs Gaikwad early.",
            video_clip_title="RR vs CSK — Over 3 Powerplay Ring",
            video_duration="00:52",
            video_timestamps="2.6 -> 3.6",
        ),
        alternatives=[
            dict(option_name="Catching Cover + Deep Fine (Chosen)", is_chosen=True, expected_runs=6.9, win_prob_pct=55.1, projected_score=80, matchup_note="Matches inswing plan."),
            dict(option_name="Traditional Ring", is_chosen=False, expected_runs=8.2, win_prob_pct=52.4, projected_score=67, matchup_note="Leaves leg-side flick four open."),
        ],
        deliveries=[
            dict(ball_number="3.2", bowler="S. Sharma", batter="R. Gaikwad", planned_delivery="Inswing middle-leg", actual_line_length="Full, middle stump", speed_kph=126.4, runs_conceded=1, is_wicket=False, execution_rating=84, execution_verdict="Executed", luck_event="Clipped to deep square", luck_delta=0),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 4 (IPL-2025-M54: RCB vs CSK)
    # ------------------------------------------------------------------
    add_decision(
        m4,
        dict(
            over_num=16,
            ball_ref="16.1 - 16.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="16th Over: Hold Jadeja for Left-Hand Matchup",
            actor="Ruturaj Gaikwad -> R. Jadeja",
            traditional_view="Conceded 19 runs — 'Spin at Chinnaswamy is suicide'",
            actual_outcome="19 runs conceded, 0 wickets",
            win_prob_swing=-10.8,
            impact_rank=1,
            decision_score=74,
            original_decision_score=74,
            execution_score=44,
            luck_score=-12,
            luck_label="Slightly Unfavourable",
            confidence_score=71,
            confidence_label="Medium",
            situation_score="154/3 after 15.0 overs",
            situation_need="Navigate 16th over with two left-handers at crease",
            batters_at_crease="Lomror 21*(11) & Maxwell 12*(7)",
            available_bowlers="R. Jadeja (1 over), S. Thakur (2 overs), M. Pathirana (2 overs)",
            stated_plan="Dart flat outside off into pitch, force mistimed hits to 66m boundary.",
            pre_decision_explanation=(
                "Solid process call (74/100) to preserve Pathirana for 18 & 20 while using Jadeja against favourable angle. "
                "Execution slipped onto leg-stump slot balls (44/100)."
            ),
            lesson="Middle-to-death spin works when pace is kept >95 kph outside off; slot length is costly.",
            video_clip_title="RCB vs CSK — Over 16 Jadeja",
            video_duration="01:22",
            video_timestamps="15.6 -> 16.6",
        ),
        alternatives=[
            dict(option_name="Ravindra Jadeja (Chosen)", is_chosen=True, expected_runs=10.6, win_prob_pct=48.9, projected_score=74, matchup_note="Preserves Pathirana for 18 & 20."),
            dict(option_name="Shardul Thakur", is_chosen=False, expected_runs=11.9, win_prob_pct=46.5, projected_score=61, matchup_note="Lower control on small ground."),
        ],
        deliveries=[
            dict(ball_number="16.3", bowler="R. Jadeja", batter="G. Maxwell", planned_delivery="96 kph flat outside off", actual_line_length="90 kph slot on middle", speed_kph=90.2, runs_conceded=6, is_wicket=False, execution_rating=30, execution_verdict="Slot Ball", luck_event="Cleanly struck over long-on", luck_delta=-6),
        ],
    )

    add_decision(
        m4,
        dict(
            over_num=6,
            ball_ref="6.1 - 6.6",
            phase="Powerplay",
            decision_type="Bowling Change",
            title="6th Over: Mustafizur Off-Cutters Close Powerplay",
            actor="Ruturaj Gaikwad -> Mustafizur Rahman",
            traditional_view="Conceded 5 runs, 1 wicket — Great over",
            actual_outcome="5 runs conceded, 1 wicket",
            win_prob_swing=7.5,
            impact_rank=2,
            decision_score=78,
            original_decision_score=78,
            execution_score=85,
            luck_score=2,
            luck_label="Neutral",
            confidence_score=81,
            confidence_label="High",
            situation_score="54/1 after 5.0 overs",
            situation_need="Cap RCB Powerplay below 60",
            batters_at_crease="Faf du Plessis 28*(16) & Kohli 22*(14)",
            available_bowlers="Mustafizur (4 overs), Chahar (1 over), Thakur (4 overs)",
            stated_plan="Cross-seam cutters into pitch with deep backward square.",
            pre_decision_explanation="High-percentage Powerplay close (78/100) executed cleanly (85/100).",
            lesson="Keep Mustafizur for over 6 when pace-on batters look to maximise fielding restrictions.",
            video_clip_title="RCB vs CSK — Over 6 Mustafizur",
            video_duration="01:05",
            video_timestamps="5.6 -> 6.6",
        ),
        alternatives=[
            dict(option_name="Mustafizur Rahman (Chosen)", is_chosen=True, expected_runs=7.8, win_prob_pct=51.4, projected_score=78, matchup_note="Best change-up bowler."),
            dict(option_name="Shardul Thakur", is_chosen=False, expected_runs=10.4, win_prob_pct=47.8, projected_score=55, matchup_note="Predictable pace onto bat."),
        ],
        deliveries=[
            dict(ball_number="6.5", bowler="M. Rahman", batter="F. du Plessis", planned_delivery="Slow cutter into pitch", actual_line_length="Back of length off-cutter", speed_kph=114.2, runs_conceded=0, is_wicket=True, execution_rating=89, execution_verdict="Executed", luck_event="Skied pull to mid-on", luck_delta=2),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 5 (IPL-2025-M31: MI vs RR)
    # ------------------------------------------------------------------
    add_decision(
        m5,
        dict(
            over_num=12,
            ball_ref="12.1 - 12.6",
            phase="Middle Overs",
            decision_type="Bowling Change",
            title="12th Over: Delay Bumrah & Bowl Part-Timer vs Samson",
            actor="Hardik Pandya -> Part-Time Pace",
            traditional_view="Conceded 18 runs — Costly over",
            actual_outcome="18 runs conceded, 0 wickets",
            win_prob_swing=-12.4,
            impact_rank=1,
            decision_score=44,
            original_decision_score=44,
            execution_score=65,
            luck_score=-4,
            luck_label="Neutral",
            confidence_score=88,
            confidence_label="High",
            situation_score="108/2 after 11.0 overs",
            situation_need="Break Sanju Samson & Riyan Parag partnership before chase runs away",
            batters_at_crease="Sanju Samson 44*(26) & Riyan Parag 24*(14)",
            available_bowlers="Jasprit Bumrah (3 overs left), Piyush Chawla (2 overs left), Part-timer (2 overs)",
            stated_plan="Hit hard length and squeeze middle overs without spending Bumrah.",
            pre_decision_explanation=(
                "Tactical error (44/100). With 3 overs of Bumrah remaining at over 12, saving all 3 for overs 15-20 "
                "risks the chase finishing early. Attacking Samson with Bumrah yielded +8.8% higher win expectancy."
            ),
            lesson="Use strike bowler proactively in overs 11-14 when partnership crosses 40 runs.",
            video_clip_title="MI vs RR — Over 12 Strike Bowler Delay",
            video_duration="01:14",
            video_timestamps="11.6 -> 12.6",
        ),
        alternatives=[
            dict(option_name="Jasprit Bumrah (Break Partnership)", is_chosen=False, expected_runs=6.9, win_prob_pct=46.8, projected_score=84, matchup_note="32% wicket probability in 1-over burst."),
            dict(option_name="Part-Time Pace (Chosen)", is_chosen=True, expected_runs=12.6, win_prob_pct=38.0, projected_score=44, matchup_note="Low wicket threat vs set batters."),
        ],
        deliveries=[
            dict(ball_number="12.4", bowler="Part-Time Pace", batter="S. Samson", planned_delivery="Hard length middle-off", actual_line_length="Good length, off", speed_kph=131.0, runs_conceded=6, is_wicket=False, execution_rating=68, execution_verdict="Executed", luck_event="Clean pull over midwicket", luck_delta=-4),
        ],
    )

    add_decision(
        m5,
        dict(
            over_num=4,
            ball_ref="4.1 - 4.6",
            phase="Powerplay",
            decision_type="Bowling Change",
            title="4th Over: Second Over of Swing to Jaiswal",
            actor="Hardik Pandya -> Left-Arm Swing",
            traditional_view="Conceded 9 runs — Average",
            actual_outcome="9 runs conceded",
            win_prob_swing=-1.8,
            impact_rank=2,
            decision_score=69,
            original_decision_score=69,
            execution_score=81,
            luck_score=-5,
            luck_label="Neutral",
            confidence_score=74,
            confidence_label="Medium",
            situation_score="28/1 after 3.0 overs",
            situation_need="Contain Yashasvi Jaiswal",
            batters_at_crease="Yashasvi Jaiswal 19*(12) & Sanju Samson 7*(6)",
            available_bowlers="Left-arm swing (3 overs), Bumrah (3 overs)",
            stated_plan="Attack outside off with third man up.",
            pre_decision_explanation="Standard Powerplay continuation (69/100) with strong execution (81/100).",
            lesson="Solid execution despite one boundary behind square.",
            video_clip_title="MI vs RR — Over 4 Swing",
            video_duration="00:55",
            video_timestamps="3.6 -> 4.6",
        ),
        alternatives=[
            dict(option_name="Left-Arm Swing (Chosen)", is_chosen=True, expected_runs=8.1, win_prob_pct=48.2, projected_score=69, matchup_note="Good angle to Samson."),
            dict(option_name="Jasprit Bumrah", is_chosen=False, expected_runs=7.2, win_prob_pct=50.1, projected_score=74, matchup_note="Slightly tighter option."),
        ],
        deliveries=[
            dict(ball_number="4.2", bowler="Left-Arm Swing", batter="Y. Jaiswal", planned_delivery="Across outside off", actual_line_length="Good length outside off", speed_kph=137.4, runs_conceded=4, is_wicket=False, execution_rating=82, execution_verdict="Executed", luck_event="Thick edge past gully", luck_delta=-5),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 6 (STT-2025-QF2: CSK vs RCB — State T20 Trophy)
    # ------------------------------------------------------------------
    add_decision(
        m6,
        dict(
            over_num=10,
            ball_ref="10.1 - 10.6",
            phase="Middle Overs",
            decision_type="Field Placement",
            title="10th Over: Twin Sweeper Protection vs Spin",
            actor="Ruturaj Gaikwad (Field Setting)",
            traditional_view="Conceded 4 runs, 1 wicket — Clinical",
            actual_outcome="4 runs conceded, 1 wicket",
            win_prob_swing=8.9,
            impact_rank=1,
            decision_score=84,
            original_decision_score=84,
            execution_score=81,
            luck_score=4,
            luck_label="Neutral",
            confidence_score=83,
            confidence_label="High",
            situation_score="74/3 after 9.0 overs",
            situation_need="Choke singles and force lofted risk into deep square",
            batters_at_crease="Patidar 18*(14) & Lomror 11*(10)",
            available_bowlers="Noor Ahmad & Ravindra Jadeja operating in tandem",
            stated_plan="Twin deep sweepers on square boundaries; invite straight hit against turn.",
            pre_decision_explanation="High-conviction field adjustment (84/100) tailored to Chepauk dimensions.",
            lesson="Twin-sweeper spin template saved 14 runs in middle overs.",
            video_clip_title="STT QF2 — Over 10 Twin Sweepers",
            video_duration="01:08",
            video_timestamps="9.6 -> 10.6",
        ),
        alternatives=[
            dict(option_name="Twin Deep Sweepers (Chosen)", is_chosen=True, expected_runs=5.8, win_prob_pct=66.4, projected_score=84, matchup_note="Eliminates sweep boundary release."),
            dict(option_name="Deep Extra Cover + Long-Off", is_chosen=False, expected_runs=8.1, win_prob_pct=61.0, projected_score=64, matchup_note="Exposes square leg."),
        ],
        deliveries=[
            dict(ball_number="10.5", bowler="N. Ahmad", batter="M. Lomror", planned_delivery="Top-spinner middle-off", actual_line_length="Good length, off", speed_kph=87.4, runs_conceded=0, is_wicket=True, execution_rating=85, execution_verdict="Executed", luck_event="Caught at deep square leg", luck_delta=4),
        ],
    )

    add_decision(
        m6,
        dict(
            over_num=17,
            ball_ref="17.1 - 17.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="17th Over: Pathirana First Death Over Early",
            actor="Ruturaj Gaikwad -> M. Pathirana",
            traditional_view="Conceded 6 runs, 1 wicket — Dominant",
            actual_outcome="6 runs conceded, 1 wicket",
            win_prob_swing=10.1,
            impact_rank=2,
            decision_score=79,
            original_decision_score=79,
            execution_score=76,
            luck_score=1,
            luck_label="Neutral",
            confidence_score=80,
            confidence_label="High",
            situation_score="128/6 after 16.0 overs",
            situation_need="Close out tail before final 3 overs",
            batters_at_crease="Karthik 19*(12) & Lower Order",
            available_bowlers="M. Pathirana (2 overs), T. Deshpande (2 overs)",
            stated_plan="Attack stumps with full yorkers; 4-5 fielders on leg/straight.",
            pre_decision_explanation="Strong death entry (79/100) with crisp yorker execution (76/100).",
            lesson="Dry daytime conditions improved Pathirana yorker landing rate to 4/6.",
            video_clip_title="STT QF2 — Over 17 Pathirana",
            video_duration="01:19",
            video_timestamps="16.6 -> 17.6",
        ),
        alternatives=[
            dict(option_name="Matheesha Pathirana (Chosen)", is_chosen=True, expected_runs=7.4, win_prob_pct=78.5, projected_score=79, matchup_note="Highest tail-cleanout rate."),
            dict(option_name="Tushar Deshpande", is_chosen=False, expected_runs=9.6, win_prob_pct=73.1, projected_score=63, matchup_note="Higher boundary variance."),
        ],
        deliveries=[
            dict(ball_number="17.4", bowler="M. Pathirana", batter="D. Karthik", planned_delivery="Stump yorker", actual_line_length="Yorker on leg-middle", speed_kph=145.6, runs_conceded=0, is_wicket=True, execution_rating=88, execution_verdict="Executed", luck_event="LBW plumb", luck_delta=1),
        ],
    )

    # ------------------------------------------------------------------
    # MATCH 7 (IPL-2024-M42: CSK vs RR — 2024 Season Baseline)
    # ------------------------------------------------------------------
    add_decision(
        m7,
        dict(
            over_num=4,
            ball_ref="4.1 - 4.6",
            phase="Powerplay",
            decision_type="Bowling Change",
            title="4th Over: Spin Entry Inside Powerplay vs Buttler",
            actor="Ruturaj Gaikwad -> M. Theekshana",
            traditional_view="Conceded 8 runs — Standard",
            actual_outcome="8 runs conceded",
            win_prob_swing=1.9,
            impact_rank=1,
            decision_score=71,
            original_decision_score=71,
            execution_score=74,
            luck_score=0,
            luck_label="Neutral",
            confidence_score=72,
            confidence_label="Medium",
            situation_score="29/0 after 3.0 overs",
            situation_need="Slow down Buttler Powerplay acceleration",
            batters_at_crease="Jos Buttler 18*(10) & Jaiswal 10*(8)",
            available_bowlers="M. Theekshana (4 overs), D. Chahar (2 overs)",
            stated_plan="Skiddy carrom balls at stumps; keep square leg back.",
            pre_decision_explanation="2024 baseline decision (71/100) showing solid matchup thinking.",
            lesson="Carrom ball into stumps reduces Buttler's free swing room.",
            video_clip_title="2024 M42 — Over 4 Powerplay Spin",
            video_duration="01:02",
            video_timestamps="3.6 -> 4.6",
        ),
        alternatives=[
            dict(option_name="M. Theekshana (Chosen)", is_chosen=True, expected_runs=8.4, win_prob_pct=51.9, projected_score=71, matchup_note="Good control vs Buttler."),
            dict(option_name="D. Chahar", is_chosen=False, expected_runs=9.5, win_prob_pct=49.8, projected_score=64, matchup_note="Swing already fading."),
        ],
        deliveries=[
            dict(ball_number="4.3", bowler="M. Theekshana", batter="J. Buttler", planned_delivery="Carrom ball stumps", actual_line_length="Good length, middle", speed_kph=93.2, runs_conceded=1, is_wicket=False, execution_rating=76, execution_verdict="Executed", luck_event="Worked to midwicket", luck_delta=0),
        ],
    )

    add_decision(
        m7,
        dict(
            over_num=18,
            ball_ref="18.1 - 18.6",
            phase="Death Overs",
            decision_type="Bowling Change",
            title="18th Over: Pathirana Wide Yorkers vs Hetmyer",
            actor="Ruturaj Gaikwad -> M. Pathirana",
            traditional_view="Conceded 7 runs, 1 wicket — Clinical",
            actual_outcome="7 runs conceded, 1 wicket",
            win_prob_swing=11.4,
            impact_rank=2,
            decision_score=76,
            original_decision_score=76,
            execution_score=78,
            luck_score=3,
            luck_label="Neutral",
            confidence_score=82,
            confidence_label="High",
            situation_score="158/4 after 17.0 overs",
            situation_need="Defend 31 runs off 18 balls",
            batters_at_crease="Shimron Hetmyer 24*(13) & Dhruv Jurel 14*(9)",
            available_bowlers="M. Pathirana (1 over), T. Deshpande (1 over)",
            stated_plan="Wide yorkers outside off-stump to left-hander.",
            pre_decision_explanation="2024 baseline death-over call (76/100) with strong execution (78/100).",
            lesson="Consistent benchmark showing Pathirana's dry-ball yorker reliability.",
            video_clip_title="2024 M42 — Over 18 Pathirana",
            video_duration="01:15",
            video_timestamps="17.6 -> 18.6",
        ),
        alternatives=[
            dict(option_name="M. Pathirana (Chosen)", is_chosen=True, expected_runs=8.1, win_prob_pct=65.2, projected_score=76, matchup_note="Best death specialist."),
            dict(option_name="T. Deshpande", is_chosen=False, expected_runs=11.5, win_prob_pct=57.4, projected_score=55, matchup_note="Higher boundary variance."),
        ],
        deliveries=[
            dict(ball_number="18.4", bowler="M. Pathirana", batter="S. Hetmyer", planned_delivery="Wide yorker outside off", actual_line_length="Wide yorker", speed_kph=145.0, runs_conceded=0, is_wicket=True, execution_rating=89, execution_verdict="Executed", luck_event="Bowled off inside edge", luck_delta=3),
        ],
    )

    # ------------------------------------------------------------------
    # SEASON MEMORY PATTERNS (Strengths & Weaknesses)
    # ------------------------------------------------------------------
    patterns = [
        SeasonMemoryPattern(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            category="Strength",
            phase="Death Overs",
            title="Death-Over Bowler Matchup Selection",
            description=(
                "Selecting Pathirana and Deshpande based on batter-specific death-over profiles has averaged "
                "75.0 Decision Quality across 2026, even in matches where wet-ball execution dipped."
            ),
            avg_decision_score=75.0,
            avg_execution_score=58.0,
            sample_size=14,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            category="Strength",
            phase="Powerplay",
            title="New-Ball Swing & Proactive Spin Entry",
            description=(
                "Pairing Deepak Chahar's swing overs with targeted Powerplay batting promotions (Shivam Dube #3) "
                "delivered +6.8% average win-probability gain before over 6."
            ),
            avg_decision_score=80.5,
            avg_execution_score=81.5,
            sample_size=12,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            category="Weakness",
            phase="Death Overs",
            title="Wet-Ball Wide Yorker Length Drift",
            description=(
                "Under evening dew after over 14, fast bowlers missed the wide-yorker blockhole on 58% of "
                "attempts, dragging Death Execution down to 58.0 despite 75.0 Decision Quality."
            ),
            avg_decision_score=75.0,
            avg_execution_score=49.5,
            sample_size=11,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            category="Weakness",
            phase="Middle Overs",
            title="Aggressive Ring Traps vs Set Spin Hitters",
            description=(
                "Keeping an extra infield catcher in overs 10-13 against batters striking >165 vs spin "
                "cost an estimated 9.4 extra runs across 3 innings."
            ),
            avg_decision_score=64.0,
            avg_execution_score=67.0,
            sample_size=9,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Mumbai Indians",
            competition="IPL",
            category="Strength",
            phase="Death Overs",
            title="Bumrah 19th-Over Stump-Line Anchor",
            description="Using Bumrah exclusively against set finishers at over 19 yields 91.0 Decision Quality and 89.0 Execution.",
            avg_decision_score=91.0,
            avg_execution_score=89.0,
            sample_size=10,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Mumbai Indians",
            competition="IPL",
            category="Weakness",
            phase="Middle Overs",
            title="Off-Spin Matchups Against Power RHB",
            description="Bowling finger spin to set right-handers in overs 11-14 scored 42.5 Decision Quality, masked by favourable luck.",
            avg_decision_score=42.5,
            avg_execution_score=61.5,
            sample_size=8,
        ),
        SeasonMemoryPattern(
            season="2026",
            team="Rajasthan Royals",
            competition="IPL",
            category="Strength",
            phase="Middle Overs",
            title="Wide-Off Leg-Spin Arc Denial",
            description="Chahal's wide-guideline lines against left-hand spin hitters hold 85.0 Decision Quality and 82.0 Execution.",
            avg_decision_score=85.0,
            avg_execution_score=82.0,
            sample_size=11,
        ),
        SeasonMemoryPattern(
            season="2025",
            team="Chennai Super Kings",
            competition="IPL",
            category="Strength",
            phase="Powerplay",
            title="Powerplay Off-Cutter Closing Over",
            description="Closing the Powerplay with pace-off cutters scored 78.0 Decision Quality and 85.0 Execution.",
            avg_decision_score=78.0,
            avg_execution_score=85.0,
            sample_size=14,
        ),
        SeasonMemoryPattern(
            season="2025",
            team="Chennai Super Kings",
            competition="IPL",
            category="Weakness",
            phase="Death Overs",
            title="Middle-to-Death Spin Slot Misses",
            description="Hold-back spin overs in overs 16-17 suffered slot-length misses (44.0 Execution) on smaller grounds.",
            avg_decision_score=74.0,
            avg_execution_score=44.0,
            sample_size=9,
        ),
    ]
    db.session.add_all(patterns)

    # ------------------------------------------------------------------
    # TRAINING & LEARNING ACTIONS
    # ------------------------------------------------------------------
    actions = [
        LearningAction(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            focus_area="Bowling Execution",
            action_title="Wet-Ball Wide Yorker Accuracy Drill (M. Pathirana)",
            drill_description=(
                "Simulate 18th-over pressure with dampened Kookaburra balls: 3x6-ball sets targeting a 40cm "
                "wide-off target mat. Track length-miss rate (goal: <= 1 short miss per over)."
            ),
            owner="L. Balaji (Bowling Coach)",
            priority="High",
            status="In Progress",
        ),
        LearningAction(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            focus_area="Field Settings",
            action_title="Middle-Over Boundary Rider Protocol vs >165 SR Hitters",
            drill_description=(
                "Define automatic field trigger: once a set batter passes 12 balls faced in overs 9-14, "
                "shift catching midwicket to deep square/sweeper unless wicket probability exceeds 18%."
            ),
            owner="Ruturaj Gaikwad & Analyst",
            priority="Medium",
            status="Scheduled",
        ),
        LearningAction(
            season="2026",
            team="Chennai Super Kings",
            competition="IPL",
            focus_area="Batting Entry",
            action_title="Pre-Match Spin-Hitter Entry Cards",
            drill_description=(
                "Codify Powerplay #3 promotion trigger (Shivam Dube) whenever opposition introduces wrist/finger spin "
                "before over 6 on true surfaces."
            ),
            owner="Stephen Fleming (Head Coach)",
            priority="Medium",
            status="Completed",
        ),
        LearningAction(
            season="2026",
            team="Mumbai Indians",
            competition="IPL",
            focus_area="Bowling Execution",
            action_title="Middle-Over Strike Bowler Trigger (Overs 11-14)",
            drill_description=(
                "Prevent delaying Bumrah when partnerships cross 40 runs; run scenario walk-throughs on when "
                "spending 1 strike over at over 12 outperforms holding 3 for the death."
            ),
            owner="Mahela Jayawardene & Hardik Pandya",
            priority="High",
            status="In Progress",
        ),
        LearningAction(
            season="2026",
            team="Rajasthan Royals",
            competition="IPL",
            focus_area="Bowling Execution",
            action_title="Cross-Seam Cutter Backup Plan at 19th Over",
            drill_description=(
                "Continue backing Boult in over 19 on gripping pitches; focus net sessions on wide-yorker "
                "follow-up after cross-seam cutter."
            ),
            owner="Shane Bond (Bowling Coach)",
            priority="Low",
            status="Completed",
        ),
        LearningAction(
            season="2025",
            team="Chennai Super Kings",
            competition="IPL",
            focus_area="Bowling Execution",
            action_title="95+ kph Dart Channel Drill for Spinners in Over 16",
            drill_description="Target wide-of-off 95 kph flat trajectory to eliminate slot hits on 65m boundaries.",
            owner="L. Balaji (Bowling Coach)",
            priority="High",
            status="Completed",
        ),
    ]
    db.session.add_all(actions)

    db.session.commit()
