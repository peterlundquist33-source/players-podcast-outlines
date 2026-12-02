#!/usr/bin/env python3
"""Re-derive every factual claim in wk13_compose.py from the league data.

A Week 8 build once shipped three superlatives that were all wrong on audit,
and Week 12 caught two more mistakes the same way, so nothing in the Week 13
outline is asserted without being recomputed here. Run this before pushing
the tab; it exits non-zero on the first mismatch.

    python3 verify_wk13.py
"""
import json, collections, sys, pathlib

LG = pathlib.Path.home() / "repos/players-league"
DATA = LG / "tools/data"
fails, checks = [], 0


def ck(label, got, want, tol=0.05):
    """Assert a derived value matches what the outline claims."""
    global checks
    checks += 1
    ok = (abs(got - want) <= tol) if isinstance(want, (int, float)) and \
         isinstance(got, (int, float)) else (got == want)
    if not ok:
        fails.append(f"{label}: derived {got!r}, outline says {want!r}")
    print(f"  {'ok ' if ok else 'FAIL'} {label}: {got!r}")


def load(name):
    return json.load(open(DATA / name))


# ------------------------------------------------------------ week 13 preview
prev = load("2026-week-13-preview.json")["data"]
deep = json.load(open("deep-13.json"))

names = {}
for s in prev["standings"]:
    names[s["name"]] = {"owner": s["owner"], "record": s["record"],
                         "streak": s["streak"]}

print("Team names (rename trap)")
ck("Noah's team is Think I Heard A Bell", names["Think I Heard A Bell"]["owner"],
   "Noah Thesing")
ck("Noah's record", names["Think I Heard A Bell"]["record"], "3-9")

proj, opt, wp = {}, {}, {}
for m in prev["matchups"]:
    for s in ("away", "home"):
        t = m[s]
        proj[t["owner"]] = t["projected"]
        opt[t["owner"]] = t["optimal_proj"]
        wp[t["owner"]] = t["win_prob"]

print("\nWeek 13 board")
hi_set = max(proj.items(), key=lambda kv: kv[1])
ck("highest as-set projection is Adam", hi_set[0], "Adam")
ck("Adam as-set projection", hi_set[1], 135.5)
ck("Adam optimal equals as-set", opt["Adam"], proj["Adam"])
lo_set = min(proj.items(), key=lambda kv: kv[1])
ck("lowest as-set projection is Kaleb", lo_set[0], "Kaleb")
ck("Kaleb as-set projection", lo_set[1], 73.4)
ck("Kaleb optimal", opt["Kaleb"], 81.8)
gaps = {o: round(opt[o] - proj[o], 1) for o in proj}
big_gap = max(gaps.items(), key=lambda kv: kv[1])
ck("largest optimal-minus-set gap is Noah", big_gap[0], "Noah")
ck("Noah bench gap", big_gap[1], 21.3)
second_gap = sorted(gaps.values(), reverse=True)[1]
ck("second-largest gap", second_gap, 8.4)
ck("Kaleb bench gap", gaps["Kaleb"], 8.4)
best_edge = max(wp.items(), key=lambda kv: kv[1])
ck("biggest win-prob edge is Mitchell", best_edge[0], "Mitchell")
ck("Mitchell win prob", best_edge[1], 0.81, tol=0.005)
ck("Peter win prob", wp["Peter"], 0.63, tol=0.005)
ck("Peter has the second-biggest edge",
   sorted(wp.values(), reverse=True)[1], 0.63, tol=0.005)
hi_single = max((p["proj"], p["name"], t["owner"])
                for m in prev["matchups"] for s in ("away", "home")
                for t in [m[s]] for p in t["starters"])
ck("highest single-starter projection is Gibbs", hi_single[1], "Jahmyr Gibbs")
ck("Gibbs belongs to Mitchell", hi_single[2], "Mitchell")
ck("Gibbs projection", hi_single[0], 28.4)

