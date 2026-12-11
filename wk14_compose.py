#!/usr/bin/env python3
"""Compose the Week 14 2026 sheet payload without touching Google Sheets.

Every number here is read off the players-league data files and verified
against them; see `verify_wk14.py`, which re-derives each superlative from
the source data and fails loudly on a mismatch. Recording date, guest, intro
song, and the Team of the Week / Beat the Board Lock skip decisions all came
directly from Peter (2026-12-09) — nothing the league data could supply on
its own.

    python3 wk14_compose.py wk14.json
"""
import json, sys

COLS, ROWS = 21, 48          # A..U, matching the workbook's A1:U48 export

# --------------------------------------------------------------- week content

WEEK = 14
RECORDING = "Tonight (Dec 9, 2026)"
GUEST = "No guest — Peter's in Dickinson, ND for work"
# Thomas Rhett's "Die a Happy Man" — Peter's pick, ties directly into the
# Week 13 Hot Seat/dress-punishment storyline (the song literally talks
# about dresses).
SONG = "Die a Happy Man — Thomas Rhett"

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
# Peter said he doesn't need the Lock covered this week — he's spending that
# time on which matchups matter most for playoffs/seeding instead (folded
# into the matchup trend lines below). No Beat the Board picks exist for
# Week 14 either (Firestore `boardpicks` has zero Week 14 docs as of this
# build), so there's nothing concrete to lock in anyway.
LOCK = "[ skipped this week, per Peter — no Beat the Board picks in yet "
LOCK += "and he's covering playoff/seeding stakes in the matchups instead ]"

# Hot seat, rows 15-17: team in column B, evidence in column E. Ordered by
# the current power board (through Week 13) — Isaac #10, Noah #11, Peter
# #12, the bottom three.
HOT_SEAT = [
    ("A Slap in the Face — Isaac",
     "5-8 and power #10, on an L4 skid after last week's 34.32-point loss "
     "to Logan. All-play 48.3% (8th of 12). He did fix the one thing he "
     "could: Javonte Williams is on the bench now instead of starting at "
     "RB through Dallas's bye, Justice Hill's 10.3 takes the slot, and the "
     "10-point hole he was carrying is gone — 110.4 as-set against a 110.5 "
     "optimal. It still isn't enough. He draws Adam, the league's #1 power "
     "team and a 61% favorite — the longest odds of anyone on this list."),
    ("Think I Heard A Bell — Noah",
     "3-10, power #11, on an L4 skid of his own. Dead last in the league "
     "in all-play at 45-98 (31.5%) and second-worst in recent form (24.2%). "
     "Two Questionable tags — Jayden Daniels and Kyren Williams — both "
     "busted last week for a combined 34.7 points under projection, the "
     "difference between his 71.60 and a result that wouldn't have been "
     "the week's lowest score. Kyren is benched this week and Daniels is "
     "healthy, but Mitchell rebuilt his own lineup and Noah is down to a "
     "44% underdog with 4.5 points still sitting on his bench."),
    ("The Basement Of KK — Peter",
     "6-7, power #12 — dead last — despite snapping back to a W1 after "
     "beating Noah by just 6.00 last week. Worst recent form in the league "
     "at 3.0% and dead last in PF/G at 103.1. The one bright spot is still "
     "his lineup: 108.1 as-set against a 108.0 optimal, nothing left on "
     "the bench. But John has since filled both of the empty slots he was "
     "carrying — Trey McBride's bye is benched, Tee Higgins and Cade Otton "
     "are in — which flipped Peter from a 58% favorite to a 45% underdog. "
     "That is still the best win probability of anyone on the Hot Seat, "
     "which tells you how this week looks for all three."),
]

