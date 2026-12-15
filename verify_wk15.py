#!/usr/bin/env python3
"""Re-derive every factual claim in the Week 15 outline from the league data.

Covers both halves of the build:

  * the new whole-season look-back (`SEASON[15]` in build.py) — blowouts,
    photo finishes, high/low scores, swings, volatility, the full 2026 trade
    ledger and the production each side of every deal actually produced;
  * the normal Week 15 playoff content in `wk15_compose.py` — seeds, win
    probabilities, projections, lineup optimality, injuries, head-to-heads,
    the Regular-Season Receipts and the Wild Card spotlight.

Nothing here imports the builder's arithmetic: every number is recomputed from
`players-league/tools/data/2026-week-01 .. 2026-week-14.json`, the Week 15
preview, the power board, the draft board, the trade ledger and
`players-league/js/{teams-data,records}.js`. The outline's own values are read
back out of `build.py` / `wk15_compose.py` as plain data and compared.

Run it before pushing the tab; it exits non-zero on any mismatch.

    python3 verify_wk15.py
"""
import json, pathlib, re, statistics, collections, datetime, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LG = pathlib.Path.home() / "repos/players-league"
DATA = LG / "tools/data"
fails, checks = [], 0


def ck(label, got, want, tol=0.05):
    global checks
    checks += 1
    ok = (abs(got - want) <= tol) if isinstance(want, (int, float)) and \
         isinstance(got, (int, float)) and not isinstance(want, bool) \
         else (got == want)
    if not ok:
        fails.append(f"{label}: derived {got!r}, outline says {want!r}")
    print(f"  {'ok ' if ok else 'FAIL'} {label}: {got!r}")


def has(label, haystack, needle):
    """The outline text must actually contain this derived string."""
    global checks
    checks += 1
    ok = needle in haystack
    if not ok:
        fails.append(f"{label}: outline text is missing {needle!r}")
    print(f"  {'ok ' if ok else 'FAIL'} {label}: {needle!r} present")


def load(name):
    return json.load(open(DATA / name))


# ------------------------------------------------------------------ the data
DOCS = {w: load(f"2026-week-{w:02d}.json") for w in range(1, 15)}
GEN = {w: datetime.datetime.fromisoformat(DOCS[w]["generated"])
            .replace(tzinfo=datetime.timezone.utc) for w in range(1, 15)}
PREVIEW = load("2026-week-15-preview.json")["data"]
BOARD = load("2026-power-week-14.json")["board"]
DRAFT = {p["name"]: p for p in load("2026-draft-board.json")["picks"]}
LEDGER = load("2026-trades.json")

GAMES, SCORES = [], []
BYOWNER = collections.defaultdict(dict)
PLAYER_WK = collections.defaultdict(dict)       # name -> {week: actual}
PLAYER_OWNER = collections.defaultdict(dict)    # name -> {week: owner}
PLAYER_START = collections.defaultdict(dict)    # name -> {week: started?}
for w, doc in DOCS.items():
    for m in doc["data"]["matchups"]:
        a, h = m["away"], m["home"]
        GAMES.append(dict(week=w, aw=a["owner"], at=a["team"], ap=a["actual"],
                          hw=h["owner"], ht=h["team"], hp=h["actual"],
                          margin=round(abs(a["actual"] - h["actual"]), 2),
                          tot=round(a["actual"] + h["actual"], 2)))
        for t in (a, h):
            SCORES.append(dict(week=w, owner=t["owner"], team=t["team"],
                               actual=t["actual"], proj=t["projected"]))
            BYOWNER[t["owner"]][w] = t["actual"]
            for p in t["players"]:
                PLAYER_WK[p["name"]][w] = p["actual"]
                PLAYER_OWNER[p["name"]][w] = t["owner"]
                PLAYER_START[p["name"]][w] = bool(p.get("started"))

WIDEST = sorted(GAMES, key=lambda g: -g["margin"])
TIGHTEST = sorted(GAMES, key=lambda g: g["margin"])
HIGH = sorted(SCORES, key=lambda s: -s["actual"])
LOW = sorted(SCORES, key=lambda s: s["actual"])

# --------------------------------------------------- the outline's own values
import build                                     # noqa: E402
import wk15_compose as WK                        # noqa: E402

S = build.SEASON[15]
SEASON_TEXT = json.dumps(S, ensure_ascii=False)
WK15_TEXT = json.dumps([WK.AWARDS, WK.HOT_SEAT, WK.TOTW_META, WK.TOTW_ROSTER,
                        WK.IMPACT, WK.MATCHUPS, WK.LOCK], ensure_ascii=False)

print("Source data completeness")
ck("weekly result files loaded", sorted(DOCS), list(range(1, 15)))
ck("games played", len(GAMES), 84)
ck("team-weeks", len(SCORES), 168)
ck("distinct owners", len({s["owner"] for s in SCORES}), 12)
# Summed weekly actuals must equal the standings' points-for, or a week is
# missing/duplicated and every superlative below is built on sand.
pf = collections.defaultdict(float)
for s in SCORES:
    pf[s["owner"]] += s["actual"]
first = {t["owner"].split()[0] if t["owner"] != "Cj Woda" else "CJ": t
         for t in PREVIEW["standings"]}
drift = max(abs(pf[o] - first[o]["pf"]) for o in pf if o in first)
ck("max PF drift vs standings (rounding only)", round(drift, 2) <= 0.05, True)

# ------------------------------------------------------------------ blowouts
print("\nSeason superlatives — margins")
top = WIDEST[0]
ck("widest game is Week 4", top["week"], 4)
ck("widest margin", top["margin"], 80.16)
ck("widest game winner", top["hw"] if top["hp"] > top["ap"] else top["aw"], "Peter")
ck("widest game loser", top["aw"] if top["hp"] > top["ap"] else top["hw"], "Leif")
ck("Peter's Week 4 score", max(top["ap"], top["hp"]), 162.98)
ck("Leif's Week 4 score", min(top["ap"], top["hp"]), 82.82)
ck("Week 4 was Peter's best week", max(BYOWNER["Peter"].values()), 162.98)

second = WIDEST[1]
ck("second-widest game is Week 2", second["week"], 2)
ck("second-widest margin", second["margin"], 77.16)
ck("second-widest winner is Leif",
   second["aw"] if second["ap"] > second["hp"] else second["hw"], "Leif")
ck("Leif's Week 2 score", max(second["ap"], second["hp"]), 163.52)
ck("Logan's Week 2 score", min(second["ap"], second["hp"]), 86.36)
ck("games decided by more than 50", sum(1 for g in GAMES if g["margin"] > 50), 12)
ck("average margin (1dp)", round(sum(g["margin"] for g in GAMES) / len(GAMES), 1), 26.4)

