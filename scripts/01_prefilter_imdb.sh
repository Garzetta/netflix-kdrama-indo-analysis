#!/usr/bin/env bash
# Step 1: shrink the multi-GB IMDb dumps to what the project needs (run from the project root).
#   data/processed/netflix_norm.txt  normalized Netflix titles
#   data/processed/akas_small.tsv    IMDb alternative titles that match a Netflix title + Korean (KR) titles
#   data/processed/basics_small.tsv  IMDb series/films that match a Netflix title
set -euo pipefail
cd "$(dirname "$0")/.."
R=data/raw; P=data/processed; mkdir -p "$P"
NZ='function nz(s){s=tolower(s);gsub(/&/," and ",s);gsub(/[^a-z0-9]+/," ",s);gsub(/^ +| +$/,"",s);return s}'
export LC_ALL=C
awk -F'\t' "$NZ"' FNR>1{print (FILENAME ~ /countries/) ? nz($6) : nz($4)}' \
  $R/all-weeks-countries.tsv $R/all-weeks-global.tsv | sort -u | grep -v '^$' > $P/netflix_norm.txt
awk -F'\t' "$NZ"' NR==FNR{nf[$0]=1;next} FNR==1{next}
  $4=="KR" && $3 ~ /[\200-\377]/ {print $1"\tKR\t"$3; next}
  ($4=="\\N"||$4=="US"||$4=="XWW"||$4=="GB"||$4=="ID"||$4=="CA"||$4=="AU"||$4=="IN"||$4=="PH"||$4=="SG"||$4=="MY") && (nz($3) in nf) {print $1"\tMATCH\t"nz($3)}' \
  $P/netflix_norm.txt $R/title.akas.tsv > $P/akas_small.tsv
awk -F'\t' "$NZ"' FILENAME ~ /netflix_norm/ {nf[$0]=1;next} FILENAME ~ /akas_small/ {if($2=="MATCH") m[$1]=1; next}
  FNR==1{print;next}
  ($2=="tvSeries"||$2=="tvMiniSeries"||$2=="movie"||$2=="tvMovie"||$2=="tvSpecial") && (($1 in m) || (nz($3) in nf)) {print}' \
  $P/netflix_norm.txt $P/akas_small.tsv $R/title.basics.tsv > $P/basics_small.tsv
wc -l $P/akas_small.tsv $P/basics_small.tsv
