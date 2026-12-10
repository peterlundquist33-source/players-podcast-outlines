#!/usr/bin/env python3
"""Assemble the data payload for the Week 14 "season finale" PDF.

Week 14 is the last week of the 2026 regular season (2026-odds-week-13.json
reports games_left: 6 -- exactly one more game for all 12 teams), so every
scenario in this document resolves after a single week of games.

Nothing here is hand-typed league content. The six matchup write-ups are
imported verbatim from `wk14_compose.MATCHUPS`, which is already fact-checked
against the league data by `verify_wk14.py`. Everything else is derived from
the players-league data files:

  2026-week-13.json          final regular-season standings through week 13
  2026-week-14-preview.json  week 14 matchups, projections, win probabilities
  2026-odds-week-13.json     10,000-sim playoff/dress model for week 14
  2026-week-NN.json          weekly results, for season-wide superlatives

Peter supplied the six week-14 winner picks (2026-12-10); the league data
cannot supply those on its own.

    python3 build_finale_data.py finale-wk14-data.json
"""
import json
import pathlib
import sys
from itertools import product

import wk14_compose

DATA = pathlib.Path.home() / "repos/players-league/tools/data"

# Peter's week-14 winner picks, given explicitly 2026-12-10. Used as-is.
PICKS = {
    "Adam": "Isaac",
    "Logan": "Grant",
    "Christian": "CJ",
    "Leif": "Kaleb",
    "Mitchell": "Noah",
    "John": "Peter",
}

# The hypothetical format Peter wants to pitch for 2027. This year's real rule
# is still 7 playoff teams + the Dress for last place.
PLAYOFF_TEAMS = 7
SAFE_SEED = 8
TOILET_SEEDS = (9, 10, 11, 12)


def load(name):
    return json.load(open(DATA / name))


def short(owner_full):
    """'logan rezac' -> 'Logan', 'Cj Woda' -> 'CJ'. Matches the owner keys
    used in the preview and odds files."""
    first = owner_full.split()[0]
    return {"Cj": "CJ", "logan": "Logan"}.get(first, first)