print("\nSeason superlatives — photo finishes")
tight = TIGHTEST[0]
ck("tightest game is Week 13", tight["week"], 13)
ck("tightest margin", tight["margin"], 0.28)
ck("tightest winner is CJ", tight["hw"] if tight["hp"] > tight["ap"] else tight["aw"], "CJ")
ck("CJ's Week 13 score", max(tight["ap"], tight["hp"]), 91.76)
ck("Leif's Week 13 score", min(tight["ap"], tight["hp"]), 91.48)
ck("exact ties all season", sum(1 for g in GAMES if g["margin"] == 0), 0)
ck("games inside two points", sum(1 for g in GAMES if g["margin"] < 2), 9)

third = TIGHTEST[2]
ck("third-tightest game is Week 14", third["week"], 14)
ck("third-tightest margin", third["margin"], 0.84)
ck("Grant beat Logan there",
   (third["aw"] if third["ap"] > third["hp"] else third["hw"],
    third["hw"] if third["ap"] > third["hp"] else third["aw"]), ("Grant", "Logan"))
ck("Grant's Week 14 score", max(third["ap"], third["hp"]), 123.62)
ck("Logan's Week 14 score", min(third["ap"], third["hp"]), 122.78)
# Both walked in at 6-7, and it decided the last seed.
rec_through_13 = {}
for o, d in BYOWNER.items():
    wins = 0
    for g in GAMES:
        if g["week"] > 13:
            continue
        if g["aw"] == o and g["ap"] > g["hp"]:
            wins += 1
        if g["hw"] == o and g["hp"] > g["ap"]:
            wins += 1
    rec_through_13[o] = (wins, 13 - wins)
ck("Grant was 6-7 through Week 13", rec_through_13["Grant"], (6, 7))
ck("Logan was 6-7 through Week 13", rec_through_13["Logan"], (6, 7))

print("\nSeason superlatives — high and low water marks")
ck("highest score of the season", HIGH[0]["actual"], 172.72)
ck("highest score is John's", HIGH[0]["owner"], "John")
ck("highest score week", HIGH[0]["week"], 5)
_rec_src = (LG / "js/records.js").read_text()
_rec = json.loads(_rec_src[_rec_src.index("{"):_rec_src.rindex("};") + 1])
ck("172.72 is John's career best",
   (_rec["weekly"]["John Lundquist"]["highest"]["score"],
    _rec["weekly"]["John Lundquist"]["highest"]["week"],
    _rec["weekly"]["John Lundquist"]["highest"]["year"]), (172.72, 5, 2026))
ck("John's Week 5 projection", HIGH[0]["proj"], 138.3)
ck("lowest score of the season", LOW[0]["actual"], 62.74)
ck("lowest score is Kaleb's", LOW[0]["owner"], "Kaleb")
ck("lowest score week", LOW[0]["week"], 8)
ck("second-lowest score is Leif's", (LOW[1]["owner"], LOW[1]["actual"]), ("Leif", 64.66))
ck("both lows were the same game",
   any(g["week"] == 8 and {g["aw"], g["hw"]} == {"Leif", "Kaleb"} for g in GAMES), True)
low_game = sorted(GAMES, key=lambda g: g["tot"])
ck("lowest-scoring game combined", low_game[0]["tot"], 127.40)
ck("lowest-scoring game is that Week 8 one", low_game[0]["week"], 8)
ck("gap to the next-lowest game", round(low_game[1]["tot"] - low_game[0]["tot"], 2), 21.80)
# Fewest points in a win.
wins = []
for g in GAMES:
    if g["ap"] > g["hp"]:
        wins.append((g["ap"], g["aw"], g["week"]))
    else:
        wins.append((g["hp"], g["hw"], g["week"]))
wins.sort()
ck("fewest points in a win", wins[0][:2], (64.66, "Leif"))
# Weekly high/low score counts.
hi_ct, lo_ct = collections.Counter(), collections.Counter()
for w in range(1, 15):
    wk = {s["owner"]: s["actual"] for s in SCORES if s["week"] == w}
    hi_ct[max(wk, key=wk.get)] += 1
    lo_ct[min(wk, key=wk.get)] += 1
ck("John leads the league in weekly highs", hi_ct.most_common(1)[0], ("John", 3))
ck("Kaleb's weekly-low count", lo_ct["Kaleb"], 3)
ck("Kaleb's weekly-high count", hi_ct["Kaleb"], 0)
ck("Peter's weekly-low count", lo_ct["Peter"], 4)
ck("Noah's weekly-low count", lo_ct["Noah"], 4)

print("\nSeason superlatives — swings, volatility, projections")
swings = []
for o, d in BYOWNER.items():
    for w in range(1, 14):
        if w in d and w + 1 in d:
            swings.append((round(d[w + 1] - d[w], 2), o, w))
up, down = max(swings), min(swings)
ck("biggest week-to-week jump", up[0], 81.48)
ck("biggest jump is Leif's", up[1], "Leif")
ck("biggest jump spans Weeks 4-5", up[2], 4)
ck("Leif Week 5 score", BYOWNER["Leif"][5], 164.30)
ck("steepest fall", down[0], -77.74)
ck("steepest fall is John's", down[1], "John")
ck("John Week 1 score", BYOWNER["John"][1], 159.46)
ck("John Week 2 score", BYOWNER["John"][2], 81.72)

sd = {o: round(statistics.pstdev(list(d.values())), 2) for o, d in BYOWNER.items()}
rng = {o: round(max(d.values()) - min(d.values()), 2) for o, d in BYOWNER.items()}
ck("most volatile team", max(sd, key=sd.get), "Leif")
ck("Leif standard deviation", sd["Leif"], 27.62)
ck("widest range belongs to Leif", max(rng, key=rng.get), "Leif")
ck("Leif range", rng["Leif"], 99.64)
ck("Leif low score", min(BYOWNER["Leif"].values()), 64.66)
ck("steadiest team is Isaac, not Christian", min(sd, key=sd.get), "Isaac")
ck("Isaac standard deviation", sd["Isaac"], 15.97)
ck("Christian is second-steadiest",
   sorted(sd, key=sd.get)[1], "Christian")
ck("Christian standard deviation", sd["Christian"], 17.27)
ck("Christian has the league's highest floor",
   max(BYOWNER, key=lambda o: min(BYOWNER[o].values())), "Christian")
ck("Christian's floor", min(BYOWNER["Christian"].values()), 103.14)
# Leif owns the widest, second-widest and tightest games of the season.
ck("Leif in the widest game", "Leif" in (WIDEST[0]["aw"], WIDEST[0]["hw"]), True)
ck("Leif in the second-widest game", "Leif" in (WIDEST[1]["aw"], WIDEST[1]["hw"]), True)
ck("Leif in the tightest game", "Leif" in (TIGHTEST[0]["aw"], TIGHTEST[0]["hw"]), True)

