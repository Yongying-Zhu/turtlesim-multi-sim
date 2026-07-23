#!/usr/bin/env bash
# One-time setup for ROS 2 Humble on Ubuntu 22.04.
# Checks dependencies, then builds the workspace.
set -eo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$WS"

DISTRO="${ROS_DISTRO:-humble}"

# --- source ROS 2 ------------------------------------------------------
if [[ -z "${ROS_DISTRO:-}" ]]; then
  if [[ -f "/opt/ros/$DISTRO/setup.bash" ]]; then
    # shellcheck disable=SC1090
    source "/opt/ros/$DISTRO/setup.bash"
  else
    echo "ERROR: /opt/ros/$DISTRO/setup.bash not found." >&2
    echo "       Install ROS 2 Humble, or set ROS_DISTRO to your distro." >&2
    exit 1
  fi
fi
echo ">> ROS 2 distro : $ROS_DISTRO"
echo ">> Ubuntu       : $(lsb_release -rs 2>/dev/null || echo unknown)"

# --- dependencies ------------------------------------------------------
missing=()
ros2 pkg list 2>/dev/null | grep -qx turtlesim || missing+=("ros-$ROS_DISTRO-turtlesim")
command -v colcon >/dev/null                   || missing+=("python3-colcon-common-extensions")
python3 -c "import matplotlib" 2>/dev/null     || missing+=("python3-matplotlib")

if (( ${#missing[@]} )); then
  echo ">> installing: ${missing[*]}"
  sudo apt-get update
  sudo apt-get install -y "${missing[@]}"
else
  echo ">> dependencies : all present"
fi

# --- setuptools note (Humble-specific) ---------------------------------
# Humble predates the setup.py-install deprecation. With a newer setuptools,
# colcon prints SetuptoolsDeprecationWarning on every ament_python build.
# The build still SUCCEEDS -- this is noise, not an error. Pin to silence it.
SETUPTOOLS_VER="$(python3 -c 'import setuptools; print(setuptools.__version__)' 2>/dev/null || echo 0)"
SETUPTOOLS_MAJOR="${SETUPTOOLS_VER%%.*}"
if (( SETUPTOOLS_MAJOR > 58 )); then
  echo ">> note         : setuptools $SETUPTOOLS_VER will print deprecation"
  echo "                  warnings during the build. Harmless. To silence:"
  echo "                    pip install setuptools==58.2.0 packaging==21.3"
fi

# --- build -------------------------------------------------------------
echo ">> building turtle8"
colcon build --packages-select turtle8 --symlink-install

echo
echo "Build complete. Now run:  ./run.sh"
