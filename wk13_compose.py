#!/usr/bin/env python3
"""Compose the Week 13 2026 sheet payload without touching Google Sheets.

Peter's Google OAuth grant is revoked again as of 2026-12-02 (every gog call
on peterlundquist33@gmail.com returns invalid_grant), so the `Podcast Week 13
2026` tab can't be created or written any more than Week 12's could. This
follows wk12_compose.py's pattern exactly: the same cell-for-cell layout,
copied from the Week 6 tab's formatting, with Week 13's own content.

Every number here is read off the players-league data files and verified
against them; see `verify_wk13.py`, which re-derives each superlative from
the source data and fails loudly on a mismatch — the same discipline that
caught real errors building Week 8 and Week 12. Anything the league data
cannot supply — recording date, guest, Peter's six Beat the Board picks, the
Lock, the Team of the Week call, his notes — stays a bracketed placeholder.
The Week 13 board (Firestore `boardpicks`) has zero submissions as of this
build (checked directly), so the picks/lock placeholders are not a shortcut —
there is genuinely nothing to report yet.

    python3 wk13_compose.py wk13.json
"""
import json, sys

COLS, ROWS = 21, 48          # A..U, matching the workbook's A1:U48 export

# --------------------------------------------------------------- week content

WEEK = 13
RECORDING = "[ date ]"
GUEST = "[ guest ]"
# Not yet used (SONGS.md, 1-12). Fits the week's actual throughline: Kaleb
# started both Ashton Jeanty and Breece Hall through their bye weeks at
# running back, and Noah started Garrett Wilson through the Jets' bye at
# FLEX — bottom-of-the-standings roster self-sabotage, cold open, two
# seconds to recognize.
SONG = "Sabotage — Beastie Boys"

# Agenda rows D4:E11. Column F is the per-segment runtime; no finished tab in
# the workbook has ever filled it, so it is left empty rather than invented.
AGENDA = [
    "Welcome Back",
    "Last Week: Predictions vs. Results",
    "Weekly Awards + Analytics",
    "Trades + Waiver Moves",
    "Hot Seat",
    "Team of the Week",
    "Matchups",
    "Lock of the Week",
]

PREDICTION_RECORD = "0-0"
# The Week 13 Beat the Board (Firestore `boardpicks`) has zero submissions as
# of this build — `open_week` is 13 and `scored_weeks` stops at 12 in
# 2026-board-scores.json, and a direct read of the `boardpicks` collection
# returns no week-13 documents. There is no real lock to report yet.
LOCK = ("[ lock + short reason — Week 13's board just opened today (Dec 2) "
        "with no picks submitted and no confirmed lock time; fill in once "
        "Peter locks his six ]")

# Hot seat, rows 15-17: team in column B, evidence in column E. Ordered by
# power-board severity after Week 12 — Noah #12, Peter #11, Kaleb #10, the
# same three (and the same order) as last week.
HOT_SEAT = [
    ("Think I Heard A Bell — Noah",
     "3-9 and power #12, on an L3 skid. Tied for last in the league in "
     "all-play at 45-87 (34.1%) and 10th of 12 in PF/G at 106.5. Started "
     "Garrett Wilson at FLEX through the Jets' bye for zero points, leaving "
     "21.3 points unclaimed on his bench — the biggest gap on the board. "
     "Draws Peter, the only team ranked worse than him, and is a 37% "
     "underdog in that game anyway."),
    ("The Basement Of KK — Peter",
     "5-7, power #11, on the league's longest active skid at L5. Dead last "
     "in recent form at 12.1% (12th of 12) and tied with Noah for last in "
     "all-play at 34.1%. Projects 109.8 and is a 63% favorite this week — "
     "his best projected edge of the season, and it comes against the one "
     "team ranked below him."),
    ("PA Dive Your Way — Kaleb",
     "8-4 but power #10 — the record is still running well ahead of the "
     "roster. Dead last in the league in PF/G (104.4) and dead last in "
     "projected scoring, both 12th of 12. Started Ashton Jeanty and Breece "
     "Hall through their bye weeks at both running back spots, projecting a "
     "league-low 73.4; the bench upgrade to 81.8 optimal is the smallest of "
     "anyone who actually left points on the table. Draws Mitchell, an 81% "
     "favorite — the biggest mismatch on the board."),
]

