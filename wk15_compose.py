#!/usr/bin/env python3
"""Compose the Week 15 2026 playoff sheet payload without touching Google Sheets.

Week 14 was the regular-season finale, so this is Wild Card week: seven teams
in, the #1 seed on a bye, three games on the board. The toilet-bowl ladder is
excluded on purpose — `players-league/tools/league.py` keeps only
`playoffTierType` in (None, "NONE", "WINNERS_BRACKET"), so the cached preview
`2026-week-15-preview.json` holds exactly the three bracket games.

Every number here is read off the players-league data files and re-derived
independently by `verify_wk15.py`, which fails loudly on a mismatch. The
Week 15 tab in the workbook already carried the intro song and the eight-row
playoff rundown; those are Peter's and are passed through untouched. Guest,
recording date and the Upset Pick are still bracketed placeholders because the
tab does not specify them and nothing in the league data can.

Slot labels: a fantasy matchup has no broadcast night of its own, and the
tab's "WILD CARD — THURSDAY NIGHT" style headers are template furniture from
a generic playoff template (its team cells still read "[ ESPN playoff team ]").
Two of the three games do not resolve until Monday night, so rather than invent
a night for each, the blocks are labelled by the bracket pairing they actually
are, in seed order.

    python3 wk15_compose.py wk15.json
"""
import json, sys

COLS, ROWS = 21, 48          # A..U, matching the workbook's A1:U48 export

# --------------------------------------------------------------- week content

WEEK = 15
# Straight from the prepped tab — not guessed, not overwritten.
BANNER = "PLAYERS FF PLAYOFF PODCAST — WILD CARD"
RECORDING = "[ date ]"
GUEST = "[ guest ]"
SONG = "Seven Nation Army — The White Stripes"

# Agenda rows D4:E11, exactly as the tab has them. Column F is the per-segment
# runtime; no finished tab in the workbook has ever filled it.
AGENDA = [
    "Welcome to the Playoffs",
    "Regular-Season Reckoning",
    "Playoff Field + Seeds",
    "Bracket Breakers + Injuries",
    "Elimination Hot Seat",
    "Wild Card Spotlight",
    "Matchups",
    "Upset Pick of the Week",
]

PREDICTION_RECORD = "0–0"

# E12 — the Upset Pick row. Peter's actual pick is not in yet, so it stays a
# placeholder; the two real upsets already on the board sit next to it.
LOCK = ("[ Peter's upset pick — not submitted ] · The board already has two: "
        "Kaleb (2 seed, 10-4) is a 45% home underdog to Grant (7 seed, 7-7), "
        "and CJ (3 seed, 9-5) is a 45% underdog to Christian (6 seed, 7-7). "
        "Two of the three higher seeds are projected to lose.")

# Elimination Hot Seat, rows 15-17: team in column B, evidence in column E.
# Ordered by ESPN win probability in the Week 15 preview — Leif 44%, then
# Kaleb and CJ at 45% apiece, Kaleb ahead on the larger projected deficit.
HOT_SEAT = [
    ("Joey Lunchbox — Leif",
     "The 5 seed, and the longest odds in the bracket at 44%. John projects "
     "128.8 to Leif's 117.3, an 11.5-point edge and the widest of the three "
     "games. Leif arrives on an L3 with the worst all-play record in the field "
     "at 67-87 (43.5%, tenth of twelve), and the all-time head-to-head is John "
     "4-2. There is nothing left to fix either: his card reads 117.3 against a "
     "117.4 optimal, a tenth of a point, with nothing startable on the bench. "
     "He is also the most "
     "volatile team in the league — a 27.62 standard deviation over 14 weeks "
     "and a 99.64-point range — which is the only argument for him, and it is "
     "a real one. Mike Evans (14.4) is Questionable and kicks off Thursday."),
    ("PA Dive Your Way — Kaleb",
     "A 10-4 two seed that is a 45% underdog at home to a 7-7 team. Kaleb got "
     "here on 1,531.3 points for — tenth of twelve and the fewest of any team "
     "in the field — with a luck rating of +3.7, the best in the league, an "
     "all-play record of 69-85 (44.8%), three of the season's fourteen "
     "weekly-low scores and none of the highs. His 114.6 is the lowest "
     "projection of the six teams playing, 10.4 behind Grant's 125.0, and his "
     "lineup is already 0.9 off its own 115.5 optimal, so there is no fix "
     "available. The counter-argument is Week 14: 157.54 on Leif, the best "
     "single week of his career — which still did not buy him the bye, because "
     "Adam won his game too and finished 359.2 points for clear of him."),
    ("Taylor Gang — CJ",
     "The 3 seed, 9-5 and riding a W5, and still a 45% underdog — because the "
     "6 seed opposite him is the #1 team on the power board. Christian "
     "projects 130.4 to CJ's 121.0. Two specific problems: CJ is 3.9 points "
     "off his own 124.9 optimal with Bryce Young (17.0) and DK Metcalf (11.4) "
     "on the bench, and 111.3 of his 121.0 projection lands in the Sunday noon "
     "window — if noon goes badly the only thing left on the card is Rashee "
     "Rice on Monday night. Parker Washington (14.7) and Darren Waller (7.1) "
     "are both Questionable, and Christian leads the all-time series 7-3."),
]

