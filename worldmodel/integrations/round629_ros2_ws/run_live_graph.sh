#!/usr/bin/env bash
set -eo pipefail

output_dir="${1:?output directory required}"
duration="${2:-8}"
mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash
install_root="${ROUND629_INSTALL_ROOT:-/ws/install}"
source "${install_root}/setup.bash"
set -u
export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-129}"
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp

ros2 run worldmodel_ros_bridge round629_node safety_gateway --output-dir "${output_dir}" --duration "${duration}" &
gateway_pid=$!
ros2 run worldmodel_ros_bridge round629_node virtual_device --output-dir "${output_dir}" --duration "${duration}" &
device_pid=$!
ros2 run worldmodel_ros_bridge round629_node reasoning_client --output-dir "${output_dir}" --duration "${duration}" &
reasoner_pid=$!
ros2 run worldmodel_ros_bridge round629_node state_source --output-dir "${output_dir}" --duration "${duration}" &
state_pid=$!

sleep 3
ros2 node list --no-daemon | sort > "${output_dir}/graph_nodes.txt"
ros2 topic list --no-daemon -t | sort > "${output_dir}/graph_topics.txt"
topic_info() {
  local topic="$1"
  local destination="$2"
  local attempt
  for attempt in 1 2 3 4 5; do
    if ros2 topic info --no-daemon --verbose "${topic}" > "${destination}" 2>/dev/null \
      && test -s "${destination}"; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}
for topic in state proposal decision acknowledgement outcome; do
  topic_info "/worldmodel/${topic}" "${output_dir}/topic_${topic}.txt"
done
ros2 doctor --report > "${output_dir}/ros2_doctor.txt"

wait "${gateway_pid}"
wait "${device_pid}"
wait "${reasoner_pid}"
wait "${state_pid}"