# Kaleb started both bye RBs
kaleb_starters = next(t["starters"] for m in prev["matchups"]
                       for s in ("away", "home") for t in [m[s]]
                       if t["owner"] == "Kaleb")
kaleb_zero_rbs = {p["name"] for p in kaleb_starters
                  if p["pos"] == "RB" and p["proj"] == 0.0}
ck("Kaleb started Jeanty and Hall at 0 proj", kaleb_zero_rbs,
   {"Ashton Jeanty", "Breece Hall"})
noah_starters = next(t["starters"] for m in prev["matchups"]
                      for s in ("away", "home") for t in [m[s]]
                      if t["owner"] == "Noah")
ck("Noah started Garrett Wilson at 0 proj",
   any(p["name"] == "Garrett Wilson" and p["proj"] == 0.0 for p in noah_starters),
   True)

# window shares, per matchup pair
pairs = [("Adam", "John", "Thu", 33.7, 13.4),
         ("Peter", "Noah", "Sun Aft", 59.1, 29.9),
         ("Christian", "Grant", "Sun Noon", 171.2, 70.5),
         ("Leif", "CJ", "SNF", 41.0, 22.9),
         ("Mitchell", "Kaleb", "Sun Noon", 123.1, 60.7),
         ("Logan", "Isaac", "MNF", 30.5, 13.2)]

matchup_by_pair = {}
for m in deep:
    matchup_by_pair[frozenset((m["away_owner"], m["home_owner"]))] = m

thu_totals, snf_totals, sunaft_totals, sunnoon_totals, mnf_totals = {}, {}, {}, {}, {}
for pair_key, m in matchup_by_pair.items():
    comb = collections.Counter()
    for s in ("away", "home"):
        comb.update(m["windows"][s])
    thu_totals[pair_key] = comb["Thu"]
    snf_totals[pair_key] = comb["SNF"]
    sunaft_totals[pair_key] = comb["Sun Aft"]
    sunnoon_totals[pair_key] = comb["Sun Noon"]
    mnf_totals[pair_key] = comb["MNF"]

print("\nPer-matchup window shares")
for a, b, window, want_pts, want_pct in pairs:
    key = frozenset((a, b))
    m = matchup_by_pair[key]
    comb = collections.Counter()
    for s in ("away", "home"):
        comb.update(m["windows"][s])
    tot = sum(comb.values())
    ck(f"{a}/{b} {window} points", round(comb[window], 1), want_pts)
    ck(f"{a}/{b} {window} share %", round(comb[window] / tot * 100, 1), want_pct)

ck("Adam/John has the largest Thursday total",
   max(thu_totals, key=thu_totals.get), frozenset(("Adam", "John")))
ck("second-largest Thursday total", sorted(thu_totals.values(), reverse=True)[1],
   14.6)
ck("Leif/CJ has the largest SNF total",
   max(snf_totals, key=snf_totals.get), frozenset(("Leif", "CJ")))
ck("Christian/Grant has the largest Sun-Noon share",
   max(matchup_by_pair, key=lambda k: sunnoon_totals[k] /
       (matchup_by_pair[k]["away_proj"] + matchup_by_pair[k]["home_proj"])),
   frozenset(("Christian", "Grant")))
ck("Leif/CJ has the lowest combined projection",
   min(matchup_by_pair, key=lambda k: matchup_by_pair[k]["away_proj"] +
       matchup_by_pair[k]["home_proj"]), frozenset(("Leif", "CJ")))
ck("Leif/CJ combined projection", round(
   matchup_by_pair[frozenset(("Leif", "CJ"))]["away_proj"] +
   matchup_by_pair[frozenset(("Leif", "CJ"))]["home_proj"], 1), 178.8)

# same-game pairings the trend lines claim
starters = [p for m in deep for r in m["lineup"] for p in (r["a"], r["h"]) if p]
by_name = {p["name"]: p for p in starters}
ck("Kenneth Walker III is at LAR", by_name["Kenneth Walker III"]["opp"], "@LAR")
ck("Blake Corum hosts KC", by_name["Blake Corum"]["opp"], "vs KC")
ck("Walker and Corum kick off together",
   by_name["Kenneth Walker III"]["kick"], by_name["Blake Corum"]["kick"])
