#!/usr/bin/env bash
# Assembles the self-contained E6 run folder (Gazebo check of the passive-safety veto):
#   bash ros2/sim/e6/make_folder.sh /path/to/E6_gazebo_run
# Then on the Ubuntu PC: cd E6_gazebo_run && bash run_E6.sh   (see README.md)
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
R="$(cd "$HERE/../.." && pwd)"                 # ros2/
OUT="${1:?usage: make_folder.sh TARGET_FOLDER}"
[ -e "$OUT" ] && { echo "$OUT exists; choose a new folder"; exit 1; }
mkdir -p "$OUT/ws/src" "$OUT/models" "$OUT/sim" "$OUT/analysis" "$OUT/results_E6"
cp -r "$R/hospitalnav_deploy" "$R/hospitalnav_gz_plugins" "$OUT/ws/src/"
cp -r "$R/models/residual_sf_s2" "$R/models/fixed_equal_s2" "$OUT/models/"
cp "$R/sim/run_campaign.py" "$R/sim/clean_sim.sh" "$OUT/sim/"
cp "$HERE/analyze_e6.py" "$HERE/choose_v3_params.py" "$OUT/analysis/"
cp "$HERE/run_E6.sh" "$HERE/clean_for_copy.sh" "$HERE/pack_results.sh" "$HERE/README.md" "$OUT/"
(cd "$R/.." && pwd) > "$OUT/.repo_root"          # where pack_results.sh puts the results
find "$OUT" -name __pycache__ -prune -exec rm -rf {} +
echo "E6 folder ready: $OUT"
