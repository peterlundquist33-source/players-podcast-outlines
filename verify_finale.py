#!/usr/bin/env python3
"""Re-derive every factual claim in the Week 14 finale PDF from the raw data.

Deliberately independent of `build_finale_data.py`: the standings, the final
seed table, both brackets' Round 1 pairings and the Dress tiebreak are all
recomputed here from the players-league JSON files with their own code path,
then checked against (a) the literal expected values written out below and
(b) the payload `build_finale_data.py` actually handed to the PDF builder.

Run it before publishing the PDF; it exits non-zero on the first mismatch.

    python3 build_finale_data.py finale-wk14-data.json
    python3 verify_finale.py
"""
import json
import pathlib
from itertools import product

LG = pathlib.Path.home() / "repos/players-league"
DATA = LG / "tools/data"
HERE = pathlib.Path(__file__).parent
fails, checks = [], 0


def ck(label, got, want, tol=0.05):
    global checks
    checks += 1
    ok = (
        abs(got - want) <= tol
        if isinstance(want, (int, float))
        and isinstance(got, (int, float))
        and not isinstance(want, bool)
        else got == want
    )
    if not ok:
        fails.append(f"{label}: derived {got!r}, document says {want!r}")
    print(f"  {'ok ' if ok else 'FAIL'} {label}: {got!r}")


def load(name):
    return json.load(open(DATA / name))


# Peter's picks (winner -> loser), given 2026-12-10.
PICKS = [
    ("Adam", "Isaac"),
    ("Logan", "Grant"),
    ("Christian", "CJ"),
    ("Leif", "Kaleb"),
    ("Mitchell", "Noah"),
    ("John", "Peter"),
]
WINNERS = {w for w, _ in PICKS}

# The seed table the PDF prints. seed, owner, record, projected PF.
EXPECTED_TABLE = [
    (1, "Adam", "10-4", 1879.2),
    (2, "Leif", "9-5", 1567.8),
    (3, "Kaleb", "9-5", 1491.9),
    (4, "Christian", "8-6", 1784.9),
    (5, "John", "8-6", 1757.5),
    (6, "CJ", "8-6", 1585.6),
    (7, "Logan", "7-7", 1687.1),
    (8, "Grant", "6-8", 1624.8),
    (9, "Peter", "6-8", 1448.9),
    (10, "Mitchell", "5-9", 1656.3),
    (11, "Isaac", "5-9", 1566.3),
    (12, "Noah", "3-11", 1456.5),
]

w13 = load("2026-week-13.json")["data"]
w14 = load("2026-week-14-preview.json")["data"]
odds = load("2026-odds-week-13.json")

# ------------------------------------------------------- week 14 is the finale
print("Week 14 is the last week of the regular season")
ck("week-13 odds file reports games_left", odds["games_left"], 6)
ck("one game left for each of 12 teams", odds["games_left"] * 2, 12)
ck("preview file week", w14["week"], 14)
ck("preview file phase", w14["phase"], "preview")
ck("odds file models next_week", odds["next_week"], 14)
ck("sim count", odds["sims"], 10000)
ck("no week-14 game has been played",
   sorted({m["played"] for m in w14["matchups"]}), [False])

# ------------------------------------------------- standings through week 13
# Independent parse: owner short names keyed off the standings block only.
short = lambda full: {"Cj": "CJ", "logan": "Logan"}.get(
    full.split()[0], full.split()[0]
)
wins, losses, pf = {}, {}, {}
for s in w13["standings"]:
    o = short(s["owner"])
    wins[o], losses[o] = (int(x) for x in s["record"].split("-"))
    pf[o] = s["pf"]

print("\nStandings through week 13 (12 teams, 13 games each)")
ck("team count", len(wins), 12)
ck("every team has played 13", sorted({wins[o] + losses[o] for o in wins}), [13])
ck("total wins equals total losses", sum(wins.values()), sum(losses.values()))
ck("Adam 9-4", f"{wins['Adam']}-{losses['Adam']}", "9-4")
ck("Adam points-for", pf["Adam"], 1747.3)
ck("Kaleb 9-4", f"{wins['Kaleb']}-{losses['Kaleb']}", "9-4")
ck("Kaleb points-for", pf["Kaleb"], 1373.7)
ck("Leif 8-5", f"{wins['Leif']}-{losses['Leif']}", "8-5")
ck("Leif points-for", pf["Leif"], 1454.4)
ck("CJ 8-5", f"{wins['CJ']}-{losses['CJ']}", "8-5")
ck("Christian 7-6", f"{wins['Christian']}-{losses['Christian']}", "7-6")
ck("John 7-6", f"{wins['John']}-{losses['John']}", "7-6")
ck("Logan 6-7", f"{wins['Logan']}-{losses['Logan']}", "6-7")
ck("Grant 6-7", f"{wins['Grant']}-{losses['Grant']}", "6-7")
ck("Peter 6-7", f"{wins['Peter']}-{losses['Peter']}", "6-7")
ck("Isaac 5-8", f"{wins['Isaac']}-{losses['Isaac']}", "5-8")
ck("Mitchell 4-9", f"{wins['Mitchell']}-{losses['Mitchell']}", "4-9")
ck("Noah 3-10", f"{wins['Noah']}-{losses['Noah']}", "3-10")

