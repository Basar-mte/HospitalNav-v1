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
| walled | residual_sf | crowd45 | 1 | on | reached | 1/1 | 7/0 | 4 | 0.44 | 197.8 | 60.33 | 293.6 |
| walled | fixed_equal | crowd45 | 1 | on | reached | 1/1 | 2/0 | 6 | 0.37 | 197.0 | 54.06 | 287.2 |
| walled | classical_sf2 | crowd45 | 1 | on | reached | 1/1 | 2/0 | 10 | 0.36 | 241.4 | 57.32 | 310.8 |
| walled | residual_sf | crowd45 | 1 | off | reached | 1/1 | 0/0 | 0 | 0.50 | 131.2 | 46.89 | 194.8 |
| walled | fixed_equal | crowd45 | 1 | off | reached | 1/1 | 0/0 | 14 | 0.34 | 199.4 | 48.3 | 270.2 |
| walled | classical_sf2 | crowd45 | 1 | off | reached | 1/1 | 0/0 | 2 | 0.37 | 171.0 | 52.43 | 239.4 |
| walled | residual_sf | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 0 | 0.53 | 9.0 | 11.21 | 330.0 |
| walled | fixed_equal | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 0 | 0.52 | 17.4 | 6.22 | 330.0 |
| walled | classical_sf2 | crowd45 | 1 | off | timeout | 0/1 | 0/0 | 3 | 0.41 | 208.8 | 57.91 | 330.0 |
| walled | residual_sf | crowd45 | 2 | on | timeout | 0/1 | 17/0 | 3 | 0.38 | 174.0 | 50.21 | 330.0 |
| walled | fixed_equal | crowd45 | 2 | on | reached | 1/1 | 0/0 | 8 | 0.43 | 180.0 | 65.46 | 274.6 |
| walled | classical_sf2 | crowd45 | 2 | on | reached | 1/1 | 2/0 | 3 | 0.40 | 192.2 | 51.49 | 256.6 |
| walled | residual_sf | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 0 | 0.61 | 122.8 | 16.98 | 330.0 |
| walled | fixed_equal | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 12 | 0.41 | 276.6 | 29.36 | 330.0 |
| walled | classical_sf2 | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 0 | 0.56 | 287.0 | 10.24 | 330.0 |
| walled | residual_sf | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 1 | 0.40 | 135.4 | 18.89 | 330.0 |
| walled | fixed_equal | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 5 | 0.36 | 217.2 | 54.0 | 330.0 |
| walled | classical_sf2 | crowd45 | 2 | off | timeout | 0/1 | 0/0 | 4 | 0.41 | 202.2 | 71.63 | 330.0 |
| walled | residual_sf | crowd45 | 3 | on | timeout | 0/1 | 8/0 | 8 | 0.41 | 204.6 | 69.62 | 330.0 |
| walled | fixed_equal | crowd45 | 3 | on | reached | 1/1 | 2/0 | 8 | 0.44 | 182.2 | 46.67 | 247.4 |
| walled | classical_sf2 | crowd45 | 3 | on | timeout | 0/1 | 6/0 | 13 | 0.40 | 282.2 | 44.82 | 330.0 |
| walled | residual_sf | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 14 | 0.44 | 185.8 | 9.97 | 330.0 |
| walled | fixed_equal | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 6 | 0.40 | 265.2 | 23.86 | 330.0 |
| walled | classical_sf2 | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 11 | 0.39 | 275.2 | 40.88 | 330.0 |
| walled | residual_sf | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 1 | 0.43 | 60.6 | 74.12 | 330.0 |
| walled | fixed_equal | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 1 | 0.48 | 153.2 | 12.19 | 330.0 |
| walled | classical_sf2 | crowd45 | 3 | off | timeout | 0/1 | 0/0 | 5 | 0.36 | 221.4 | 60.48 | 330.0 |
| walled | residual_sf | crowd45 | 4 | on | reached | 1/1 | 1/0 | 5 | 0.44 | 120.6 | 49.26 | 187.8 |
| walled | fixed_equal | crowd45 | 4 | on | reached | 1/1 | 2/0 | 4 | 0.47 | 187.4 | 52.31 | 273.8 |
| walled | classical_sf2 | crowd45 | 4 | on | reached | 1/1 | 1/0 | 9 | 0.43 | 160.6 | 48.7 | 234.2 |
| walled | residual_sf | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 1 | 0.49 | 37.2 | 24.75 | 330.0 |
| walled | fixed_equal | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 3 | 0.36 | 252.0 | 31.65 | 330.0 |
| walled | classical_sf2 | crowd45 | 4 | off | reached | 1/1 | 0/0 | 6 | 0.32 | 195.6 | 54.84 | 259.8 |
| walled | residual_sf | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 0 | 0.87 | 9.4 | 9.39 | 330.0 |
| walled | fixed_equal | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 0 | 1.32 | 0.0 | 13.85 | 330.0 |
| walled | classical_sf2 | crowd45 | 4 | off | timeout | 0/1 | 0/0 | 4 | 0.33 | 215.6 | 37.74 | 330.0 |
| walled | residual_sf | crowd45 | 5 | on | timeout | 0/1 | 11/0 | 4 | 0.32 | 228.2 | 53.06 | 330.0 |
| walled | fixed_equal | crowd45 | 5 | on | timeout | 0/1 | 4/0 | 11 | 0.43 | 282.6 | 42.24 | 330.0 |
| walled | classical_sf2 | crowd45 | 5 | on | reached | 1/1 | 1/0 | 4 | 0.34 | 138.0 | 49.46 | 206.4 |
| walled | residual_sf | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 1 | 0.46 | 255.8 | 22.49 | 330.0 |
| walled | fixed_equal | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 6 | 0.44 | 277.4 | 29.16 | 330.0 |
| walled | classical_sf2 | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 2 | 0.41 | 291.4 | 19.92 | 330.0 |
| walled | residual_sf | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 1 | 0.46 | 60.6 | 38.75 | 330.0 |
| walled | fixed_equal | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 1 | 0.46 | 141.6 | 23.23 | 330.0 |
| walled | classical_sf2 | crowd45 | 5 | off | timeout | 0/1 | 0/0 | 7 | 0.36 | 222.4 | 53.46 | 330.0 |
| walled | residual_sf | crowd45 | 6 | on | reached | 1/1 | 11/0 | 7 | 0.43 | 223.6 | 64.75 | 321.2 |
| walled | fixed_equal | crowd45 | 6 | on | reached | 1/1 | 5/0 | 13 | 0.40 | 195.0 | 46.79 | 256.8 |
| walled | classical_sf2 | crowd45 | 6 | on | reached | 1/1 | 2/0 | 5 | 0.40 | 178.0 | 54.9 | 241.8 |
| walled | residual_sf | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 0 | 0.51 | 266.4 | 20.19 | 330.0 |
| walled | fixed_equal | crowd45 | 6 | off | reached | 1/1 | 0/0 | 5 | 0.40 | 168.0 | 46.66 | 236.4 |
| walled | classical_sf2 | crowd45 | 6 | off | reached | 1/1 | 0/0 | 0 | 0.54 | 107.0 | 47.26 | 178.6 |
| walled | residual_sf | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 4 | 0.44 | 156.6 | 50.06 | 330.0 |
| walled | classical_sf2 | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 1 | 0.48 | 267.4 | 14.32 | 330.0 |
| walled | residual_sf | crowd45 | 7 | on | timeout | 0/1 | 9/0 | 7 | 0.40 | 246.6 | 51.2 | 330.0 |
| walled | fixed_equal | crowd45 | 7 | on | timeout | 0/1 | 13/0 | 3 | 0.45 | 49.0 | 51.94 | 330.0 |
| walled | classical_sf2 | crowd45 | 7 | on | timeout | 0/1 | 10/0 | 20 | 0.36 | 278.4 | 31.45 | 330.0 |
| walled | residual_sf | crowd45 | 7 | off | reached | 1/1 | 0/0 | 1 | 0.49 | 97.6 | 50.05 | 168.6 |
| walled | fixed_equal | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 1 | 0.44 | 43.0 | 25.19 | 330.0 |
| walled | classical_sf2 | crowd45 | 7 | off | reached | 1/1 | 0/0 | 4 | 0.43 | 118.8 | 46.73 | 186.2 |
| walled | fixed_equal | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 3 | 0.46 | 142.0 | 55.38 | 330.0 |
| walled | classical_sf2 | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 7 | 0.34 | 237.4 | 54.19 | 330.0 |
| walled | residual_sf | crowd45 | 8 | on | timeout | 0/1 | 9/0 | 7 | 0.42 | 236.8 | 50.37 | 330.0 |
| walled | fixed_equal | crowd45 | 8 | on | timeout | 0/1 | 6/0 | 4 | 0.43 | 167.6 | 39.47 | 330.0 |
| walled | classical_sf2 | crowd45 | 8 | on | reached | 1/1 | 3/0 | 3 | 0.39 | 200.6 | 51.09 | 263.4 |
| walled | residual_sf | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 7 | 0.41 | 286.2 | 22.59 | 330.0 |
| walled | fixed_equal | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 7 | 0.33 | 186.2 | 37.31 | 330.0 |
| walled | classical_sf2 | crowd45 | 8 | off | reached | 1/1 | 0/0 | 3 | 0.48 | 154.6 | 50.41 | 212.4 |
| walled | residual_sf | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 0 | 0.70 | 13.2 | 19.11 | 330.0 |
| walled | fixed_equal | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 1 | 0.49 | 60.0 | 19.12 | 330.0 |
| walled | classical_sf2 | crowd45 | 8 | off | timeout | 0/1 | 0/0 | 3 | 0.33 | 222.6 | 52.95 | 330.0 |
| walled | residual_sf | crowd45 | 9 | on | reached | 1/1 | 4/0 | 4 | 0.36 | 170.4 | 63.48 | 249.6 |
| walled | fixed_equal | crowd45 | 9 | on | reached | 1/1 | 2/0 | 6 | 0.38 | 168.2 | 47.06 | 244.6 |
| walled | classical_sf2 | crowd45 | 9 | on | reached | 1/1 | 0/0 | 2 | 0.40 | 164.8 | 48.56 | 218.6 |
| walled | residual_sf | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 4 | 0.39 | 270.6 | 26.68 | 330.0 |
| walled | fixed_equal | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 2 | 0.43 | 279.4 | 20.99 | 330.0 |
| walled | classical_sf2 | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 9 | 0.43 | 281.8 | 23.09 | 330.0 |
| walled | residual_sf | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 0 | 0.52 | 147.4 | 11.13 | 330.0 |
| walled | fixed_equal | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 2 | 0.40 | 257.8 | 16.86 | 330.0 |
| walled | classical_sf2 | crowd45 | 9 | off | timeout | 0/1 | 0/0 | 6 | 0.41 | 272.4 | 40.15 | 330.0 |
| walled | residual_sf | crowd45 | 10 | on | timeout | 0/1 | 10/0 | 14 | 0.36 | 275.2 | 41.85 | 330.0 |
| walled | fixed_equal | crowd45 | 10 | on | timeout | 0/1 | 9/0 | 0 | 0.50 | 16.6 | 35.98 | 330.0 |
| walled | classical_sf2 | crowd45 | 10 | on | reached | 1/1 | 0/0 | 4 | 0.47 | 181.6 | 52.6 | 250.2 |
| walled | residual_sf | crowd45 | 10 | off | reached | 1/1 | 0/0 | 4 | 0.36 | 127.0 | 47.52 | 192.0 |
| walled | fixed_equal | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 4 | 0.43 | 246.4 | 29.23 | 330.0 |
| walled | classical_sf2 | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 0 | 0.51 | 286.2 | 11.16 | 330.0 |
| walled | residual_sf | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 1 | 0.49 | 33.2 | 23.73 | 330.0 |
| walled | fixed_equal | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 0 | 0.56 | 86.6 | 35.26 | 330.0 |
| walled | classical_sf2 | crowd45 | 10 | off | timeout | 0/1 | 0/0 | 1 | 0.39 | 242.2 | 24.79 | 330.0 |
| walled | fixed_equal | crowd45 | 6 | off | timeout | 0/1 | 0/0 | 0 | 0.52 | 102.2 | 16.15 | 330.0 |
| walled | residual_sf | crowd45 | 7 | off | timeout | 0/1 | 0/0 | 1 | 0.42 | 91.4 | 84.53 | 330.0 |
