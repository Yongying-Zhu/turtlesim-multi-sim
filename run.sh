#!/usr/bin/env bash
# Launch turtlesim + driver + logger + live plot.
#
#   ./run.sh                                  # run forever
#   ./run.sh laps:=2.0                        # stop after two eights
#   ./run.sh amplitude:=4.0 period:=12.0      # bigger and faster
#   ./run.sh closed_loop:=false               # feedforward only, watch it drift
#   ./run.sh live_plot:=false                 # log only, no plot window
#
# Any argument is forwarded straight to ros2 launch.
set -eo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$WS"

if [[ ! -f install/setup.bash ]]; then
  echo "ERROR: workspace not built. Run ./build.sh first." >&2
  exit 1
fi

if [[ -z "${ROS_DISTRO:-}" ]]; then
  source "/opt/ros/${ROS_DISTRO:-humble}/setup.bash"
fi

# shellcheck disable=SC1091
source install/setup.bash

echo ">> launching (Ctrl-C to stop)"
ros2 launch turtle8 turtle8.launch.py "$@"