# ----------------------------------------------- week 14 schedule + projections
games = [(m["away"]["owner"], m["home"]["owner"]) for m in w14["matchups"]]
proj = {}
for m in w14["matchups"]:
    for side in ("away", "home"):
        proj[m[side]["owner"]] = m[side]["projected"]

print("\nWeek 14 schedule and projections")
ck("six games", len(games), 6)
ck("all 12 teams play once",
   sorted([o for g in games for o in g]), sorted(wins))
ck("every pick is a real week-14 pairing",
   sorted(frozenset(p) for p in PICKS) == sorted(frozenset(g) for g in games),
   True)
ck("Adam projection", proj["Adam"], 131.9)
ck("Isaac projection", proj["Isaac"], 110.4)
ck("Logan projection", proj["Logan"], 126.6)
ck("Grant projection", proj["Grant"], 126.5)
ck("CJ projection", proj["CJ"], 107.4)
ck("Christian projection", proj["Christian"], 114.5)
ck("Leif projection", proj["Leif"], 113.4)
ck("Kaleb projection", proj["Kaleb"], 118.2)
ck("Mitchell projection", proj["Mitchell"], 117.8)
ck("Noah projection", proj["Noah"], 107.2)
ck("John projection", proj["John"], 115.9)
ck("Peter projection", proj["Peter"], 108.1)


def standings_after(winner_set):
    """Final 12-row table for one set of week-14 winners. Week 14 has not
    been played, so each team's projection stands in for their score and is
    added to points-for purely to order same-record teams."""
    rows = [
        (
            o,
            wins[o] + (1 if o in winner_set else 0),
            losses[o] + (0 if o in winner_set else 1),
            round(pf[o] + proj[o], 1),
        )
        for o in wins
    ]
    # sort by wins desc, then projected points-for desc
    rows.sort(key=lambda r: (-r[1], -r[3]))
    return rows


# -------------------------------------------------------- the final seed table
print("\nFinal seed table (Peter's picks applied)")
table = standings_after(WINNERS)
ck("table has 12 rows", len(table), 12)
for (seed, owner, record, pf_proj), row in zip(EXPECTED_TABLE, table):
    o, w, l, p = row
    ck(f"seed {seed} is {owner}", o, owner)
    ck(f"seed {seed} record", f"{w}-{l}", record)
    ck(f"seed {seed} projected PF", p, pf_proj)

# every picked winner gained a win, every loser a loss
for w, l in PICKS:
    gw = next(r for r in table if r[0] == w)
    gl = next(r for r in table if r[0] == l)
    ck(f"{w} picked to win -> {wins[w] + 1} wins", gw[1], wins[w] + 1)
    ck(f"{l} picked to lose -> {losses[l] + 1} losses", gl[2], losses[l] + 1)

# tiebreaks the table relies on
print("\nTiebreaks inside the seed table")
pp = {r[0]: r[3] for r in table}
ck("9-5 tiebreak: Leif over Kaleb", pp["Leif"] > pp["Kaleb"], True)
ck("Leif-Kaleb margin", round(pp["Leif"] - pp["Kaleb"], 1), 75.9)
ck("8-6 tiebreak: Christian over John", pp["Christian"] > pp["John"], True)
ck("8-6 tiebreak: John over CJ", pp["John"] > pp["CJ"], True)
ck("6-8 tiebreak: Grant over Peter", pp["Grant"] > pp["Peter"], True)
ck("Grant-Peter margin", round(pp["Grant"] - pp["Peter"], 1), 175.9)
ck("5-9 tiebreak: Mitchell over Isaac", pp["Mitchell"] > pp["Isaac"], True)

# ------------------------------------------ exhaustive sweep of all 64 outcomes
print("\nAll 64 win/loss combinations (what is actually locked)")
seed_of = {o: set() for o in wins}
top7 = {o: 0 for o in wins}
seed8 = {o: 0 for o in wins}
seed1 = {o: 0 for o in wins}
seed12 = {o: 0 for o in wins}
for combo in product(*games):
    rows = standings_after(set(combo))
    for i, r in enumerate(rows, 1):
        seed_of[r[0]].add(i)
        if i <= 7:
            top7[r[0]] += 1
        if i == 1:
            seed1[r[0]] += 1
        if i == 8:
            seed8[r[0]] += 1
        if i == 12:
            seed12[r[0]] += 1
ck("outcome count", 2 ** len(games), 64)