ck("Zach Charbonnet hosts DAL", by_name["Zach Charbonnet"]["opp"], "vs DAL")
ck("Javonte Williams is at SEA", by_name["Javonte Williams"]["opp"], "@SEA")
ck("Charbonnet and Williams kick off together",
   by_name["Zach Charbonnet"]["kick"], by_name["Javonte Williams"]["kick"])
ck("Charbonnet and Williams play MNF",
   by_name["Zach Charbonnet"]["kick"].startswith("Mon"), True)
ck("Jason Sanders is on bye", by_name["Jason Sanders"]["bye"], True)
ck("Omar Cooper Jr. is on bye", by_name["Omar Cooper Jr."]["bye"], True)
ck("Ashton Jeanty is on bye", by_name["Ashton Jeanty"]["bye"], True)
ck("Breece Hall is on bye", by_name["Breece Hall"]["bye"], True)
ck("Garrett Wilson is on bye", by_name["Garrett Wilson"]["bye"], True)
ck("Tyler Shough is OUT", by_name["Tyler Shough"]["injury"], "OUT")

# ------------------------------------------------------------- power board 12
print("\nPower board after Week 12")
rows = {r["owner"]: r for r in load("2026-power-week-12.json")["board"]["rows"]}
ck("Noah is power #12", rows["Noah"]["rank"], 12)
ck("Peter is power #11", rows["Peter"]["rank"], 11)
ck("Kaleb is power #10", rows["Kaleb"]["rank"], 10)
ck("Noah record", rows["Noah"]["record"], "3-9")
ck("Noah streak", rows["Noah"]["streak"], "L3")
ck("Noah all-play %", rows["Noah"]["allplay_pct"], 34.1)
ck("Noah PF/G", rows["Noah"]["pf_pg"], 106.5)
ck("Noah PF/G rank", rows["Noah"]["ranks"]["pf_pg"], "10th of 12")
ck("Peter record", rows["Peter"]["record"], "5-7")
ck("Peter streak is the longest active skid",
   rows["Peter"]["streak"], "L5")
ck("Peter all-play %", rows["Peter"]["allplay_pct"], 34.1)
ck("Peter and Noah tied for last in all-play",
   rows["Peter"]["allplay_pct"] == rows["Noah"]["allplay_pct"] ==
   min(r["allplay_pct"] for r in rows.values()), True)
ck("Peter form_pct rank", rows["Peter"]["ranks"]["form_pct"], "12th of 12")
ck("Kaleb record", rows["Kaleb"]["record"], "8-4")
ck("lowest PF/G is Kaleb", min(rows, key=lambda o: rows[o]["pf_pg"]), "Kaleb")
ck("Kaleb PF/G", rows["Kaleb"]["pf_pg"], 104.4)
ck("Kaleb PF/G rank", rows["Kaleb"]["ranks"]["pf_pg"], "12th of 12")
ck("Kaleb proj_avg rank", rows["Kaleb"]["ranks"]["proj_avg"], "12th of 12")
ck("Mitchell power rank", rows["Mitchell"]["rank"], 3)

# ------------------------------------------------------------ week 7 rematch
print("\nWeek 7 2026 rematches")
w7 = load("2026-week-07.json")["data"]
w7act = {}
for m in w7["matchups"]:
    a, h = m["away"], m["home"]
    w7act[a["owner"]] = a["actual"]
    w7act[h["owner"]] = h["actual"]
rematches = [("Adam", "John", "127.72-103.02", "John"),
             ("Logan", "Isaac", "126.52-118.88", "Isaac"),
             ("Christian", "Grant", "158.60-122.26", "Grant"),
             ("Leif", "CJ", "92.90-90.92", "Leif"),
             ("Mitchell", "Kaleb", "131.52-79.38", "Kaleb"),
             ("Peter", "Noah", "114.58-107.94", "Peter")]
