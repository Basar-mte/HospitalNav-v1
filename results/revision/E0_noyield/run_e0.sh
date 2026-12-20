#!/usr/bin/env bash
# Revision E0: non-yielding crowd, speed at contact logged (v_end, v_last5_max). Eval-only, protocol seeds 1000+k.
cd "$(dirname "$0")/../../.."
R=../runs_v5; OUT=results/revision/E0_noyield
export OMP_NUM_THREADS=1 PYTHONUTF8=1 PILOT_NORM_REWARD=0 UNC_PED_NOYIELD=1
jobs_list=()
for s in 0 1 2 3 4; do jobs_list+=("fixed_equal_s$s|tier2/fixed_equal_s$s|cult|"); jobs_list+=("vanilla_s$s|tier2/vanilla_s$s|geo|"); done
for s in 0 1 2; do jobs_list+=("residual_s$s|tier2_residual/residual_sf_s$s|cult|residual_sf"); done
run() { IFS='|' read -r name dir mode agent <<<"$1"; sh=$2
  rd=$(ls -d $R/$dir/*/ | sort | tail -1); tag="${name}${sh:+_shield2}"
  [ -f "$OUT/$tag.json" ] && return
  if [ -n "$agent" ]; then PILOT_AGENT=$agent python training/patches.py evaluation/eval_planner.py --run_dir "$rd" --mode $mode --ratio 3 --dist geo --config configs/tier2_walled_ward.yaml --n_eps 500 ${sh:+--shield_v2} --out $OUT/$tag.json > $OUT/$tag.log 2>&1
  else python evaluation/eval_planner.py --run_dir "$rd" --mode $mode --ratio 3 --dist geo --config configs/tier2_walled_ward.yaml --n_eps 500 ${sh:+--shield_v2} --out $OUT/$tag.json > $OUT/$tag.log 2>&1; fi; }
n=0
for j in "${jobs_list[@]}"; do for sh in "" 1; do run "$j" "$sh" & n=$((n+1)); if [ $((n%3)) -eq 0 ]; then wait; fi; done; done
wait; echo E0 done; ls $OUT/*.json | wc -l
