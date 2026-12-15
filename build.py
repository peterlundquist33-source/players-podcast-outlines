#!/usr/bin/env python3
"""Build podcast outline pages from a Google Sheet export (tools/wk*.json)."""
import json, html, re, sys, pathlib, collections

# Chronological, so the matchup cards run in the order the games resolve. The
# Thanksgiving and Black Friday slots only exist in a late-November week, where
# the NFL puts real games on Wednesday, Thursday and Friday; a heading missing
# from this list sorts to the end of the show instead of into its slot.
ORDER = ["THURSDAY NIGHT GAME", "THANKSGIVING GAME", "BLACK FRIDAY GAME",
         "SUNDAY NOON GAME", "SUNDAY AFTERNOON GAME",
         "SUNDAY NIGHT GAME", "MONDAY NIGHT GAME"]

# The sheet's agenda column *is* the show rundown, so it also decides the order
# the body sections run in: recap and awards look back at the week that just
# finished, trades and the hot seat cover what happened between weeks, and the
# matchup previews — the part that looks forward — come near the end, where the
# host actually reaches them. Each key lists the substrings an agenda row may
# use for it; first match wins, so keep the more specific patterns earlier.
RUNDOWN = [
    ("thankful", ("thankful", "thanksgiving")),
    ("recap",    ("last week", "predictions vs")),
    # Playoff weeks open with a look back at the whole regular season instead
    # of one week. Deliberately narrow keywords: the Week 15 tab also has a
    # "Regular-Season Receipts" block, which is the awards section, not this.
    ("season",   ("reckoning", "season recap", "regular-season recap")),
    ("awards",   ("award",)),
    ("trades",   ("trade",)),
    ("hotseat",  ("hot seat",)),
    ("totw",     ("team of the week",)),
    ("matchups", ("matchup",)),
    ("boardpicks", ("beat the board",)),
    ("drinks",   ("drink",)),
]
# Fallback for a segment with no agenda row of its own (and for a week with no
# agenda at all): the house rundown, in the same order.
SECTION_ORDER = [key for key, _ in RUNDOWN]


def section_for(name):
    """Section key an agenda row introduces, or None if it opens no section."""
    low = name.lower()
    for key, keys in RUNDOWN:
        if any(k in low for k in keys):
            return key
    return None


def running_order(agenda):
    """Section keys in the order the agenda runs them, then anything left."""
    seen = []
    for name, _ in agenda:
        key = section_for(name)
        if key and key not in seen:
            seen.append(key)
    return seen + [key for key in SECTION_ORDER if key not in seen]

# Team name -> owner. Keeps picks working even when a team gets renamed.
OWNERS = {
    "Uncut Cokerr": "Adam", "Joey Lunchbox": "Leif", "The Aura Farm": "Christian",
    "The Basement Of KK": "Peter", "Runnin' Rezac": "Logan", "Pukachu": "John",
    "RIPukachu": "John",
    "Amon that inhaler": "Grant", "PA Dive Your Way": "Kaleb",
    "Finding Nico": "Mitchell", "A Slap in the Face": "Isaac",
    "Maye Be Cook'd": "Noah", "Maye, Quit Football": "Noah",
    "Maye Have Downs": "Noah", "I Didn't Hear No Bell": "Noah",
    "Think I Heard A Bell": "Noah",
    "Taylor Gang": "CJ",
}
# Names the sheet still has under an old label.
RENAMES = {"Achane Smokin CiGarretts": "Maye, Quit Football",
           "Maye Be Cook'd": "Maye, Quit Football",
           "Burrowed Treasure": "Taylor Gang"}

# Peter's weekly picks, by owner.
PICKS = {
    3: ["Logan", "CJ", "Grant", "Kaleb", "Christian", "Leif"],
}

# Last week's results, by the week the outline is for. The sheet has no cells for
# this, and it has to survive a sheet rebuild, so it lives here like TEAM_OF_WEEK.
#   lead     — one line the host opens on
#   results  — (matchup, final, preview pick, verdict) rows, as played
#   notes    — standings/trend bullets
RECAP = {
    5: {
        "title": "Last Week — Week 4",
        "lead": "The preview went 4–2 on picks. Both misses were blowouts the other way: "
                "Kaleb over Grant, and Peter over Leif by 80.2.",
        "results": [
            ("CJ 114.6 — Noah 110.5",        "CJ by 4.1",        "CJ by 19",        "hit"),
            ("Grant 104.4 — Kaleb 109.6",    "Kaleb by 5.2",     "Grant by 9",      "miss"),
            ("Isaac 110.3 — John 135.7",     "John by 25.4",     "John by 11",      "hit"),
            ("Mitchell 102.5 — Adam 146.8",  "Adam by 44.3",     "Adam by 21",      "hit"),
            ("Leif 82.8 — Peter 163.0",      "Peter by 80.2",    "Leif by 16",      "miss"),
            ("Christian 157.5 — Logan 112.9", "Christian by 44.6", "Christian by 21", "hit"),
        ],
        "notes": [
            "Two unbeatens left: Adam 4–0 (610.7 PF, most in the league) and Peter 4–0 "
            "(350.7 PA, fewest in the league). They play each other Sunday night.",
            "Peter's 162.98 was the top score of the week; Leif's 82.82 was the lowest, and "
            "all nine of Leif's starters finished under their projection.",
            "Christian is 2nd on the power board at 1–3 — 538.6 PF is 2nd-most in the league "
            "and his luck sits at −1.6. The schedule, not the roster.",
            "Logan is 0–4 having been hit for 603.6 points against, the most any team has "
            "allowed. Luck −1.7.",
            "Noah is 0–4 at 89.9 ppg and an all-play record of 7–37. That one is the roster.",
        ],
    },
}

