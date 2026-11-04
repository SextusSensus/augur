#!/usr/bin/env bash
set -eo pipefail
output_dir="${1:?output directory required}";mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash;install_root="${ROUND629_INSTALL_ROOT:-/ws/install}";source "${install_root}/setup.bash";set -u
exe="${install_root}/worldmodel_ros_bridge/lib/worldmodel_ros_bridge/round629_restart_probe"
ROS_DOMAIN_ID=141 "${exe}" gateway --output-dir "${output_dir}" --duration 12 & gateway=$!
ROS_DOMAIN_ID=142 "${exe}" alien --output-dir "${output_dir}" --duration 10 & alien=$!
sleep 1
ROS_DOMAIN_ID=141 "${exe}" publisher --epoch 1 --output-dir "${output_dir}" --duration 3 & epoch1=$!
wait "${epoch1}"
sleep 1
ROS_DOMAIN_ID=141 "${exe}" late_probe --output-dir "${output_dir}" --duration 2 & late=$!
wait "${late}"
ROS_DOMAIN_ID=141 "${exe}" publisher --epoch 2 --output-dir "${output_dir}" --duration 4 & epoch2=$!
wait "${epoch2}"
wait "${gateway}"
wait "${alien}"
