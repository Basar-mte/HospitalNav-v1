#!/usr/bin/env bash
# E6 part 3 (2026-12-21): passive-safety veto with progress search (H11, method change M-4) in Gazebo.
# Same setting as the wall-recovery follow-up (walled, crowd45, GT people, escape off, measured t_l / a_b,
# a_h 2, wall recovery on) plus V3_PROGRESS=1. 3 drivers x seeds 1-10 = 30 runs -> results_E6_progress/.
# Run only after the benchmark test of H11 passed. Copy this whole folder over the old one first.
#   setsid nohup env -i HOME=$HOME PATH=/usr/bin:/bin DISPLAY=${DISPLAY:-:0} bash run_E6_progress.sh >/dev/null 2>&1 &
set -o pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cd "$HERE"
OUT="$HERE/results_E6_progress"; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run_progress.log") 2>&1
die() { echo "STOPPED: $*"; exit 1; }
echo "=== E6 progress-search run start $(date -Is)"
pgrep -f "sim/run_campaign.py" >/dev/null && die "a campaign is still running"

source /opt/ros/jazzy/setup.bash
( cd ws && colcon build --symlink-install 2>&1 | tail -5 ) || die "colcon build failed"
source ws/install/setup.bash
export V3_WHEELBASE=0.20 HOSPITALNAV_MODELS="$HERE/models"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST GZ_IP=127.0.0.1
export V3_WALLREC=1 V3_PROGRESS=1
source "$HERE/results_E6/v3_params.txt"; V3_AH=2.0
python3 -c "import hospitalnav_deploy.safety_v3 as m; assert hasattr(m, 'PROG_LIB') and m.Params().progress" \
  || die "progress search not in the built package"
VETO_ARGS=(--tiers walled --peds crowd45 --people-source gt --escapes off --shield 3
       --v3-tl "$V3_TL" --v3-ab "$V3_AB" --v3-ah "$V3_AH")

for seed in $(seq 1 10); do
  echo "=== progress-search veto, seed $seed ($(date +%H:%M))"
  python3 sim/run_campaign.py --presets residual_sf,fixed_equal,classical_sf2 "${VETO_ARGS[@]}" \
      --seeds "$seed" --out "$OUT" || echo "WARN progress-search veto seed $seed"
done
python3 analysis/analyze_e6.py "$OUT" | head -20
echo "=== E6 progress-search run done $(date -Is)"