vs_proj = sorted(SCORES, key=lambda s: -(s["actual"] - s["proj"]))
best, worst = vs_proj[0], vs_proj[-1]
ck("biggest beat on projection", round(best["actual"] - best["proj"], 2), 56.70)
ck("biggest beat is CJ's", (best["owner"], best["week"]), ("CJ", 12))
ck("CJ Week 12 score / projection", (best["actual"], best["proj"]), (166.40, 109.7))
ck("worst miss", round(worst["actual"] - worst["proj"], 2), -49.12)
ck("worst miss is Peter's", (worst["owner"], worst["week"]), ("Peter", 6))
ck("Peter Week 6 score / projection", (worst["actual"], worst["proj"]), (69.78, 118.9))

losses = []
for g in GAMES:
    if g["ap"] > g["hp"]:
        losses.append((g["hp"], g["hw"], g["week"]))
    else:
        losses.append((g["ap"], g["aw"], g["week"]))
losses.sort(reverse=True)
ck("most points in a loss", losses[0][:2], (152.88, "Christian"))
ck("most points in a loss was Week 14", losses[0][2], 14)
high_game = sorted(GAMES, key=lambda g: -g["tot"])[0]
ck("highest-scoring game combined", high_game["tot"], 315.26)
ck("highest-scoring game is CJ/Christian Week 14",
   (high_game["week"], {high_game["aw"], high_game["hw"]}), (14, {"CJ", "Christian"}))

# --------------------------------------------------------------- trade ledger
print("\nTrade ledger — count and season filter")
dates = [datetime.datetime.fromisoformat(t["date"]) for t in LEDGER]
ck("raw ledger entries", len(LEDGER), 11)
# The filter, stated out loud: the 2026 NFL season runs Sept 2026 -> Feb 2027.
lo_b = datetime.datetime(2026, 9, 1, tzinfo=datetime.timezone.utc)
hi_b = datetime.datetime(2027, 3, 1, tzinfo=datetime.timezone.utc)
in_season = [t for t, d in zip(LEDGER, dates) if lo_b <= d < hi_b]
ck("entries inside the 2026-09-01 .. 2027-03-01 window", len(in_season), 11)
ck("entries outside it", len(LEDGER) - len(in_season), 0)
ck("earliest trade date", min(dates).date().isoformat(), "2026-09-24")
ck("latest trade date", max(dates).date().isoformat(), "2026-12-02")
has("lead names the eleven", SEASON_TEXT, "eleven trades")
has("lead states the date window", SEASON_TEXT,
    "between September 24 and December 2, 2026")

involved = collections.Counter()
for t in LEDGER:
    for o in t["sides"]:
        involved[o] += 1
ck("most trades by one owner", involved.most_common(1)[0][1], 4)
ck("owners with four trades", sorted(o for o, n in involved.items() if n == 4),
   ["Logan", "Noah"])
ck("Kaleb's trade count", involved["Kaleb"], 0)
ck("Christian's trade count", involved["Christian"], 0)


def eff_week(dt):
    """First league week whose recap had not been generated when this posted."""
    for w in range(1, 15):
        if dt < GEN[w]:
            return w
    return 15


def acquired_points(owner, players, week):
    """Points these players scored while on `owner`'s roster from `week` on."""
    tot, started, spans = 0.0, 0.0, {}
    for p in players:
        n = p["name"]
        wks = [w for w in PLAYER_WK[n] if w >= week and PLAYER_OWNER[n].get(w) == owner]
        tot += sum(PLAYER_WK[n][w] for w in wks)
        started += sum(PLAYER_WK[n][w] for w in wks if PLAYER_START[n][w])
        spans[n] = (round(sum(PLAYER_WK[n][w] for w in wks), 1), len(wks))
    return round(tot, 1), round(started, 1), spans


print("\nTrade ledger — per-deal production, as printed in the table")
rows = S["trades"]["rows"]
ck("table rows match the ledger length", len(rows), len(LEDGER))
for i, (t, d) in enumerate(zip(LEDGER, dates)):
    ew = eff_week(d)
    owners = list(t["sides"])
    tots = {o: acquired_points(o, t["sides"][o]["players"], ew)[0] for o in owners}
    lead, trail = sorted(owners, key=lambda o: -tots[o])
    want_wk, want_who, want_got, want_since = rows[i]
    ck(f"row {i+1} effective week", str(ew), want_wk)
    ck(f"row {i+1} owners", f"{owners[0]} ↔ {owners[1]}", want_who)
    got = " · ".join(
        f'{o}: ' + ", ".join(p["name"] for p in t["sides"][o]["players"])
        for o in owners)
    ck(f"row {i+1} who got what", got, want_got)
    ck(f"row {i+1} production since",
       f"{lead} {tots[lead]:.1f} — {trail} {tots[trail]:.1f}", want_since)

print("\nTrade ledger — the three re-graded deals")
# 1. Mitchell <-> Peter, Week 3.
t1, d1 = LEDGER[0], dates[0]
ck("deal 1 effective week", eff_week(d1), 3)
ck("deal 1 ledger grade", t1["grade"], "EVEN")
ck("deal 1 value margin", t1["margin"], 1.3)
ck("deal 1 is the tightest valuation of the year",
   min(x["margin"] for x in LEDGER), 1.3)
m_tot, m_started, m_spans = acquired_points("Mitchell", t1["sides"]["Mitchell"]["players"], 3)
p_tot, _, p_spans = acquired_points("Peter", t1["sides"]["Peter"]["players"], 3)
ck("Dak Prescott for Mitchell", m_spans["Dak Prescott"][0], 227.0)
ck("every Dak point for Mitchell came from the starting lineup",
   round(sum(PLAYER_WK["Dak Prescott"][w] for w in PLAYER_WK["Dak Prescott"]
             if w >= 3 and PLAYER_OWNER["Dak Prescott"][w] == "Mitchell"
             and PLAYER_START["Dak Prescott"][w]), 1), 227.0)
ck("Dak was benched once, in Week 14, for 0.0",
   [w for w in sorted(PLAYER_WK["Dak Prescott"])
    if w >= 3 and PLAYER_OWNER["Dak Prescott"][w] == "Mitchell"
    and not PLAYER_START["Dak Prescott"][w]], [14])
ck("and scored nothing that week", PLAYER_WK["Dak Prescott"][14], 0.0)
ck("Dak weeks on Mitchell's roster", m_spans["Dak Prescott"][1], 12)
ck("Jordan Mason for Mitchell", m_spans["Jordan Mason"][0], 61.6)
ck("Mitchell's side total", m_tot, 288.6)
ck("Josh Jacobs for Peter", p_spans["Josh Jacobs"][0], 43.8)
ck("Josh Jacobs weeks on Peter's roster", p_spans["Josh Jacobs"][1], 9)
ck("Chris Brooks snapshots after the deal", p_spans["Chris Brooks"][1], 0)
ck("Peter's side total", p_tot, 43.8)
ck("Mitchell's production edge", round(m_tot - p_tot, 1), 244.8)
edges = []
for t, d in zip(LEDGER, dates):
    ew = eff_week(d)
    v = [acquired_points(o, t["sides"][o]["players"], ew)[0] for o in t["sides"]]
    edges.append(round(abs(v[0] - v[1]), 1))
