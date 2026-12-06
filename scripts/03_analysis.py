"""Step 3: every number behind the dashboard -> data/processed/data.json"""
import json
import numpy as np
import pandas as pd

SEA = ["Indonesia", "Malaysia", "Philippines", "Singapore", "Thailand", "Vietnam"]
MIN_VOTES = 50      # an episode needs at least this many IMDb votes to count
MIN_EPISODES = 6    # a series needs at least this many rated episodes

c = pd.read_csv("data/raw/all-weeks-countries.tsv", sep="\t", na_values=["N/A"], keep_default_na=False)
tags = pd.read_csv("data/processed/netflix_tv_tags.csv")
eps = pd.read_csv("data/processed/kdrama_episodes.csv")

tv = c[c.category == "TV"].copy()
korean = set(tags[tags.is_korean].show_title)
tv["is_korean"] = tv.show_title.isin(korean)
# same title, different show in different countries (e.g. a US and a Korean "Your Honor")
co = pd.read_csv("data/country_overrides.csv")
for t, iso, val in zip(co.show_title, co.country_iso2, co.is_korean):
    tv.loc[(tv.show_title == t) & (tv.country_iso2 == iso), "is_korean"] = bool(val)
out = {"period": [tv.week.min(), tv.week.max()], "n_weeks": int(tv.week.nunique()),
       "n_countries": int(tv.country_name.nunique()), "n_korean_titles": len(korean)}
out["n_korean_titles"] = int(tv.groupby("show_title").is_korean.max().sum())

idn = tv[tv.country_name == "Indonesia"]
out["n_reviewed_titles"] = int(tv[tv.country_iso2.isin(["ID", "KR"])].show_title.nunique())

# 1) Korean share of Top 10 TV slots per country ---------------------------
share = tv.groupby("country_name").is_korean.mean()
share = share.loc[sorted(share.index, key=lambda c: (-round(share[c], 9), c))]  # stable order for ties
out["country_share"] = [{"country": k, "share": round(v * 100, 1)} for k, v in share.items()]
out["idn_rank"] = int(list(share.index).index("Indonesia") + 1)
out["idn_share"] = round(share["Indonesia"] * 100, 1)
out["avg_share"] = round(share.mean() * 100, 1)

# 2) share over time (quarters) --------------------------------------------
tv["quarter"] = pd.PeriodIndex(pd.to_datetime(tv.week), freq="Q").astype(str)
q = tv.groupby(["quarter", "country_name"]).is_korean.mean().unstack()
trend = pd.DataFrame({
    "Indonesia": q["Indonesia"], "SEA (others)": q[[s for s in SEA if s != "Indonesia"]].mean(axis=1),
    "World average": q.mean(axis=1), "United States": q["United States"]}) * 100
out["trend"] = {"quarters": list(trend.index),
                "series": {k: [round(x, 1) for x in trend[k]] for k in trend.columns}}

# 3) taste twins --------------------------------------------------------------
sets = tv.groupby(["country_name", "week"]).show_title.apply(set)
idn_sets = sets.loc["Indonesia"]
korean_idn = set(idn[idn.is_korean].show_title)
twins = []
for ctry in tv.country_name.unique():
    if ctry == "Indonesia":
        continue
    s = sets.loc[ctry]
    weeks = idn_sets.index.intersection(s.index)
    shared = [t for w in weeks for t in (idn_sets[w] & s[w])]
    twins.append({"country": ctry,
                  "overlap": round(100 * len(shared) / (10 * len(weeks)), 1),
                  "korean_of_shared": round(100 * np.mean([t in korean_idn for t in shared]), 1)
                  if shared else 0})
twins.sort(key=lambda d: (-d["overlap"], d["country"]))
out["twins_top"] = twins[:10]
out["twins_bottom"] = twins[-5:]

# 4) staying power in Indonesia ----------------------------------------------
stay = idn.groupby("show_title").agg(weeks=("week", "nunique"),
                                     no1=("weekly_rank", lambda s: int((s == 1).sum())),
                                     best=("weekly_rank", "min"))
stay["is_korean"] = idn.groupby("show_title").is_korean.max().reindex(stay.index)
grp = stay.groupby("is_korean").weeks
out["stay"] = {
    "korean": {"titles": int(stay.is_korean.sum()), "median": float(grp.median()[True]),
               "mean": round(grp.mean()[True], 1),
               "pct_5plus": round(100 * (stay[stay.is_korean].weeks >= 5).mean(), 1)},
    "other": {"titles": int((~stay.is_korean).sum()), "median": float(grp.median()[False]),
              "mean": round(grp.mean()[False], 1),
              "pct_5plus": round(100 * (stay[~stay.is_korean].weeks >= 5).mean(), 1)},
}
hist = stay.assign(bucket=pd.cut(stay.weeks, [0, 1, 2, 4, 8, 12, 999],
                                 labels=["1", "2", "3-4", "5-8", "9-12", "13+"]))