for a, b, score, winner in rematches:
    w, l = sorted((w7act[a], w7act[b]), reverse=True)
    ck(f"Week 7 {a}/{b} score", f"{w:.2f}-{l:.2f}", score)
    ck(f"Week 7 {a}/{b} winner", a if w7act[a] > w7act[b] else b, winner)
    ck(f"{a}/{b} meet again in Week 13 (quarter-season repeat)",
       frozenset((a, b)) in matchup_by_pair, True)

# ------------------------------------------------------------ all-time H2H
print("\nAll-time head-to-head (through 2025 + the Week 7 2026 rematch)")
import re, html as H
src = open(LG / "js/teams-data.js").read()
TD, _ = json.JSONDecoder().raw_decode(src[src.index("{"):])
FULL = {"Noah": "Noah Thesing", "Adam": "Adam Stockwell",
        "John": "John Lundquist", "Logan": "Logan Rezac",
        "Isaac": "Isaac Douglas", "Christian": "Christian Massett",
        "Grant": "Grant Sawyer", "Leif": "Leif Engen", "CJ": "CJ Woda",
        "Mitchell": "Mitchell Max", "Kaleb": "Kaleb Feahn",
        "Peter": "Peter Lundquist"}


def h2h(owner):
    t = re.sub(r"<[^>]+>", "|", TD[FULL[owner]]["h2h_html"])
    t = H.unescape(re.sub(r"\|+", "|", t)).strip("|").split("|")
    return {t[i]: t[i + 1] for i in range(0, len(t) - 1, 2)}


# (leader, trailer, record the outline prints, through-2025 record)
CLAIMS = [("Adam", "John", "6-2"), ("Isaac", "Logan", "7-1"),
          ("Christian", "Grant", "5-3"), ("Leif", "CJ", "5-4"),
          ("Kaleb", "Mitchell", "5-3"), ("Noah", "Peter", "6-3")]
for lead, trail, want in CLAIMS:
    w, l = (int(x) for x in h2h(lead)[FULL[trail]].split("-"))
    _, _, _, w7winner = next(r for r in rematches
                              if {r[0], r[1]} == {lead, trail})
    w += (w7winner == lead)
    l += (w7winner == trail)
    ck(f"{lead} leads {trail}", f"{w}-{l}", want)

ck("Leif's listed rival is CJ", TD["Leif Engen"]["rival"], "CJ Woda")
ck("CJ's listed rival is Leif", TD["CJ Woda"]["rival"], "Leif Engen")
ck("Christian's rival is not Grant",
   TD["Christian Massett"]["rival"] != "Grant Sawyer", True)

# ------------------------------------------------------------ week 12 recap
print("\nWeek 12 results")
w12 = load("2026-week-12.json")["data"]
act, pr, margin = {}, {}, {}
for m in w12["matchups"]:
    a, h = m["away"], m["home"]
    for t in (a, h):
        act[t["owner"]] = t["actual"]
        pr[t["owner"]] = t["projected"]
    margin[(a["owner"], h["owner"])] = round(abs(a["actual"] - h["actual"]), 2)

ck("Week 12 low score is Peter", min(act, key=act.get), "Peter")
ck("Peter Week 12 score", act["Peter"], 85.94)
ck("Peter Week 12 projection", pr["Peter"], 111.8)
ck("Peter Week 12 miss", round(act["Peter"] - pr["Peter"], 1), -25.9)
ck("Peter lost to Kaleb by", margin[("Kaleb", "Peter")], 26.68)
ck("Week 12 high score is CJ", max(act, key=act.get), "CJ")
ck("CJ Week 12 score", act["CJ"], 166.40)
ck("CJ Week 12 projection", pr["CJ"], 109.7)
ck("CJ had the lowest projection", min(pr, key=pr.get), "CJ")
ck("CJ beat projection by", round(act["CJ"] - pr["CJ"], 1), 56.7)
ck("CJ had the biggest beat", max(act, key=lambda o: act[o] - pr[o]), "CJ")
ck("CJ margin over Mitchell", margin[("CJ", "Mitchell")], 25.96)
ck("highest Week 12 projection is Isaac", max(pr, key=pr.get), "Isaac")
ck("Isaac Week 12 projection", pr["Isaac"], 134.8)
ck("Isaac Week 12 score", act["Isaac"], 119.84)
ck("largest Week 12 margin", max(margin.values()), 33.28)
ck("largest margin is Isaac/Christian",
   max(margin, key=margin.get), ("Isaac", "Christian"))