ck("that is the biggest production gap of any 2026 trade", max(edges), 244.8)
ck("Mitchell missed the playoffs", first["Mitchell"]["record"], "5-9")
ck("Peter missed the playoffs", first["Peter"]["record"], "6-8")

# 2. CJ <-> Logan, Week 5 — the one the show graded backwards.
t5, d5 = LEDGER[4], dates[4]
ck("deal 5 effective week", eff_week(d5), 5)
ck("deal 5 ledger grade", t5["grade"], "ROBBERY")
ck("deal 5 ledger winner", t5["winner"], "Logan")
ck("deal 5 value margin", t5["margin"], 55.7)
l_tot, l_started, l_spans = acquired_points("Logan", t5["sides"]["Logan"]["players"], 5)
c_tot, _, c_spans = acquired_points("CJ", t5["sides"]["CJ"]["players"], 5)
ck("Joe Burrow for Logan", l_spans["Joe Burrow"][0], 219.6)
ck("every Burrow point was started",
   round(sum(PLAYER_WK["Joe Burrow"][w] for w in PLAYER_WK["Joe Burrow"]
             if w >= 5 and PLAYER_OWNER["Joe Burrow"][w] == "Logan"
             and PLAYER_START["Joe Burrow"][w]), 1), 219.6)
ck("Zach Charbonnet for Logan", l_spans["Zach Charbonnet"][0], 78.3)
ck("Logan's side total", l_tot, 297.9)
ck("CJ's side total", c_tot, 135.7)
ck("Jalen Hurts weeks on CJ's roster", c_spans["Jalen Hurts"][1], 2)
ck("Logan's production edge", round(l_tot - c_tot, 1), 162.2)
# The Week 5 outline's own grades, read straight out of build.TRADES.
wk5 = {ow: g for label, who, gets, grades, take in build.TRADES[5]["deals"]
       if label == "Trade 3" for ow, g in grades}
ck("Week 5 outline graded CJ", wk5.get("CJ"), "A")
ck("Week 5 outline graded Logan", wk5.get("Logan"), "D")
ck("Week 5 outline called CJ the day's winner",
   build.TRADES[5]["day"][0][0], "CJ")

# 3. Isaac <-> Logan, Week 5 — the four-hour DK.
t3, d3 = LEDGER[2], dates[2]
ck("deal 3 effective week", eff_week(d3), 5)
ck("deal 3 ledger grade", t3["grade"], "CLEAR WIN")
ck("deal 3 ledger winner", t3["winner"], "Logan")
ck("deal 3 value margin", t3["margin"], 21.1)
i_tot, _, i_spans = acquired_points("Isaac", t3["sides"]["Isaac"]["players"], 5)
l3_tot, _, l3_spans = acquired_points("Logan", t3["sides"]["Logan"]["players"], 5)
ck("Saquon Barkley for Isaac", i_spans["Saquon Barkley"][0], 79.8)
ck("J.K. Dobbins for Isaac", i_spans["J.K. Dobbins"][0], 52.5)
ck("Isaac's side total", i_tot, 132.3)
ck("DK Metcalf for Logan", l3_spans["DK Metcalf"][0], 0.0)
ck("DK weeks on Logan's roster", l3_spans["DK Metcalf"][1], 0)
ck("Jaylen Warren for Logan", l3_spans["Jaylen Warren"][0], 98.6)
ck("Warren weeks on Logan's roster", l3_spans["Jaylen Warren"][1], 7)
ck("Logan's side total", l3_tot, 98.6)
ck("Isaac's production edge", round(i_tot - l3_tot, 1), 33.7)
# Logan flipped DK to CJ in the same cycle, which is why his return is zero.
ck("DK moved on to CJ in Week 5",
   PLAYER_OWNER["DK Metcalf"].get(5), "CJ")
wk5_t1 = {ow: g for label, who, gets, grades, take in build.TRADES[5]["deals"]
          if label == "Trade 1" for ow, g in grades}
ck("Week 5 outline graded Isaac", wk5_t1.get("Isaac"), "A−")
ck("Week 5 outline graded Logan on that one", wk5_t1.get("Logan"), "C")

# ------------------------------------------------------------- seeds and race
print("\nPlayoff field and seeding")
# League rules, from players-league/tools/odds.py.
odds_src = (LG / "tools/odds.py").read_text()
ck("PLAYOFF_TEAMS in the league's own code",
   int(re.search(r"PLAYOFF_TEAMS = (\d+)", odds_src).group(1)), 7)
ck("BYES in the league's own code",
   int(re.search(r"BYES = (\d+)", odds_src).group(1)), 1)


def wl(rec):
    w, l = rec.split("-")
    return int(w), int(l)


seeded = sorted(PREVIEW["standings"],
                key=lambda t: (-wl(t["record"])[0], -t["pf"]))
seeds = [(t["owner"].split()[0] if t["owner"] != "Cj Woda" else "CJ",
          t["record"]) for t in seeded]
ck("final seeds 1-7", seeds[:7],
   [("Adam", "10-4"), ("Kaleb", "10-4"), ("CJ", "9-5"), ("John", "8-6"),
    ("Leif", "8-6"), ("Christian", "7-7"), ("Grant", "7-7")])
ck("Adam outranks Kaleb on points for",
   (first["Adam"]["pf"], first["Kaleb"]["pf"]), (1890.5, 1531.3))
# The three bracket games must be 2v7, 3v6, 4v5.
seed_of = {o: i + 1 for i, (o, _) in enumerate(seeds)}
pairs = sorted(tuple(sorted((seed_of[m["away"]["owner"]], seed_of[m["home"]["owner"]])))
               for m in PREVIEW["matchups"])
ck("bracket pairings", pairs, [(2, 7), (3, 6), (4, 5)])
ck("Adam has the bye", seed_of["Adam"], 1)
pv_owners = {m[s]["owner"] for m in PREVIEW["matchups"] for s in ("away", "home")}
ck("six owners actually playing", len(pv_owners), 6)
ck("games in the Week 15 preview", len(PREVIEW["matchups"]), 3)

print("\nRace bullets")
row = {r["owner"]: r for r in BOARD["rows"]}
ck("Christian is power #1", row["Christian"]["rank"], 1)
ck("Christian all-play", row["Christian"]["allplay"], [106, 48, 0])
ck("Christian all-play pct", row["Christian"]["allplay_pct"], 68.8)
ck("Christian all-play is the league's best",
   max(r["allplay_pct"] for r in BOARD["rows"]), 68.8)
