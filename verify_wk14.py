#!/usr/bin/env python3
"""Re-derive every factual claim in wk14_compose.py from the league data.

Run this before pushing the tab; it exits non-zero on the first mismatch.

    python3 verify_wk14.py
"""
import json, pathlib

LG = pathlib.Path.home() / "repos/players-league"
DATA = LG / "tools/data"
fails, checks = [], 0


def ck(label, got, want, tol=0.05):
    global checks
    checks += 1
    ok = (abs(got - want) <= tol) if isinstance(want, (int, float)) and \
         isinstance(got, (int, float)) else (got == want)
    if not ok:
        fails.append(f"{label}: derived {got!r}, outline says {want!r}")
    print(f"  {'ok ' if ok else 'FAIL'} {label}: {got!r}")


def load(name):
    return json.load(open(DATA / name))


# ------------------------------------------------------------ week 13 recap (awards)
w13 = load("2026-week-13.json")["data"]
act, pr, margin = {}, {}, {}
for m in w13["matchups"]:
    a, h = m["away"], m["home"]
    for t in (a, h):
        act[t["owner"]] = t["actual"]
        pr[t["owner"]] = t["projected"]
    margin[(a["owner"], h["owner"])] = round(abs(a["actual"] - h["actual"]), 2)

print("Week 13 recap (feeds the Weekly Awards)")
ck("Week 13 low score is Noah", min(act, key=act.get), "Noah")
ck("Noah Week 13 score", act["Noah"], 71.60)
ck("Noah Week 13 projection", pr["Noah"], 114.70)
ck("Noah Week 13 miss", round(act["Noah"] - pr["Noah"], 1), -43.1)
ck("Noah lost to Peter by", margin[("Peter", "Noah")], 6.00)
ck("Week 13 high score is Logan", max(act, key=act.get), "Logan")
ck("Logan Week 13 score", act["Logan"], 149.64)
ck("Logan Week 13 projection", pr["Logan"], 118.10)
ck("Logan beat projection by", round(act["Logan"] - pr["Logan"], 1), 31.5)
ck("Logan margin over Isaac", margin[("Logan", "Isaac")], 34.32)

losers = []
for m in w13["matchups"]:
    a, h = m["away"], m["home"]
    loser = a["owner"] if a["actual"] < h["actual"] else h["owner"]
    losers.append(loser)
ck("losers this week", sorted(losers),
   sorted(["John", "Isaac", "Grant", "Mitchell", "Noah", "Leif"]))
hi_proj_loser = max(losers, key=lambda o: pr[o])
ck("biggest disappointment is Mitchell (highest proj among losers)",
   hi_proj_loser, "Mitchell")
ck("Mitchell Week 13 projection", pr["Mitchell"], 128.00)
ck("Mitchell Week 13 score", act["Mitchell"], 101.92)
ck("Mitchell lost to Kaleb by", margin[("Mitchell", "Kaleb")], 19.00)
ck("Kaleb had the lowest projection", min(pr, key=pr.get), "Kaleb")
ck("Kaleb Week 13 projection", pr["Kaleb"], 80.40)

sl = [(p, t["owner"]) for m in w13["matchups"] for s in ("away", "home")
      for t in [m[s]] for p in t["starters"]]
diffs = sorted(sl, key=lambda x: x[0]["actual"] - x[0]["proj"])
worst, worst_o = diffs[0]
best, best_o = diffs[-1]
ck("worst Week 13 starter bust", worst["name"], "Jayden Daniels")
ck("Daniels bust size", round(worst["actual"] - worst["proj"], 1), -21.2)
ck("Daniels belongs to Noah", worst_o, "Noah")
ck("biggest Week 13 overperformance", best["name"], "Justin Jefferson")
ck("Jefferson overperformance", round(best["actual"] - best["proj"], 1), 22.6)
ck("Jefferson belongs to Logan", best_o, "Logan")
ck("Jefferson score", best["actual"], 40.90)

kyren = next(p for p, o in sl if p["name"] == "Kyren Williams" and o == "Noah")
ck("Kyren Williams bust (Noah's)", round(kyren["actual"] - kyren["proj"], 1), -13.5)
ck("Kyren Williams questionable", kyren["injury"], "QUESTIONABLE")
jdaniels = next(p for p, o in sl if p["name"] == "Jayden Daniels")
ck("Jayden Daniels questionable", jdaniels["injury"], "QUESTIONABLE")

dak = next(p for p, o in sl if p["name"] == "Dak Prescott" and o == "Mitchell")
ck("Dak Prescott bust (Mitchell's)", round(dak["actual"] - dak["proj"], 1), -9.5)
gibbs = next(p for p, o in sl if p["name"] == "Jahmyr Gibbs" and o == "Mitchell")
ck("Jahmyr Gibbs vs number (Mitchell's)", round(gibbs["actual"] - gibbs["proj"], 1), -4.9)

