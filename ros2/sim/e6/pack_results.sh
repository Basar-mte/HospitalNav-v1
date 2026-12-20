#!/usr/bin/env bash
# Copies the E6 results into the HospitalNav-v1 repository, small enough for git:
#   bash pack_results.sh                 # into the repository this folder was made from
#   bash pack_results.sh /path/to/HospitalNav-v1
# Kept per run: result.json, run.csv.gz, run.log. Not copied: peds.csv (8 MB a run); it stays in
# results_E6/ here. The contact analysis (E6_summary.*) is made from the full data first.
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="${1:-$(cat "$HERE/.repo_root" 2>/dev/null)}"
[ -d "$REPO/.git" ] || { echo "give the path of the HospitalNav-v1 clone: bash pack_results.sh /path/to/HospitalNav-v1"; exit 1; }
SRC="$HERE/results_E6"
DST="$REPO/results/revision/E6_gazebo"
ls -d "$SRC"/walled__* >/dev/null 2>&1 || { echo "no runs in $SRC"; exit 1; }

python3 "$HERE/analysis/analyze_e6.py" "$SRC" > /dev/null
mkdir -p "$DST"
for f in campaign.json campaign.md E6_summary.md E6_summary.json environment.txt v3_params.txt run_E6.log; do
  [ -f "$SRC/$f" ] && cp "$SRC/$f" "$DST/"
done
n=0
for d in "$SRC"/walled__*/; do
  t="$DST/$(basename "$d")"; mkdir -p "$t"
  [ -f "$d/result.json" ] && cp "$d/result.json" "$t/"
  [ -f "$d/run.log" ] && cp "$d/run.log" "$t/"
  [ -f "$d/run.csv" ] && gzip -9 -c "$d/run.csv" > "$t/run.csv.gz"
  n=$((n + 1))
done
if [ -d "$SRC/_smoke" ]; then
  mkdir -p "$DST/_smoke"
  for d in "$SRC"/_smoke/walled__*/; do
    t="$DST/_smoke/$(basename "$d")"; mkdir -p "$t"
    cp "$d"/result.json "$d"/run.log "$t/" 2>/dev/null || true
    [ -f "$d/run.csv" ] && gzip -9 -c "$d/run.csv" > "$t/run.csv.gz"
  done
fi
du -sh "$DST"
echo "$n runs copied to $DST"
echo "Now:  cd \"$REPO\" && git add results/revision/E6_gazebo && git commit -m \"E6: Gazebo results\" && git push"
