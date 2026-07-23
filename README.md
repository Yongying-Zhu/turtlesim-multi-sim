# ROS 2 Turtlesim Multi-Simulator Demo

Two keyboard-controlled ROS 2 Humble demos:

1. Three turtles in one `turtlesim` process and canvas.
2. Three independent `turtlesim` processes, with SIM2 and SIM3 projected into
   SIM1 by periodic pose alignment.

The second demo adds red/green/blue trails, terminal timing diagnostics, and a
live visualization of projection latency and residual error.

## Requirements

- Ubuntu 22.04
- ROS 2 Humble
- `turtlesim`, `colcon`, and `python3-matplotlib`
- A graphical desktop session

## Build

```bash
git clone https://github.com/Yongying-Zhu/turtlesim-multi-sim.git
cd turtlesim-multi-sim
chmod +x build.sh run_three_turtles.sh run_three_sims.sh
./build.sh
```

## Run

```bash
# One simulator containing three turtles
./run_three_turtles.sh

# Three simulators with SIM2/SIM3 projected into SIM1
./run_three_sims.sh
```

Disable the extra alignment visualization window if needed:

```bash
./run_three_sims.sh visualization:=false
```

## Controls

| Turtle | Forward | Backward | Left | Right |
|---|---|---|---|---|
| 1 | `1` | `2` | `3` | `4` |
| 2 | `W` | `S` | `A` | `D` |
| 3 | `7` | `8` | `9` | `0` |

Hold a key for continuous motion. Press `Q` or `Ctrl-C` to stop.

## Reading the visualization

- The top diagram contrasts a shared process/canvas with three independent
  simulators connected by forced pose alignment.
- Solid dots are turtles displayed in SIM1.
- `x` markers are source poses from SIM2 or SIM3.
- Dashed segments show residual projection error.
- `err`, `skew`, and `age` report position error, receive-time difference, and
  projection data age.

`turtlesim/Pose` has no message header, so timing values use local ROS receive
timestamps rather than source-provided sample timestamps.

The original figure-eight demo remains available through `./run.sh`.
