#!/usr/bin/env bash
# E9 (v3 component ablation): starts when the tuned-SF/E2 queue has finished.
cd "$(dirname "$0")/../.."
until [ "$(ls results/revision/E1E3/tunedsf_*.json 2>/dev/null | wc -l)" -ge 12 ] && grep -q "E2 done" results/revision/E2_scenarios/rerun_bufrec.log 2>/dev/null; do sleep 30; done
PYTHONUTF8=1 python ablations/revision/run_revision.py 20 > results/revision/E1E3/e9.out 2>&1
OUT=results/revision/E1E3
for ny in 0 0.25 0.5 1; do   # tuned SF under the final method
  tag=tunedsf_s0__v3ah2rec__ny${ny}__act0-inf
  [ -f $OUT/$tag.json ] || ( env PYTHONUTF8=1 NOYIELD_FRAC=$ny V3_AH=2 V3_RECOVER=1 EVAL_OUT=$OUT/$tag.json python evaluation/eval_classical.py tier2 planner_sf2 --filter_v3 > $OUT/$tag.log 2>&1 ) &
done
wait
echo "E9 done"
