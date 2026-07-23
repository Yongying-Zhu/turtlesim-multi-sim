#!/usr/bin/env bash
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
source install/setup.bash

echo "Turtle 1: 1/2/3/4 | Turtle 2: W/S/A/D | Turtle 3: 7/8/9/0 | Q: quit"
ros2 launch turtle8 three_sims_projection.launch.py "$@" teleop:=false &
LAUNCH_PID=$!
cleanup() {
  kill -INT "$LAUNCH_PID" 2>/dev/null || true
  wait "$LAUNCH_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
sleep 1
ros2 run turtle8 three_turtle_teleop --ros-args -p mode:=projection