# Whole-season look-back, by the week the outline is for. Only a playoff week
# has one, and like RECAP the sheet has no cells for it, so it lives here.
# Every number is re-derived from players-league/tools/data by verify_wk15.py.
#   marks   — (label, body, tag) headline superlatives
#   trades  — the season's trade ledger plus the editorial read on it
#   race    — standings/seeding bullets
#   method  — how the derived numbers were computed, stated on the page
SEASON = {
    15: {
        "title": "Regular-Season Reckoning",
        "lead": "Fourteen weeks, 84 games, 168 team-weeks, an average margin of "
                "26.4 points and not one tie all year. Here is the whole regular "
                "season in receipts — the beatings, the photo finishes, the "
                "eleven trades, and the 0.84 points that handed out the last "
                "ticket into this bracket.",
        "marks": [
            ("Biggest Blowout of the Season",
             "Week 4: Peter put up 162.98 on Leif's 82.82 — an 80.16-point "
             "margin, the widest of 84 games. It was also the best week Peter "
             "had all year, which is its own punchline: he finished 6-8 with "
             "1,431.0 points for, the fewest in the league.",
             "Peter over Leif · Wk 4 · +80.16"),
            ("Runner-Up Beating",
             "Week 2: Leif 163.52, Logan 86.36, a 77.16-point margin. Twelve of "
             "the season's 84 games were decided by more than 50 points, so the "
             "blowout was not exactly a rare animal.",
             "Leif over Logan · Wk 2 · +77.16"),
            ("Closest Game of the Season",
             "Week 13: CJ 91.76, Leif 91.48. Twenty-eight hundredths of a "
             "point. Nothing finished level all season — nine games landed "
             "inside two points and none of them tied.",
             "CJ over Leif · Wk 13 · +0.28"),
            ("The 0.84 That Built This Bracket",
             "Week 14: Grant 123.62, Logan 122.78. Third-closest game of the "
             "year and the only one that handed out a playoff spot — both teams "
             "walked in 6-7, the winner took the 7 seed and a trip to Kaleb, "
             "the loser went home 6-8 holding the fourth-most points in the "
             "league.",
             "Grant over Logan · Wk 14 · +0.84"),
            ("Highest Score of the Season",
             "John's 172.72 in Week 5, on a 138.3 projection. He led the league "
             "with three weekly-high scores, and that 172.72 is the best single "
             "week of his career.",
             "John · Wk 5 · 172.72"),
            ("Lowest Score — in the Worst Game of the Year",
             "Kaleb's 62.74 in Week 8 is the floor of the season, and it "
             "happened in the same game as Leif's 64.66: 127.40 combined, the "
             "lowest-scoring game of 2026 by 21.8 points. Leif's 64.66 is also "
             "the fewest points anyone scored in a win.",
             "Kaleb 62.74 · Leif 64.66 · Wk 8"),
            ("Biggest Week-to-Week Swing",
             "Leif, 82.82 in Week 4 to 164.30 in Week 5 — an 81.48-point jump, "
             "the largest move in either direction. The steepest fall was "
             "John's: 159.46 in Week 1 down to 81.72 in Week 2, −77.74.",
             "Leif · Wk 4 → Wk 5 · +81.48"),
            ("The Variance Trophy",
             "Leif played in the widest game of the season (lost by 80.16), the "
             "second-widest (won by 77.16) and the tightest (lost by 0.28). "
             "Highest week-to-week standard deviation in the league at 27.62, "
             "widest range at 99.64 points between his 164.30 and his 64.66. "
             "He is 8-6 and the 5 seed, and nobody — Leif included — knows "
             "which team shows up Saturday.",
             "Leif Engen · Joey Lunchbox"),
            ("Most Points in a Loss",
             "Christian's 152.88 in Week 14 lost to CJ's 162.38 — 315.26 "
             "combined, the highest-scoring game of the season, and the last "
             "thing either of them did before being drawn against each other "
             "again this round.",
             "Christian · Wk 14 · 152.88"),
            ("Best and Worst Against the Number",
             "CJ's 166.40 on a 109.70 projection in Week 12 beat the number by "
             "56.70, the biggest overshoot of the year. The worst miss was "
             "Peter's Week 6: 69.78 on a 118.90 projection, −49.12.",
             "CJ +56.70 · Peter −49.12"),
        ],
        "trades": {
            "title": "Eleven Trades, One Robbery",
            "lead": "The 2026 ledger holds eleven trades — every one dated "
                    "between September 24 and December 2, 2026, so that is the "
                    "entire season and nothing borrowed from an earlier one. "
                    "Logan and Noah were in four apiece. Kaleb and Christian "
                    "never made one, and they are seeds 2 and 6.",
            # (effective week, owners, who got what, production since)
            "rows": [
                ("3", "Mitchell ↔ Peter",
                 "Mitchell: Dak Prescott, Jordan Mason · Peter: Josh Jacobs, Chris Brooks",
                 "Mitchell 288.6 — Peter 43.8"),
                ("4", "Noah ↔ Leif",
                 "Noah: Patrick Mahomes · Leif: Mike Evans",
                 "Leif 92.3 — Noah 27.5"),
                ("5", "Isaac ↔ Logan",
                 "Isaac: Saquon Barkley, J.K. Dobbins · Logan: Jaylen Warren, DK Metcalf",
                 "Isaac 132.3 — Logan 98.6"),
                ("5", "CJ ↔ Grant",
                 "CJ: Juwan Johnson · Grant: Quinshon Judkins",
                 "Grant 68.5 — CJ 24.8"),
                ("5", "CJ ↔ Logan",
                 "CJ: Emanuel Wilson, Jalen Hurts, DK Metcalf · Logan: Joe Burrow, Zach Charbonnet",
                 "Logan 297.9 — CJ 135.7"),
                ("7", "Grant ↔ Noah",
                 "Grant: Patrick Mahomes · Noah: Jaylen Waddle",
                 "Grant 142.6 — Noah 66.6"),
                ("10", "Peter ↔ John",
                 "Peter: Brock Bowers · John: Tee Higgins",
                 "John 31.5 — Peter 12.3"),
                ("11", "Noah ↔ Adam",
                 "Noah: Antonio Williams, Sam LaPorta, Jayden Daniels · "
                 "Adam: Colston Loveland, Mike Washington Jr.",
                 "Noah 102.3 — Adam 23.3"),
                ("12", "Peter ↔ Logan",
                 "Peter: Jaylen Warren · Logan: Josh Jacobs",
                 "Logan 28.8 — Peter 26.7"),
                ("13", "Grant ↔ Logan",
                 "Grant: Jeremiyah Love · Logan: Quinshon Judkins",
                 "Logan 10.4 — Grant 0.0"),
                ("13", "Noah ↔ John",
                 "Noah: Kyren Williams · John: Garrett Wilson",
                 "John 9.6 — Noah 6.0"),
            ],
            # Same shape as TRADES' deal cards: (label, owners, gets, grades, take)
            "deals": [
                ("The One Everybody Mocked", "Mitchell ↔ Peter · Week 3",
                 [("Mitchell", "Dak Prescott, Jordan Mason"),
                  ("Peter", "Josh Jacobs, Chris Brooks")],
                 [("Mitchell", "A+"), ("Peter", "F")],
                 "The league's trade ledger graded this one EVEN — 1.3 points of "
                 "value apart, the tightest valuation of the year. Then it "
                 "became the most lopsided outcome of the season by a distance: "
                 "Dak Prescott scored 227.0 for Mitchell, every point of it out "
                 "of the starting lineup, Jordan Mason added 61.6, and "
                 "Mitchell's side came out at 288.6. Peter got 43.8 out of Josh Jacobs before "
                 "trading him away again, and Chris Brooks never showed up in a "
                 "single weekly roster snapshot after the deal. Mitchell by "
                 "244.8 points of production. Both of them missed the playoffs "
                 "anyway, which is the most Players League ending available."),
                ("The Robbery We Graded Backwards", "CJ ↔ Logan · Week 5",
                 [("CJ", "Emanuel Wilson, Jalen Hurts, DK Metcalf"),
                  ("Logan", "Joe Burrow, Zach Charbonnet")],
                 [("Logan", "A"), ("CJ", "D")],
                 "Read the Week 5 outline back: this show handed CJ an A and "
                 "Logan a D on this trade, and called CJ the winner of the "
                 "whole day. The ledger had it the other way — ROBBERY, 55.7 "
                 "points of value to Logan — and the ledger was right. Joe "
                 "Burrow produced 219.6 for Logan with every point in the "
                 "starting lineup, Zach Charbonnet added 78.3, and Logan's side "
                 "finished at 297.9 against CJ's 135.7. Jalen Hurts lasted two "
                 "weeks on CJ's roster before disappearing from the snapshots "
                 "entirely. Logan by 162.2. We were wrong on air; the tape says "
                 "so."),
                ("The Four-Hour DK Metcalf", "Isaac ↔ Logan · Week 5",
                 [("Isaac", "Saquon Barkley, J.K. Dobbins"),
                  ("Logan", "Jaylen Warren, DK Metcalf")],
                 [("Isaac", "B+"), ("Logan", "C−")],
                 "Graded a CLEAR WIN for Logan on value, 21.1 points apart, and "
                 "this show gave Isaac an A− and Logan a C. Isaac won it: "
                 "Barkley's 79.8 and Dobbins' 52.5 add to 132.3, while Logan "
                 "flipped DK Metcalf to CJ the same afternoon — so of the two "
                 "players Logan acquired here, Metcalf produced exactly 0.0 for "
                 "him and the entire return is Jaylen Warren's 98.6 over seven "
                 "weeks. Isaac by 33.7, and the headline piece of a CLEAR WIN "
                 "never scored a point for the man who won it."),
            ],
        },
        "race": [
            "Final seeds: 1 Adam (10-4), 2 Kaleb (10-4), 3 CJ (9-5), 4 John "
            "(8-6), 5 Leif (8-6), 6 Christian (7-7), 7 Grant (7-7). Seven get "
            "in, the 1 seed gets the bye, and ties break on record then points "
            "for — which is the only reason Adam's 10-4 sits above Kaleb's "
            "identical 10-4: 1,890.5 points for against 1,531.3.",
            "Christian is the #1 team on the power board and the 6 seed. "
            "League-best all-play record at 106-48 (68.8%), second-most points "
            "at 1,823.3, and the highest floor in the league at 103.14 — only "
            "Isaac bounced around less week to week, 15.97 to Christian's 17.27 "
            "standard deviation. And a 7-7 record, because his luck rating of "
            "−2.6 is dead last of twelve. He has to go through CJ to prove a "
            "point he has been making since September.",
            "Kaleb is the 2 seed at 10-4 on 1,531.3 points for — tenth of "
            "twelve, and the fewest of any team in the field. All-play 69-85 "
            "(44.8%), luck +3.7 (best in the league), three of the season's "
            "fourteen weekly-low scores and none of the highs. Then he dropped "
            "157.54 on Leif in Week 14, the best single week of his career — "
            "and it still did not get him the bye, because Adam won too and "
            "finished 359.2 points for ahead of him.",
            "Logan is the best team that missed. Fourth-most points at 1,683.3, "
            "all-play 86-68 (55.8%, fourth), a luck rating of −1.8 and a 6-8 "
            "finish that came up 0.84 points short on the final Sunday. He also "
            "made four of the season's eleven trades and won three of them on "
            "production.",
            "Peter started 4-0 and finished 6-8 — that is 2-8 across the last "
            "ten weeks, with the fewest points in the league (1,431.0) and four "
            "of the season's weekly-low scores. He owns the biggest blowout win "
            "of the year and did not make the bracket.",
            "Noah wears the Dress: 3-11, an all-play record of 46-108 (29.9%) "
            "tied with Peter for last in the league, four weekly-low scores "
            "including the 71.60 in Week 13, and an L5 to close the season.",
        ],
        "method": "Every number here is re-derived from the weekly result files "
                  "in players-league/tools/data (2026-week-01 through "
                  "2026-week-14) by verify_wk15.py. Trade production counts only "
                  "the points a player scored while on the acquiring owner's "
                  "roster, from the week the deal took effect onward; a deal's "
                  "effective week is the first league week whose recap had not "
                  "been generated yet when the trade posted. Standard deviation "
                  "is the population figure over all 14 weekly scores.",
    },
}

