"""Step 2: tag Korean titles in the Netflix TV Top 10 and pull their IMDb episode ratings.

Tagging order (later steps win):
  1. rule        IMDb original title is romanized Korean (see tag_korean.py)
  2. kr_only     a title that only ever charted in South Korea is Korean
                 (except the titles in data/kr_only_exceptions.csv)
  3. manual      hand-checked corrections in data/manual_overrides.csv
Country-level fixes for titles shared by two different shows live in
data/country_overrides.csv and are applied in step 3.

Outputs (data/processed/):
  netflix_tv_tags.csv   every Netflix TV title, its IMDb match and is_korean
  kdrama_episodes.csv   episode ratings for every Korean series with a trusted IMDb match
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from tag_korean import load, build_tags  # noqa: E402

c, g, b, a, r = load()
ov = pd.read_csv("data/manual_overrides.csv")
tags = build_tags(c, g, b, a, r, {})
tags = tags[tags.category == "TV"].copy()

# 2) charted only in South Korea -> Korean
tv = c[c.category == "TV"]
countries = tv.groupby("show_title").country_iso2.agg(set)
kr_only = set(countries[countries.map(lambda s: s == {"KR"})].index)
kr_only -= set(pd.read_csv("data/kr_only_exceptions.csv").show_title)
hit = tags.show_title.isin(kr_only) & ~tags.is_korean
tags.loc[hit, "is_korean"] = True
tags.loc[hit, "tag_source"] = "kr_only"

# 3) manual overrides
for title, val in zip(ov.show_title, ov.is_korean):
    m = tags.show_title == title
    tags.loc[m, "is_korean"] = bool(val)
    tags.loc[m, "tag_source"] = "manual"

# IMDb matches known to point at a different show: drop them
bad = set(pd.read_csv("data/imdb_bad_matches.csv").show_title)
cols = ["tconst", "titleType", "primaryTitle", "originalTitle", "startYear", "genres",
        "kr_title", "averageRating", "numVotes"]
tags.loc[tags.show_title.isin(bad), cols] = None
# KR-only titles were matched by name alone, often to a foreign show: don't trust those matches
tags.loc[tags.tag_source == "kr_only", cols] = None

tags.to_csv("data/processed/netflix_tv_tags.csv", index=False)
print("Korean TV titles:", int(tags.is_korean.sum()), "of", len(tags))
print(tags[tags.is_korean].tag_source.value_counts().to_dict())

ids = set(tags[tags.is_korean & tags.tconst.notna()].tconst)
ep = pd.read_csv("data/raw/title.episode.tsv", sep="\t", na_values=["\\N"], dtype=str)
ep = ep[ep.parentTconst.isin(ids)].merge(r, on="tconst", how="left")
ep.to_csv("data/processed/kdrama_episodes.csv", index=False)
print("episodes:", len(ep))
