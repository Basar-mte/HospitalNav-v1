#!/usr/bin/env bash
# E6 follow-up (2026-12-21), run AFTER run_E6.sh has finished. Two parts:
#
#  1. Re-run the two network-damaged runs of the original passive-safety veto in results_E6 (V3_WALLREC=0):
#       fixed_equal seed 6 (aborted: Wi-Fi drop, DDS multicast failed, sim stalled)
#       residual_sf seed 7 (completed, but 748 network errors and a map_server heartbeat failure)
#     Their old folders are kept in results_E6/_superseded/.
#  2. Passive-safety veto with the wall-recovery fix (V3_WALLREC=1), 3 drivers x seeds 1-10, into
#     results_E6_wall_recovery/. Post-hoc: the fix was written after the original veto's runs showed the robot
#     holding next to walls. Report the original veto's runs unchanged next to these and say so.
#
# ROS/gz traffic is kept on loopback so a Wi-Fi drop cannot stall a run.
#   setsid nohup env -i HOME=$HOME PATH=/usr/bin:/bin DISPLAY=${DISPLAY:-:0} bash run_E6_followup.sh >/dev/null 2>&1 &
set -o pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cd "$HERE"
OUT="$HERE/results_E6"; OUT_WR="$HERE/results_E6_wall_recovery"; mkdir -p "$OUT_WR"
exec > >(tee -a "$OUT_WR/run_followup.log") 2>&1
die() { echo "STOPPED: $*"; exit 1; }
echo "=== E6 follow-up start $(date -Is)"
pgrep -f "sim/run_campaign.py" >/dev/null && die "a campaign is still running"

source /opt/ros/jazzy/setup.bash; source ws/install/setup.bash
export V3_WHEELBASE=0.20 HOSPITALNAV_MODELS="$HERE/models"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST GZ_IP=127.0.0.1
source "$OUT/v3_params.txt"; V3_AH=2.0
python3 -c "import hospitalnav_deploy.safety_v3 as m; assert hasattr(m, 'WALL_RECOVERY')" || die "wall-recovery patch not in the built package"
VETO_ARGS=(--tiers walled --peds crowd45 --people-source gt --escapes off --shield 3
       --v3-tl "$V3_TL" --v3-ab "$V3_AB" --v3-ah "$V3_AH")

# ---- 1. re-run the two damaged runs (original passive-safety veto)
mkdir -p "$OUT/_superseded"
python3 - "$OUT" <<'EOF'
import json, os, shutil, sys
out = sys.argv[1]
bad = ["walled__fixed_equal__escape-off__peds-crowd45__shield-v3__seed-06",
       "walled__residual_sf__escape-off__peds-crowd45__shield-v3__seed-07"]
p = os.path.join(out, "campaign.json"); recs = json.load(open(p))
json.dump([r for r in recs if r.get("tag") not in bad], open(p, "w"), indent=1)
for b in bad:
    if os.path.isdir(os.path.join(out, b)):
        shutil.move(os.path.join(out, b), os.path.join(out, "_superseded", b))
print("removed from campaign.json and moved to _superseded/:", *bad, sep="\n  ")
EOF
V3_WALLREC=0 python3 sim/run_campaign.py --presets fixed_equal "${VETO_ARGS[@]}" --seeds 6 --out "$OUT" || echo "WARN re-run fixed_equal 6"
V3_WALLREC=0 python3 sim/run_campaign.py --presets residual_sf "${VETO_ARGS[@]}" --seeds 7 --out "$OUT" || echo "WARN re-run residual_sf 7"
grep -q '"aborted"' "$OUT"/walled__fixed_equal__escape-off__peds-crowd45__shield-v3__seed-06/result.json \
  && die "the re-run aborted again (loopback networking?); see its run.log"
python3 analysis/analyze_e6.py "$OUT" | head -5

# ---- 2. passive-safety veto with the wall-recovery fix
for seed in $(seq 1 10); do
  echo "=== wall-recovery veto, seed $seed ($(date +%H:%M))"
  V3_WALLREC=1 python3 sim/run_campaign.py --presets residual_sf,fixed_equal,classical_sf2 "${VETO_ARGS[@]}" \
      --seeds "$seed" --out "$OUT_WR" || echo "WARN wall-recovery veto seed $seed"
done
python3 analysis/analyze_e6.py "$OUT_WR" | head -5
echo "=== E6 follow-up done $(date -Is)"