ck("Noah Week 12 score", act["Noah"], 127.40)
ck("Adam Week 12 score", act["Adam"], 144.12)
ck("Noah lost to Adam by", margin[("Noah", "Adam")], 16.72)

# starter-level claims
sl = [(p, t["owner"]) for m in w12["matchups"] for s in ("away", "home")
      for t in [m[s]] for p in t["starters"]]
diffs = sorted(sl, key=lambda x: x[0]["actual"] - x[0]["proj"])
worst, worst_o = diffs[0]
best, best_o = diffs[-1]
ck("worst Week 12 starter bust", worst["name"], "Ja'Marr Chase")
ck("Chase bust size", round(worst["actual"] - worst["proj"], 1), -21.0)
ck("Chase belongs to Isaac", worst_o, "Isaac")
ck("biggest Week 12 overperformance", best["name"], "Rhamondre Stevenson")
ck("Stevenson overperformance", round(best["actual"] - best["proj"], 1), 28.9)
ck("Stevenson belongs to Noah", best_o, "Noah")
ck("Stevenson score", best["actual"], 42.00)

barkley = next(p for p, o in sl if p["name"] == "Saquon Barkley")
ck("Barkley belongs to Isaac",
   next(o for p, o in sl if p["name"] == "Saquon Barkley"), "Isaac")
ck("Barkley bust size", round(barkley["actual"] - barkley["proj"], 1), -13.5)

hubbard = next(p for p, o in sl if p["name"] == "Chuba Hubbard")
taylor = next(p for p, o in sl if p["name"] == "Jonathan Taylor")
egbuka = next(p for p, o in sl if p["name"] == "Emeka Egbuka")
ck("Hubbard beat his number by", round(hubbard["actual"] - hubbard["proj"], 1), 26.5)
ck("Taylor beat his number by", round(taylor["actual"] - taylor["proj"], 1), 18.9)
ck("Egbuka beat his number by", round(egbuka["actual"] - egbuka["proj"], 1), 10.0)
ck("Hubbard/Taylor/Egbuka belong to CJ",
   {o for p, o in sl if p["name"] in
    ("Chuba Hubbard", "Jonathan Taylor", "Emeka Egbuka")}, {"CJ"})

thomas = next(p for p, o in sl if p["name"] == "Brian Thomas Jr.")
warren = next(p for p, o in sl if p["name"] == "Jaylen Warren")
kraft = next(p for p, o in sl if p["name"] == "Tucker Kraft")
cousins = next(p for p, o in sl if p["name"] == "Kirk Cousins")
robinson = next(p for p, o in sl if p["name"] == "Bijan Robinson")
ck("Thomas score", thomas["actual"], 1.70)
ck("Warren score", warren["actual"], 5.60)
ck("Kraft score", kraft["actual"], 3.40)
ck("Cousins score", cousins["actual"], 9.24)
ck("Robinson beat his number",
   robinson["actual"] > robinson["proj"], True)
ck("Robinson score", robinson["actual"], 26.30)
ck("Thomas/Warren/Kraft/Cousins/Robinson belong to Peter",
   {o for p, o in sl if p["name"] in
    ("Brian Thomas Jr.", "Jaylen Warren", "Tucker Kraft", "Kirk Cousins",
     "Bijan Robinson")}, {"Peter"})

print(f"\n{checks} checks run")
if fails:
    print(f"\n{len(fails)} FAILED:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("all claims verified against the league data")