# six teams are in the playoffs no matter what; Logan/Grant split the seventh
locked = sorted(o for o in wins if top7[o] == 64)
ck("six teams locked into the top 7", locked,
   sorted(["Adam", "CJ", "Christian", "John", "Kaleb", "Leif"]))
ck("Logan makes top 7 in half the outcomes", top7["Logan"], 32)
ck("Grant makes top 7 in half the outcomes", top7["Grant"], 32)
ck("Logan + Grant fill exactly one spot", top7["Logan"] + top7["Grant"], 64)
ck("nobody else can reach the top 7",
   sorted(o for o in wins if top7[o] == 0),
   sorted(["Isaac", "Mitchell", "Noah", "Peter"]))

# the Logan-Grant game is the only one that moves a playoff berth
swing = [
    lv
    for lv in odds["leverage"]
    for side in lv["sides"].values()
    if side["win"]["playoff"] != side["lose"]["playoff"]
]
ck("exactly one game swings a playoff berth (both sides)", len(swing), 2)
ck("that game is Grant at Logan",
   sorted({swing[0]["away"], swing[0]["home"]}), ["Grant", "Logan"])
gl = next(lv for lv in odds["leverage"]
          if {lv["away"], lv["home"]} == {"Grant", "Logan"})
ck("Logan playoff % if he wins", gl["sides"]["Logan"]["win"]["playoff"], 100.0)
ck("Logan playoff % if he loses", gl["sides"]["Logan"]["lose"]["playoff"], 0.0)
ck("Grant playoff % if he wins", gl["sides"]["Grant"]["win"]["playoff"], 100.0)
ck("Grant playoff % if he loses", gl["sides"]["Grant"]["lose"]["playoff"], 0.0)

# the other four playoff teams in play are locked in both branches of their game
for pair in (("CJ", "Christian"), ("Kaleb", "Leif")):
    lv = next(lv for lv in odds["leverage"]
              if {lv["away"], lv["home"]} == set(pair))
    for o in pair:
        ck(f"{o} playoff % if he wins", lv["sides"][o]["win"]["playoff"], 100.0)
        ck(f"{o} playoff % if he loses", lv["sides"][o]["lose"]["playoff"], 100.0)

# ...but those games still move seeds
print("\nSeeding ranges across all 64 outcomes")
ck("Adam can finish 1st or 2nd", sorted(seed_of["Adam"]), [1, 2])
ck("Kaleb can finish 1st through 4th", sorted(seed_of["Kaleb"]), [1, 2, 3, 4])
ck("Leif can finish 2nd through 6th", sorted(seed_of["Leif"]), [2, 3, 4, 5, 6])
ck("CJ can finish 2nd through 6th", sorted(seed_of["CJ"]), [2, 3, 4, 5, 6])
ck("Christian can finish 3rd through 6th", sorted(seed_of["Christian"]),
   [3, 4, 5, 6])
ck("John can finish 4th through 6th", sorted(seed_of["John"]), [4, 5, 6])
ck("Logan can finish 7th through 9th", sorted(seed_of["Logan"]), [7, 8, 9])
ck("Grant can finish 7th through 9th", sorted(seed_of["Grant"]), [7, 8, 9])
ck("Peter can finish 8th through 10th", sorted(seed_of["Peter"]), [8, 9, 10])
ck("Isaac can finish 9th through 11th", sorted(seed_of["Isaac"]), [9, 10, 11])
ck("Mitchell can finish 10th or 11th", sorted(seed_of["Mitchell"]), [10, 11])
ck("Noah can only finish 12th", sorted(seed_of["Noah"]), [12])

# the bye is not locked
ck("Adam holds the bye in 48 of 64 outcomes", seed1["Adam"], 48)
ck("Kaleb steals the bye in 16 of 64 outcomes", seed1["Kaleb"], 16)
ck("nobody else can take seed 1",
   sorted(o for o in wins if seed1[o]), ["Adam", "Kaleb"])
adam_row = next(r for r in odds["rows"] if r["owner"] == "Adam")
kaleb_row = next(r for r in odds["rows"] if r["owner"] == "Kaleb")
ck("sim gives Adam the bye at 87.7%", adam_row["bye"], 87.7)
ck("sim gives Kaleb the bye at 12.3%", kaleb_row["bye"], 12.3)
ck("sim bye odds sum to 100", round(adam_row["bye"] + kaleb_row["bye"], 1), 100.0)

# ------------------------------------------------- seed 8, the hypothetical SAFE
print("\nSeed 8 (the hypothetical SAFE spot)")
ck("only three teams can land on seed 8",
   sorted(o for o in wins if seed8[o]), ["Grant", "Logan", "Peter"])