def build():
    w13 = load("2026-week-13.json")["data"]
    w14 = load("2026-week-14-preview.json")["data"]
    odds = load("2026-odds-week-13.json")

    # ---------------------------------------------- standings through week 13
    teams = {}
    for s in w13["standings"]:
        o = short(s["owner"])
        wins, losses = (int(x) for x in s["record"].split("-"))
        teams[o] = {
            "owner": o,
            "owner_full": s["owner"],
            "team": s["name"],
            "wins": wins,
            "losses": losses,
            "record": s["record"],
            "pf": s["pf"],
            "pa": s["pa"],
            "streak": s["streak"],
        }

    # ------------------------------------------------- week 14 games + proj
    games = []
    for m in w14["matchups"]:
        away, home = m["away"], m["home"]
        for side in (away, home):
            teams[side["owner"]]["proj"] = side["projected"]
            teams[side["owner"]]["optimal_proj"] = side["optimal_proj"]
            teams[side["owner"]]["win_prob"] = side["win_prob"]
        games.append(
            {
                "away": away["owner"],
                "home": home["owner"],
                "away_team": away["team"],
                "home_team": home["team"],
                "away_proj": away["projected"],
                "home_proj": home["projected"],
                "away_win_prob": away["win_prob"],
                "home_win_prob": home["win_prob"],
            }
        )

    pairs = [(g["away"], g["home"]) for g in games]

    # -------------------------------------------------------- final seeding
    # Week 14 has not been played. Each team's week-14 projection stands in
    # for their not-yet-played score, and is added to points-for only to give
    # the same-record tiebreak something to sort on.
    def final_table(winners):
        rows = []
        for o, t in teams.items():
            won = o in winners
            rows.append(
                {
                    "owner": o,
                    "team": t["team"],
                    "wins": t["wins"] + (1 if won else 0),
                    "losses": t["losses"] + (0 if won else 1),
                    "pf_proj": round(t["pf"] + t["proj"], 1),
                }
            )
        rows.sort(key=lambda r: (-r["wins"], -r["pf_proj"]))
        for i, r in enumerate(rows, 1):
            r["seed"] = i
            r["record"] = f"{r['wins']}-{r['losses']}"
        return rows

    picked_winners = set(PICKS)
    table = final_table(picked_winners)
    by_seed = {r["seed"]: r for r in table}

    # ------------------------------- exhaustive sweep of all 64 outcome sets
    # Independent of the Monte-Carlo model: every one of the 2**6 win/loss
    # combinations, to separate what is actually locked from what is merely
    # likely.
    seed_range = {o: set() for o in teams}
    top7 = {o: 0 for o in teams}
    seed8 = {o: 0 for o in teams}
    last = {o: 0 for o in teams}
    bye = {o: 0 for o in teams}
    for combo in product(*pairs):
        rows = final_table(set(combo))
        for r in rows:
            seed_range[r["owner"]].add(r["seed"])
            if r["seed"] <= PLAYOFF_TEAMS:
                top7[r["owner"]] += 1
            if r["seed"] == SAFE_SEED:
                seed8[r["owner"]] += 1
            if r["seed"] == 1:
                bye[r["owner"]] += 1
            if r["seed"] == len(rows):
                last[r["owner"]] += 1
    total_outcomes = 2 ** len(pairs)

    # ----------------------------------------------------- season-wide facts
    high_score = {"score": 0.0}
    big_margin = {"margin": 0.0}
    noah_scores = []
    for wk in range(1, 14):
        d = load(f"2026-week-{wk:02d}.json")["data"]
        for m in d["matchups"]:
            away, home = m["away"], m["home"]
            for side in (away, home):
                if side["actual"] > high_score["score"]:
                    high_score = {
                        "score": side["actual"],
                        "owner": side["owner"],
                        "week": wk,
                    }
                if side["owner"] == "Noah":
                    noah_scores.append(side["actual"])
            margin = round(abs(away["actual"] - home["actual"]), 2)
            if margin > big_margin["margin"]:
                big_margin = {
                    "margin": margin,
                    "winner": away["owner"]
                    if away["actual"] > home["actual"]
                    else home["owner"],
                    "loser": home["owner"]
                    if away["actual"] > home["actual"]
                    else away["owner"],
                    "week": wk,
                }

    # ------------------------------------------- the Dress: why Noah is stuck
    # At 3-10 Noah finishes 3-11 or 4-10. Mitchell (4-9) is the only team that
    # can join him at 4-10, and only by losing to him. Isaac (5-8) cannot
    # finish below 5-9. So last place is one head-to-head points-for tiebreak.
    dress_gap = round(teams["Mitchell"]["pf"] - teams["Noah"]["pf"], 1)
    dress = {
        "owner": "Noah",
        "team": teams["Noah"]["team"],
        "owner_full": teams["Noah"]["owner_full"],
        "record": teams["Noah"]["record"],
        "pf": teams["Noah"]["pf"],
        "streak": teams["Noah"]["streak"],
        "rival": "Mitchell",
        "rival_team": teams["Mitchell"]["team"],
        "rival_record": teams["Mitchell"]["record"],
        "rival_pf": teams["Mitchell"]["pf"],
        "gap": dress_gap,
        "sim_pct": next(r["dress"] for r in odds["rows"] if r["owner"] == "Noah"),
        "leverage": next(
            lv["sides"]["Noah"]
            for lv in odds["leverage"]
            if "Noah" in lv["sides"]
        ),
        "last_in_outcomes": last["Noah"],
        "total_outcomes": total_outcomes,
        "margin_multiple": round(dress_gap / big_margin["margin"], 1),
        "biggest_margin": big_margin,
        "isaac_floor": f"{teams['Isaac']['wins']}-{teams['Isaac']['losses'] + 1}",
    }

    # --------------------------------------------------- the one swing game
    swing = next(
        lv
        for lv in odds["leverage"]
        if lv["sides"][lv["home"]]["win"]["playoff"]
        != lv["sides"][lv["home"]]["lose"]["playoff"]
    )
    locked_in = sorted(
        o
        for o in teams
        if top7[o] == total_outcomes
    )

    # ------------------------------------------------------------- brackets
    playoffs = {
        "bye": by_seed[1],
        "round1": [
            {"high": by_seed[2], "low": by_seed[7]},
            {"high": by_seed[3], "low": by_seed[6]},
            {"high": by_seed[4], "low": by_seed[5]},
        ],
    }
    toilet = {
        "safe": by_seed[SAFE_SEED],
        "round1": [
            {"high": by_seed[9], "low": by_seed[12]},
            {"high": by_seed[10], "low": by_seed[11]},
        ],
    }

    # ----------------------------------------- matchup pages (verbatim import)
    team_owner = {t["team"]: o for o, t in teams.items()}
    winner_of = {}
    for w, l in PICKS.items():
        winner_of[frozenset((w, l))] = w

    matchups = []
    for m in wk14_compose.MATCHUPS:
        away_o = team_owner[m["away"]]
        home_o = team_owner[m["home"]]
        pick = winner_of[frozenset((away_o, home_o))]
        entry = dict(m)
        entry["away_owner"] = away_o
        entry["home_owner"] = home_o
        entry["pick"] = pick
        entry["away_proj"] = teams[away_o]["proj"]
        entry["home_proj"] = teams[home_o]["proj"]
        entry["away_record"] = teams[away_o]["record"]
        entry["home_record"] = teams[home_o]["record"]
        entry["away_win_prob"] = teams[away_o]["win_prob"]
        entry["home_win_prob"] = teams[home_o]["win_prob"]
        matchups.append(entry)

    return {
        "season": w13["season"],
        "week": 14,
        "generated": "2026-12-10",
        "games_left": odds["games_left"],
        "sims": odds["sims"],
        "picks": PICKS,
        "teams": teams,
        "games": games,
        "table": table,
        "matchups": matchups,
        "dress": dress,
        "swing": swing,
        "locked_in": locked_in,
        "playoffs": playoffs,
        "toilet": toilet,
        "odds_rows": odds["rows"],
        "leverage": odds["leverage"],
        "sweep": {
            "total": total_outcomes,
            "seed_range": {o: sorted(v) for o, v in seed_range.items()},
            "top7": top7,
            "seed8": seed8,
            "last": last,
            "bye": bye,
        },
        "season_facts": {
            "high_score": high_score,
            "biggest_margin": big_margin,
            "noah_scores": noah_scores,
        },
        "format": {
            "playoff_teams": PLAYOFF_TEAMS,
            "safe_seed": SAFE_SEED,
            "toilet_seeds": list(TOILET_SEEDS),
        },
    }


def main(out_path):
    payload = build()
    with open(out_path, "w") as fh:
        json.dump(payload, fh, indent=1)
    print(f"wrote {out_path}")
    print("\nProjected final seeding (Peter's picks applied):")
    for r in payload["table"]:
        tag = ""
        if r["seed"] == 1:
            tag = "  (bye)"
        elif r["seed"] <= PLAYOFF_TEAMS:
            tag = "  playoffs"
        elif r["seed"] == SAFE_SEED:
            tag = "  SAFE"
        elif r["seed"] == 12:
            tag = "  the Dress"
        else:
            tag = "  toilet bowl"
        print(
            f"  {r['seed']:2d}  {r['owner']:10s} {r['record']:5s} "
            f"{r['pf_proj']:8.1f}{tag}"
        )


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "finale-wk14-data.json")