ck("Christian points for", row["Christian"]["pf"], 1823.3)
ck("Christian PF rank", row["Christian"]["ranks"]["pf"], "2nd of 12")
ck("Christian luck", row["Christian"]["luck"], -2.6)
ck("Christian luck is worst of twelve", row["Christian"]["ranks"]["luck"], "12th of 12")
ck("Kaleb points for", row["Kaleb"]["pf"], 1531.3)
ck("Kaleb PF rank", row["Kaleb"]["ranks"]["pf"], "10th of 12")
ck("Kaleb has the fewest PF of the seven playoff teams",
   min(first[o]["pf"] for o, _ in seeds[:7]), 1531.3)
ck("Kaleb all-play", row["Kaleb"]["allplay"], [69, 85, 0])
ck("Kaleb all-play pct", row["Kaleb"]["allplay_pct"], 44.8)
ck("Kaleb luck", row["Kaleb"]["luck"], 3.7)
ck("Kaleb luck is the league's best", max(r["luck"] for r in BOARD["rows"]), 3.7)
ck("Kaleb's Week 14 score", BYOWNER["Kaleb"][14], 157.54)
# Kaleb's finale did not win the bye: Adam won his own game and holds the
# points-for tiebreak, so the bye went to Adam.
adam14 = [g for g in GAMES if g["week"] == 14 and "Adam" in (g["aw"], g["hw"])][0]
ck("Adam won in Week 14 too",
   (adam14["hw"] if adam14["hp"] > adam14["ap"] else adam14["aw"]), "Adam")
ck("Adam's points-for lead over Kaleb",
   round(first["Adam"]["pf"] - first["Kaleb"]["pf"], 1), 359.2)
ck("the bye is Adam's, not Kaleb's", seed_of["Adam"], 1)
ck("Leif all-play rank", row["Leif"]["ranks"]["allplay_pct"], "10th of 12")
ck("Leif has the worst all-play of the six teams playing",
   min(row[o]["allplay_pct"] for o in pv_owners), row["Leif"]["allplay_pct"])
ck("Logan points for", row["Logan"]["pf"], 1683.3)
ck("Logan PF rank", row["Logan"]["ranks"]["pf"], "4th of 12")
ck("Logan all-play", row["Logan"]["allplay"], [86, 68, 0])
ck("Logan all-play pct", row["Logan"]["allplay_pct"], 55.8)
ck("Logan all-play rank", row["Logan"]["ranks"]["allplay_pct"], "4th of 12")
ck("Logan luck", row["Logan"]["luck"], -1.8)
ck("Logan record", row["Logan"]["record"], "6-8")
ck("Logan traded four times", involved["Logan"], 4)
logan_wins = 0
for t, d in zip(LEDGER, dates):
    if "Logan" not in t["sides"]:
        continue
    ew = eff_week(d)
    v = {o: acquired_points(o, t["sides"][o]["players"], ew)[0] for o in t["sides"]}
    if v["Logan"] > max(x for o, x in v.items() if o != "Logan"):
        logan_wins += 1
ck("Logan won three of them on production", logan_wins, 3)
peter_seq = "".join("W" if (g["aw"] == "Peter") == (g["ap"] > g["hp"]) else "L"
                    for g in sorted((g for g in GAMES
                                     if "Peter" in (g["aw"], g["hw"])),
                                    key=lambda g: g["week"]))
ck("Peter's first four weeks", peter_seq[:4], "WWWW")
ck("Peter's last ten weeks", (peter_seq[4:].count("W"), peter_seq[4:].count("L")), (2, 8))
ck("Peter's points for", first["Peter"]["pf"], 1431.0)
ck("Peter has the fewest points in the league",
   min(t["pf"] for t in PREVIEW["standings"]), 1431.0)
ck("Noah record", first["Noah"]["record"], "3-11")
ck("Noah all-play", row["Noah"]["allplay"], [46, 108, 0])
ck("Noah and Peter tie for last in all-play",
   (row["Noah"]["allplay_pct"], row["Peter"]["allplay_pct"]), (29.9, 29.9))
ck("Noah's Week 13 low", BYOWNER["Noah"][13], 71.60)
ck("Noah's closing streak", first["Noah"]["streak"], "L5")

# -------------------------------------------------- Week 15 playoff content
print("\nWeek 15 matchups — projections and odds")
pv = {}
for m in PREVIEW["matchups"]:
    for side in ("away", "home"):
        pv[m[side]["owner"]] = dict(m[side], side=side,
                                    opp=m["home" if side == "away" else "away"]["owner"])
ck("Leif projection", pv["Leif"]["projected"], 117.3)
ck("John projection", pv["John"]["projected"], 128.8)
ck("John win prob", round(pv["John"]["win_prob"] * 100), 56)
ck("Leif win prob", round(pv["Leif"]["win_prob"] * 100), 44)
ck("Leif is the biggest underdog in the field",
   min(round(pv[o]["win_prob"] * 100) for o in pv), 44)
ck("John's projected edge", round(pv["John"]["projected"] - pv["Leif"]["projected"], 1), 11.5)
ck("that is the widest edge of the three",
   max(round(abs(m["home"]["projected"] - m["away"]["projected"]), 1)
       for m in PREVIEW["matchups"]), 11.5)
ck("Christian projection", pv["Christian"]["projected"], 130.4)
ck("CJ projection", pv["CJ"]["projected"], 121.0)
ck("Christian win prob", round(pv["Christian"]["win_prob"] * 100), 55)
ck("CJ win prob", round(pv["CJ"]["win_prob"] * 100), 45)
ck("Grant projection", pv["Grant"]["projected"], 125.0)
ck("Kaleb projection", pv["Kaleb"]["projected"], 114.6)
ck("Grant win prob", round(pv["Grant"]["win_prob"] * 100), 55)
ck("Kaleb win prob", round(pv["Kaleb"]["win_prob"] * 100), 45)
ck("Grant's projected edge", round(pv["Grant"]["projected"] - pv["Kaleb"]["projected"], 1), 10.4)
ck("Kaleb has the lowest projection of the six",
   min(pv[o]["projected"] for o in pv), 114.6)
ck("two higher seeds are projected to lose",
   sum(1 for m in PREVIEW["matchups"]
       if seed_of[m["away"]["owner"]] > seed_of[m["home"]["owner"]]
       and m["away"]["win_prob"] > 0.5), 2)

print("\nWeek 15 lineups — optimality and injuries")
for who, want_proj, want_opt in (("Leif", 117.3, 117.4), ("John", 128.8, 128.8),
                                 ("Christian", 130.4, 135.2), ("CJ", 121.0, 124.9),
                                 ("Grant", 125.0, 125.0), ("Kaleb", 114.6, 115.5)):
    ck(f"{who} optimal projection", pv[who]["optimal_proj"], want_opt)