# Trade segment, by week. The roster effects are derived in apply_trades.py;
# only the editorial read lives here, like RECAP, so a sheet rebuild keeps it.
#   deals    — (label, owners, [(owner, gets)], [(owner, grade)], take)
#   day      — full-day grades, (owner, grade, line)
#   spotlight/caveats — host talking points
TRADES = {
    5: {
        "title": "Trade Deadline Frenzy",
        "lead": "Three deals on Thursday, eleven players moved, and four rosters "
                "that do not look like they did on Wednesday. CJ made two of the "
                "three and won the day.",
        "deals": [
            ("Trade 1", "Isaac ↔ Logan",
             [("Isaac", "Saquon Barkley, J.K. Dobbins"),
              ("Logan", "DK Metcalf, Jaylen Warren")],
             [("Isaac", "A−"), ("Logan", "C")],
             "Isaac buys the best asset in any of the three deals. Barkley is "
             "projected 0.0 and listed questionable right now, so this is a bet "
             "on the back half of the season, not on Sunday — Isaac's card "
             "actually drops to 117.4 because he gave up Warren's 14.5 and "
             "refilled the flex with Terry McLaurin at 13.2."),
            ("Trade 2", "CJ ↔ Grant",
             [("CJ", "Juwan Johnson"),
              ("Grant", "Quinshon Judkins")],
             [("CJ", "C+"), ("Grant", "B−")],
             "The quiet one. Grant turns a tight end he was starting into "
             "Quinshon Judkins, a genuine starting back — but it blows a hole in "
             "his lineup: Dallas Goedert is doubtful at 0.0, so Grant has no "
             "startable tight end and his projection falls to 106.2 with only "
             "eight starters on the card."),
            ("Trade 3", "CJ ↔ Logan",
             [("CJ", "Emanuel Wilson, DK Metcalf, Jalen Hurts"),
              ("Logan", "Zach Charbonnet, Joe Burrow")],
             [("CJ", "A"), ("Logan", "D")],
             "Three-for-two in CJ's favour and the deal of the day. CJ lands "
             "Hurts and DK; Logan's side is a quarterback swap plus Charbonnet, "
             "who is OUT at 0.0. Logan is 0–4 and just traded the DK he had "
             "owned since lunchtime."),
        ],
        "day": [
            ("CJ", "A+", "Best day in the league. Two deals, and he finished with "
                         "DK Metcalf, Jalen Hurts, Emanuel Wilson and Juwan "
                         "Johnson for Judkins, Charbonnet and Burrow. Worth saying "
                         "out loud: it costs him this week. His Week 5 card drops "
                         "114.7 to 107.0, because the new pieces are on the bench "
                         "and Tyler Shough at 16.5 is still his best startable "
                         "quarterback. The grade is for the asset haul, not Sunday."),
            ("Isaac", "A−", "Best single asset. Saquon Barkley is the most "
                            "valuable player who changed hands all day."),
            ("Grant", "B−", "Judkins is a real upgrade. The tight end slot is now "
                            "a hole he has to solve."),
            ("Logan", "D−", "Moved four players, got worse at the position he was "
                            "already losing with, and sold the one asset that "
                            "appreciated inside four hours."),
        ],
        "spotlight": [
            "Logan owned DK Metcalf for under four hours. He acquired him from "
            "Isaac in Trade 1 and shipped him to CJ in Trade 3 the same "
            "afternoon — the whole arc inside one Thursday.",
            "Both DK valuations cannot be right. In Trade 1 he is a headline "
            "piece coming back for Barkley and Dobbins; in Trade 3 he is a "
            "throw-in on CJ's side of a three-for-two. One of those two prices "
            "is wrong, and Logan set both of them.",
        ],
        "caveats": [
            "Saquon Barkley's status is unresolved — questionable, projected 0.0. "
            "Isaac's A− assumes he plays and holds value; if he is out long-term "
            "that grade comes down.",
            "Grant's B− improves if Dallas Goedert returns soon. Right now "
            "Goedert is doubtful at 0.0 and Grant has no other startable tight "
            "end, which is the entire reason his card reads eight starters.",
            "CJ's three-for-two leaves him carrying 18 players. A corresponding "
            "drop or IR move is still owed; Alec Pierce has been moved to the "
            "IR slot Charbonnet vacated.",
        ],
    },
}

# Beach-drink segment, by week. Every owner exactly once, ordered by power rank.
# The sheet has no cells for this, so it lives here to survive a sheet rebuild.
#   items — (power rank, owner, team, drink, note)
BEACH_DRINKS = {
    5: {
        "title": "Beach Drink Draft",
        "lead": "Twelve teams, twelve drinks on a Saint Lucia beach, best to worst "
                "in power-board order. Earn your pour.",
        "items": [
            (1, "Adam", "Uncut Cokerr",
             "Piña colada",
             "4–0, 152.7 ppg, 610.7 PF, all-play 40–4 — the best drink on the beach "
             "goes to the best team in the league."),
            (2, "Christian", "The Aura Farm",
             "Frozen strawberry daiquiri",
             "134.7 ppg and 538.6 PF, both 2nd, all-play 29–15, and still 1–3 with "
             "luck −1.6 — excellent, just not the one everyone orders."),
            (3, "John", "Pukachu",
             "Ice-cold Piton",
             "2–2, 124.6 ppg, all-play 26–18, power #3 — cold, local, and reliable "
             "every single week."),
            (4, "Peter", "The Basement Of KK",
             "Rum punch",
             "4–0 on 125.3 ppg while allowing 350.7 points, fewest in the league, "
             "with luck +1.5 — goes down easier than it should."),
            (5, "CJ", "Taylor Gang",
             "Dark and stormy",
             "3–1, 116.3 ppg, all-play 24–20, power #5 — and he won Thursday "
             "outright, adding Hurts, DK and Juwan Johnson. Best drink outside "
             "the top four and climbing."),
            (6, "Kaleb", "PA Dive Your Way",
             "Rum and Coke from the happy hour menu",
             "3–1 and riding W2 on an all-play of 21–23 — great value, cheap "
             "ingredients."),
            (7, "Leif", "Joey Lunchbox",
             "Fresh coconut water",
             "123.5 ppg and 494.0 PF most weeks, then an 82.8 in Week 4, the week's "
             "low, and L2 — healthy, not satisfying."),
            (8, "Mitchell", "Finding Nico",
             "Iced tea from the buffet dispenser",
             "112.3 ppg is middle of the pack, but 502.1 points allowed and a "
             "44.3-point loss to Adam leave him 1–3 — watery and free."),
            (9, "Isaac", "A Slap in the Face",
             "Flat Sprite",
             "2–2 on 102.7 ppg with an all-play of 13–31, and he bought Barkley at "
             "0.0 projected — no fizz now, might come back carbonated."),
            (10, "Grant", "Amon that inhaler",
             "Warm beer",
             "2–2 on 105.1 ppg, power #10, propped up by 389.0 points against, "
             "2nd-fewest — and he traded away the only tight end he could start."),
            (11, "Logan", "Runnin' Rezac",
             "Hot black coffee",
             "0–4 with 603.6 points against, the most any team has allowed, luck "
             "−1.7 — then traded four players and still has three empty slots."),
            (12, "Noah", "Maye Have Downs",
             "Warm milk",
             "0–4, 89.9 ppg and 359.5 PF, both last, all-play 7–37, power #12 — "
             "the only thing on this list nobody would finish."),
        ],
    },
}

