#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
set -u
printf 'ROS_DISTRO=%s\n' "${ROS_DISTRO:-}"
gz sim --versions
ros2 pkg executables ros_gz_bridge
ros2 pkg executables ros_gz_sim
dpkg-query -W -f='${Package}=${Version}\n' \
  ros-jazzy-ros-gz-sim ros-jazzy-ros-gz-bridge ros-jazzy-ros-gz-interfaces
dpkg-query -W -f='${Package}=${Version}\n' | LC_ALL=C sort