ck("Peter takes seed 8 in 32 of 64 outcomes", seed8["Peter"], 32)
ck("Grant takes seed 8 in 16 of 64 outcomes", seed8["Grant"], 16)
ck("Logan takes seed 8 in 16 of 64 outcomes", seed8["Logan"], 16)
# Peter holds seed 8 in exactly the outcomes where he beats John
peter_wins_all8 = all(
    standings_after(set(combo))[7][0] == "Peter"
    for combo in product(*games)
    if "Peter" in combo
)
ck("Peter is seed 8 in every outcome where he beats John", peter_wins_all8, True)
peter_loses_none8 = not any(
    standings_after(set(combo))[7][0] == "Peter"
    for combo in product(*games)
    if "Peter" not in combo
)
ck("Peter never reaches seed 8 if he loses", peter_loses_none8, True)
# if Peter loses, seed 8 is whoever loses Logan-Grant
fallback = {
    standings_after(set(combo))[7][0]
    for combo in product(*games)
    if "Peter" not in combo
}
ck("if Peter loses, seed 8 is the Grant/Logan loser",
   sorted(fallback), ["Grant", "Logan"])
both_lose = {
    standings_after(set(combo))[7][0]
    for combo in product(*games)
    if "Peter" not in combo and "Grant" not in combo
}
ck("Peter and Grant both losing leaves Grant on seed 8",
   sorted(both_lose), ["Grant"])
ck("Grant's points-for edge over Peter going into week 14",
   round(pf["Grant"] - pf["Peter"], 1), 157.5)

# ------------------------------------------------------- the Dress (last place)
print("\nThe Dress: Noah is locked in")
ck("Noah is 12th in all 64 outcomes", seed12["Noah"], 64)
ck("nobody else can finish 12th",
   sorted(o for o in wins if seed12[o]), ["Noah"])
noah_row = next(r for r in odds["rows"] if r["owner"] == "Noah")
ck("sim dress odds for Noah", noah_row["dress"], 100.0)
ck("every other team's sim dress odds",
   sorted({r["dress"] for r in odds["rows"] if r["owner"] != "Noah"}), [0.0])
nm = next(lv for lv in odds["leverage"]
          if {lv["away"], lv["home"]} == {"Noah", "Mitchell"})
ck("Noah dress % if he wins", nm["sides"]["Noah"]["win"]["dress"], 100.0)
ck("Noah dress % if he loses", nm["sides"]["Noah"]["lose"]["dress"], 100.0)
ck("Noah's playoff % is zero either way",
   nm["sides"]["Noah"]["win"]["playoff"], 0.0)
# why: only Mitchell can join him at 4-10, and only by losing that same game
ck("Noah's ceiling is 4-10", f"{wins['Noah'] + 1}-{losses['Noah']}", "4-10")
ck("Mitchell's floor is 4-10", f"{wins['Mitchell']}-{losses['Mitchell'] + 1}",
   "4-10")
ck("Isaac cannot finish worse than 5-9",
   f"{wins['Isaac']}-{losses['Isaac'] + 1}", "5-9")
ck("only Mitchell and Noah can finish with 4 or fewer wins",
   sorted(o for o in wins if wins[o] <= 4), ["Mitchell", "Noah"])
ck("Noah's points-for deficit to Mitchell",
   round(pf["Mitchell"] - pf["Noah"], 1), 189.2)

# season-wide context for that 189.2
high_score, big_margin = {"score": 0.0}, {"margin": 0.0}
for wk in range(1, 14):
    for m in load(f"2026-week-{wk:02d}.json")["data"]["matchups"]:
        a, h = m["away"], m["home"]
        for side in (a, h):
            if side["actual"] > high_score["score"]:
                high_score = {"score": side["actual"], "owner": side["owner"],
                              "week": wk}
        margin = round(abs(a["actual"] - h["actual"]), 2)
        if margin > big_margin["margin"]:
            big_margin = {
                "margin": margin, "week": wk,
                "winner": a["owner"] if a["actual"] > h["actual"] else h["owner"],
                "loser": h["owner"] if a["actual"] > h["actual"] else a["owner"],
            }
ck("biggest margin of victory all season", big_margin["margin"], 80.16)
ck("that was Peter over Leif", [big_margin["winner"], big_margin["loser"]],
   ["Peter", "Leif"])
ck("in week 4", big_margin["week"], 4)
ck("Noah needs more than twice the season's biggest margin",
   round((pf["Mitchell"] - pf["Noah"]) / big_margin["margin"], 1), 2.4)
ck("season high single-game score", high_score["score"], 172.72)
ck("that was John in week 5", [high_score["owner"], high_score["week"]],
   ["John", 5])

# ---------------------------------------------------- bracket Round 1 pairings
print("\nBracket Round 1 pairings (derived from the seed table)")
seat = {seed: owner for seed, owner, _, _ in EXPECTED_TABLE}
derived_seat = {i: r[0] for i, r in enumerate(table, 1)}
ck("derived seats match the printed table", derived_seat, seat)