ck("CJ is 3.9 off his optimal",
   round(pv["CJ"]["optimal_proj"] - pv["CJ"]["projected"], 1), 3.9)
ck("Christian is 4.8 off his optimal",
   round(pv["Christian"]["optimal_proj"] - pv["Christian"]["projected"], 1), 4.8)
ck("Christian's is the widest gap of the six",
   max(round(pv[o]["optimal_proj"] - pv[o]["projected"], 1) for o in pv), 4.8)
ck("Kaleb is 0.9 off his optimal",
   round(pv["Kaleb"]["optimal_proj"] - pv["Kaleb"]["projected"], 1), 0.9)
ck("Leif is a tenth off his optimal",
   round(pv["Leif"]["optimal_proj"] - pv["Leif"]["projected"], 1), 0.1)
ck("John's lineup is set",
   round(pv["John"]["optimal_proj"] - pv["John"]["projected"], 1), 0.0)
ck("Grant's lineup is set",
   round(pv["Grant"]["optimal_proj"] - pv["Grant"]["projected"], 1), 0.0)

bench = {o: {p["name"]: p for p in pv[o]["players"] if not p.get("started")} for o in pv}
start = {o: {p["name"]: p for p in pv[o]["starters"]} for o in pv}
ck("Bryce Young is benched for CJ", round(bench["CJ"]["Bryce Young"]["proj"], 1), 17.0)
ck("DK Metcalf is benched for CJ", round(bench["CJ"]["DK Metcalf"]["proj"], 1), 11.4)
ck("Ladd McConkey is benched for Kaleb", round(bench["Kaleb"]["Ladd McConkey"]["proj"], 1), 13.0)
ck("Leif has nothing startable on the bench",
   round(pv["Leif"]["optimal_proj"] - pv["Leif"]["projected"], 1) <= 0.1, True)
ck("Leif bench top projection is below his worst starter",
   max(p["proj"] for p in bench["Leif"].values())
   < max(p["proj"] for p in pv["Leif"]["starters"]), True)
for who, name, proj in (("Leif", "Mike Evans", 14.4), ("John", "D'Andre Swift", 14.2),
                        ("Christian", "CeeDee Lamb", 20.4), ("CJ", "Parker Washington", 14.7),
                        ("CJ", "Darren Waller", 7.1), ("Grant", "Patrick Mahomes", 18.2)):
    ck(f"{name} is Questionable for {who}", start[who][name]["injury"], "QUESTIONABLE")
    ck(f"{name} projection", round(start[who][name]["proj"], 1), proj)

print("\nWeek 15 window splits")
deep = json.load(open(HERE / "deep-15.json"))
dw, dp = {}, {}
for m in deep:
    dw[m["away_owner"]] = m["windows"]["away"]
    dw[m["home_owner"]] = m["windows"]["home"]
    for r in m["lineup"]:
        for p in (r["a"], r["h"]):
            if p:
                dp[p["name"]] = p
ck("CJ's Sunday-noon load", round(dw["CJ"]["Sun Noon"], 1), 111.3)
ck("CJ has only Monday night after it",
   [w for w, v in dw["CJ"].items() if v and w != "Sun Noon"], ["MNF"])
ck("Rashee Rice is CJ's Monday-night piece", round(dw["CJ"]["MNF"], 1), 9.6)
ck("John's Sunday-afternoon load", round(dw["John"]["Sun Aft"], 1), 71.7)
ck("McCaffrey and Evans are both in Leif's Thursday game",
   (dp["Christian McCaffrey"]["pro"], dp["Christian McCaffrey"]["kick"],
    dp["Mike Evans"]["pro"], dp["Mike Evans"]["kick"]),
   ("SF", "Thu 7:15p", "SF", "Thu 7:15p"))
ck("Josh Allen and D'Andre Swift are in the same Saturday-night game",
   (dp["Josh Allen"]["pro"], dp["Josh Allen"]["opp"], dp["Josh Allen"]["kick"],
    dp["D'Andre Swift"]["pro"], dp["D'Andre Swift"]["opp"], dp["D'Andre Swift"]["kick"]),
   ("BUF", "vs CHI", "Sat 7:20p", "CHI", "@BUF", "Sat 7:20p"))
ck("Mahomes is Grant's Monday-night piece", round(dw["Grant"]["MNF"], 1), 18.2)

print("\nWeek 15 matchup cards — every bullet's projection and kickoff")
BULLET = re.compile(r"^(.+?) — (?:vs\. |at )([A-Z]+) \(([^)]+)\), ([\d.]+) proj$")
for m in WK.MATCHUPS:
    for team, bullets in m["rosters"]:
        for b in bullets:
            mm = BULLET.match(b)
            ck(f"bullet parses: {b[:40]}", bool(mm), True)
            if not mm:
                continue
            name, opp, when, proj = mm.groups()
            p = dp.get(name)
            ck(f"{name} is a starter this week", bool(p), True)
            if not p:
                continue
            ck(f"{name} projection", round(p["proj"], 1), float(proj))
            ck(f"{name} NFL opponent", p["opp"].lstrip("@v s."), opp)
            # "Sun noon" / "Sun 3:25" / "Mon 7:15" must match enrich's kickoff.
            kick = p["kick"]
            day, _, rest = when.partition(" ")
            rest = rest.replace(", Questionable", "")
            ck(f"{name} kickoff day", kick.split()[0], day)
            if rest == "noon":
                ck(f"{name} kickoff is noon", kick.split()[1], "12:00p")
            else:
                ck(f"{name} kickoff time", kick.split()[1].rstrip("ap"), rest)
            if "Questionable" in when:
                ck(f"{name} carries a Questionable tag", p["injury"], "QUESTIONABLE")

print("\nAll-time head-to-head (through 2025, plus this season's meetings)")
src = (LG / "js/teams-data.js").read_text()
src = src[src.index("const TEAM_DATA"):]
raw = json.loads(src[src.index("{"):src.index("};") + 1])
h2h25 = {}
for full, t in raw.items():
    me = "CJ" if full.startswith("CJ") else full.split()[0]
    for opp, rec in re.findall(
            r'<span>([^<]+)</span><span[^>]*>(\d+-\d+(?:-\d+)?)</span>', t["h2h_html"]):
        them = "CJ" if opp.strip().startswith("CJ") else opp.strip().split()[0]
        h2h25[(me, them)] = tuple(int(x) for x in rec.split("-")[:2])
ck("teams-data.js predates the 2026 season",
   sorted({int(y) for t in raw.values()
           for y in re.findall(r"<span>(\d{4})</span>", t["seasons_html"])}),
   [2022, 2023, 2024, 2025])
this_season = collections.Counter()
for g in GAMES:
    win, lose = ((g["aw"], g["hw"]) if g["ap"] > g["hp"] else (g["hw"], g["aw"]))
    this_season[(win, lose)] += 1
