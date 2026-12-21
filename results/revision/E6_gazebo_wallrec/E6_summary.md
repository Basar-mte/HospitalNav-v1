# E6: Gazebo check of the passive-safety veto (PSV)

Folder `/home/roky-ubuntu/Desktop/E6_gazebo_run/results_E6_wall_recovery`, tier walled, walkers crowd45. Contact: centre distance < 0.5 m. Robot-initiated: robot speed > 0.02 m/s and its velocity closes the gap.

## This campaign (30 runs)

| Arm | Driver | Runs | Reached | Contacts | Robot-initiated | Walker-initiated | Runs with robot-init. | Max robot speed at contact (m/s) | Min dist (m) |
|---|---|---|---|---|---|---|---|---|---|
| C  PSV, no escape | classical_sf2 | 10 | 0 | 32 | 0 | 32 | 0 | 0.00 | 0.33 |
| C  PSV, no escape | fixed_equal | 10 | 0 | 38 | 0 | 38 | 0 | 0.00 | 0.34 |
| C  PSV, no escape | residual_sf | 10 | 0 | 18 | 0 | 18 | 0 | 0.00 | 0.33 |


PSV modes (share of control steps, all PSV runs): nominal 28.1 %, pullover 8.5 %, intervene 2.4 %, backup 3.4 %, evade 3.1 %, hold 51.0 %, assist 22.7 %, warn 98.2 %, recover 3.6 %

Actuator (from 396 stop commands): latency median 0.10 s (p90 0.10), mean deceleration to rest median 2.57 m/s^2 (p10 1.94). The filter assumed t_l = 0, a_b = inf.