# Regular-Season Receipts, rows 21-24: label in B, body in C, owner in E.
# Four season-long awards, every one of them a total read off the weekly
# roster snapshots in 2026-week-01 .. 2026-week-14.
AWARDS = [
    ("Regular-Season MVP",
     "Jahmyr Gibbs — 352.90 points, the most of any player in the league, and "
     "every one of them out of Mitchell's starting lineup. Rostered all 14 "
     "weeks and started 12 of them; the two he sat, Weeks 6 and 14, he scored "
     "0.00 anyway. The #1 overall pick returned #1 overall value, and Mitchell "
     "finished 5-9 and missed the playoffs with it.",
     "Mitchell Max"),
    ("Best Draft Pick",
     "Chuba Hubbard — 303.50 points out of the 88th overall pick, Round 8. "
     "That is the third-highest total of any player in the league, behind only "
     "Jahmyr Gibbs (1.01) and Jaxon Smith-Njigba (1.07). CJ is the 3 seed and "
     "this is a large part of why.",
     "Cj Woda"),
    ("Waiver-Wire Heist",
     "C.J. Stroud — undrafted, on Isaac's roster from Week 3 and every week "
     "after: 221.08 points, 177.16 of them while started. The most of any "
     "player who went undrafted in 2026. It still only bought a 5-9 season.",
     "Isaac Douglas"),
    ("Biggest Collapse",
     "Started 4-0, finished 6-8 — a 2-8 run over the last ten weeks, the "
     "fewest points in the league at 1,431.0, and four of the season's "
     "weekly-low scores. He also owns the single biggest blowout win of 2026, "
     "Week 4's 162.98 over Leif. One hell of a sample.",
     "Peter Lundquist"),
]

# Wild Card Team Spotlight, rows 27-39. Kaleb: the 2 seed with the fewest
# points of anyone in the field, the 2023 champion, and the strangest resume
# in the bracket. Season totals and position ranks are points scored while
# rostered in this league across Weeks 1-14; draft rounds from
# 2026-draft-board.json, where "FA" means the player went undrafted.
TOTW_META = [
    ("Team Name", "PA Dive Your Way"),
    ("Owner", "Kaleb Nelson"),
    ("Record", "10-4 (2 seed)"),
    ("Best Finish", "Champion, 2023"),
    ("Playoff Appearances", "4 (2023, 2024, 2025, 2026)"),
    ("Fun Fact", "The original Cinderella — he won the 2023 title and has gone "
                 "8-6, 8-6, 8-6 in the three seasons since. This year he is the "
                 "2 seed on 1,531.3 points for, tenth of twelve and the fewest "
                 "of any playoff team, with zero weekly-high scores and three "
                 "of the season's fourteen weekly lows, including the league "
                 "floor of 62.74 in Week 8. Then he put 157.54 on Leif in Week "
                 "14 — the best single week of his career."),
]
TOTW_ROSTER = [
    ("QB", "Jared Goff", "14", "QB #6"),
    ("RB", "Ashton Jeanty", "1", "RB #10"),
    ("RB", "Breece Hall", "3", "RB #34"),
    ("WR", "Drake London", "2", "WR #8"),
    ("WR", "Carnell Tate", "5", "WR #18"),
    ("TE", "Harold Fannin Jr.", "6", "TE #6"),
    ("FLEX", "KC Concepcion", "10", "WR #26"),
    ("D/ST", "Vikings D/ST", "13", "D/ST #1"),
    ("K", "Cairo Santos", "FA", "K #22"),
]
IMPACT = [
    "Carnell Tate — 16.8, the highest projection on the card, and WR #18 on "
    "the season at 167.1 points from a Round 5 pick. Titans vs. Colts, Sunday "
    "noon.",
    "Drake London — 15.2 projected, WR #8 on the season at 204.7 points, the "
    "Round 2 pick and the best player on the roster. Falcons at Washington, "
    "Sunday noon.",
    "Ashton Jeanty — the Round 1 pick, RB #10 at 203.9 on the season, and only "
    "15.1 projected here. Raiders vs. Broncos, Sunday 3:25.",
    "Jared Goff and the Vikings D/ST — the Round 14 and Round 13 picks, and "
    "the two best values on the roster: Goff is QB #6 on the season at 245.1 "
    "points, the Vikings are the league's #1 defense at 142.0. They are in the "
    "same NFL game, Detroit at Minnesota on Sunday night, and between them they "
    "project 20.1 of Kaleb's 114.6.",
    "Ladd McConkey — 13.0 projected and on the bench, which is the whole "
    "optimization story: Kaleb is set at 114.6 against a 115.5 optimal, 0.9 "
    "off, and it is still the lowest projection of the six teams playing.",
]