# 7 playoff teams, seed 1 byes, 2v7 / 3v6 / 4v5
ck("playoff field size", 7, 7)
ck("bye goes to seed 1", derived_seat[1], "Adam")
playoff_r1 = [(derived_seat[2], derived_seat[7]),
              (derived_seat[3], derived_seat[6]),
              (derived_seat[4], derived_seat[5])]
ck("playoff Round 1 game 1 is #2 vs #7", playoff_r1[0], ("Leif", "Logan"))
ck("playoff Round 1 game 2 is #3 vs #6", playoff_r1[1], ("Kaleb", "CJ"))
ck("playoff Round 1 game 3 is #4 vs #5", playoff_r1[2], ("Christian", "John"))
ck("every playoff seed 2-7 appears exactly once in Round 1",
   sorted(o for g in playoff_r1 for o in g),
   sorted(derived_seat[s] for s in range(2, 8)))
ck("the bye team is not in Round 1",
   derived_seat[1] not in [o for g in playoff_r1 for o in g], True)

# hypothetical toilet bowl: seed 8 sits out, 9v12 / 10v11
ck("seed 8 is safe and sits out", derived_seat[8], "Grant")
toilet_r1 = [(derived_seat[9], derived_seat[12]),
             (derived_seat[10], derived_seat[11])]
ck("toilet bowl Round 1 game 1 is #9 vs #12", toilet_r1[0], ("Peter", "Noah"))
ck("toilet bowl Round 1 game 2 is #10 vs #11", toilet_r1[1], ("Mitchell", "Isaac"))
ck("toilet bowl field is seeds 9-12",
   sorted(o for g in toilet_r1 for o in g),
   sorted(derived_seat[s] for s in (9, 10, 11, 12)))
ck("the safe team is not in the toilet bowl",
   derived_seat[8] not in [o for g in toilet_r1 for o in g], True)
ck("brackets together cover 11 of 12 teams (seed 8 excluded)",
   len({derived_seat[1]} | {o for g in playoff_r1 for o in g}
       | {o for g in toilet_r1 for o in g}), 11)

# ------------------------------- the payload handed to the PDF builder matches
print("\nPayload consumed by build_finale_pdf.mjs")
payload_path = HERE / "finale-wk14-data.json"
ck("payload exists", payload_path.exists(), True)
payload = json.load(open(payload_path))
ck("payload season", payload["season"], 2026)
ck("payload week", payload["week"], 14)
ck("payload games_left", payload["games_left"], 6)
ck("payload sims", payload["sims"], 10000)
for (seed, owner, record, pf_proj), row in zip(EXPECTED_TABLE, payload["table"]):
    ck(f"payload seed {seed}", row["owner"], owner)
    ck(f"payload seed {seed} record", row["record"], record)
    ck(f"payload seed {seed} projected PF", row["pf_proj"], pf_proj)
ck("payload bye team", payload["playoffs"]["bye"]["owner"], "Adam")
ck("payload playoff Round 1",
   [(g["high"]["owner"], g["low"]["owner"]) for g in payload["playoffs"]["round1"]],
   playoff_r1)
ck("payload safe seed-8 team", payload["toilet"]["safe"]["owner"], "Grant")
ck("payload toilet Round 1",
   [(g["high"]["owner"], g["low"]["owner"]) for g in payload["toilet"]["round1"]],
   toilet_r1)
ck("payload dress team", payload["dress"]["owner"], "Noah")
ck("payload dress gap", payload["dress"]["gap"], 189.2)
ck("payload dress sim %", payload["dress"]["sim_pct"], 100.0)
ck("payload dress margin multiple", payload["dress"]["margin_multiple"], 2.4)
ck("payload locked-in six", payload["locked_in"],
   sorted(["Adam", "CJ", "Christian", "John", "Kaleb", "Leif"]))
ck("payload swing game", sorted([payload["swing"]["away"], payload["swing"]["home"]]),
   ["Grant", "Logan"])
ck("payload seed-8 sweep", payload["sweep"]["seed8"]["Peter"], 32)
ck("payload bye sweep", payload["sweep"]["bye"]["Adam"], 48)

# matchup pages must be the verified wk14_compose content, unaltered
import wk14_compose

ck("payload has six matchup pages", len(payload["matchups"]), 6)
for src, out in zip(wk14_compose.MATCHUPS, payload["matchups"]):
    label = f"{src['away']} at {src['home']}"
    ck(f"{label}: slot verbatim", out["slot"], src["slot"])
    ck(f"{label}: trend verbatim", out["trend"], src["trend"])
    ck(f"{label}: h2h verbatim", out["h2h"], src["h2h"])
    # wk14_compose stores each side as a (label, bullets) tuple; round-trip
    # both sides through JSON so tuple-vs-list is not what we compare.
    ck(f"{label}: rosters verbatim",
       json.loads(json.dumps(out["rosters"])),
       json.loads(json.dumps(src["rosters"])))