for a, b, want in (("Kaleb", "Grant", "Kaleb leads Grant 4-2"),
                   ("Christian", "CJ", "Christian leads CJ 7-3"),
                   ("John", "Leif", "John leads Leif 4-2")):
    w25, l25 = h2h25[(a, b)]
    w = w25 + this_season[(a, b)]
    l = l25 + this_season[(b, a)]
    print(f"       ({a} v {b}: {w25}-{l25} through 2025, "
          f"{this_season[(a, b)]}-{this_season[(b, a)]} in 2026)")
    has(f"{a} v {b} all-time line", WK15_TEXT, f"{want} all time")
    has(f"{a} v {b} through-2025 split", WK15_TEXT, f"{w25}-{l25} through 2025")
    ck(f"{a} v {b} all-time including 2026", f"{a} leads {b} {w}-{l}", want)
ck("Kaleb beat Grant in Week 4",
   [(g["week"], g["ap"], g["hp"]) for g in GAMES
    if {g["aw"], g["hw"]} == {"Kaleb", "Grant"}], [(4, 104.38, 109.58)])
ck("Leif beat John in Week 10",
   [(g["week"], g["ap"], g["hp"]) for g in GAMES
    if {g["aw"], g["hw"]} == {"Leif", "John"}], [(10, 129.44, 110.2)])
ck("Christian and CJ split 2026",
   sorted((g["week"], g["ap"], g["hp"]) for g in GAMES
          if {g["aw"], g["hw"]} == {"Christian", "CJ"}),
   [(8, 123.5, 95.1), (14, 162.38, 152.88)])

# --------------------------------------------------- regular-season receipts
print("\nRegular-Season Receipts")
tot = collections.Counter()
started = collections.Counter()
posn = {}
for n, wk in PLAYER_WK.items():
    tot[n] = round(sum(wk.values()), 2)
    started[n] = round(sum(v for w, v in wk.items() if PLAYER_START[n][w]), 2)
for w, doc in DOCS.items():
    for m in doc["data"]["matchups"]:
        for s in ("away", "home"):
            for p in m[s]["players"]:
                posn[p["name"]] = p["pos"]
rank_all = [n for n, _ in tot.most_common()]
ck("top scorer in the league", rank_all[0], "Jahmyr Gibbs")
ck("Gibbs total", tot["Jahmyr Gibbs"], 352.90)
ck("every Gibbs point was started", started["Jahmyr Gibbs"], 352.90)
ck("Gibbs rostered all 14 weeks", len(PLAYER_WK["Jahmyr Gibbs"]), 14)
ck("Gibbs started 12 of the 14",
   sum(1 for w in PLAYER_WK["Jahmyr Gibbs"] if PLAYER_START["Jahmyr Gibbs"][w]), 12)
ck("the two he sat were Weeks 6 and 14",
   [w for w in sorted(PLAYER_WK["Jahmyr Gibbs"])
    if not PLAYER_START["Jahmyr Gibbs"][w]], [6, 14])
ck("and he scored 0.00 in both",
   [PLAYER_WK["Jahmyr Gibbs"][w] for w in (6, 14)], [0.0, 0.0])
ck("Gibbs belongs to Mitchell", set(PLAYER_OWNER["Jahmyr Gibbs"].values()), {"Mitchell"})
ck("Gibbs was pick 1.01", (DRAFT["Jahmyr Gibbs"]["overall"],
                           DRAFT["Jahmyr Gibbs"]["round"]), (1, 1))
ck("Mitchell's record", first["Mitchell"]["record"], "5-9")

ck("second-highest scorer", rank_all[1], "Jaxon Smith-Njigba")
ck("JSN was pick 1.07", DRAFT["Jaxon Smith-Njigba"]["overall"], 7)
ck("third-highest scorer", rank_all[2], "Chuba Hubbard")
ck("Hubbard total", tot["Chuba Hubbard"], 303.50)
ck("Hubbard draft slot", (DRAFT["Chuba Hubbard"]["overall"],
                          DRAFT["Chuba Hubbard"]["round"]), (88, 8))
ck("Hubbard is CJ's", set(PLAYER_OWNER["Chuba Hubbard"].values()), {"CJ"})
ck("Hubbard is the best of any pick from Round 8 on",
   max((tot[n] for n in tot if n in DRAFT and DRAFT[n]["round"] >= 8)), 303.50)

undrafted = [n for n in rank_all if n not in DRAFT]
ck("top undrafted scorer", undrafted[0], "C.J. Stroud")
ck("Stroud total", tot["C.J. Stroud"], 221.08)
ck("Stroud started total", started["C.J. Stroud"], 177.16)
ck("Stroud weeks rostered", sorted(PLAYER_WK["C.J. Stroud"]), list(range(3, 15)))
ck("Stroud is Isaac's throughout", set(PLAYER_OWNER["C.J. Stroud"].values()), {"Isaac"})
ck("Isaac's record", first["Isaac"]["record"], "5-9")
ck("Peter's record for the collapse award", first["Peter"]["record"], "6-8")

# ------------------------------------------------------- wild card spotlight
print("\nWild Card Spotlight — Kaleb")
ck("Kaleb's record", pv["Kaleb"]["record"], "10-4")
ck("Kaleb is the 2 seed", seed_of["Kaleb"], 2)
ck("Kaleb's 2026 best week is his career best", max(BYOWNER["Kaleb"].values()), 157.54)
rec_src = (LG / "js/records.js").read_text()
rec = json.loads(rec_src[rec_src.index("{"):rec_src.rindex("};") + 1])
kal = rec["weekly"]["Kaleb Feahn"]
ck("records.js has Kaleb's best week as Week 14, 2026",
   (kal["highest"]["score"], kal["highest"]["week"], kal["highest"]["year"]),
   (157.54, 14, 2026))
ck("records.js weekly lows this season", kal["low_weeks_season"], 3)
ck("records.js weekly highs this season", kal["high_weeks_season"], 0)
ach = [(a["year"], a["label"]) for a in rec["achievements"]["Kaleb Feahn"]]
ck("Kaleb's best finish is the 2023 title", (2023, "Champion") in ach, True)
ck("Kaleb's prior playoff berths",
   sorted(y for y, lab in ach if lab == "Playoff Berth"), [2023, 2024, 2025])
ck("so 2026 is his fourth appearance",
   len({y for y, lab in ach if lab == "Playoff Berth"}) + 1, 4)
kseasons = re.findall(r"<span>(\d{4})</span><span[^>]*>(\d+-\d+)</span>",
                      raw["Kaleb Feahn"]["seasons_html"])
ck("three straight 8-6 seasons since the title",
   [r for y, r in kseasons if y in ("2023", "2024", "2025")], ["8-6", "8-6", "8-6"])

