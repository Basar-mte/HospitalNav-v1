#!/usr/bin/env bash
# E6: Gazebo check of the passive-safety veto (PSV) (T-VT manuscript, Dec 2026)
# Code names: PSV = shield_version 3 (safety_v3.py), swept filter = shield_version 2.
#
#   bash run_E6.sh            # build, smoke test, then all 90 runs (resumable: run it again to continue)
#   bash run_E6.sh smoke      # build and smoke test only (about 5 minutes)
#   SEEDS="1-3" bash run_E6.sh   # fewer seeds (default 1-10)
#
# Everything stays inside this folder. The results are in results_E6/; copy the whole folder back.
set -o pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
OUT="$HERE/results_E6"
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run_E6.log") 2>&1

SEEDS="${SEEDS:-1-10}"
PRESETS="residual_sf,fixed_equal,classical_sf2"
V3_AH="${V3_AH:-2.0}"                 # pedestrian acceleration bound (benchmark p99), as in the paper
V3_TL_DEFAULT="${V3_TL:-0.1}"         # one control period for the ROS pipeline; raised if measured higher
V3_AB_DEFAULT="${V3_AB:-0}"           # 0 = instantaneous; replaced by the measured bound if slower
export V3_WHEELBASE="${V3_WHEELBASE:-0.20}"    # executed curvature tan(delta)/0.20: gz_cmd_adapter uses the training wheelbase
export HOSPITALNAV_MODELS="$HERE/models"

die() { echo; echo "STOPPED: $*"; echo "Copy this folder back as it is; results_E6/run_E6.log says what happened."; exit 1; }
echo "=== E6 start $(date -Is)  seeds=$SEEDS"

# ---------------------------------------------------------------- 1. environment
if [ -z "${ROS_DISTRO:-}" ]; then
  for d in jazzy humble; do [ -f /opt/ros/$d/setup.bash ] && { source /opt/ros/$d/setup.bash; break; }; done
fi
[ "${ROS_DISTRO:-}" = "jazzy" ] || die "ROS 2 Jazzy not found (ROS_DISTRO='${ROS_DISTRO:-}'); the Gazebo study needs Jazzy + Gazebo Harmonic"
command -v colcon >/dev/null || die "colcon not installed"
command -v gz >/dev/null || die "Gazebo (gz) not installed"
ros2 pkg prefix rmw_cyclonedds_cpp >/dev/null 2>&1 || die "rmw_cyclonedds_cpp missing: sudo apt install ros-jazzy-rmw-cyclonedds-cpp"
python3 -c "import numpy, yaml, torch, gymnasium, stable_baselines3" 2>/dev/null \
  || die "Python packages missing: pip install stable-baselines3 torch gymnasium numpy pyyaml (in the Python ROS uses)"
for p in "${HOSPITALNAV_MODELS}/residual_sf_s2/final_model.zip" "${HOSPITALNAV_MODELS}/fixed_equal_s2/final_model.zip" \
         "$HERE/ws/src/hospitalnav_deploy/meshes/acker/base_link.STL"; do
  [ -f "$p" ] || die "missing file $p"
done
chmod +x sim/clean_sim.sh

{
  echo "date: $(date -Is)"; echo "host: $(uname -a)"; echo "ros: $ROS_DISTRO"
  echo "gz: $(gz sim --versions 2>/dev/null | head -1)"; echo "python: $(python3 --version)"
  python3 -c "import torch, stable_baselines3, numpy; print('torch', torch.__version__, 'sb3', stable_baselines3.__version__, 'numpy', numpy.__version__)"
  echo "cpu: $(nproc) cores, $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)"
  echo "V3_WHEELBASE=$V3_WHEELBASE V3_AH=$V3_AH SEEDS=$SEEDS"
  md5sum ws/src/hospitalnav_deploy/hospitalnav_deploy/{safety_v3,controller_node,gt_pedestrians,csv_logger}.py sim/run_campaign.py
} > "$OUT/environment.txt"

