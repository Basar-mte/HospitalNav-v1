# Gazebo campaign results

Per-run binary outcomes from the gz-sim Harmonic deployment of the
runs_v5 policies on the real MentorPi Ackermann chassis. Each row is ONE
run of the nurse-desk -> emergency-room task (a single goal; the trained
route planner picks the path); `reached` means the robot came within
0.4 m (the training GOAL_TOL) of the destination inside the 300 s
simulation-time budget. Localisation is ground truth; pedestrians
are scripted non-yielding walkers (ped_routes.py); a pedestrian contact is
a ground-truth centre distance below 0.5 m (robot + body radius). These
are demonstration runs: reported as outcomes, not as a success rate.

| tier | policy | peds | seed | escape | outcome | goals reached | escapes (stall/wedge) | ped contacts | ped min m | personal-zone s | path m | sim s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| walled | residual_sf | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 0 | 0.51 | 73.0 | 50.62 | 330.0 |
| walled | fixed_equal | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 10 | 0.35 | 165.4 | 54.69 | 330.0 |
| walled | classical_sf2 | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 5 | 0.40 | 256.2 | 29.21 | 330.0 |
| walled | residual_sf | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 1 | 0.48 | 117.2 | 63.67 | 330.0 |
| walled | fixed_equal | crowd45 | 2 | off | aborted | 0/0 | 0/0 | 1 | 0.49 | 14.6 | 13.05 | 72.2 |
| walled | classical_sf2 | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 1 | 0.50 | 245.8 | 30.4 | 330.0 |
| walled | residual_sf | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 1 | 0.46 | 97.0 | 80.68 | 330.0 |
| walled | fixed_equal | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 1 | 0.35 | 119.4 | 76.14 | 330.0 |
| walled | classical_sf2 | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 2 | 0.41 | 228.8 | 41.58 | 330.0 |
| walled | residual_sf | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 3 | 0.36 | 171.0 | 61.7 | 330.0 |
| walled | fixed_equal | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 0 | 0.57 | 49.2 | 68.43 | 330.0 |
| walled | classical_sf2 | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 4 | 0.47 | 247.8 | 57.79 | 330.0 |
| walled | residual_sf | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 5 | 0.34 | 104.6 | 77.63 | 330.0 |
| walled | fixed_equal | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 6 | 0.36 | 139.8 | 67.94 | 330.0 |
| walled | classical_sf2 | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 7 | 0.36 | 221.6 | 61.09 | 330.0 |
| walled | residual_sf | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 4 | 0.33 | 164.0 | 38.46 | 330.0 |
| walled | fixed_equal | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 7 | 0.41 | 138.8 | 56.25 | 330.0 |
| walled | classical_sf2 | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 2 | 0.46 | 259.4 | 24.15 | 330.0 |
| walled | residual_sf | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 0 | 0.82 | 10.2 | 26.7 | 330.0 |
| walled | fixed_equal | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 3 | 0.42 | 44.6 | 69.69 | 330.0 |
| walled | classical_sf2 | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 3 | 0.42 | 252.6 | 41.11 | 330.0 |
| walled | residual_sf | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 1 | 0.46 | 133.8 | 37.09 | 330.0 |
| walled | fixed_equal | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 3 | 0.42 | 245.4 | 32.42 | 330.0 |
| walled | classical_sf2 | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 4 | 0.33 | 238.8 | 54.87 | 330.0 |
| walled | residual_sf | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 2 | 0.36 | 285.0 | 11.9 | 330.0 |
| walled | fixed_equal | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 3 | 0.34 | 179.2 | 54.09 | 330.0 |
| walled | classical_sf2 | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 0 | 0.52 | 283.8 | 10.6 | 330.0 |
| walled | residual_sf | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 1 | 0.48 | 30.2 | 35.76 | 330.0 |
| walled | fixed_equal | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 2 | 0.45 | 156.2 | 58.1 | 330.0 |
| walled | classical_sf2 | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 2 | 0.38 | 283.4 | 10.8 | 330.0 |