# Weekly awards, rows 21-24: label in B, body in C, owner in E. All four
# describe Week 13, which is the week this episode looks back on.
AWARDS = [
    ("Shit Cup Performance",
     "71.60 — the lowest score of Week 13, 43.1 points under his own "
     "114.70 projection. Both of his Questionable tags cratered: Jayden "
     "Daniels 0.40 on a 21.6 projection and Kyren Williams 2.50 on 16.0. "
     "Lost to Peter by just 6.00 — the week's closest margin.",
     "Noah Thesing"),
    ("Statement Win",
     "149.64 over Isaac's 115.32 (margin 34.32) — the highest score of "
     "Week 13 and the biggest beat-on-projection of anyone (+31.54 on a "
     "118.10 projection). Justin Jefferson's 40.90 on an 18.30 projection "
     "(+22.6) was the week's single biggest overperformance, and it was "
     "on this roster.",
     "Logan Rezac"),
    ("Biggest Disappointment",
     "Carried the highest projection of anyone who lost this week (128.00) "
     "and scored 101.92, losing to Kaleb — who had the week's LOWEST "
     "projection at 80.40 — by 19.00. Dak Prescott's 7.82 on a 17.30 "
     "projection and Jahmyr Gibbs's 23.50 on 28.40 both came up short of "
     "the number.",
     "Mitchell Max"),
    ("Shining Star",
     "Justin Jefferson 40.90 on an 18.30 projection (+22.6) — the biggest "
     "single-starter overperformance of Week 13. Unlike most Shining Star "
     "picks, this one actually won: it anchored Logan's Statement Win "
     "score above.",
     "Logan Rezac"),
]

# Team of the Week, rows 27-39. Skipped this week per Peter — no roster
# headers or rows, just the header and the skip note.
TOTW_SKIPPED = "Skipped this week, per Peter."
TOTW_META = []
TOTW_ROSTER = []
IMPACT = []

# Peter's Beat the Board picks for Week 14, in slate order (matches MATCHUPS
# below). Zero submissions in the Firestore `boardpicks` collection for
# Week 14 as of this build — these stay placeholders, same as every week
# the board's been checked fresh.
PICK = [
    "[ Peter's pick, Amon that inhaler (Grant) vs. Runnin' Rezac (Logan) "
    "— not yet submitted ]",
    "[ Peter's pick, RIPukachu (John) vs. The Basement Of KK (Peter) "
    "— not yet submitted ]",
    "[ Peter's pick, PA Dive Your Way (Kaleb) vs. Joey Lunchbox (Leif) "
    "— not yet submitted ]",
    "[ Peter's pick, A Slap in the Face (Isaac) vs. Uncut Cokerr (Adam) "
    "— not yet submitted ]",
    "[ Peter's pick, Taylor Gang (CJ) vs. The Aura Farm (Christian) "
    "— not yet submitted ]",
    "[ Peter's pick, Think I Heard A Bell (Noah) vs. Finding Nico (Mitchell) "
    "— not yet submitted ]",
]

