# E6: Gazebo check of the passive-safety veto (PSV)

Folder `/home/roky-ubuntu/Desktop/E6_gazebo_run/results_E6`, tier walled, walkers crowd45. Contact: centre distance < 0.5 m. Robot-initiated: robot speed > 0.02 m/s and its velocity closes the gap.

## This campaign (90 runs)

| Arm | Driver | Runs | Reached | Contacts | Robot-initiated | Walker-initiated | Runs with robot-init. | Max robot speed at contact (m/s) | Min dist (m) |
|---|---|---|---|---|---|---|---|---|---|
| B  swept filter, no escape | classical_sf2 | 10 | 5 | 37 | 0 | 37 | 0 | 0.00 | 0.32 |
| B  swept filter, no escape | fixed_equal | 10 | 2 | 65 | 0 | 65 | 0 | 0.00 | 0.33 |
| B  swept filter, no escape | residual_sf | 10 | 3 | 36 | 0 | 36 | 0 | 0.00 | 0.36 |
| C  PSV, no escape | classical_sf2 | 10 | 0 | 44 | 0 | 44 | 0 | 0.00 | 0.33 |
| C  PSV, no escape | fixed_equal | 10 | 0 | 13 | 0 | 13 | 0 | 0.00 | 0.36 |
| C  PSV, no escape | residual_sf | 10 | 0 | 9 | 0 | 9 | 0 | 0.00 | 0.40 |
| A  swept filter + escape (published setting) | classical_sf2 | 10 | 8 | 72 | 3 | 69 | 3 | 0.30 | 0.34 |
| A  swept filter + escape (published setting) | fixed_equal | 10 | 6 | 65 | 5 | 60 | 4 | 0.30 | 0.37 |
| A  swept filter + escape (published setting) | residual_sf | 10 | 4 | 67 | 8 | 59 | 4 | 0.30 | 0.32 |

- classical_sf2: A vs C on 10 paired seeds: reached 8 vs 0 (only-A 8, only-C 0, exact McNemar p = 0.00781); robot-initiated contacts 3 vs 0
- fixed_equal: A vs C on 10 paired seeds: reached 6 vs 0 (only-A 6, only-C 0, exact McNemar p = 0.0312); robot-initiated contacts 5 vs 0
- residual_sf: A vs C on 10 paired seeds: reached 4 vs 0 (only-A 4, only-C 0, exact McNemar p = 0.125); robot-initiated contacts 8 vs 0
- classical_sf2: B vs C on 10 paired seeds: reached 5 vs 0 (only-B 5, only-C 0, exact McNemar p = 0.0625); robot-initiated contacts 0 vs 0
- fixed_equal: B vs C on 10 paired seeds: reached 2 vs 0 (only-B 2, only-C 0, exact McNemar p = 0.5); robot-initiated contacts 0 vs 0
- residual_sf: B vs C on 10 paired seeds: reached 3 vs 0 (only-B 3, only-C 0, exact McNemar p = 0.25); robot-initiated contacts 0 vs 0
- classical_sf2: A vs B on 10 paired seeds: reached 8 vs 5 (only-A 4, only-B 1, exact McNemar p = 0.375); robot-initiated contacts 3 vs 0
- fixed_equal: A vs B on 10 paired seeds: reached 6 vs 2 (only-A 4, only-B 0, exact McNemar p = 0.125); robot-initiated contacts 5 vs 0
- residual_sf: A vs B on 10 paired seeds: reached 4 vs 3 (only-A 3, only-B 2, exact McNemar p = 1); robot-initiated contacts 8 vs 0

PSV modes (share of control steps, all PSV runs): nominal 20.4 %, pullover 6.7 %, intervene 1.9 %, backup 2.3 %, evade 2.7 %, hold 64.5 %, assist 46.5 %, warn 98.7 %, recover 1.5 %

Actuator (from 900 stop commands): latency median 0.10 s (p90 0.10), mean deceleration to rest median 2.70 m/s^2 (p10 2.01). The filter assumed t_l = 0, a_b = inf.

Robot-initiated contacts (tag, sim time s, distance m, robot speed, robot closing, walker closing):
- walled__classical_sf2__escape-on__peds-crowd45__seed-01  t=98.9  d=0.47  v=0.17  rc=0.02  pc=0.20
- walled__classical_sf2__escape-on__peds-crowd45__seed-04  t=147.4  d=0.47  v=0.30  rc=0.30  pc=-0.25
- walled__classical_sf2__escape-on__peds-crowd45__seed-07  t=141.2  d=0.48  v=0.30  rc=0.17  pc=0.05
- walled__fixed_equal__escape-on__peds-crowd45__seed-01  t=177.6  d=0.47  v=0.30  rc=0.30  pc=-0.37
- walled__fixed_equal__escape-on__peds-crowd45__seed-02  t=72.3  d=0.47  v=0.08  rc=0.00  pc=0.15
- walled__fixed_equal__escape-on__peds-crowd45__seed-05  t=202.5  d=0.49  v=0.30  rc=0.15  pc=-0.04
- walled__fixed_equal__escape-on__peds-crowd45__seed-05  t=241.8  d=0.49  v=0.02  rc=0.00  pc=0.08
- walled__fixed_equal__escape-on__peds-crowd45__seed-09  t=112.5  d=0.48  v=0.30  rc=0.30  pc=0.01
- walled__residual_sf__escape-on__peds-crowd45__seed-02  t=211.3  d=0.50  v=0.30  rc=0.27  pc=-0.67
- walled__residual_sf__escape-on__peds-crowd45__seed-03  t=59.1  d=0.48  v=0.30  rc=0.24  pc=-0.08
- walled__residual_sf__escape-on__peds-crowd45__seed-03  t=98.4  d=0.48  v=0.30  rc=0.25  pc=0.08
- walled__residual_sf__escape-on__peds-crowd45__seed-05  t=272.3  d=0.48  v=0.30  rc=0.24  pc=0.04
- walled__residual_sf__escape-on__peds-crowd45__seed-10  t=140.9  d=0.45  v=0.30  rc=0.30  pc=0.19
- walled__residual_sf__escape-on__peds-crowd45__seed-10  t=152.4  d=0.50  v=0.30  rc=0.19  pc=-0.30
- walled__residual_sf__escape-on__peds-crowd45__seed-10  t=230.2  d=0.49  v=0.30  rc=0.26  pc=-0.34
- walled__residual_sf__escape-on__peds-crowd45__seed-10  t=294.1  d=0.49  v=0.30  rc=0.18  pc=-0.08

