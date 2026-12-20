# E6: Gazebo check of the passive-safety veto (PSV)

Naming: the **swept filter** is the safety filter of the submitted paper; the **passive-safety veto (PSV)** is the new filter of the revised manuscript. In the code the PSV is `shield_version:=3` (`safety_v3.py`) and the swept filter is `shield_version:=2`.

Scripts for the revision's Gazebo experiment. `bash ros2/sim/e6/make_folder.sh TARGET` assembles a
self-contained run folder from this repository; copy it to the Ubuntu PC, run one script, and copy
the whole folder back. The paths below are relative to that folder.

## The question

Does the PSV remove the robot-initiated contacts seen in the published Gazebo runs?
In those runs, the escape recovery bypassed the filter, and the swept filter assumed that people avoid a stopped robot.

Re-analysing the published 120 walled-ward runs with 45 walkers shows about half the contacts
started with the robot moving toward the person. That happened even with the escape off.

## The design: 90 runs, about 2 to 4 hours

Every run uses the walled ward with 45 walkers. Pedestrians come from ground truth (the PSV needs all of
them within 8 m). Each run is the nurse desk to emergency room task, with 300 s of simulated time.

The run matrix:

- **3 drivers:** `residual_sf`, `fixed_equal` (SAC-CARS) and `classical_sf2` (tuned SF).
- **3 arms:**
  - **A:** swept filter with the escape on (the published setting).
  - **B:** swept filter with the escape off.
  - **C:** PSV with the escape off.
- **Seeds:** 1 to 10, the same as the published study.

The script interleaves the arms by seed, so an interrupted campaign stays balanced.

PSV settings:

- **Pedestrian acceleration bound:** a_h = 2 m/s².
- **Wheelbase:** 0.20 m. The chassis's own wheelbase is 0.137 m, but `gz_cmd_adapter.py` makes it drive the
  curvature tan(δ)/0.20 of the training model, which is the arc the filter must check.
- **Braking bounds:** latency t_l and deceleration a_b are measured in the smoke test and then fixed
  for all runs. The chosen values are in `results_E6/v3_params.txt`.

## What you need

These are the same requirements as the published Gazebo study:

- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic.
- `ros-jazzy-rmw-cyclonedds-cpp`.
- `pip install stable-baselines3 torch gymnasium numpy pyyaml`, in the Python that ROS uses.

## Run

Open a **new terminal**. Do not source your old `~/hn_ws` workspace in it; check `~/.bashrc`.

```bash
cd E6_gazebo_run
bash run_E6.sh smoke     # optional first: build + one test run, about 5 min
bash run_E6.sh           # everything; run it again to continue after a stop or reboot
```

The script checks the setup and stops with a clear message if something is missing. It then:

1. builds the workspace in `ws/`;
2. runs one smoke test, checking that the PSV runs and the new log columns are written;
3. runs the 90 runs;
4. writes `results_E6/E6_summary.md`.

Do not run another Gazebo simulation at the same time, because the cleanup between runs stops it.

## Copy back

```bash
bash clean_for_copy.sh   # deletes ws/build, ws/install, ws/log only; keeps results_E6/
```

Then copy the whole `E6_gazebo_run` folder back to the project folder on the Windows PC. If the
script stopped with an error, copy the folder back as it is. `results_E6/run_E6.log` says what happened.

## What is in the folder

| Path | What it is |
|---|---|
| `run_E6.sh` | the one script: checks, build, smoke test, campaign, summary |
| `ws/src/hospitalnav_deploy` | the ROS 2 package with the E6 changes (below) and the robot meshes |
| `ws/src/hospitalnav_gz_plugins` | the walker plugins, unchanged |
| `models/` | `residual_sf_s2` and `fixed_equal_s2`, identical to the published models (md5 checked) |
| `sim/run_campaign.py`, `sim/clean_sim.sh` | the published campaign runner, with `--shield 3` and `--v3-*` added |
| `analysis/analyze_e6.py` | contact classification and the summary (numpy only) |
| `analysis/choose_v3_params.py` | smoke-test check and the measured braking bounds |
| `results_E6/` | one folder per run (`result.json`, `run.csv`, `peds.csv`, `run.log`), `campaign.json`, logs |

## Changes to the ROS 2 package for E6

The swept-filter path is unchanged, so arms A and B behave as in the published study.

- `safety_v3.py`: the vendored benchmark PSV. Only the import block differs, plus
  `V3_WHEELBASE`, which sets the wheelbase of the executed curvature (0.20 m in Gazebo, see above).
- `controller_node.py`: `shield_version:=3`. It reads the full-resolution scan and `/people_all`,
  and publishes `/v3_stats`.
- `gt_pedestrians.py`: a new `/people_all` topic, with every walker within 8 m and its world
  velocity in the robot frame.
- `csv_logger.py`: appended columns `v_odom`, `ped_min_id`, `ped_min_x`, `ped_min_y` and `v3_stats`.
  The columns are appended, so older readers still work.
- `launch/gz_bringup.launch.py`: `v3_tl`, `v3_ab` and `v3_ah` arguments.