# Peter's picks, in slate order. No Beat the Board submissions exist for
# Week 15 (same as Week 14), so these stay placeholders.
PICK = [
    "[ Peter's pick, Amon that inhaler (Grant) at PA Dive Your Way (Kaleb) "
    "— not yet submitted ]",
    "[ Peter's pick, The Aura Farm (Christian) at Taylor Gang (CJ) "
    "— not yet submitted ]",
    "[ Peter's pick, Joey Lunchbox (Leif) at RIPukachu (John) "
    "— not yet submitted ]",
]

# Matchup blocks, in bracket order (2v7, 3v6, 4v5). Seeds come from the final
# standings in 2026-week-15-preview.json under the league's own playoff rules
# (tools/odds.py: 7 playoff teams, 1 bye, ties break record then points for).
MATCHUPS = [
    dict(
        slot="WILD CARD — 7 SEED AT 2 SEED",
        away="Amon that inhaler", home="PA Dive Your Way",
        rosters=[
            ("AMON THAT INHALER (Grant)", [
                "Tony Pollard — vs. IND (Sun noon), 19.9 proj",
                "Patrick Mahomes — vs. NE (Mon 7:15, Questionable), 18.2 proj",
                "Amon-Ra St. Brown — at MIN (Sun 7:20), 17.6 proj",
            ]),
            ("PA DIVE YOUR WAY (Kaleb)", [
                "Carnell Tate — vs. IND (Sun noon), 16.8 proj",
                "Drake London — at WSH (Sun noon), 15.2 proj",
                "Ashton Jeanty — vs. DEN (Sun 3:25), 15.1 proj",
            ]),
        ],
        trend="The 7 seed is the favorite. Grant's 125.0 is 10.4 clear of "
              "Kaleb's 114.6 and ESPN has him at 55% on the road against a "
              "team three games better in the standings. That is the season in "
              "one line: Kaleb is 10-4 on 1,531.3 points with a luck rating of "
              "+3.7, the best in the league, while Grant is 7-7 and only here "
              "because he beat Logan by 0.84 points in Week 14. Both lineups "
              "are effectively maxed — Grant is exactly on his 125.0 optimal, "
              "Kaleb is 0.9 short of his 115.5 — so this is about who shows "
              "up, not who sets it right. One wrinkle: Patrick Mahomes is "
              "Questionable at 18.2 and does not kick off until Monday night, "
              "so Grant could be defending a lead for 24 hours. Tony Pollard "
              "and Carnell Tate are both Titans, on opposite sides of this.",
        h2h="Kaleb leads Grant 4-2 all time — 3-2 through 2025, and Kaleb took "
            "the Week 4 meeting this season, 109.58 to 104.38.",
    ),
    dict(
        slot="WILD CARD — 6 SEED AT 3 SEED",
        away="The Aura Farm", home="Taylor Gang",
        rosters=[
            ("THE AURA FARM (Christian)", [
                "CeeDee Lamb — at LAR (Sun 3:25, Questionable), 20.4 proj",
                "Jordan Love — vs. MIA (Sun noon), 20.3 proj",
                "Chase Brown — at CAR (Sun noon), 15.4 proj",
            ]),
            ("TAYLOR GANG (CJ)", [
                "Chuba Hubbard — vs. CIN (Sun noon), 21.9 proj",
                "Jonathan Taylor — at TEN (Sun noon), 19.6 proj",
                "Baker Mayfield — vs. NO (Sun noon), 18.0 proj",
            ]),
        ],
        trend="The best team in the league knocking on the 3 seed's door. "
              "Christian is #1 on the power board at 7-7, carrying the "
              "league's best all-play record (106-48, 68.8%), its second-most "
              "points (1,823.3) and its worst luck rating (−2.6) — and he is a "
              "55% favorite here, 130.4 to 121.0. CJ is 9-5 on a W5 with the "
              "season's biggest overshoot behind him (166.40 on a 109.70 "
              "projection in Week 12) and two specific holes: he is 3.9 off "
              "his own 124.9 optimal with Bryce Young at 17.0 and DK Metcalf "
              "at 11.4 benched, and 111.3 of his 121.0 sits in the Sunday noon "
              "window, with only Rashee Rice (9.6, Monday night) left after it. "
              "Christian is not clean either — 4.8 points off his own 135.2 "
              "optimal, the widest gap of the six teams playing — and CeeDee "
              "Lamb (20.4) is Questionable. Chase "
              "Brown and Chuba Hubbard are in the same NFL game on opposite "
              "sides of this one.",
        h2h="Christian leads CJ 7-3 all time — 6-2 through 2025, then a 2026 "
            "split: Christian 123.50 to 95.10 in Week 8, CJ 162.38 to 152.88 "
            "in Week 14.",
    ),
    dict(
        slot="WILD CARD — 5 SEED AT 4 SEED",
        away="Joey Lunchbox", home="RIPukachu",
        rosters=[
            ("JOEY LUNCHBOX (Leif)", [
                "Josh Allen — vs. CHI (Sat 7:20), 21.5 proj",
                "Christian McCaffrey — at LAC (Thu 7:15), 21.4 proj",
                "Mike Evans — at LAC (Thu 7:15, Questionable), 14.4 proj",
            ]),
            ("RIPUKACHU (John)", [
                "Blake Corum — vs. DAL (Sun 3:25), 19.5 proj",
                "Jonah Coleman — at LV (Sun 3:25), 18.3 proj",
                "Cam Ward — vs. IND (Sun noon), 18.1 proj",
            ]),
        ],
        trend="Two 8-6 teams separated only by points for, and the biggest "
              "favorite in the bracket: John at 56%, 128.8 to Leif's 117.3, an "
              "11.5-point edge. Both cards are set — Leif 117.3 against a "
              "117.4 optimal, John 128.8 against 128.8 — so neither has a "
              "lever left to pull. Leif comes in on an L3 with the worst all-play "
              "record in the field at 67-87 (43.5%), and he is the most "
              "volatile team in the league: a 27.62 standard deviation, a "
              "99.64-point range, and appearances in both the widest game of "
              "the season (lost by 80.16) and the tightest (lost by 0.28). "
              "This one starts early and finishes late: McCaffrey and Evans "
              "both play Thursday for Leif, Josh Allen and John's D'Andre "
              "Swift are in Saturday night's game, and 71.7 of John's "
              "projection does not land until Sunday afternoon. Evans (14.4) "
              "and Swift (14.2) are both Questionable.",
        h2h="John leads Leif 4-2 all time — 4-1 through 2025, and Leif took "
            "the Week 10 meeting this season, 129.44 to 110.20.",
    ),
]