h = hist.groupby(["bucket", "is_korean"], observed=False).size().unstack(fill_value=0)
out["stay_hist"] = {"buckets": [str(b) for b in h.index],
                    "korean": [round(100 * x / h[True].sum(), 1) for x in h[True]],
                    "other": [round(100 * x / h[False].sum(), 1) for x in h[False]]}
lead = stay.sort_values(["weeks", "no1"], ascending=False).head(15)
out["leaderboard"] = [{"title": t, "weeks": int(r.weeks), "no1": int(r.no1),
                       "korean": bool(r.is_korean)} for t, r in lead.iterrows()]
no1 = idn[idn.weekly_rank == 1]
out["no1_korean_pct"] = round(100 * no1.is_korean.mean(), 1)
out["no1_weeks"] = int(len(no1))
out["slots_korean_pct"] = round(100 * idn.is_korean.mean(), 1)
by_year = idn.assign(y=idn.week.str[:4]).groupby("y").is_korean.mean() * 100
out["idn_by_year"] = {k: round(v, 1) for k, v in by_year.items()}

# 5) the "ending curse": IMDb rating per episode -------------------------------
idn_korean_ids = set(tags[tags.is_korean & tags.show_title.isin(idn.show_title)].tconst.dropna())
tag_by_id = tags.dropna(subset=["tconst"]).drop_duplicates("tconst").set_index("tconst")
e = eps[eps.parentTconst.isin(idn_korean_ids)].dropna(subset=["seasonNumber", "episodeNumber"])
first_season = e.groupby("parentTconst").seasonNumber.transform("min")
e = e[e.seasonNumber == first_season]
# the real finale must be rated, and most episodes must be rated, or the curve is misleading
season_len = e.groupby("parentTconst").episodeNumber.max()
e = e[e.numVotes >= MIN_VOTES].sort_values(["parentTconst", "episodeNumber"])
last_rated = e.groupby("parentTconst").episodeNumber.max()
coverage = e.groupby("parentTconst").size() / season_len
ok = last_rated.index[(last_rated == season_len[last_rated.index]) & (coverage[last_rated.index] >= 0.8)]
e = e[e.parentTconst.isin(ok)]
curves, rows = [], []
for pid, g in e.groupby("parentTconst"):
    if len(g) < MIN_EPISODES:
        continue
    r = g.averageRating.to_numpy()
    v = g.numVotes.to_numpy()
    n = len(r)
    pos = np.linspace(0, 1, n)
    rows.append({"title": tag_by_id.loc[pid, "show_title"], "episodes": n,
                 "premiere": float(r[0]), "finale": float(r[-1]),
                 "mean_rest": round(float(r[:-1].mean()), 2),
                 "finale_gap": round(float(r[-1] - r[:-1].mean()), 2),
                 "peak_ep": int(np.argmax(r) + 1),
                 "mid_dip": round(float(r[n // 3: 2 * n // 3].mean() - r[: n // 3].mean()), 2),
                 "vote_retention": round(float(v[-1] / v[0]) * 100, 1),
                 "curve": [round(float(x), 1) for x in r]})
    bins = np.minimum((pos * 10).astype(int), 9)
    rel = r - r.mean()
    curves.append(pd.Series(rel).groupby(bins).mean())
ser = pd.DataFrame(rows)
shape = pd.concat(curves, axis=1).mean(axis=1)
out["ending"] = {
    "n_series": len(ser),
    "finale_below_avg_pct": round(100 * (ser.finale_gap < 0).mean(), 1),
    "finale_above_avg_pct": round(100 * (ser.finale_gap > 0).mean(), 1),
    "median_gap": round(float(ser.finale_gap.median()), 2),
    "mid_dip_pct": round(100 * (ser.mid_dip < 0).mean(), 1),
    "median_vote_retention": round(float(ser.vote_retention.median()), 1),
    "shape": [round(float(x), 3) for x in shape],
    "worst_endings": ser.nsmallest(8, "finale_gap")[["title", "episodes", "finale", "mean_rest", "finale_gap"]].to_dict("records"),
    "best_endings": ser.nlargest(8, "finale_gap")[["title", "episodes", "finale", "mean_rest", "finale_gap"]].to_dict("records"),
    "series": ser.sort_values("title")[["title", "episodes", "premiere", "finale", "mean_rest", "finale_gap", "vote_retention", "curve"]].to_dict("records"),
}
ser.drop(columns="curve").to_csv("data/processed/ending_curse_by_series.csv", index=False)
json.dump(out, open("data/processed/data.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k not in ("country_share", "trend", "ending")}, indent=1, ensure_ascii=False)[:3500])
print({k: v for k, v in out["ending"].items() if k not in ("series",)})
print(out["country_share"][:12], out["idn_rank"], out["idn_share"], out["avg_share"])
