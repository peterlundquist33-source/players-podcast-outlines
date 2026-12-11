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


def bench(m, owner, name):
    """A player on `owner`'s roster who is not in the starting lineup."""
    return next(p for p in side(m, owner)["players"]
                if p["name"] == name and not p.get("started"))


def starter(m, owner, name):
    return next(p for p in side(m, owner)["starters"] if p["name"] == name)


def gap(m, owner):
    t = side(m, owner)
    return round(t["optimal_proj"] - t["projected"], 1)


m_io = w14m[frozenset(("Isaac", "Adam"))]
ck("Isaac Week 14 projection", side(m_io, "Isaac")["projected"], 110.4)
ck("Isaac Week 14 optimal", side(m_io, "Isaac")["optimal_proj"], 110.5)
ck("Isaac is set within a tenth of optimal", gap(m_io, "Isaac"), 0.1)
ck("Adam Week 14 projection", side(m_io, "Adam")["projected"], 131.9)
ck("Adam Week 14 optimal (near as-set, not exactly equal)",
   side(m_io, "Adam")["optimal_proj"], 132.6)
ck("Adam carries the top projection on the board",
   max((t["projected"], t["owner"]) for mm in w14["matchups"]
       for t in (mm["away"], mm["home"]))[1], "Adam")
ck("Adam win prob", side(m_io, "Adam")["win_prob"], 0.61)
ck("Adam's edge over Isaac (widest of the week)",
   round(side(m_io, "Adam")["projected"] - side(m_io, "Isaac")["projected"], 1),
   21.5)
ck("Isaac has the longest odds of the three Hot Seat teams",
   min((side(w14m[frozenset((o, opp))], o)["win_prob"], o)
       for o, opp in (("Isaac", "Adam"), ("Noah", "Mitchell"),
                      ("Peter", "John")))[1], "Isaac")

jw = bench(m_io, "Isaac", "Javonte Williams")
ck("Javonte Williams is benched now, not started", jw.get("started", False),
   False)
ck("Javonte Williams proj (Dallas bye)", jw["proj"], 0.0)
ck("Justice Hill takes the RB slot",
   starter(m_io, "Isaac", "Justice Hill")["proj"], 10.3)
ck("Malik Nabers questionable",
   starter(m_io, "Isaac", "Malik Nabers")["injury"], "QUESTIONABLE")
ck("C.J. Stroud projection", starter(m_io, "Isaac", "C.J. Stroud")["proj"], 18.9)
for who in ("Jakobi Meyers", "Chris Boswell"):
    ck(f"{who} still starts for Isaac (Monday night)",
       starter(m_io, "Isaac", who)["started"], True)

m_jp = w14m[frozenset(("John", "Peter"))]
ck("John Week 14 projection", side(m_jp, "John")["projected"], 115.9)
ck("John starter count (both holes filled)",
   len(side(m_jp, "John")["starters"]), 9)
ck("John is set within a tenth of optimal", gap(m_jp, "John"), -0.1)
ck("Trey McBride is benched on his bye",
   bench(m_jp, "John", "Trey McBride")["proj"], 0.0)
ck("Tee Higgins fills the WR slot",
   starter(m_jp, "John", "Tee Higgins")["proj"], 13.3)
ck("Cade Otton fills the TE slot",
   starter(m_jp, "John", "Cade Otton")["proj"], 7.7)
ck("Caleb Williams is no longer questionable",
   starter(m_jp, "John", "Caleb Williams")["injury"], "")
ck("D'Andre Swift is questionable",
   starter(m_jp, "John", "D'Andre Swift")["injury"], "QUESTIONABLE")
ck("John Week 14 win prob", side(m_jp, "John")["win_prob"], 0.55)
ck("Peter Week 14 projection", side(m_jp, "Peter")["projected"], 108.1)
ck("Peter Week 14 optimal ~ as-set", side(m_jp, "Peter")["optimal_proj"], 108.0)
ck("Peter Week 14 win prob", side(m_jp, "Peter")["win_prob"], 0.45)
ck("Peter still has the best odds on the Hot Seat",
   max((side(w14m[frozenset((o, opp))], o)["win_prob"], o)
       for o, opp in (("Isaac", "Adam"), ("Noah", "Mitchell"),
                      ("Peter", "John")))[1], "Peter")

m_gl = w14m[frozenset(("Grant", "Logan"))]
ck("Grant Week 14 projection", side(m_gl, "Grant")["projected"], 126.5)
ck("Logan Week 14 projection", side(m_gl, "Logan")["projected"], 126.6)
ck("Logan edges Grant by a tenth",
   round(side(m_gl, "Logan")["projected"] - side(m_gl, "Grant")["projected"], 1),
   0.1)
ck("Grant win prob (true 50/50)", side(m_gl, "Grant")["win_prob"], 0.5)
ck("Logan win prob (true 50/50)", side(m_gl, "Logan")["win_prob"], 0.5)
ck("Grant's lineup is maxed out", gap(m_gl, "Grant"), -0.1)
ck("Logan leaves points on the bench", gap(m_gl, "Logan"), 2.1)
ck("Josh Jacobs questionable",
   starter(m_gl, "Logan", "Josh Jacobs")["injury"], "QUESTIONABLE")
ck("Amon-Ra St. Brown projection",
   starter(m_gl, "Grant", "Amon-Ra St. Brown")["proj"], 20.3)