# Matchup blocks, in slate order. Broadcast-slot assignment (which game gets
# which NFL-night label) follows the same interest-ranking the players-league
# podcast prep pipeline already computed for this week (tools/podcast.py),
# not re-derived independently here.
MATCHUPS = [
    dict(
        slot="THURSDAY NIGHT GAME",
        away="Amon that inhaler", home="Runnin' Rezac",
        rosters=[
            ("AMON THAT INHALER (Grant)", [
                "Amon-Ra St. Brown — vs. TEN (Sun noon), 20.3 proj",
                "Omarion Hampton — at LV (Sun 3:05), 15.9 proj",
                "Patrick Mahomes — at CIN (Sun noon), 17.3 proj",
            ]),
            ("RUNNIN' REZAC (Logan)", [
                "Justin Jefferson — at NE (Thu 7:15), 19.8 proj",
                "Joe Burrow — vs. KC (Sun noon), 18.6 proj",
                "Zach Charbonnet — vs. NYG (Sun 3:25), 17.5 proj",
            ]),
        ],
        trend="This is as even as it gets, and it got tighter: Logan's "
              "126.6 to Grant's 126.5, a tenth of a point apart and a "
              "genuine 50/50. Both are 6-7 and the winner takes the last "
              "playoff spot outright. Logan's Justin Jefferson tips it off "
              "early — Vikings at Patriots, Thursday night, 19.8 projected "
              "— before Grant's Amon-Ra St. Brown (20.3) answers Sunday. "
              "The one asymmetry: Grant's lineup is maxed out, while Logan "
              "still has 2.1 points on his bench and Josh Jacobs now "
              "carrying a Questionable tag.",
        h2h="Grant leads Logan 5-4 all-time.",
    ),
    dict(
        slot="SUNDAY AFTERNOON GAME",
        away="RIPukachu", home="The Basement Of KK",
        rosters=[
            ("RIPUKACHU (John)", [
                "Caleb Williams — at MIA (Sun noon), 18.8 proj",
                "Blake Corum — at SF (Sun 3:25), 17.2 proj",
                "D'Andre Swift — at MIA (Sun noon, Questionable), 15.2 "
                "proj",
            ]),
            ("THE BASEMENT OF KK (Peter)", [
                "Bijan Robinson — at CLE (Sun noon), 18.0 proj",
                "Fernando Mendoza — vs. LAC (Sun 3:05), 18.0 proj",
                "Brock Bowers — vs. LAC (Sun 3:05, Questionable), 15.7 "
                "proj",
            ]),
        ],
        trend="John has plugged the two empty starting slots he was "
              "carrying: Trey McBride's Arizona bye is on the bench, Tee "
              "Higgins and Cade Otton fill the WR and TE spots, and he is "
              "set at 115.9 within a tenth of his own optimal. That flips "
              "the game. Peter's lineup is still perfectly set (108.1 "
              "as-set vs. a 108.0 ceiling, nothing left on the bench), but "
              "the league's #12 power team is now a 45% underdog to John's "
              "55% — and seed 8 only stays Peter's if he wins this.",
        h2h="John leads Peter 6-3 all-time.",
    ),
    dict(
        slot="SUNDAY NOON GAME",
        away="PA Dive Your Way", home="Joey Lunchbox",
        rosters=[
            ("PA DIVE YOUR WAY (Kaleb)", [
                "Jared Goff — vs. TEN (Sun noon), 20.7 proj",
                "Ashton Jeanty — vs. LAC (Sun 3:05), 16.5 proj",
                "Carnell Tate — at DET (Sun noon), 15.1 proj",
            ]),
            ("JOEY LUNCHBOX (Leif)", [
                "Josh Allen — at GB (SNF), 19.3 proj",
                "Christian McCaffrey — vs. LAR (Sun 3:25), 18.7 proj",
                "Derrick Henry — vs. TB (Sun noon), 16.6 proj",
            ]),
        ],
        trend="Kaleb is 9-4 on a four-game win streak and he is no longer "
              "doing it with a half-set lineup: Ashton Jeanty, Breece Hall "
              "and Cairo Santos are in, Tyrone Tracy Jr.'s IR spot is off "
              "the field, and his 118.2 sits three tenths under his own "
              "118.5 optimal. That turns a 60/40 for Leif into the closest "
              "game on the board after the coin flip — Kaleb by a hair at "
              "53% over Leif's 113.4. Both are already clinched, so this "
              "is purely seeding: Kaleb can still steal the #1 bye.",
        h2h="Kaleb leads Leif 4-3 all-time.",
    ),
    dict(
        slot="MONDAY NIGHT GAME",
        away="A Slap in the Face", home="Uncut Cokerr",
        rosters=[
            ("A SLAP IN THE FACE (Isaac)", [
                "Ja'Marr Chase — vs. KC (Sun noon), 20.4 proj",
                "C.J. Stroud — at WSH (Sun noon), 18.9 proj",
                "Malik Nabers — at SEA (Sun 3:25, Questionable), 13.8 "
                "proj",
            ]),
            ("UNCUT COKERR (Adam)", [
                "Kenneth Walker III — at CIN (Sun noon), 22.0 proj",
                "Bucky Irving — at BAL (Sun noon), 20.2 proj",
                "Jaxon Smith-Njigba — vs. NYG (Sun 3:25), 19.8 proj",
            ]),
        ],
        trend="This one closes out on Monday night — Isaac's got two "
              "pieces in the Steelers-at-Jaguars game (Jakobi Meyers and "
              "Chris Boswell). He also finally moved Javonte Williams to "
              "the bench, so Dallas's bye no longer eats a starting RB "
              "slot; Justice Hill's 10.3 takes it and the 10-point "
              "self-inflicted gap is closed — 110.4 set against a 110.5 "
              "optimal. It barely dents the mismatch. Adam is the league's "
              "#1 power team for a reason: 131.9 projected, the top number "
              "on the board, a 61% favorite and a 21.5-point edge, the "
              "widest of the week. Malik Nabers is Questionable for Isaac.",
        h2h="Isaac leads Adam 5-3 all-time.",
    ),
    dict(
        slot="SUNDAY NOON GAME",
        away="Taylor Gang", home="The Aura Farm",
        rosters=[
            ("TAYLOR GANG (CJ)", [
                "Chuba Hubbard — vs. NO (Sun noon), 22.5 proj",
                "Bryce Young — vs. NO (Sun noon), 17.7 proj",
                "Jonathan Taylor — at PHI (Sun noon), 17.1 proj",
            ]),
            ("THE AURA FARM (Christian)", [
                "DeVonta Smith — vs. IND (Sun noon, Questionable), 17.9 "
                "proj",
                "Jordan Love — vs. BUF (SNF), 15.7 proj",
                "George Kittle — vs. LAR (Sun 3:25), 13.4 proj",
            ]),
        ],
        trend="The board's biggest reversal. CJ is still 8-5 on a "
              "four-game streak, but Ollie Gordon II's RB slot now "
              "projects a flat 0.0 with Rashee Rice and DK Metcalf sitting "
              "on the bench, which leaves CJ set at 107.4 against a 117.7 "
              "optimal — a 10.3-point gap, the widest in the league this "
              "week — and turns him into a 46% underdog. Christian's 114.5 "
              "and 54% make him the favorite now. Both rosters still live "
              "almost entirely in the Sunday noon window, and Christian "
              "carries his own risk: DeVonta Smith (17.9) is Questionable.",
        h2h="Christian leads CJ 6-2 all-time.",
    ),
    dict(
        slot="SUNDAY NIGHT GAME",
        away="Think I Heard A Bell", home="Finding Nico",
        rosters=[
            ("THINK I HEARD A BELL (Noah)", [
                "James Cook III — at GB (SNF), 17.5 proj",
                "Rhamondre Stevenson — vs. MIN (Thu 7:15), 16.5 proj",
                "Jayden Daniels — vs. HOU (Sun noon), 17.8 proj",
            ]),
            ("FINDING NICO (Mitchell)", [
                "Jahmyr Gibbs — vs. TEN (Sun noon, Questionable), 26.4 "
                "proj",
                "Matthew Golden — vs. BUF (SNF, Questionable), 16.6 proj",
                "Nico Collins — at WSH (Sun noon), 14.1 proj",
            ]),
        ],
        trend="Still the two worst records on the board (3-10 vs. 4-9), "
              "but it isn't a coinflip anymore. Mitchell swapped Dak "
              "Prescott's Dallas bye out for Sam Darnold and is now set "
              "exactly at his optimal, 117.8, which makes him a 56% "
              "favorite over Noah's 107.2. Jahmyr Gibbs is still "
              "Questionable and still the highest-projected starter in the "
              "league at 26.4 — Mitchell's whole edge and his whole risk "
              "in one name. Noah has 4.5 points left on his bench and the "
              "Dress locked in either way.",
        h2h="Mitchell leads Noah 7-2 all-time.",
    ),
]

NOTES = [
    ("What surprised me?", "[ note ]"),
    ("Who deserves praise?", "[ note ]"),
    ("Who deserves heat?", "[ note ]"),
    ("Best joke / callback", "[ note ]"),
    ("Episode theme", "Which matchups actually matter for playoffs and "
     "seeding — not just who's favored."),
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
    for i, (who, evidence) in enumerate(HOT_SEAT):
        put(15 + i, "B", who)
        put(15 + i, "E", evidence)

    # weekly awards, rows 20-24
    put(20, "B", "WEEKLY AWARDS")
    for i, (label, body, owner) in enumerate(AWARDS):
        put(21 + i, "B", label)
        put(21 + i, "C", body)
        put(21 + i, "E", owner)

    # team of the week, rows 27-39 — skipped, just the header and skip note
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
    main(sys.argv[1] if len(sys.argv) > 1 else "wk14.json")
