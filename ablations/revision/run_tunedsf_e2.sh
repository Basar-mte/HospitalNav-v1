#!/usr/bin/env bash
# Revision: tuned social-force driver (planner_sf2) under v2 / v3 / v3ah2, non-yield 0/25/50/100 %,
# then the E2 scenarios with buffer recovery. Waits for the E1/E3 re-run to finish first.
cd "$(dirname "$0")/../.."
OUT=results/revision/E1E3
until grep -q " done" $OUT/campaign.log 2>/dev/null && [ "$(grep -c ' done' $OUT/campaign.log)" -ge 2 ]; do sleep 30; done
export PYTHONUTF8=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for f in v2 v3 v3ah2; do
  for ny in 0 0.25 0.5 1; do
    tag=tunedsf_s0__${f}__ny${ny}__act0-inf
    [ -f $OUT/$tag.json ] && continue
    args="--shield_v2"; ah=""
    [ $f = v3 ] && args="--filter_v3"
    [ $f = v3ah2 ] && args="--filter_v3" && ah=2
    ( env NOYIELD_FRAC=$ny V3_AH=$ah EVAL_OUT=$OUT/$tag.json python evaluation/eval_classical.py tier2 planner_sf2 $args > $OUT/$tag.log 2>&1 ) &
  done
done
cp results/revision/E2_scenarios/summary.json results/revision/E2_scenarios/summary_pre_bufrec.json
python ablations/revision/scenarios.py 8 > results/revision/E2_scenarios/rerun_bufrec.log 2>&1
wait
echo "tunedsf + E2 done"