# Weekly awards, rows 21-24: label in B, body in C, owner in E. All four
# describe Week 12, which is the week this episode looks back on.
AWARDS = [
    ("Shit Cup Performance",
     "85.94 — the lowest score of Week 12, and 25.9 under his own 111.8 "
     "projection. Brian Thomas Jr. 1.70 on an 11.7 projection, Jaylen Warren "
     "5.60 on 14.5, Tucker Kraft 3.40 on 8.9, and Kirk Cousins 9.24 on 17.4 "
     "all missed; Bijan Robinson's 26.30 was the only starter who beat his "
     "number. Lost to Kaleb by 26.68.",
     "Peter Lundquist"),
    ("Statement Win",
     "166.40 over Mitchell's 140.44 (margin 25.96) — the highest score of "
     "Week 12, and the biggest beat on projection of anyone (+56.7) despite "
     "carrying the week's lowest projection (109.7). Chuba Hubbard 44.00 on "
     "a 17.5 projection (+26.5), Jonathan Taylor 32.90 on 14.0 (+18.9) and "
     "Emeka Egbuka 20.40 on 10.4 (+10.0) all blew past their numbers.",
     "CJ Woda"),
    ("Biggest Disappointment",
     "Carried Week 12's highest projection at 134.8 and scored 119.84, "
     "losing to Christian by 33.28 — the week's largest margin. Ja'Marr "
     "Chase 2.50 on a 23.5 projection was the week's single worst starter "
     "bust (-21.0), and Saquon Barkley added 0.70 on 14.2 (-13.5).",
     "Isaac Douglas"),
    ("Shining Star",
     "Rhamondre Stevenson 42.00 on a 13.1 projection (+28.9) — the biggest "
     "single-starter overperformance of Week 12. Wasn't enough: Noah still "
     "lost to Adam, 144.12-127.40.",
     "Noah Thesing"),
]

# Team of the Week, rows 27-39. Same four owners still eligible as Week 12
# (Logan, John, Adam, Isaac, Leif, CJ, Grant and Christian have all had it —
# W1, W2, W3, W4, W6, W7, W10, W11 respectively), and it was skipped again
# for Week 12, so nobody new joined the "has had it" list this time either.
TOTW_SKIPPED = ("Skipped again. Still eligible: Peter, Kaleb, Mitchell, Noah "
                "— Mitchell's the strongest case (Week 12's 140.44, the "
                "third-highest score of the week and the best of the four "
                "still eligible) if it comes back.")
TOTW_META = []
TOTW_ROSTER = []
IMPACT = []

# Peter's Beat the Board picks for Week 13, in slate order (matches MATCHUPS
# below). The board opened today with zero submissions (checked against the
# Firestore `boardpicks` collection directly) — these stay placeholders.
PICK = [
    "[ Peter's pick, Uncut Cokerr (Adam) vs. RIPukachu (John) — not yet "
    "submitted; board opened today ]",
    "[ Peter's pick, The Basement Of KK (Peter) vs. Think I Heard A Bell "
    "(Noah) — not yet submitted; board opened today ]",
    "[ Peter's pick, The Aura Farm (Christian) vs. Amon that inhaler "
    "(Grant) — not yet submitted; board opened today ]",
    "[ Peter's pick, Joey Lunchbox (Leif) vs. Taylor Gang (CJ) — not yet "
    "submitted; board opened today ]",
    "[ Peter's pick, Finding Nico (Mitchell) vs. PA Dive Your Way (Kaleb) "
    "— not yet submitted; board opened today ]",
    "[ Peter's pick, Runnin' Rezac (Logan) vs. A Slap in the Face (Isaac) "
    "— not yet submitted; board opened today ]",
]