# Position ranks on the spotlight roster: points scored while rostered in this
# league across Weeks 1-14, ranked inside the player's position.
prank = {}
for ps in set(posn.values()):
    for i, n in enumerate(sorted((n for n in tot if posn[n] == ps),
                                 key=lambda n: -tot[n]), 1):
        prank[n] = f"{ps} #{i}"
for slot, name, rd, want_rank in WK.TOTW_ROSTER:
    ck(f"{name} season position rank", prank[name], want_rank)
    want_rd = str(DRAFT[name]["round"]) if name in DRAFT else "FA"
    ck(f"{name} draft round", want_rd, rd)
    ck(f"{name} is in Kaleb's Week 15 starting lineup", name in start["Kaleb"], True)
ck("spotlight roster covers the whole starting nine",
   sorted(n for _, n, _, _ in WK.TOTW_ROSTER), sorted(start["Kaleb"]))
for name, want_tot in (("Carnell Tate", 167.1), ("Drake London", 204.7),
                       ("Ashton Jeanty", 203.9), ("Vikings D/ST", 142.0),
                       ("Jared Goff", 245.1)):
    ck(f"{name} season total (1dp)", round(tot[name], 1), want_tot)
    has(f"{name} total appears in the spotlight", WK15_TEXT, f"{want_tot}")
ck("Tate is Kaleb's highest-projected starter",
   max(start["Kaleb"], key=lambda n: start["Kaleb"][n]["proj"]), "Carnell Tate")
ck("Tate projection", round(start["Kaleb"]["Carnell Tate"]["proj"], 1), 16.8)
ck("London projection", round(start["Kaleb"]["Drake London"]["proj"], 1), 15.2)
ck("Jeanty projection", round(start["Kaleb"]["Ashton Jeanty"]["proj"], 1), 15.1)
ck("Vikings D/ST projection", round(start["Kaleb"]["Vikings D/ST"]["proj"], 1), 5.1)
ck("Vikings are the league's top D/ST", prank["Vikings D/ST"], "D/ST #1")
ck("Goff and the Vikings are in the same NFL game",
   (dp["Jared Goff"]["pro"], dp["Jared Goff"]["opp"],
    dp["Vikings D/ST"]["pro"], dp["Vikings D/ST"]["opp"]),
   ("DET", "@MIN", "MIN", "vs DET"))
ck("Goff + Vikings projected together",
   round(start["Kaleb"]["Jared Goff"]["proj"] + start["Kaleb"]["Vikings D/ST"]["proj"], 1),
   20.1)
ck("that is Kaleb's whole Sunday-night load", round(dw["Kaleb"]["SNF"], 1), 20.1)
ck("Pollard and Tate are both Titans",
   (start["Grant"]["Tony Pollard"]["pro"], start["Kaleb"]["Carnell Tate"]["pro"]),
   ("TEN", "TEN"))
ck("Chase Brown and Chuba Hubbard are in the same NFL game",
   (dp["Chase Brown"]["pro"], dp["Chase Brown"]["opp"],
    dp["Chuba Hubbard"]["pro"], dp["Chuba Hubbard"]["opp"]),
   ("CIN", "@CAR", "CAR", "vs CIN"))

# ------------------------------------------------------------- sheet payload
print("\nSheet payload")
PAY = json.load(open(HERE / "wk15.json"))
V = PAY["values"]


def cell(r, c):
    return str(V[r - 1][ord(c) - 65]).strip()


sheet = json.load(open(HERE / "wk15_sheet.json"))["values"]


def src_cell(r, c):
    row = sheet[r - 1] if r - 1 < len(sheet) else []
    return str(row[ord(c) - 65]).strip() if ord(c) - 65 < len(row) else ""


ck("payload range", PAY["range"], "'Podcast Week 15 2026'!A1:U48")
ck("rows", len(V), 48)
ck("cols", len(V[0]), 21)
# Things that came off the prepped tab must go back unchanged.
for r, c, what in ((1, "B", "banner"), (2, "E", "recording date"),
                   (5, "B", "guest"), (5, "C", "intro song"), (12, "C", "prediction record")):
    ck(f"{what} passed through from the tab", cell(r, c), src_cell(r, c))
ck("guest is still a placeholder", cell(5, "B"), "[ guest ]")
ck("recording date is still a placeholder", cell(2, "E"), "[ date ]")
ck("intro song is the tab's", cell(5, "C"), "Seven Nation Army — The White Stripes")
ck("agenda matches the tab's rundown",
   [cell(r, "E") for r in range(4, 12)],
   [src_cell(r, "E") for r in range(4, 12)])
ck("week number", cell(2, "C"), "15")
ck("three matchup slots filled",
   [cell(r, c) for r in (4, 17, 30) for c in ("I", "N") if cell(r, c)],
   ["WILD CARD — 7 SEED AT 2 SEED", "WILD CARD — 6 SEED AT 3 SEED",
    "WILD CARD — 5 SEED AT 4 SEED"])
ck("no fourth matchup block", cell(17, "N"), "")
ck("hot seat rows", [cell(r, "B") for r in (15, 16, 17)],
   ["Joey Lunchbox — Leif", "PA Dive Your Way — Kaleb", "Taylor Gang — CJ"])
ck("receipts rows", [cell(r, "B") for r in range(21, 25)],
   ["Regular-Season MVP", "Best Draft Pick", "Waiver-Wire Heist", "Biggest Collapse"])
ck("spotlight team", cell(29, "C"), "Kaleb Nelson")
ck("nine roster slots written", sum(1 for r in range(29, 38) if cell(r, "D")), 9)
ck("five win-or-go-home lines", sum(1 for r in range(35, 40) if cell(r, "C")), 5)
ck("notes left as placeholders",
   [cell(r, "C") for r in range(44, 48)], ["[ note ]"] * 4)

# --------------------------------------------------------- built page sanity
print("\nBuilt page")
doc = (HERE / "week-15.html").read_text()
ck("season section is in the page", 'id="season"' in doc, True)
ck("season section follows the agenda's second row",
   doc.index('id="season"') < doc.index('id="hotseat"') < doc.index('<h2 class="hdr">Matchups</h2>'),
   True)
ck("the jump-nav links it", 'href="#season"' in doc, True)
ck("all three matchup cards rendered",
   sum(1 for s in ("amon-that-inhaler-pa-dive-your-way", "the-aura-farm-taylor-gang",
                   "joey-lunchbox-ripukachu") if f'id="{s}"' in doc), 3)
ck("no placeholder leaked into a derived claim", "[ candidate ]" in doc, False)
ck("page does not claim 32 trades", "32 trades" in doc, False)
has("page states the trade count", doc, "eleven trades")

print(f"\n{checks} checks, {len(fails)} failures")
for f in fails:
    print("  FAIL", f)
raise SystemExit(1 if fails else 0)
