"""Step 2 helpers: decide which Netflix Top 10 titles are Korean productions.

For each Netflix title we pick the best IMDb candidate (right type, released
before it charted, most votes). A title counts as Korean when IMDb's
originalTitle is the romanized form of its Korean (region KR) title.
A short manual override list fixes the cases the rule gets wrong.
"""
import re
import pandas as pd
from hangul import korean_score, looks_romanized_korean, HANGUL

TV_TYPES = {"tvSeries", "tvMiniSeries"}
FILM_TYPES = {"movie", "tvMovie", "tvSpecial"}


def nz(s):
    s = re.sub(r"[A-Z]", lambda m: m.group(0).lower(), str(s))
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


RAW = "data/raw/"
PROC = "data/processed/"


def load():
    c = pd.read_csv(RAW + "all-weeks-countries.tsv", sep="\t", na_values=["N/A"], keep_default_na=False)
    g = pd.read_csv(RAW + "all-weeks-global.tsv", sep="\t", na_values=["N/A"], keep_default_na=False)
    b = pd.read_csv(PROC + "basics_small.tsv", sep="\t", na_values=["\\N"], keep_default_na=False,
                    quoting=3, dtype=str)
    a = pd.read_csv(PROC + "akas_small.tsv", sep="\t", header=None, names=["tconst", "kind", "title"],
                    quoting=3, dtype=str, keep_default_na=False)
    r = pd.read_csv(RAW + "title.ratings.tsv", sep="\t", dtype={"tconst": str})
    return c, g, b, a, r


def build_tags(c, g, b, a, r, overrides):
    # netflix titles with category + first year charted
    cc = c[["show_title", "category", "week"]]
    gg = g[["show_title", "category", "week"]].copy()
    gg["category"] = gg.category.str.startswith("TV").map({True: "TV", False: "Films"})
    nt = (pd.concat([cc, gg]).groupby(["show_title", "category"]).week.min()
          .reset_index().rename(columns={"week": "first_week"}))
    nt["key"] = nt.show_title.map(nz)
    nt["first_year"] = nt.first_week.str[:4].astype(int)

    # candidate pairs: primaryTitle match + aka match
    b = b.merge(r, on="tconst", how="left")
    b["numVotes"] = b.numVotes.fillna(0)
    b["startYear"] = pd.to_numeric(b.startYear, errors="coerce")
    kr = a[a.kind == "KR"].drop_duplicates("tconst").set_index("tconst").title
    b["kr_title"] = b.tconst.map(kr).fillna("")
    pairs = pd.concat([
        b.assign(key=b.primaryTitle.map(nz)),
        b.merge(a[a.kind == "MATCH"][["tconst", "title"]].drop_duplicates()
                .rename(columns={"title": "key"}), on="tconst"),
    ]).drop_duplicates(["tconst", "key"])

    m = nt.merge(pairs, on="key", how="left")
    ok_type = ((m.category == "TV") & m.titleType.isin(TV_TYPES)) | \
              ((m.category == "Films") & m.titleType.isin(FILM_TYPES))
    ok_year = m.startYear.isna() | (m.startYear <= m.first_year + 1)
    m = m[ok_type & ok_year].sort_values(["numVotes", "startYear", "tconst"],
                                         ascending=[False, False, True], kind="mergesort")
    best = m.drop_duplicates(["show_title", "category"])

    out = nt.merge(best[["show_title", "category", "tconst", "titleType", "primaryTitle",
                         "originalTitle", "startYear", "genres", "kr_title",
                         "averageRating", "numVotes"]],
                   on=["show_title", "category"], how="left")
    out["kr_score"] = [korean_score(o, k) if isinstance(o, str) else 0.0
                       for o, k in zip(out.originalTitle, out.kr_title.fillna(""))]
    same = [isinstance(o, str) and nz(o) == nz(p) for o, p in zip(out.originalTitle, out.primaryTitle)]
    has_kr = out.kr_title.fillna("").map(lambda k: bool(HANGUL.search(k)))
    out["is_korean"] = ((out.kr_score >= 0.75) & has_kr & ~pd.Series(same, index=out.index)) | \
        out.originalTitle.map(looks_romanized_korean)
    out["tag_source"] = "rule"
    for title, val in overrides.items():
        hit = out.show_title == title
        out.loc[hit, "is_korean"] = val
        out.loc[hit, "tag_source"] = "manual"
    return out