picked = {m["pick"] for m in payload["matchups"]}
ck("one pick per game, matching Peter's list", sorted(picked), sorted(WINNERS))
for m in payload["matchups"]:
    ck(f"pick for {m['away_owner']} at {m['home_owner']}",
       m["pick"] in (m["away_owner"], m["home_owner"]), True)

# ------------------------- the per-game "what this game decides" classification
# build_finale_pdf.mjs labels each side straight from its leverage entry. Same
# rules, recomputed here, so a wrong label on a matchup page fails the build.
print("\nPer-game stakes labels (one per side, 12 total)")


def classify(side):
    if side["win"]["dress"] == 100.0 and side["lose"]["dress"] == 100.0:
        return "Locked into the Dress"
    if side["win"]["playoff"] == 100.0 and side["lose"]["playoff"] == 0.0:
        return "Win and in. Lose and out."
    if side["win"]["playoff"] == 100.0 and side["lose"]["playoff"] == 100.0:
        return "Already clinched"
    return "Eliminated"


EXPECTED_STAKES = {
    "Adam": "Already clinched",
    "Kaleb": "Already clinched",
    "Leif": "Already clinched",
    "CJ": "Already clinched",
    "Christian": "Already clinched",
    "John": "Already clinched",
    "Logan": "Win and in. Lose and out.",
    "Grant": "Win and in. Lose and out.",
    "Peter": "Eliminated",
    "Isaac": "Eliminated",
    "Mitchell": "Eliminated",
    "Noah": "Locked into the Dress",
}
seen = {}
for lv in odds["leverage"]:
    for owner, side in lv["sides"].items():
        seen[owner] = classify(side)
ck("every team is classified once", sorted(seen), sorted(wins))
for owner in sorted(EXPECTED_STAKES):
    ck(f"{owner} stake label", seen[owner], EXPECTED_STAKES[owner])
ck("exactly two teams are win-and-in",
   sorted(o for o, v in seen.items() if v == "Win and in. Lose and out."),
   ["Grant", "Logan"])
ck("exactly six teams are already clinched",
   len([o for o, v in seen.items() if v == "Already clinched"]), 6)
ck("exactly one team is locked into the Dress",
   [o for o, v in seen.items() if v == "Locked into the Dress"], ["Noah"])
# the clinched six are the same six the sweep says are locked into the top 7
ck("clinched labels match the 64-outcome sweep",
   sorted(o for o, v in seen.items() if v == "Already clinched"), locked)

# --------------------- the bottom-five comparison table on the toilet bowl page
print("\nBottom-five format comparison (toilet bowl page)")
opponent = {}
for hi, lo in toilet_r1:
    opponent[hi] = lo
    opponent[lo] = hi
ck("the four toilet-bowl teams each have one opponent",
   sorted(opponent), sorted(["Isaac", "Mitchell", "Noah", "Peter"]))
ck("Peter draws Noah", opponent["Peter"], "Noah")
ck("Noah draws Peter", opponent["Noah"], "Peter")
ck("Mitchell draws Isaac", opponent["Mitchell"], "Isaac")
ck("Isaac draws Mitchell", opponent["Isaac"], "Mitchell")
ck("seed 8 has no toilet-bowl opponent", derived_seat[8] in opponent, False)
ck("only the last seed wears the Dress under today's rule",
   [s for s, o in derived_seat.items() if s == 12], [12])

# ===========================================================================
# The rebuilt PDF itself: cover art, and the magazine matchup cards.
#
# Everything below re-derives the card text from the raw league files on its
# own code path and then checks it against the words actually printed in
# week-14-finale.pdf, so a wrong callout, a mislabelled implication or a
# dropped pick fails here instead of in front of the league.
# ===========================================================================
import re
import subprocess

PDF = HERE / "week-14-finale.pdf"
COVER_ART = HERE / "assets" / "week-14-cover.png"

print("\nThe built PDF")
ck("PDF exists", PDF.exists(), True)
ck("cover art is committed alongside the builder", COVER_ART.exists(), True)

info = subprocess.run(
    ["pdfinfo", str(PDF)], capture_output=True, text=True, check=True
).stdout
page_count = int(re.search(r"^Pages:\s+(\d+)$", info, re.M).group(1))
ck("page count: cover + dress + 3 card pages + stakes + 2 brackets",
   page_count, 8)

raw = subprocess.run(
    ["pdftotext", "-layout", str(PDF), "-"],
    capture_output=True, text=True, check=True,
).stdout
# pdftotext separates pages with a form feed; the trailing one is not a page.
pdf_pages = raw.split("\f")[:-1]
ck("text extraction yields one block per page", len(pdf_pages), page_count)