# Beat the Board vote tallies, by week — who every submitted owner picked to
# win each matchup, pulled from the live Firestore picks (players-league
# tools/board.py fetch_picks()), not from the sheet. These are a snapshot as
# of composition time; picks stay open until the Thursday lock, so re-pull
# before recording if it matters.
THANKFUL = {
    12: {
        "title": "What Every GM Should Be Thankful For",
        "lead": ("Before we carve up Week 12, let’s give every GM one thing "
                 "to be thankful for—because some of these records need more "
                 "grace than gravy."),
        "items": [
            ("Leif", "Christian McCaffrey",
             "A healthy CMC remains fantasy football’s closest thing to legal cheating."),
            ("Adam", "Jaxon Smith-Njigba and, strictly for fantasy purposes, Baker Mayfield’s injury",
             "JSN became the WR1, while Tampa Bay became run-first and turned Bucky Irving back into a fantasy stud. Morally complicated; statistically wonderful."),
            ("Kaleb", "the health of Breece Hall and Ashton Jeanty",
             "They’re his only healthy running backs, so every untouched knee ligament deserves a place at the Thanksgiving table."),
            ("John", "the league switching to FAAB",
             "Under the old waiver-order system, Jonah Coleman lands on somebody else’s roster. Instead, John bought himself a running back who immediately dropped 34.9 points."),
            ("CJ", "Chuba Hubbard",
             "Quietly producing like a top-tier running back while receiving almost none of the respect."),
            ("Christian", "CeeDee Lamb",
             "A true lineup anchor on a roster built to be far better than 5-6."),
            ("Logan", "the ability to trade players",
             "He turned Saquon Barkley, J.K. Dobbins and Jalen Hurts into Joe Burrow, Jaylen Warren and Zach Charbonnet. His roster is basically a Ship of Theseus."),
            ("Grant", "Amon-Ra St. Brown",
             "Elite production, elite consistency and Thanksgiving football."),
            ("Isaac", "Ja’Marr Chase",
             "Week 12’s highest individual projection and a permanent matchup eraser."),
            ("Peter", "the first four weeks of the season",
             "Bijan Robinson, Lamar Jackson and Tee Higgins carried him to a 4-0 start, building the cushion his roster has spent the last seven weeks trying to erase."),
            ("Mitchell", "Jahmyr Gibbs and Peter Lundquist",
             "Gibbs is the RB1, and Peter traded him Dak Prescott—now the QB2—in a deal everyone mocked Mitchell for initially. The apology line is open."),
            ("Noah", "James Cook and the Colts trading Josh Downs to Kansas City",
             "He already has a top-five running back, and now Downs gets Patrick Mahomes instead of the Indianapolis quarterback carousel. That’s two answered prayers."),
        ],
    },
}

BOARD_PICKS = {
    12: {
        "asof": "Nov 24, 2:17p CT — 9 of 12 submitted",
        # Columns, in slate order (same grouping as the matchup cards below).
        "matchups": [
            ("CJ v Mitchell", "cj-mitchell"),
            ("John v Logan", "john-logan"),
            ("Christian v Isaac", "christian-isaac"),
            ("Grant v Leif", "grant-leif"),
            ("Kaleb v Peter", "kaleb-peter"),
            ("Adam v Noah", "adam-noah"),
        ],
        # Rows, same owner grouping as the columns above.
        "owners": ["CJ", "Mitchell", "John", "Logan", "Christian", "Isaac",
                   "Grant", "Leif", "Kaleb", "Peter", "Adam", "Noah"],
        # (pick, confidence 1-6) per owner per matchup.
        "picks": {
            "Adam":     {"cj-mitchell": ("Mitchell", 4), "john-logan": ("Logan", 2),
                         "christian-isaac": ("Isaac", 3), "grant-leif": ("Grant", 1),
                         "kaleb-peter": ("Peter", 5), "adam-noah": ("Adam", 6)},
            "CJ":       {"cj-mitchell": ("CJ", 4), "john-logan": ("Logan", 2),
                         "christian-isaac": ("Christian", 3), "grant-leif": ("Grant", 1),
                         "kaleb-peter": ("Peter", 5), "adam-noah": ("Adam", 6)},
            "Grant":    {"cj-mitchell": ("Mitchell", 2), "john-logan": ("John", 1),
                         "christian-isaac": ("Isaac", 4), "grant-leif": ("Leif", 3),
                         "kaleb-peter": ("Kaleb", 5), "adam-noah": ("Adam", 6)},
            "John":     {"cj-mitchell": ("Mitchell", 5), "john-logan": ("John", 1),
                         "christian-isaac": ("Isaac", 3), "grant-leif": ("Grant", 2),
                         "kaleb-peter": ("Peter", 4), "adam-noah": ("Adam", 6)},
            "Kaleb":    {"cj-mitchell": ("Mitchell", 4), "john-logan": ("Logan", 5),
                         "christian-isaac": ("Christian", 6), "grant-leif": ("Grant", 2),
                         "kaleb-peter": ("Kaleb", 1), "adam-noah": ("Adam", 3)},
            "Leif":     {"cj-mitchell": ("Mitchell", 3), "john-logan": ("John", 1),
                         "christian-isaac": ("Isaac", 4), "grant-leif": ("Grant", 2),
                         "kaleb-peter": ("Peter", 5), "adam-noah": ("Adam", 6)},
            "Logan":    {"cj-mitchell": ("Mitchell", 5), "john-logan": ("Logan", 2),
                         "christian-isaac": ("Christian", 4), "grant-leif": ("Grant", 1),
                         "kaleb-peter": ("Peter", 3), "adam-noah": ("Adam", 6)},
            "Mitchell": {"cj-mitchell": ("Mitchell", 1), "john-logan": ("John", 4),
                         "christian-isaac": ("Christian", 6), "grant-leif": ("Leif", 5),
                         "kaleb-peter": ("Peter", 3), "adam-noah": ("Noah", 2)},
            "Peter":    {"cj-mitchell": ("Mitchell", 4), "john-logan": ("Logan", 3),
                         "christian-isaac": ("Christian", 5), "grant-leif": ("Grant", 1),
                         "kaleb-peter": ("Peter", 2), "adam-noah": ("Adam", 6)},
        },
        "missing": ["Isaac", "Christian", "Noah"],
        # Majority pick per matchup: (team, vote count, avg confidence among
        # those backers). Computed straight off the picks above.
        "majority": {
            "cj-mitchell": ("Mitchell", 8, 3.5),
            "john-logan": ("Logan", 5, 2.8),
            "christian-isaac": ("Christian", 5, 4.8),
            "grant-leif": ("Grant", 7, 1.4),
            "kaleb-peter": ("Peter", 7, 3.9),
            "adam-noah": ("Adam", 8, 5.6),
        },
    },
}