# ------------------------------------------------------------ power board (hot seat)
power = load("2026-power-week-13.json")["board"]
rows = {r["owner"]: r for r in power["rows"]}
print("\nPower board through Week 13 (feeds Hot Seat)")
ck("Isaac power rank", rows["Isaac"]["rank"], 10)
ck("Noah power rank", rows["Noah"]["rank"], 11)
ck("Peter power rank", rows["Peter"]["rank"], 12)
ck("Isaac is bottom-3-worst (3rd from bottom)", 13 - rows["Isaac"]["rank"], 3)
ck("Isaac record", rows["Isaac"]["record"], "5-8")
ck("Isaac streak", rows["Isaac"]["streak"], "L4")
ck("Isaac allplay_pct", rows["Isaac"]["allplay_pct"], 48.3)
ck("Noah record", rows["Noah"]["record"], "3-10")
ck("Noah streak", rows["Noah"]["streak"], "L4")
ck("Noah allplay pct", rows["Noah"]["allplay_pct"], 31.5)
ck("Noah allplay raw", tuple(rows["Noah"]["allplay"][:2]), (45, 98))
ck("Noah form_pct", rows["Noah"]["form_pct"], 24.2)
ck("Peter record", rows["Peter"]["record"], "6-7")
ck("Peter streak", rows["Peter"]["streak"], "W1")
ck("Peter form_pct (worst in league)", rows["Peter"]["form_pct"],
   min(r["form_pct"] for r in power["rows"]))
ck("Peter pf_pg rank", rows["Peter"]["ranks"]["pf_pg"], "12th of 12")
ck("Peter next opponent", rows["Peter"]["next_opp"], "John")
ck("Noah next opponent", rows["Noah"]["next_opp"], "Mitchell")
ck("Isaac next opponent", rows["Isaac"]["next_opp"], "Adam")

# ------------------------------------------------------------ week 14 preview (matchups)
w14 = load("2026-week-14-preview.json")["data"]
w14m = {}
for m in w14["matchups"]:
    a, h = m["away"], m["home"]
    w14m[frozenset((a["owner"], h["owner"]))] = m

print("\nWeek 14 preview (feeds matchup blocks)")


def side(m, owner):
    return m["away"] if m["away"]["owner"] == owner else m["home"]


m_io = w14m[frozenset(("Isaac", "Adam"))]
ck("Isaac Week 14 projection", side(m_io, "Isaac")["projected"], 100.0)
ck("Isaac Week 14 optimal", side(m_io, "Isaac")["optimal_proj"], 110.3)
ck("Adam Week 14 projection", side(m_io, "Adam")["projected"], 132.3)
ck("Adam Week 14 optimal (near as-set, not exactly equal)",
   side(m_io, "Adam")["optimal_proj"], 132.2)
ck("Adam win prob (as home, 1 - away wp)",
   round(1 - side(m_io, "Isaac").get("win_prob", 0) if m_io["away"]["owner"] == "Isaac"
         else side(m_io, "Adam").get("win_prob", 0), 2), 0.68)

jw = next(p for m in w14["matchups"] for s in ("away", "home")
          for p in m[s]["starters"] if p["name"] == "Javonte Williams")
ck("Javonte Williams proj (bye)", jw["proj"], 0.0)

m_jp = w14m[frozenset(("John", "Peter"))]
ck("John Week 14 projection", side(m_jp, "John")["projected"], 94.9)
ck("John starter count (shorthanded)", len(side(m_jp, "John")["starters"]), 7)
ck("Peter Week 14 projection", side(m_jp, "Peter")["projected"], 107.7)
ck("Peter Week 14 optimal ~ as-set", side(m_jp, "Peter")["optimal_proj"], 108.0)
ck("Peter Week 14 win prob", side(m_jp, "Peter")["win_prob"], 0.58)

m_gl = w14m[frozenset(("Grant", "Logan"))]
ck("Grant Week 14 projection", side(m_gl, "Grant")["projected"], 126.4)
ck("Logan Week 14 projection", side(m_gl, "Logan")["projected"], 126.1)

m_kl = w14m[frozenset(("Kaleb", "Leif"))]
ck("Kaleb Week 14 projection", side(m_kl, "Kaleb")["projected"], 93.7)
ck("Leif Week 14 projection", side(m_kl, "Leif")["projected"], 111.2)
ck("Leif Week 14 win prob (home = 1 - away)",
   round(1 - side(m_kl, "Kaleb")["win_prob"], 2), 0.6)

m_cc = w14m[frozenset(("CJ", "Christian"))]
ck("CJ Week 14 projection", side(m_cc, "CJ")["projected"], 121.2)
ck("Christian Week 14 projection", side(m_cc, "Christian")["projected"], 103.8)
ck("Christian Week 14 optimal", side(m_cc, "Christian")["optimal_proj"], 107.0)
ck("CJ win prob", side(m_cc, "CJ")["win_prob"], 0.6)

m_nm = w14m[frozenset(("Noah", "Mitchell"))]
ck("Noah Week 14 projection", side(m_nm, "Noah")["projected"], 109.6)
ck("Mitchell Week 14 projection", side(m_nm, "Mitchell")["projected"], 108.2)
ck("Mitchell Week 14 optimal", side(m_nm, "Mitchell")["optimal_proj"], 121.2)
ck("Noah Week 14 win prob", side(m_nm, "Noah")["win_prob"], 0.51)

gibbs14 = next(p for m in w14["matchups"] for s in ("away", "home")
               for p in m[s]["starters"] if p["name"] == "Jahmyr Gibbs")
ck("Gibbs Week 14 projection (highest of any starter)", gibbs14["proj"],
   max(p["proj"] for m in w14["matchups"] for s in ("away", "home")
       for p in m[s]["starters"]))
ck("Gibbs Week 14 questionable", gibbs14["injury"], "QUESTIONABLE")

print(f"\n{checks} checks run")
if fails:
    for f in fails:
        print("FAIL:", f)
    raise SystemExit(1)
print("all claims verified against the league data")