# Matchup blocks, in slate order. Each lands at rows r/r+1/r+2/r+3/r+4 and
# r+7/r+8 of its column pair, anchored at rows 4, 17 and 30 in columns I and
# N. A normal Week 13 slate only has five real broadcast windows (Thu, Sun
# noon, Sun afternoon, SNF, MNF — no Wed/Fri/Sat/Sun-AM game this week), so
# "SUNDAY NOON GAME" repeats for two matchups, exactly like Week 11's actual
# (non-Thanksgiving) slate did. Each matchup takes whichever window most
# distinguishes it from the rest of the board, not necessarily its own
# largest window.
MATCHUPS = [
    dict(
        slot="THURSDAY NIGHT GAME",
        away="Uncut Cokerr", home="RIPukachu",
        rosters=[
            ("UNCUT COKERR (Adam)", [
                "Kenneth Walker III — @LAR (Thu 7:15), 18.4 proj",
                "Bucky Irving — vs. LAC (Sun noon), 23.0 proj",
                "Jaxon Smith-Njigba — vs. DAL (MNF), 24.8 proj",
            ]),
            ("RIPUKACHU (John)", [
                "Blake Corum — vs. KC (Thu 7:15), 15.3 proj",
                "Tee Higgins — at CLE (Sun noon, Questionable), 13.8 proj",
                "Caleb Williams — vs. JAX (Sun noon, Questionable), 15.5 "
                "proj",
            ]),
        ],
        trend="Adam's Kenneth Walker III and John's Blake Corum open the "
              "week on opposite sides of the same game — Chiefs at Rams on "
              "Thursday night — combining for 33.7 points, the largest "
              "Thursday total on the board (next-closest is 14.6). Adam's "
              "lineup is already optimal: 135.5 projected equals his 135.5 "
              "ceiling, nothing left unclaimed. He's a 60% favorite; John "
              "is 40%, with both Tee Higgins and Caleb Williams listed "
              "questionable.",
        h2h="Adam 6-2 John — Adam's historical lead held even though John "
            "won the Week 7 meeting 127.72-103.02.",
    ),
    dict(
        slot="SUNDAY AFTERNOON GAME",
        away="The Basement Of KK", home="Think I Heard A Bell",
        rosters=[
            ("THE BASEMENT OF KK (Peter)", [
                "Bijan Robinson — vs. DET (Sun noon), 20.9 proj",
                "Kirk Cousins — vs. CAR (Sun 3:25), 15.4 proj",
                "Jaylen Warren — vs. HOU (SNF), 13.9 proj",
            ]),
            ("THINK I HEARD A BELL (Noah)", [
                "Jayden Daniels — at TEN (Sun noon), 22.8 proj",
                "James Cook III — at NE (Sun 3:25), 18.2 proj",
                "Garrett Wilson — bye (FLEX), 0.0 proj",
            ]),
        ],
        trend="Noah started Garrett Wilson at FLEX through the Jets' bye "
              "for zero points, leaving his 109.4-optimal lineup set at "
              "just 88.1 — a 21.3-point gap, the largest on the board by a "
              "wide margin (next is 8.4). Peter is a 63% favorite off 109.8 "
              "projected, his best edge of the season outside of a "
              "Mitchell-sized mismatch. Sunday afternoon carries 59.1 of "
              "this game's 197.9 combined points (29.9%), where Noah's "
              "James Cook III (18.2, BUF@NE) and Peter's Kirk Cousins (15.4, "
              "MIN-CAR) both play.",
        h2h="Noah leads Peter 6-3 all-time, though Peter took the Week 7 "
            "meeting 114.58-107.94.",
    ),
    dict(
        slot="SUNDAY NOON GAME",
        away="The Aura Farm", home="Amon that inhaler",
        rosters=[
            ("THE AURA FARM (Christian)", [
                "CeeDee Lamb — at SEA (MNF), 20.3 proj",
                "Trevor Lawrence — at CHI (Sun noon), 18.3 proj",
                "Bhayshul Tuten — at CHI (Sun noon, Questionable), 16.7 "
                "proj",
            ]),
            ("AMON THAT INHALER (Grant)", [
                "Amon-Ra St. Brown — at ATL (Sun noon), 18.7 proj",
                "Tony Pollard — vs. WSH (Sun noon), 17.1 proj",
                "Christian Watson — at NO (Sun noon, Questionable), 14.0 "
                "proj",
            ]),
        ],
        trend="Christian and Grant have 171.2 combined points in the "
              "Sunday noon window — 70.5% of the matchup's total, the most "
              "Sunday-noon-concentrated game of the week. Christian is a "
              "56% favorite off 126.6 projected; Grant projects 116.1 at "
              "44%, with Christian Watson questionable.",
        h2h="Christian leads Grant 5-3 — Grant won the Week 7 meeting "
            "158.60-122.26, but Christian's series lead survives.",
    ),
    dict(
        slot="SUNDAY NIGHT GAME",
        away="Joey Lunchbox", home="Taylor Gang",
        rosters=[
            ("JOEY LUNCHBOX (Leif)", [
                "Josh Allen — at NE (Sun 3:25), 20.4 proj",
                "Christian McCaffrey — at NYG (Sun noon), 19.4 proj",
                "Omar Cooper Jr. — bye (FLEX, OUT), 0.0 proj",
            ]),
            ("TAYLOR GANG (CJ)", [
                "Chuba Hubbard — at MIN (Sun 3:25), 19.2 proj",
                "DK Metcalf — vs. HOU (SNF), 10.3 proj",
                "Tyler Shough — vs. GB (Sun noon, OUT), 0.0 proj",
            ]),
        ],
        trend="The week's lowest combined projection (178.8) belongs to a "
              "mutual rivalry game — Leif's and CJ's team pages each list "
              "the other as their rival. Both are shorthanded: Leif started "
              "Omar Cooper Jr. (OUT) and Jason Sanders at FLEX and K "
              "despite the Jets' bye, forfeiting those two slots outright, "
              "while CJ started Tyler Shough (OUT) at QB for zero. It still "
              "carries the board's largest Sunday-night total — 41.0 "
              "points, 22.9% of the matchup — between CJ's DK Metcalf, "
              "Steelers D/ST and Ka'imi Fairbairn and Leif's Texans D/ST "
              "and David Montgomery, all in the Houston-at-Pittsburgh "
              "window.",
        h2h="Leif leads CJ 5-4 — a mutual rivalry game. Leif won the Week 7 "
            "meeting 92.90-90.92.",
    ),
    dict(
        slot="SUNDAY NOON GAME",
        away="Finding Nico", home="PA Dive Your Way",
        rosters=[
            ("FINDING NICO (Mitchell)", [
                "Jahmyr Gibbs — at ATL (Sun noon), 28.4 proj",
                "Dak Prescott — at SEA (MNF), 17.3 proj",
                "Matthew Golden — at NO (Sun noon), 16.7 proj",
            ]),
            ("PA DIVE YOUR WAY (Kaleb)", [
                "Ashton Jeanty — bye (RB), 0.0 proj",
                "Breece Hall — bye (RB), 0.0 proj",
                "Jared Goff — at ATL (Sun noon), 18.7 proj",
            ]),
        ],
        trend="Kaleb projects a league-low 73.4 — he started both Ashton "
              "Jeanty and Breece Hall through their bye weeks, forfeiting "
              "both running back spots outright, and the optimal lineup "
              "only climbs to 81.8 because nothing behind them is better "
              "either. Mitchell projects 129.4 and is an 81% favorite, the "
              "biggest mismatch on the board, powered by Jahmyr Gibbs's "
              "28.4 — the highest single-starter projection of the week.",
        h2h="Kaleb leads Mitchell 5-3 — Kaleb won the Week 7 meeting "
            "131.52-79.38.",
    ),
    dict(
        slot="MONDAY NIGHT GAME",
        away="Runnin' Rezac", home="A Slap in the Face",
        rosters=[
            ("RUNNIN' REZAC (Logan)", [
                "Zach Charbonnet — vs. DAL (MNF), 15.8 proj",
                "Justin Jefferson — vs. CAR (Sun 3:25), 18.4 proj",
                "Joe Burrow — at CLE (Sun noon, Questionable), 20.5 proj",
            ]),
            ("A SLAP IN THE FACE (Isaac)", [
                "Javonte Williams — at SEA (MNF), 14.7 proj",
                "Ja'Marr Chase — at CLE (Sun noon), 21.2 proj",
                "C.J. Stroud — at PIT (SNF), 16.1 proj",
            ]),
        ],
        trend="Logan's Zach Charbonnet and Isaac's Javonte Williams start "
              "on opposite sides of the same Monday nighter — Seattle at "
              "Dallas — 30.5 combined points (13.2% of the matchup) between "
              "them. Logan is a 54% favorite off 119.2 projected to Isaac's "
              "111.4 at 46%.",
        h2h="Isaac leads Logan 7-1 — Isaac won the Week 7 meeting "
            "126.52-118.88.",
    ),
]