# Completed Team of the Week profiles. These preserve a finished profile when
# the source sheet is later rebuilt from its weekly template.
TEAM_OF_WEEK = {
    4: {
        "meta": [
            ("Team Name", "A Slap in the Face"),
            ("Owner", "Isaac Douglas"),
            ("Record", "2–1"),
            ("Best Finish", "Runner-up, #2 seed, 11–3 (2022)"),
            ("Playoff Appearances", "1"),
            ("Fun Fact", "His only playoff trip was the inaugural 2022 season, when he went 11–3 and finished runner-up. A Slap in the Face has kept the same name all five seasons."),
        ],
        "roster": [
            ("QB", "Bo Nix", "10", "QB #14"),
            ("RB", "Javonte Williams", "2", "RB #11"),
            ("RB", "Cam Skattebo", "5", "RB #20"),
            ("WR", "Ja'Marr Chase", "1", "WR #8"),
            ("WR", "Malik Nabers", "3", "WR #44"),
            ("TE", "Dalton Kincaid", "12", "TE #5"),
            ("FLEX", "Jaylen Warren", "7", "RB #17"),
            ("D/ST", "Lions D/ST", "16", "D/ST #12"),
            ("K", "Chris Boswell", "15", "K #6"),
        ],
        "impact": [
            "Ja'Marr Chase — 54.5 through three weeks, WR #8; coming off 24.8 in Week 3",
            "Javonte Williams — 50.5 through three weeks, RB #11; 18.3 in Week 3",
            "Dalton Kincaid — 44.3 through three weeks, TE #5 as a 12th-round pick",
            "Jaylen Warren — 40.6 through three weeks, RB #17 as a 7th-round pick; "
            "since traded to Logan in Thursday's deal for Saquon Barkley",
            "Cam Skattebo — 36.6 through three weeks, RB #20 as a 5th-round pick",
        ],
        # This is the Week 4 roster as it stood when the profile was written.
        "asof": "Roster as of Week 4. Isaac has since traded Jaylen Warren and "
                "DK Metcalf to Logan for Saquon Barkley and J.K. Dobbins.",
    },
    7: {
        "meta": [
            ("Team Name", "Taylor Gang"),
            ("Owner", "CJ Woda"),
            ("Record", "4-2"),
            ("Best Finish", "8-6 (2024)"),
            ("Playoff Appearances", "1"),
            ("Fun Fact", "Taylor Gang is 4-2 for the first time in CJ's 25-31 career "
             "outside his lone winning season (8-6, 2024). Tyler Shough, a 14th-round "
             "pick, has taken the job from 6th-round Joe Burrow and is already the "
             "league's #5 scoring quarterback through three starts."),
        ],
        "roster": [
            ("QB", "Tyler Shough", "14", "QB #5"),
            ("RB", "Jonathan Taylor", "1", "RB #6"),
            ("RB", "Chuba Hubbard", "8", "RB #13"),
            ("WR", "Parker Washington", "7", "WR #11"),
            ("WR", "DK Metcalf", "FA", "WR #28"),
            ("TE", "Juwan Johnson", "FA", "TE #7"),
            ("FLEX", "Emanuel Wilson", "FA", "RB #31"),
            ("D/ST", "Steelers D/ST", "15", "D/ST #3"),
            ("K", "Ka'imi Fairbairn", "13", "K #2"),
        ],
        "impact": [
            "Jonathan Taylor — 118.5 through six weeks, RB #6 on the season; the Rd-1 pick",
            "Tyler Shough — 112.1 through three starts, QB #5 on the season; the Rd-14 pick",
            "Chuba Hubbard — 98.1 through four starts, RB #13 on the season; the Rd-8 pick",
            "Parker Washington — 91.9 through six weeks, WR #11 on the season; the Rd-7 pick",
            "Joe Burrow — 76.6 through two starts, now benched behind Shough; the Rd-6 pick",
        ],
        "asof": "Roster as of Week 7.",
    },
}

def check_trades(week):
    """Cross-check the editorial deal cards against apply_trades.py's ledger.

    The ledger is the source of truth for who received what; TRADES above only
    carries the host's read. They are written by hand in two places, so a deal
    card can silently end up listing one side of a swap — which is exactly what
    happened to Trade 2 (Grant's Quinshon Judkins was missing). This makes that
    a build failure instead of something a reader has to catch.
    """
    trades = TRADES.get(int(week))
    if not trades:
        return []
    try:
        from apply_trades import TRADES as LEDGER
    except Exception as e:                      # ledger not importable; skip
        return [f"could not import apply_trades ledger: {e}"]
    ledger = LEDGER.get(int(week))
    if not ledger:
        return [f"no trade ledger for week {week} to check against"]
    if len(ledger) != len(trades["deals"]):
        return [f'{len(trades["deals"])} deal cards vs {len(ledger)} ledger deals']

    problems = []
    for deal, (label, who, gets, _grades, _take) in zip(ledger, trades["deals"]):
        shown = {}
        for owner, players in gets:
            if owner in shown:
                problems.append(f"{label}: {owner} listed twice in the gets list")
            shown[owner] = [p.strip() for p in players.split(",") if p.strip()]
        truth = {deal["a"]: deal["a_gets"], deal["b"]: deal["b_gets"]}
        for owner, names in truth.items():
            if owner not in shown:
                problems.append(f'{label}: missing "{owner} gets {", ".join(names)}"')
            elif shown[owner] != names:
                problems.append(f'{label}: {owner} gets {shown[owner]} '
                                f'but ledger says {names}')
        for owner in shown:
            if owner not in truth:
                problems.append(f"{label}: {owner} is not part of this deal")
    return problems


def load(path):
    return (json.load(open(path)).get("values") or [])

def cell(V, r, c):
    ci = ord(c) - 65
    row = V[r - 1] if r - 1 <= len(V) - 1 else []
    return str(row[ci]).strip() if ci < len(row) and row[ci] is not None else ""

