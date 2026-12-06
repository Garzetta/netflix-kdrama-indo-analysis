# Is Indonesia K-Drama Obsessed? Netflix Top 10 x IMDb

Indonesians are known for loving Korean dramas. This project tests that reputation with five years of Netflix's official weekly Top 10 charts (94 countries, July 2021 to November 2026), then uses IMDb episode ratings to check a second popular belief: that K-drama endings are always disappointing.

**Live dashboard:** https://garzetta.github.io/netflix-kdrama-indo-analysis/

## Key findings

| Question | Answer |
|---|---|
| How much of Indonesia's Netflix Top 10 is Korean? | **53.7%** of all TV slots. Indonesia ranks **#2 of 94 countries**, behind only South Korea (86.5%). The 94-country average is 12.7%. |
| Who dominates #1? | Korean titles held the #1 spot in **78.4%** of the 283 weeks. |
| Is it growing? | No. The Korean share fell from about 66% in 2021 to 2022 to about 42% to 48% in 2024 to 2026. The rest of Southeast Asia shows the same decline. |
| Who watches like Indonesia? | **Malaysia** (71% weekly overlap), then Vietnam, Singapore and the Philippines. About 60% of the titles Indonesia shares with these neighbors are Korean. The US and UK overlap only about 16%. |
| Do K-dramas stay longer? | Yes. Median **5 weeks** in Indonesia's Top 10 vs **2 weeks** for other titles. 57% of Korean titles last 5+ weeks (others: 22%). |
| Are K-drama endings bad? | Mostly a myth. Across 149 K-dramas, **56%** of finales were rated higher than the episodes before them. The typical curve starts lowest, peaks around two thirds of the way in, and dips slightly at the end. A few finales were punished hard, led by *When the Phone Rings* (3.1 vs 6.7). |

## Data

| Source | Files | Notes |
|---|---|---|
| [Netflix Tudum Top 10](https://www.netflix.com/tudum/top10) | `all-weeks-countries.tsv`, `all-weeks-global.tsv` | Official weekly rankings. The TV list is used. |
| [IMDb non-commercial datasets](https://developer.imdb.com/non-commercial-datasets/) | `title.basics`, `title.akas`, `title.episode`, `title.ratings` | Personal, non-commercial use only. Not included in this repo. |

## Method

1. **Pre-filter IMDb** (`scripts/01_prefilter_imdb.sh`). The raw IMDb files are several GB, so `awk` keeps only titles whose name or alternative name matches a Netflix Top 10 title, plus every Korean-language (region KR) title.
2. **Tag Korean titles** (`scripts/02_tag_korean.py`). Each Netflix title is matched to the most-voted IMDb series of the right type released before it charted. IMDb stores Korean original titles in romanized form (Squid Game is *Ojing-eo geim*), so a title counts as Korean when its original title is romanized Korean. This is checked two ways: by romanizing the Korean title with a small Hangul romanizer and comparing, and by a syllable parser that tests whether every word splits into valid Korean syllables. On top of that rule:
   - A title that only ever charted in South Korea is counted as Korean (Netflix Korea's chart is almost entirely local shows), except for the few listed in `data/kr_only_exceptions.csv`.
   - Every title that charted in Indonesia or South Korea (784 titles, covering 79% of Top 10 slots in the other Asian markets) was reviewed by hand in two rounds. Uncertain titles were checked against Netflix and other web sources. Korean-looking titles from other countries were screened as well.
   - Corrections live in `data/manual_overrides.csv` (title level), `data/country_overrides.csv` (one title, two different shows, e.g. the US and Korean *Your Honor*) and `data/imdb_bad_matches.csv` (IMDb matches that point at the wrong show, excluded from the rating analysis).
   - Result: 459 Korean TV titles, including Korean variety and reality shows.
3. **Analysis** (`scripts/03_analysis.py`). Korean share of Top 10 slots per country and per quarter, weekly overlap with Indonesia, weeks in the chart, and the episode rating curve. For the curve, only season 1 is used, an episode needs 50+ IMDb votes, the finale must be rated, and at least 80% of episodes must qualify. Results are stable at 20 and 100 votes too.
4. **Dashboard** (`scripts/04_build_dashboard.py`). Inlines `data.json` into `dashboard/template.html` and writes `docs/index.html`, a single self-contained page with interactive SVG charts (no libraries).

## Limitations

- The Top 10 is a ranking, not viewing hours, so a "slot" measures presence, not audience size.
- Indonesia's numbers are fully hand-checked. Titles that never charted in Indonesia or South Korea were screened rather than reviewed one by one, so a few could still be mislabeled in other countries' numbers. A second review round moved Indonesia's share by only 1.5 points (52.2% to 53.7%), so the main findings are stable.
- IMDb voters skew international, and some shows show signs of review bombing (for example a block of unusually low episode ratings, or a finale with a sudden jump in votes). Single-show extremes should be read with care.
- The last quarter (2026 Q4) only covers October and November.

## How to run

```bash
# 1. Download the Netflix TSVs and the IMDb .tsv.gz files into data/raw/ and unzip them
# 2. Run from the project root
bash scripts/01_prefilter_imdb.sh
python3 scripts/02_tag_korean.py
python3 scripts/03_analysis.py
python3 scripts/04_build_dashboard.py
# open docs/index.html
```

Requires Python 3.10+ with pandas and numpy.

## Project structure

```
data/
  raw/                  Netflix + IMDb downloads (git-ignored)
  processed/            filtered IMDb data, tags, episode ratings, data.json
  manual_overrides.csv  hand-checked Korean / not-Korean corrections
  country_overrides.csv same title, different show in different countries
  kr_only_exceptions.csv titles that charted only in South Korea but are not Korean
  imdb_bad_matches.csv  IMDb matches that point at the wrong show
scripts/                pipeline steps 01 to 04 + helpers (hangul.py, tag_korean.py)
dashboard/template.html dashboard source
docs/index.html         built dashboard (GitHub Pages)
```