ck("Justin Jefferson projection",
   starter(m_gl, "Logan", "Justin Jefferson")["proj"], 19.8)

m_kl = w14m[frozenset(("Kaleb", "Leif"))]
ck("Kaleb Week 14 projection", side(m_kl, "Kaleb")["projected"], 118.2)
ck("Kaleb Week 14 optimal", side(m_kl, "Kaleb")["optimal_proj"], 118.5)
ck("Kaleb is set within three tenths of optimal", gap(m_kl, "Kaleb"), 0.3)
ck("Leif Week 14 projection", side(m_kl, "Leif")["projected"], 113.4)
ck("Kaleb Week 14 win prob", side(m_kl, "Kaleb")["win_prob"], 0.53)
ck("Leif Week 14 win prob", side(m_kl, "Leif")["win_prob"], 0.47)
for who, pr14 in (("Ashton Jeanty", 16.5), ("Breece Hall", 12.6),
                  ("Cairo Santos", 9.8)):
    ck(f"{who} is in Kaleb's lineup now",
       starter(m_kl, "Kaleb", who)["proj"], pr14)
ck("Tyrone Tracy Jr. is off the field (IR)",
   bench(m_kl, "Kaleb", "Tyrone Tracy Jr.")["injury"], "INJURY_RESERVE")
ck("Kaleb/Leif is the closest game after the 50/50",
   sorted(round(abs(mm["away"]["win_prob"] - mm["home"]["win_prob"]), 2)
          for mm in w14["matchups"])[1],
   round(abs(side(m_kl, "Kaleb")["win_prob"]
             - side(m_kl, "Leif")["win_prob"]), 2))

m_cc = w14m[frozenset(("CJ", "Christian"))]
ck("CJ Week 14 projection", side(m_cc, "CJ")["projected"], 107.4)
ck("CJ Week 14 optimal", side(m_cc, "CJ")["optimal_proj"], 117.7)
ck("CJ's as-set gap is the widest in the league",
   max(round(t["optimal_proj"] - t["projected"], 1) for mm in w14["matchups"]
       for t in (mm["away"], mm["home"])), gap(m_cc, "CJ"))
ck("CJ's as-set gap", gap(m_cc, "CJ"), 10.3)
ck("Ollie Gordon II's RB slot projects a flat zero",
   starter(m_cc, "CJ", "Ollie Gordon II")["proj"], 0.0)
for who in ("Rashee Rice", "DK Metcalf"):
    ck(f"{who} sits on CJ's bench", bench(m_cc, "CJ", who).get("started", False),
       False)
ck("Christian Week 14 projection", side(m_cc, "Christian")["projected"], 114.5)
ck("CJ win prob", side(m_cc, "CJ")["win_prob"], 0.46)
ck("Christian win prob", side(m_cc, "Christian")["win_prob"], 0.54)
dsmith = starter(m_cc, "Christian", "DeVonta Smith")
ck("DeVonta Smith projection", dsmith["proj"], 17.9)
ck("DeVonta Smith questionable", dsmith["injury"], "QUESTIONABLE")

m_nm = w14m[frozenset(("Noah", "Mitchell"))]
ck("Noah Week 14 projection", side(m_nm, "Noah")["projected"], 107.2)
ck("Noah leaves 4.5 on the bench", gap(m_nm, "Noah"), 4.5)
ck("Mitchell Week 14 projection", side(m_nm, "Mitchell")["projected"], 117.8)
ck("Mitchell Week 14 optimal equals as-set",
   side(m_nm, "Mitchell")["optimal_proj"], 117.8)
ck("Mitchell is set exactly at optimal", gap(m_nm, "Mitchell"), 0.0)
ck("Mitchell Week 14 win prob", side(m_nm, "Mitchell")["win_prob"], 0.56)
ck("Noah Week 14 win prob", side(m_nm, "Noah")["win_prob"], 0.44)
ck("Dak Prescott's Dallas bye is benched",
   bench(m_nm, "Mitchell", "Dak Prescott")["proj"], 0.0)
ck("Sam Darnold starts at QB instead",
   starter(m_nm, "Mitchell", "Sam Darnold")["proj"], 12.9)
ck("Kyren Williams is benched for Noah",
   bench(m_nm, "Noah", "Kyren Williams").get("started", False), False)
ck("Jayden Daniels is healthy this week",
   starter(m_nm, "Noah", "Jayden Daniels")["injury"], "")
ck("Matthew Golden questionable",
   starter(m_nm, "Mitchell", "Matthew Golden")["injury"], "QUESTIONABLE")
ck("Nico Collins projection",
   starter(m_nm, "Mitchell", "Nico Collins")["proj"], 14.1)

gibbs14 = starter(m_nm, "Mitchell", "Jahmyr Gibbs")
ck("Gibbs Week 14 projection", gibbs14["proj"], 26.4)
ck("Gibbs is the highest-projected starter in the league", gibbs14["proj"],
   max(p["proj"] for m in w14["matchups"] for s in ("away", "home")
       for p in m[s]["starters"]))
ck("Gibbs Week 14 questionable", gibbs14["injury"], "QUESTIONABLE")

print(f"\n{checks} checks run")
if fails:
    for f in fails:
        print("FAIL:", f)
    raise SystemExit(1)
print("all claims verified against the league data")