def rosters(txt):
    """One cell holds both rosters, separated by a blank line."""
    out, cur = [], None
    for line in txt.split("\n"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("•"):
            if cur:
                cur[1].append(s.lstrip("• ").strip())
        else:
            cur = (s, [])
            out.append(cur)
    return out

def fix_team(name):
    return RENAMES.get(name.strip(), name.strip())

def strip_label(txt, label):
    t = txt.strip()
    return t[len(label):].strip() if t.upper().startswith(label) else t

def matchups(V):
    blocks = []
    for r in (4, 17, 30):
        for L, R in (("I", "K"), ("N", "P")):
            slot = cell(V, r, L)
            if not slot:
                continue
            blocks.append({
                "slot": slot,
                "away": fix_team(cell(V, r + 1, L)),
                "home": fix_team(cell(V, r + 1, R)),
                "rosters": rosters(cell(V, r + 2, L)),
                "h2h": strip_label(cell(V, r + 4, L), "ALL-TIME H2H"),
            })
    blocks.sort(key=lambda b: ORDER.index(b["slot"]) if b["slot"] in ORDER else 99)
    return blocks

def attach_picks(blocks, week):
    picks = PICKS.get(int(week), [])
    for i, b in enumerate(blocks):
        owner = picks[i] if i < len(picks) else ""
        b["pick_owner"] = owner
        b["pick_team"] = next(
            (t for t in (b["away"], b["home"]) if OWNERS.get(t) == owner), "")
    return blocks

def rows_from(V, start, cols, stop_blank=True):
    out = []
    r = start
    while r <= len(V):
        vals = [cell(V, r, c) for c in cols]
        if stop_blank and not any(vals):
            break
        out.append(vals)
        r += 1
    return out

E = html.escape

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")

def total(agenda):
    """Sum m:ss agenda durations -> 'M:SS'."""
    secs = 0
    for _, t in agenda:
        m = re.match(r"^\s*(\d+):(\d{2})\s*$", t or "")
        if m:
            secs += int(m.group(1)) * 60 + int(m.group(2))
    return f"{secs // 60}:{secs % 60:02d}"

def render_deep(A, E, m, slug):
    """Lineup card + window split + season form for one matchup."""
    # Take the window order from the data itself (enrich.py's WINDOWS) rather
    # than a second hard-coded copy that can drift out of sync, then drop any
    # window no game in this matchup falls in so the table stays narrow.
    keys = list(m["windows"]["away"]) or list(m["windows"]["home"])
    W = [w for w in keys
         if m["windows"]["away"].get(w) or m["windows"]["home"].get(w)]

    fa, fh = m["form"]["away"], m["form"]["home"]
    if fa and fh:
        A('<div class="form">')
        for f, who in ((fa, m["away_owner"]), (fh, m["home_owner"])):
            A('<div><b>#%d</b> %s · %s (%s) · %.1f ppg · all-play %s · luck %+.1f</div>'
              % (f["rank"], E(who), E(f["record"]), E(f["streak"]),
                 f["ppg"], E(f["allplay"]), f["luck"]))
        wp = m.get("win_prob")
        if wp is not None:
            A('<div><b>Win prob</b> %s %.0f%% · %s %.0f%%</div>'
              % (E(m["away_owner"]), wp * 100, E(m["home_owner"]), (1 - wp) * 100))
        elif m.get("wp_stale"):
            # ESPN's win chance was computed before the trades; the projected
            # edge is the honest post-trade comparison we can actually derive.
            d = m["away_proj"] - m["home_proj"]
            lead = m["away_owner"] if d >= 0 else m["home_owner"]
            A('<div><b>Projected edge</b> %s by %.1f '
              '<span class="dim">— post-trade lineups; ESPN win %% retired, '
              'it predates the Oct 8 trades</span></div>'
              % (E(lead), abs(d)))
        A('</div>')

    def nm(pl):
        if not pl:
            return '<span class="dim">—</span>'
        flag = ' <i class="inj" title="%s">!</i>' % E(pl["injury"]) if pl["injury"] else ''
        pro = E(pl["pro"])
        if pl.get("opp"):
            # Matchup, then the Central kickoff the host reads on air. A game
            # ESPN hasn't timed says so; it never gets a guessed slot.
            tag = E(pl["opp"])
            if pl.get("kick"):
                tag += ' <span class="kick">%s</span>' % E(pl["kick"])
            else:
                tag += ' <span class="kick tbd">time TBD</span>'
            if pl.get("site"):
                tag += ' <span class="intl">%s</span>' % E(pl["site"])
            pro += ' <span class="opp">%s</span>' % tag
        elif pl.get("bye"):
            pro += ' <span class="opp bye">BYE</span>'
        return '%s <span class="dim">%s</span>%s' % (E(pl["name"]), pro, flag)

    A('<table class="lc"><thead><tr>')
    A('<th class="l">%s</th><th class="c">Proj</th><th class="c">Slot</th>'
      '<th class="c">Proj</th><th class="r">%s</th></tr></thead><tbody>'
      % (E(m["away"]), E(m["home"])))
    for row in m["lineup"]:
        a, h = row["a"], row["h"]
        ca = ' win' if row["edge"] > 0 else ''
        ch = ' win' if row["edge"] < 0 else ''
        pa = '%.1f' % a["proj"] if a else '—'
        ph = '%.1f' % h["proj"] if h else '—'
        A('<tr><td class="l%s">%s</td><td class="c%s">%s</td>'
          '<td class="c slotc">%s</td>'
          '<td class="c%s">%s</td><td class="r%s">%s</td></tr>'
          % (ca, nm(a), ca, pa, E(row["slot"]), ch, ph, ch, nm(h)))
    A('<tr class="tot"><td class="l">Projected</td><td class="c">%.1f</td>'
      '<td class="c"></td><td class="c">%.1f</td><td class="r">Projected</td></tr>'
      % (m["away_proj"], m["home_proj"]))
    A('</tbody></table>')

    A('<div class="win"><h5>Points by game window</h5><table class="wt"><thead><tr><th></th>')
    for w in W:
        A('<th>%s</th>' % w)
    A('</tr></thead><tbody>')
    for side, who in (("away", m["away_owner"]), ("home", m["home_owner"])):
        vals = m["windows"][side]
        peak = max(vals.values()) if vals else 0
        total = sum(vals.values()) or 0
        A('<tr><td class="who">%s</td>' % E(who))
        for w in W:
            v = vals.get(w, 0)
            if not v:
                A('<td class="zero">·</td>')
            else:
                pct = (v / total * 100) if total else 0
                A('<td class="%s">%.0f<span class="pct">%.0f%%</span></td>'
                  % ("hot" if v == peak else "", v, pct))
        A('</tr>')
    A('</tbody></table></div>')


def load_deep(path):
    try:
        return json.load(open(path))
    except Exception:
        return []

def match_deep(block, deep):
    """Find the deep record for a sheet matchup block, by owner pair."""
    want = {OWNERS.get(block["away"]), OWNERS.get(block["home"])}
    for m in deep:
        if {m["away_owner"], m["home_owner"]} == want:
            return m
    return None


def page(V, week, season, deep=()):
    b = attach_picks(matchups(V), week)
    guest = cell(V, 5, "B")
    song = cell(V, 5, "C")
    rec = cell(V, 2, "E")
    SKIP = ("overreaction", "total time")
    agenda = [(cell(V, r, "E"), cell(V, r, "F")) for r in range(4, 14)
              if cell(V, r, "E")
              and not any(k in cell(V, r, "E").lower() for k in SKIP)]
    awards = [(cell(V, r, "B"), cell(V, r, "C"), cell(V, r, "E"))
              for r in range(21, 25) if cell(V, r, "B")]
    totw_meta = [(cell(V, r, "B"), cell(V, r, "C")) for r in range(28, 34)
                 if cell(V, r, "B")]
    totw_roster = [(cell(V, r, "D"), cell(V, r, "E"), cell(V, r, "F"), cell(V, r, "G"))
                   for r in range(29, 38) if cell(V, r, "D")]
    impact = [(cell(V, r, "B"), cell(V, r, "C")) for r in range(35, 40)
              if cell(V, r, "C")]
    hotseat = [cell(V, r, "B") for r in range(15, 18) if cell(V, r, "B")]
    recap = RECAP.get(int(week))
    season_recap = SEASON.get(int(week))
    trades = TRADES.get(int(week))
    drinks = BEACH_DRINKS.get(int(week))
    thankful = THANKFUL.get(int(week))
    board_picks = BOARD_PICKS.get(int(week))
    if trades:
        # Verified trades are in hand, so the sheet's "Trades + Waiver Moves"
        # row no longer needs its not-wired-up placeholder: point it at the
        # real segment instead. Renamed in place, keeping its timing cell, so
        # the sheet stays the one deciding where in the rundown it sits.
        for i, (name, t) in enumerate(agenda):
            if "trade" in name.lower():
                agenda[i] = (trades["title"], t)
                break
        else:
            agenda.append((trades["title"], ""))
    if season_recap:
        # Same deal as the trades row above: the playoff tab already has a
        # "Regular-Season Reckoning" row in its rundown, so rename it in place
        # rather than appending a second one and letting the sheet keep saying
        # where in the show it sits.
        for i, (name, t) in enumerate(agenda):
            if section_for(name) == "season":
                agenda[i] = (season_recap["title"], t)
                break
        else:
            agenda.append((season_recap["title"], ""))
    if drinks and agenda:
        agenda.append((drinks["title"] + " — all 12 teams", ""))
    totw_override = TEAM_OF_WEEK.get(int(week))
    totw_asof = ""
    if totw_override:
        totw_meta = totw_override["meta"]
        totw_roster = totw_override["roster"]
        impact = [("", text) for text in totw_override["impact"]]
        totw_asof = totw_override.get("asof", "")

    P = []
    A = P.append
    A(f'<!doctype html><html lang="en"><head><meta charset="utf-8">')
    A(f'<meta name="viewport" content="width=device-width,initial-scale=1">')
    A(f'<meta name="robots" content="noindex,nofollow">')
    A(f'<title>Week {week} — Players FF Podcast Outline</title>')
    cssv = ""
    try:
        import hashlib
        cssv = "?v=" + hashlib.md5(
            pathlib.Path(__file__).with_name("style.css").read_bytes()
        ).hexdigest()[:8]
    except Exception:
        pass
    A('<link rel="stylesheet" href="style.css%s"></head><body>' % cssv)
    order = running_order(agenda)

    def nav_for(key):
        if key == "recap":   return [(recap["title"], "recap")] if recap else []
        if key == "season":
            return [(season_recap["title"], "season")] if season_recap else []
        if key == "trades":  return [(trades["title"], "trades")] if trades else []
        if key == "awards":  return [("Weekly Awards", "awards")] if awards else []
        if key == "totw":    return [("Team of the Week", "totw")] if totw_roster else []
        if key == "hotseat": return [("Hot Seat", "hotseat")] if hotseat else []
        if key == "drinks":  return [(drinks["title"], "drinks")] if drinks else []
        if key == "thankful": return [(thankful["title"], "thankful")] if thankful else []
        if key == "boardpicks":
            return [("Beat the Board — Picks", "boardpicks")] if board_picks else []
        if key == "matchups":
            return [(f'{m["slot"].replace(" GAME","").title()} · {m["away"]} v {m["home"]}',
                     slug(m["away"] + "-" + m["home"])) for m in b]
        return []

    nav = [(thankful["title"], "thankful")] if thankful else []
    if board_picks:
        nav.append(("Beat the Board — Picks", "boardpicks"))
    if agenda:
        nav.append(("Agenda", "agenda"))
    for key in order:
        if key not in ("thankful", "boardpicks"):
            nav.extend(nav_for(key))

    A('<div class="bar"><a class="back" href="index.html">← Weeks</a>')
    A('<details class="menu"><summary>Jump to<span class="car">▾</span></summary><nav>')
    for label, sid in nav:
        A(f'<a href="#{sid}">{E(label)}</a>')
    A('</nav></details></div>')
    A('<header class="top">')
    A(f'<h1>Week {week}<span class="yr">{season}</span></h1>')
    A('<div class="meta">')
    if rec:   A(f'<span><b>Recording</b> {E(rec)}</span>')
    if guest: A(f'<span><b>Guest</b> {E(guest)}</span>')
    if song:  A(f'<span><b>Intro</b> {E(song)}</span>')
    A('</div></header><main>')

    # Thanksgiving gratitude renders first — Peter wants it at the very top
    # of the Week 12 outline, above Beat the Board and the Agenda.
    if thankful:
        A(f'<section id="thankful" class="card"><h2>{E(thankful["title"])}</h2>')
        A(f'<p class="h2h">{E(thankful["lead"])}</p>')
        A('<ol class="impact">')
        for owner, subject, note in thankful["items"]:
            A(f'<li><b>{E(owner)} — {E(subject)}.</b> {E(note)}</li>')
        A('</ol></section>')

    # Beat the Board picks also render above the Agenda, immediately after
    # the Thanksgiving segment when that Week 12-only segment is present.
    if board_picks:
        A('<section id="boardpicks" class="card"><h2>Beat the Board — Picks</h2>')
        A(f'<p class="h2h"><b>As of</b> {E(board_picks["asof"])}</p>')
        A('<table><thead><tr><th>Owner</th>')
        for label, _ in board_picks["matchups"]:
            A(f'<th>{E(label)}</th>')
        A('</tr></thead><tbody>')
        for owner in board_picks["owners"]:
            row = board_picks["picks"].get(owner)
            A(f'<tr><td>{E(owner)}</td>')
            for _, mid in board_picks["matchups"]:
                entry = row.get(mid) if row else None
                if entry is None:
                    A('<td class="dim">—</td>')
                else:
                    pick, conf = entry
                    text = f'{E(pick)} ({conf})'
                    A(f'<td><b>{text}</b>*</td>' if pick == owner else f'<td>{text}</td>')
            A('</tr>')
        if board_picks.get("majority"):
            A('<tr class="dim"><td><b>Majority avg conf</b></td>')
            for _, mid in board_picks["matchups"]:
                m = board_picks["majority"].get(mid)
                if m:
                    team, n, avg = m
                    A(f'<td>{E(team)} {avg} avg ({n})</td>')
                else:
                    A('<td>—</td>')
            A('</tr>')
        A('</tbody></table>')
        A('<p class="h2h">* picked their own team · number in parens is confidence points (1-6)</p>')
        if board_picks.get("missing"):
            A(f'<p class="h2h"><b>Still to pick</b> {E(", ".join(board_picks["missing"]))}</p>')
        A('</section>')

    if agenda:
        A('<section id="agenda" class="card agenda"><h2>Agenda</h2><ol>')
        for name, t in agenda:
            A(f'<li><span>{E(name)}</span><em>{E(t)}</em></li>')
        A('</ol>')
        A(f'<p class="total"><span>Total</span><em>{E(total(agenda))}</em></p>')
        A('</section>')

    def emit_recap():
        if not recap: return
        A(f'<section id="recap" class="card"><h2>{E(recap["title"])}</h2>')
        if recap.get("lead"):
            A(f'<p class="h2h">{E(recap["lead"])}</p>')
        if recap.get("results"):
            A('<table><thead><tr><th>Matchup</th><th>Final</th><th>Preview pick</th>'
              '<th>Call</th></tr></thead><tbody>')
            for game, final, pick, verdict in recap["results"]:
                A(f'<tr><td>{E(game)}</td><td>{E(final)}</td><td>{E(pick)}</td>'
                  f'<td>{"✓" if verdict == "hit" else "✗"}</td></tr>')
            A('</tbody></table>')
        if recap.get("notes"):
            A('<h4>Where that leaves everyone</h4><ul class="over">')
            for n in recap["notes"]:
                A(f'<li>{E(n)}</li>')
            A('</ul>')
        A('</section>')

    def emit_season():
        if not season_recap: return
        s = season_recap
        A(f'<section id="season" class="card"><h2>{E(s["title"])}</h2>')
        A(f'<p class="h2h">{E(s["lead"])}</p>')
        A('<h4>The season in superlatives</h4><dl class="awards">')
        for label, body, tag in s["marks"]:
            A(f'<dt>{E(label)}</dt><dd>{E(body)}<span class="who">{E(tag)}</span></dd>')
        A('</dl>')
        t = s["trades"]
        A(f'<h4>{E(t["title"])}</h4>')
        A(f'<p class="h2h">{E(t["lead"])}</p>')
        A('<table><thead><tr><th>Wk</th><th>Deal</th><th>Who got what</th>'
          '<th>Production since</th></tr></thead><tbody>')
        for wk, who, got, since in t["rows"]:
            A(f'<tr><td>{E(wk)}</td><td>{E(who)}</td><td>{E(got)}</td>'
              f'<td>{E(since)}</td></tr>')
        A('</tbody></table>')
        A('<h4>Three deals, re-graded with the season in hand</h4>')
        for label, who, gets, grades, take in t["deals"]:
            A('<div class="deal">')
            A(f'<h4>{E(label)} <span class="dim">{E(who)}</span>'
              + "".join(f'<span class="grade">{E(ow)} {E(g)}</span>'
                        for ow, g in grades)
              + '</h4>')
            A('<ul class="gets">')
            for ow, players in gets:
                A(f'<li><b>{E(ow)} got</b> {E(players)}</li>')
            A('</ul>')
            A(f'<p>{E(take)}</p>')
            A('</div>')
        A('<h4>How that left the bracket</h4><ul class="over">')
        for line in s["race"]:
            A(f'<li>{E(line)}</li>')
        A('</ul>')
        A(f'<p class="h2h"><b>Showing the work</b> {E(s["method"])}</p>')
        A('</section>')

    def emit_trades():
        if not trades: return
        A(f'<section id="trades" class="card"><h2>{E(trades["title"])}</h2>')
        if trades.get("lead"):
            A(f'<p class="h2h">{E(trades["lead"])}</p>')
        for label, who, gets, grades, take in trades["deals"]:
            A('<div class="deal">')
            A(f'<h4>{E(label)} <span class="dim">{E(who)}</span>'
              + "".join(f'<span class="grade">{E(ow)} {E(g)}</span>'
                        for ow, g in grades)
              + '</h4>')
            A('<ul class="gets">')
            for ow, players in gets:
                A(f'<li><b>{E(ow)} gets</b> {E(players)}</li>')
            A('</ul>')
            A(f'<p>{E(take)}</p>')
            A('</div>')
        if trades.get("day"):
            A('<h4>Grading the whole day</h4><dl class="awards">')
            for ow, g, line in trades["day"]:
                A(f'<dt>{E(ow)} <span class="grade">{E(g)}</span></dt>'
                  f'<dd>{E(line)}</dd>')
            A('</dl>')
        if trades.get("spotlight"):
            A('<h4>Spotlight</h4><ul class="over">')
            for s in trades["spotlight"]:
                A(f'<li>{E(s)}</li>')
            A('</ul>')
        if trades.get("caveats"):
            A('<h4>Caveats</h4><ul class="over">')
            for c in trades["caveats"]:
                A(f'<li>{E(c)}</li>')
            A('</ul>')
        A('</section>')

    def emit_matchups():
        A('<h2 class="hdr">Matchups</h2>')
        if any(p.get("kick") for dm in deep for r in dm["lineup"]
               for p in (r["a"], r["h"]) if p):
            A('<p class="tznote">Lineup-card kickoffs are Central time.</p>')
        for m in b:
            A(f'<section id="{slug(m["away"] + "-" + m["home"])}" class="card game">')
            A(f'<div class="slot">{E(m["slot"].replace(" GAME",""))}</div>')
            A(f'<h3>{E(m["away"])} <i>vs</i> {E(m["home"])}</h3>')
            A('<div class="teams">')
            for tname, players in m["rosters"]:
                A(f'<div class="team"><h4>{E(tname)}</h4><ul>')
                for p in players:
                    A(f'<li>{E(p)}</li>')
                A('</ul></div>')
            A('</div>')
            dm = match_deep(m, deep)
            if dm:
                render_deep(A, E, dm, slug)
            if m["h2h"]:
                A(f'<p class="h2h"><b>All-time H2H</b> {E(m["h2h"])}</p>')
            if m.get("pick_team"):
                A(f'<p class="pick"><b>Pick</b> <span class="won">{E(m["pick_team"])}</span>'
                  f'<span class="ow">{E(m["pick_owner"])}</span></p>')
            else:
                A('<p class="pick"><b>Pick</b> <span class="blank">—</span></p>')
            A('</section>')

    def emit_awards():
        if not awards: return
        A('<section id="awards" class="card"><h2>Weekly Awards</h2><dl class="awards">')
        for label, body, who in awards:
            A(f'<dt>{E(label)}</dt><dd>{E(body)}<span class="who">{E(who)}</span></dd>')
        A('</dl></section>')

    def emit_totw():
        if not totw_roster: return
        A('<section id="totw" class="card"><h2>Team of the Week</h2>')
        if totw_meta:
            A('<dl class="kv">')
            for k, v in totw_meta:
                A(f'<dt>{E(k)}</dt><dd>{E(v)}</dd>')
            A('</dl>')
        if totw_asof:
            A(f'<p class="h2h"><b>As of</b> {E(totw_asof)}</p>')
        A('<table><thead><tr><th>Pos</th><th>Player</th><th>Rd</th><th>Rank</th></tr></thead><tbody>')
        for pos, nm, rd, rk in totw_roster:
            A(f'<tr><td>{E(pos)}</td><td>{E(nm)}</td><td>{E(rd)}</td><td>{E(rk)}</td></tr>')
        A('</tbody></table>')
        if impact:
            A('<h4>Impact players</h4><ol class="impact">')
            for n, t in impact:
                A(f'<li>{E(t)}</li>')
            A('</ol>')
        A('</section>')

    def emit_hotseat():
        if not hotseat: return
        A('<section id="hotseat" class="card"><h2>Hot Seat</h2><ul>')
        for h in hotseat:
            A(f'<li>{E(h)}</li>')
        A('</ul></section>')

    def emit_drinks():
        if not drinks: return
        A(f'<section id="drinks" class="card"><h2>{E(drinks["title"])}</h2>')
        if drinks.get("lead"):
            A(f'<p class="h2h">{E(drinks["lead"])}</p>')
        A('<dl class="drinks">')
        for rank, owner, team, drink, note in drinks["items"]:
            A(f'<dt><span class="rk">#{rank}</span>{E(drink)}</dt>'
              f'<dd>{E(note)}<span class="who">{E(team)} · {E(owner)}</span></dd>')
        A('</dl></section>')

    emit = {"recap": emit_recap, "season": emit_season,
            "awards": emit_awards, "trades": emit_trades,
            "hotseat": emit_hotseat, "totw": emit_totw,
            "matchups": emit_matchups, "drinks": emit_drinks}
    for key in order:
        if key in emit:  # thankful and boardpicks already rendered above
            emit[key]()

    A('</main><footer>Players FF Podcast · outline</footer></body></html>')
    return "\n".join(P)

MARKER = {"matchups": '<h2 class="hdr">Matchups</h2>'}


def check_kickoffs(deep):
    """Every starter must resolve to an opponent + kickoff, or to a bye.

    Returns (problems, counts). A starter whose pro team the NFL schedule
    doesn't recognise is a mapping bug and blocks the write; a game ESPN has
    not timed yet only reports, because the page says "time TBD" honestly.
    """
    starters = [p for m in deep for r in m["lineup"]
                for p in (r["a"], r["h"]) if p]
    if not any("kick" in p or "bye" in p for p in starters):
        # deep file predates kickoff enrichment; nothing to check.
        return [], {"starters": len(starters), "skipped": True}
    counts = collections.Counter(starters=len(starters))
    problems = []
    for p in starters:
        who = "%s (%s)" % (p.get("name", "?"), p.get("pro", "?"))
        if p.get("opp"):
            counts["timed" if p.get("kick") else "no_time"] += 1
            if not p.get("kick"):
                print("  KICKOFF: no time yet for", who, p["opp"])
            if p.get("site"):
                counts["international"] += 1
        elif p.get("bye"):
            counts["bye"] += 1
        else:
            problems.append(f"{who} has no NFL opponent and is not on a bye")
    return problems, counts


def check_order(doc):
    """Section headings and jump-nav links must both follow the rundown.

    The expected order is read back off the page's own rendered Agenda, so this
    checks the finished HTML rather than trusting the values page() built from.
    """
    body = doc.split("<main>", 1)[1]
    rows = re.findall(r"<li><span>(.*?)</span><em>", body.split("</ol>", 1)[0])
    order = running_order([(html.unescape(r), "") for r in rows])
    # Thanksgiving gratitude and Beat the Board are intentionally hoisted
    # above the Agenda card itself, so the rundown check doesn't apply to them.
    order = [k for k in order if k not in ("thankful", "boardpicks")]
    seen = [(body.index(m), key) for key in order
            for m in [MARKER.get(key, f'id="{key}"')] if m in body]
    bad = []
    if seen != sorted(seen):
        bad.append("body section order is %s, rundown says %s"
                   % ([k for _, k in sorted(seen)], [k for _, k in seen]))
    # Every jump-nav target must exist, and in the same order it is linked.
    nav = re.findall(r'<a href="#([\w-]+)">', doc.split("</nav>", 1)[0])
    at = []
    for sid in nav:
        if f'id="{sid}"' not in doc:
            bad.append(f"jump-nav link #{sid} has no section")
        elif sid != "agenda":
            at.append((body.index(f'id="{sid}"'), sid))
    if at != sorted(at):
        bad.append("jump-nav order disagrees with the page: " +
                   ", ".join(s for _, s in at))
    return bad


if __name__ == "__main__":
    src, week, season, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    deep = load_deep(sys.argv[5]) if len(sys.argv) > 5 else []
    bad = check_trades(week)
    if bad:
        for p in bad:
            print("  TRADE COPY:", p)
        raise SystemExit("deal cards disagree with the trade ledger; refusing to write")
    bad, counts = check_kickoffs(deep)
    print("  kickoffs:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    if bad:
        for p in bad:
            print("  KICKOFF:", p)
        raise SystemExit("a starter's NFL team is unmapped; refusing to write")
    V = load(src)
    doc = page(V, week, season, deep)
    bad = check_order(doc)
    if bad:
        for p in bad:
            print("  ORDER:", p)
        raise SystemExit("page does not follow the agenda's rundown; refusing to write")
    pathlib.Path(out).write_text(doc)
    print("wrote", out)