NOTES = [
    ("What surprised me?", "[ note ]"),
    ("Who deserves praise?", "[ note ]"),
    ("Who deserves heat?", "[ note ]"),
    ("Best joke / callback", "[ note ]"),
    ("Episode theme", "Fourteen weeks produced an 80.16-point blowout and a "
     "0.28-point photo finish, and starting Thursday none of it counts."),
]

# ----------------------------------------------------------------- composition


def compose():
    V = [["" for _ in range(COLS)] for _ in range(ROWS)]

    def put(row, col, val):
        V[row - 1][ord(col) - 65] = val

    # header
    put(1, "B", BANNER)
    put(2, "B", "Week")
    put(2, "C", WEEK)
    put(2, "D", "Recording Date")
    put(2, "E", RECORDING)
    put(3, "E", "AGENDA")
    put(4, "B", "Guest")
    put(4, "C", "Intro Song")
    put(5, "B", GUEST)
    put(5, "C", SONG)

    # agenda, rows 4-11
    for i, name in enumerate(AGENDA):
        put(4 + i, "D", i + 1)
        put(4 + i, "E", name)
    put(11, "C", "Prediction Record")
    put(12, "C", PREDICTION_RECORD)
    put(12, "E", LOCK)

    # elimination hot seat, rows 15-17
    put(14, "B", "ELIMINATION HOT SEAT")
    put(15, "D", "Why")
    for i, (who, evidence) in enumerate(HOT_SEAT):
        put(15 + i, "A", i + 1)
        put(15 + i, "B", who)
        put(15 + i, "E", evidence)

    # regular-season receipts, rows 19-24
    put(19, "B", "REGULAR-SEASON RECEIPTS")
    put(20, "B", "Award")
    put(20, "C", "Player / Moment")
    put(20, "E", "Team Owner")
    for i, (label, body, owner) in enumerate(AWARDS):
        put(21 + i, "B", label)
        put(21 + i, "C", body)
        put(21 + i, "E", owner)

    # wild card team spotlight, rows 27-39
    put(27, "B", "WILD CARD TEAM SPOTLIGHT")
    put(28, "D", "Position")
    put(28, "E", "Name")
    put(28, "F", "Draft Rd.")
    put(28, "G", "Current Rank")
    for i, (label, val) in enumerate(TOTW_META):
        put(28 + i, "B", label)
        put(28 + i, "C", val)
    for i, (slot, name, rd, rank) in enumerate(TOTW_ROSTER):
        put(29 + i, "D", slot)
        put(29 + i, "E", name)
        put(29 + i, "F", rd)
        put(29 + i, "G", rank)
    put(34, "B", "WIN-OR-GO-HOME PLAYERS")
    for i, line in enumerate(IMPACT):
        put(35 + i, "B", i + 1)
        put(35 + i, "C", line)

    # matchup blocks: rows 4/17/30, column pairs (I,K) and (N,P). Only three
    # games exist in the Wild Card round, so the first three anchors are used
    # and the rest of the grid stays empty.
    anchors = [(r, L, R) for r in (4, 17, 30) for L, R in (("I", "K"), ("N", "P"))]
    if len(MATCHUPS) > len(anchors):
        raise SystemExit(f"{len(MATCHUPS)} matchups for {len(anchors)} blocks")
    if len(PICK) != len(MATCHUPS):
        raise SystemExit(f"{len(PICK)} picks for {len(MATCHUPS)} matchups")
    for m, pick, (r, L, R) in zip(MATCHUPS, PICK, anchors):
        put(r, L, m["slot"])
        put(r + 1, L, m["away"])
        put(r + 1, "J" if L == "I" else "O", "vs.")
        put(r + 1, R, m["home"])
        body = "\n\n".join(
            "\n".join([team] + [f"• {b}" for b in bullets])
            for team, bullets in m["rosters"])
        put(r + 2, L, body)
        put(r + 3, L, "Trend / stat\n" + m["trend"])
        put(r + 4, L, "ALL-TIME H2H\n" + m["h2h"])
        put(r + 7, L, "PREDICTION")
        put(r + 8, L, pick)

    # Peter's notes, rows 43-48
    put(43, "B", "PETER'S NOTES / VOICE DUMP")
    for i, (label, val) in enumerate(NOTES):
        put(44 + i, "B", label)
        put(44 + i, "C", val)

    return V


def main(out_path):
    V = compose()
    filled = sum(1 for row in V for c in row if str(c).strip())
    with open(out_path, "w") as fh:
        json.dump({"range": f"'Podcast Week {WEEK} 2026'!A1:U{ROWS}",
                   "values": V}, fh, indent=1)
    print(f"wrote {out_path}: {filled} filled cells, "
          f"{len(MATCHUPS)} matchups, {len(AWARDS)} awards, "
          f"{len(HOT_SEAT)} hot-seat entries, {len(TOTW_ROSTER)} roster slots")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "wk15.json")