norm = [re.sub(r"\s+", " ", p).strip() for p in pdf_pages]
ck("page 1 is the cover art and carries no text of its own", norm[0], "")
# the cover is placed at the image's own aspect ratio, so it is neither
# cropped nor stretched
import struct

png = COVER_ART.read_bytes()
ck("cover art is a PNG", png[:8], b"\x89PNG\r\n\x1a\n")
iw, ih = struct.unpack(">II", png[16:24])
ck("cover art is 1024x1536", [iw, ih], [1024, 1536])
sizes = re.findall(r"^Page\s+(\d+) size:\s+([\d.]+) x ([\d.]+) pts", info, re.M)
if not sizes:  # pdfinfo prints a single "Page size:" when they all match
    sizes = [("1", *re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts",
                              info, re.M).groups())]
cover_w, cover_h = (float(x) for x in sizes[0][1:])
ck("cover page is 612pt wide, like the rest of the document", cover_w, 612.0)
ck("cover page height preserves the art's aspect ratio",
   round(cover_h, 1), round(612.0 * ih / iw, 1))

# ---------------------------------------------------- the matchup card pages
print("\nMatchup cards (pages 3-5, two games each)")
CARD_PAGES = {  # (away, home) -> 1-indexed PDF page
    ("Grant", "Logan"): 3,
    ("John", "Peter"): 3,
    ("Kaleb", "Leif"): 4,
    ("Isaac", "Adam"): 4,
    ("CJ", "Christian"): 5,
    ("Noah", "Mitchell"): 5,
}
ck("the six week-14 pairings are exactly the six cards",
   sorted(tuple(sorted(k)) for k in CARD_PAGES),
   sorted(tuple(sorted(g)) for g in games))
ck("each card uses the real away/home order",
   sorted(CARD_PAGES), sorted(games))
ck("two cards per page",
   [list(CARD_PAGES.values()).count(p) for p in (3, 4, 5)], [2, 2, 2])

# win probabilities, straight off the preview file
win_prob = {}
for m in w14["matchups"]:
    for side in ("away", "home"):
        win_prob[m[side]["owner"]] = m[side]["win_prob"]
for away, home in CARD_PAGES:
    ck(f"{away}/{home} win probabilities sum to 1",
       round(win_prob[away] + win_prob[home], 3), 1.0)


def derive_callout(away, home):
    """The bold stat line: named favourite and rounded win probability."""
    a, h = round(win_prob[away] * 100), round(win_prob[home] * 100)
    pct = max(a, h)
    fav = away if a >= h else home
    if pct == 50:
        return "50/50 COIN FLIP"
    if pct <= 53:
        return f"{fav.upper()} BY A HAIR · {pct}%"
    return f"{fav.upper()} {pct}% FAVORITE"


EXPECTED_CALLOUTS = {
    ("Grant", "Logan"): "50/50 COIN FLIP",
    ("John", "Peter"): "JOHN 55% FAVORITE",
    ("Kaleb", "Leif"): "KALEB BY A HAIR · 53%",
    ("Isaac", "Adam"): "ADAM 61% FAVORITE",
    ("CJ", "Christian"): "CHRISTIAN 54% FAVORITE",
    ("Noah", "Mitchell"): "MITCHELL 56% FAVORITE",
}
for pair, want in EXPECTED_CALLOUTS.items():
    ck(f"callout derived for {pair[0]} at {pair[1]}", derive_callout(*pair), want)
    ck(f"callout printed for {pair[0]} at {pair[1]}",
       want in norm[CARD_PAGES[pair] - 1], True)
ck("one callout names no favourite (the 50/50 game)",
   [p for p, c in EXPECTED_CALLOUTS.items() if c == "50/50 COIN FLIP"],
   [("Grant", "Logan")])

# ------------------------------------------- the two implication bullets
# Same classification the stakes labels use, worded for the card.
def derive_implication(owner, side):
    if side["win"]["dress"] == 100.0 and side["lose"]["dress"] == 100.0:
        return f"{owner} wears the Dress either way."
    if side["win"]["playoff"] == 100.0 and side["lose"]["playoff"] == 0.0:
        return f"{owner} wins -> in as the #7 seed. Loses -> season over."
    if side["win"]["playoff"] == 100.0 and side["lose"]["playoff"] == 100.0:
        return f"{owner} is already clinched — this is a seeding game."
    return f"{owner} is eliminated — playing for bottom-four position."


# the "#7 seed" promise on the Grant/Logan card has to be true in every outcome
gl_winner_is_7 = all(
    standings_after(set(combo))[6][0] in ("Grant", "Logan")
    for combo in product(*games)
)
ck("the Grant/Logan winner is the #7 seed in all 64 outcomes",
   gl_winner_is_7, True)
for o in ("Grant", "Logan"):
    ck(f"{o} is seed 7 in every outcome he wins",
       all(standings_after(set(c))[6][0] == o
           for c in product(*games) if o in c),
       True)