NOTES = [
    ("What surprised me?", "[ note ]"),
    ("Who deserves praise?", "[ note ]"),
    ("Who deserves heat?", "[ note ]"),
    ("Best joke / callback", "[ note ]"),
    ("Episode theme", "[ one sentence ]"),
]

# ----------------------------------------------------------------- composition


def compose():
    V = [["" for _ in range(COLS)] for _ in range(ROWS)]

    def put(row, col, val):
        V[row - 1][ord(col) - 65] = val

    # header
    put(1, "B", "PLAYERS FF PODCAST — 2026")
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

    # hot seat, rows 15-17
    put(14, "B", "HOT SEAT")
    put(15, "D", "Why")
    for i, (team, why) in enumerate(HOT_SEAT):
        put(15 + i, "A", i + 1)
        put(15 + i, "B", team)
        put(15 + i, "E", why)

    # weekly awards, rows 19-24
    put(19, "B", "WEEKLY AWARDS")
    put(20, "B", "Award")
    put(20, "C", "Player / Moment")
    put(20, "E", "Team Owner")
    for i, (label, body, who) in enumerate(AWARDS):
        put(21 + i, "B", label)
        put(21 + i, "C", body)
        put(21 + i, "E", who)

    # team of the week, rows 27-39 — skipped again for Week 13; just the
    # header and the skip note, no roster headers or rows.
    put(27, "B", "TEAM OF THE WEEK")
    put(28, "B", TOTW_SKIPPED)
    for i, (label, val) in enumerate(TOTW_META):
        put(29 + i, "B", label)
        put(29 + i, "C", val)
    for i, (slot, name, rd, rank) in enumerate(TOTW_ROSTER):
        put(29 + i, "D", slot)
        put(29 + i, "E", name)
        put(29 + i, "F", rd)
        put(29 + i, "G", rank)
    for i, line in enumerate(IMPACT):
        put(35 + i, "B", i + 1)
        put(35 + i, "C", line)

    # matchup blocks: rows 4/17/30, column pairs (I,K) and (N,P)
    anchors = [(r, L, R) for r in (4, 17, 30) for L, R in (("I", "K"), ("N", "P"))]
    if len(MATCHUPS) != len(anchors):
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
    main(sys.argv[1] if len(sys.argv) > 1 else "wk13.json")