# ---------------------------------------------------------------- 2. build
echo "=== building the workspace"
( cd ws && colcon build --symlink-install 2>&1 | tail -5 ) || die "colcon build failed"
[ -f ws/install/setup.bash ] || die "colcon build failed (no ws/install/setup.bash)"
source ws/install/setup.bash
pkgdir="$(ros2 pkg prefix hospitalnav_deploy)"
case "$pkgdir" in "$HERE"/*) ;; *) die "ROS finds hospitalnav_deploy at $pkgdir, not in this folder: open a new terminal without the old workspace sourced (check ~/.bashrc) and run again";; esac
python3 -c "import hospitalnav_deploy.safety_v3 as m; assert abs(m.WHEELBASE - $V3_WHEELBASE) < 1e-9, m.WHEELBASE" \
  || die "the PSV does not import from the built package"

COMMON=(--presets "$PRESETS" --tiers walled --peds crowd45 --people-source gt)

# ---------------------------------------------------------------- 3. smoke test (one PSV run)
PARAMS="$OUT/v3_params.txt"
if [ ! -f "$PARAMS" ]; then
  echo "=== smoke test: residual_sf, PSV, seed 1 (about 3 minutes)"
  rm -rf "$OUT/_smoke"
  python3 sim/run_campaign.py --presets residual_sf --tiers walled --peds crowd45 --people-source gt \
      --seeds 1 --escapes off --shield 3 --v3-tl "$V3_TL_DEFAULT" --v3-ab "$V3_AB_DEFAULT" --v3-ah "$V3_AH" \
      --out "$OUT/_smoke" || die "smoke run crashed"
  python3 analysis/choose_v3_params.py "$OUT/_smoke/walled__residual_sf__escape-off__peds-crowd45__shield-v3__seed-01" \
      "$PARAMS" "$V3_TL_DEFAULT" "$V3_AB_DEFAULT" || { rm -f "$PARAMS"; die "smoke test failed"; }
fi
source "$PARAMS"
echo "=== PSV bounds: t_l=$V3_TL s, a_b=$V3_AB m/s^2 (0 = instantaneous), a_h=$V3_AH m/s^2, wheelbase=$V3_WHEELBASE m"
[ "${1:-}" = "smoke" ] && { echo "smoke only: done"; exit 0; }

# ---------------------------------------------------------------- 4. campaign: 3 arms x 3 drivers x seeds
# A: swept filter + escape  (the published setting, here with ground-truth people as the PSV needs them)
# B: swept filter, escape off (the filter alone)
# C: PSV, escape off (every motion passes the veto)
lo=${SEEDS%-*}; hi=${SEEDS#*-}
for seed in $(seq "$lo" "$hi"); do
  echo "=== seed $seed  ($(date +%H:%M))"
  python3 sim/run_campaign.py "${COMMON[@]}" --seeds "$seed" --escapes on  --shield 2 --out "$OUT" || echo "WARN arm A seed $seed"
  python3 sim/run_campaign.py "${COMMON[@]}" --seeds "$seed" --escapes off --shield 2 --out "$OUT" || echo "WARN arm B seed $seed"
  python3 sim/run_campaign.py "${COMMON[@]}" --seeds "$seed" --escapes off --shield 3 \
      --v3-tl "$V3_TL" --v3-ab "$V3_AB" --v3-ah "$V3_AH" --out "$OUT" || echo "WARN arm C seed $seed"
done

# ---------------------------------------------------------------- 5. summary
echo "=== analysis"
python3 analysis/analyze_e6.py "$OUT" | head -40
n=$(ls -d "$OUT"/walled__* 2>/dev/null | wc -l)
echo "=== E6 done $(date -Is): $n run folders in results_E6/."
echo "Next: bash pack_results.sh, then git add/commit/push in the clone (see README.md)."
echo "Without GitHub: bash clean_for_copy.sh, then copy this folder back."