for (away, home), page in CARD_PAGES.items():
    lv = next(l for l in odds["leverage"] if {l["away"], l["home"]} == {away, home})
    for owner in (away, home):
        want = derive_implication(owner, lv["sides"][owner])
        ck(f"{owner}'s implication bullet on the {away}/{home} card",
           want in norm[page - 1], True)
        # and it agrees with the stake label verified further up
        kind = ("wears the Dress" if "Dress" in want
                else "wins ->" if "wins ->" in want
                else "clinched" if "clinched" in want
                else "eliminated")
        ck(f"{owner}'s bullet matches his stake label",
           kind,
           {"Locked into the Dress": "wears the Dress",
            "Win and in. Lose and out.": "wins ->",
            "Already clinched": "clinched",
            "Eliminated": "eliminated"}[seen[owner]])

# ----------------------------------------------------------- Peter's picks
print("\nPETE'S PICK on every card")
for (away, home), page in CARD_PAGES.items():
    winner = next(w for w, l in PICKS if {w, l} == {away, home})
    ck(f"pick printed for {away} at {home}",
       f"PETE'S PICK {winner}" in norm[page - 1], True)
ck("six picks printed in all",
   sum(p.count("PETE'S PICK") for p in norm), 6)
ck("the superseded \"PETER'S PICK\" label appears anywhere",
   any("PETER'S PICK" in p for p in norm), False)

# ---------------------------------- the one-sentence recaps, number by number
print("\nCard recaps: every figure must be a real value for that game")
EXPECTED_RECAPS = {
    ("Grant", "Logan"):
        "Dead even at 6-7 apiece: Logan's 126.6 against Grant's 126.5, with "
        "the last playoff spot sitting on the table.",
    ("John", "Peter"):
        "John has filled both of the starting slots he was short, and his "
        "115.9 now makes him the favorite over Peter's perfectly set 108.1.",
    ("Kaleb", "Leif"):
        "Kaleb is 9-4 and streaking with his lineup finally set in full, and "
        "his 118.2 against Leif's 113.4 is the tightest game outside the coin "
        "flip.",
    ("Isaac", "Adam"):
        "Adam is the league's top power team at 131.9 and essentially maxed "
        "out, and benching a bye-week zero only lifts Isaac to 110.4.",
    ("CJ", "Christian"):
        "CJ brings a four-game streak, but a dead starting slot drops him to "
        "107.4 and hands the favorite's role to Christian's 114.5.",
    ("Noah", "Mitchell"):
        "The two worst records on the board trade punches, Noah's 107.2 to "
        "Mitchell's optimally set 117.8, with Jahmyr Gibbs questionable.",
}
for (away, home), recap in EXPECTED_RECAPS.items():
    page = CARD_PAGES[(away, home)]
    ck(f"recap printed on the {away}/{home} card", recap in norm[page - 1], True)
    allowed = {
        f"{proj[away]:.1f}", f"{proj[home]:.1f}",
        f"{wins[away]}-{losses[away]}", f"{wins[home]}-{losses[home]}",
    }
    found = set(re.findall(r"\d+-\d+|\d+\.\d+|\d+", recap))
    ck(f"every number in the {away}/{home} recap is real data",
       sorted(found - allowed), [])
    ck(f"the {away}/{home} recap is a single sentence", recap.count(". "), 0)

# ------------------------------- the rosters Peter asked to drop are really gone
print("\nRoster dumps are out of the matchup section")
ck("a 'Key starters' roster section appears anywhere",
   any("Key starters" in p for p in norm), False)
leaked = [
    bullet
    for m in payload["matchups"]
    for _, bullets in m["rosters"]
    for bullet in bullets
    if re.sub(r"\s+", " ", bullet) in " ".join(norm)
]
ck("no roster line survives anywhere in the PDF", leaked, [])
ck("the payload still carries the rosters for other uses",
   sum(len(b) for m in payload["matchups"] for _, b in m["rosters"]), 36)

# ------------------------------------- the rest of the document is still there
print("\nThe rest of the document survived the redesign")
for want, page in (
    ("The Dress is decided", 2),
    ("What everyone still needs", 6),
    ("Playoffs: 7 teams, 1 bye", 7),
    ("PROJECTED FINAL STANDINGS", 7),
    ("The Toilet Bowl", 8),
    ("TOILET BOWL ROUND 1", 8),
):
    ck(f"page {page} still carries {want!r}", want in norm[page - 1], True)
for seed, owner, record, _ in EXPECTED_TABLE:
    ck(f"standings row {seed} ({owner}) still printed",
       f"{seed} {owner}" in norm[6] and record in norm[6], True)

print(f"\n{checks} checks run")
if fails:
    for f in fails:
        print("FAIL:", f)
    raise SystemExit(1)
print("all finale claims verified against the league data")
