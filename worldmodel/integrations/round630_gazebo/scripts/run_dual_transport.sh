#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash
set -u
output=${1:-/evidence}
mkdir -p "$output"

capture_topic_info() {
  topic=$1; destination=$2; errors=$3
  found=0
  for _ in 1 2 3 4 5; do
    if ros2 topic info --no-daemon --spin-time 3 -v "$topic" >"$destination" 2>"$errors" \
        && ! grep -q '_UNKNOWN_' "$destination"; then
      found=1
      break
    fi
    sleep 0.2
  done
  [[ "$found" == 1 ]]
}

run_one() {
  embodiment=$1; world=$2; domain=$3; joint_topic=$4; shift 4
  export ROS_DOMAIN_ID=$domain
  : >"$output/${embodiment}_adapter.jsonl"
  : >"$output/${embodiment}_source.jsonl"
  : >"$output/${embodiment}_sink.jsonl"
  # Give every launched component its own process group.  `ros2 run` spawns the
  # installed executable as a child, so terminating only the wrapper PID would
  # leak the actual node into the next embodiment run.
  setsid gz sim -s -r -v 3 "/opt/worldmodel/round630/worlds/${world}.sdf" >"$output/${embodiment}_gazebo.log" 2>&1 & gz_pid=$!
  ready=0
  for _ in $(seq 1 50); do
    if gz topic -l | grep -q "$joint_topic"; then ready=1; break; fi
    sleep 0.1
  done
  [[ "$ready" == 1 ]]
  setsid ros2 run ros_gz_bridge parameter_bridge "$@" >"$output/${embodiment}_ros_gz_bridge.log" 2>&1 & bridge_pid=$!
  setsid ros2 run worldmodel_gazebo_bridge round630_validated_adapter --ros-args -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_adapter.jsonl" >"$output/${embodiment}_adapter.log" 2>&1 & adapter_pid=$!
  setsid ros2 run worldmodel_gazebo_bridge round630_state_sink --ros-args -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_sink.jsonl" >"$output/${embodiment}_sink.log" 2>&1 & sink_pid=$!
  setsid ros2 run worldmodel_gazebo_bridge round630_command_source --ros-args -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_source.jsonl" >"$output/${embodiment}_source.log" 2>&1 & source_pid=$!
  sleep 7
  # Each embodiment deliberately occupies a distinct DDS domain.  Bypass the
  # long-lived ros2cli daemon so discovery is performed inside the domain set
  # immediately above instead of against a daemon cached in an earlier domain.
  : >"$output/${embodiment}_ros_nodes.txt"
  for _ in 1 2 3; do
    ros2 node list --no-daemon --spin-time 3 | LC_ALL=C sort >"$output/${embodiment}_ros_nodes.txt"
    [[ "$(wc -l <"$output/${embodiment}_ros_nodes.txt")" -eq 4 ]] && break
  done
  [[ "$(wc -l <"$output/${embodiment}_ros_nodes.txt")" -eq 4 ]]
  topics_ready=0
  for _ in 1 2 3 4 5; do
    ros2 topic list --no-daemon --spin-time 3 -t | LC_ALL=C sort >"$output/${embodiment}_ros_topics.txt"
    if grep -q "/worldmodel/gazebo/${embodiment}/state \[worldmodel_msgs/msg/StateFrame\]" \
        "$output/${embodiment}_ros_topics.txt" \
        && grep -q "/worldmodel/gazebo/${embodiment}/decision \[worldmodel_msgs/msg/CommandDecision\]" \
        "$output/${embodiment}_ros_topics.txt"; then
      topics_ready=1; break
    fi
    sleep 0.2
  done
  [[ "$topics_ready" == 1 ]]
  capture_topic_info "/worldmodel/gazebo/${embodiment}/state" \
    "$output/${embodiment}_generated_state_info.txt" "$output/${embodiment}_state_discovery_stderr.txt"
  capture_topic_info "/worldmodel/gazebo/${embodiment}/decision" \
    "$output/${embodiment}_generated_decision_info.txt" "$output/${embodiment}_decision_discovery_stderr.txt"
  gz topic -l | LC_ALL=C sort >"$output/${embodiment}_gz_topics.txt"
  ps -eo pid,ppid,comm,args >"$output/${embodiment}_processes.txt"
  for pid in "$source_pid" "$sink_pid" "$adapter_pid" "$bridge_pid" "$gz_pid"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
  sleep 1
  # Enforce the lifecycle bound if a ROS or Gazebo child does not finish its
  # signal handler.  Targets are the five explicit per-run process groups.
  for pid in "$source_pid" "$sink_pid" "$adapter_pid" "$bridge_pid" "$gz_pid"; do kill -KILL -- "-$pid" 2>/dev/null || true; done
  for pid in "$source_pid" "$sink_pid" "$adapter_pid" "$bridge_pid" "$gz_pid"; do wait "$pid" 2>/dev/null || true; done
  ps -eo pid,ppid,pgid,comm,args >"$output/${embodiment}_post_cleanup_processes.txt"
  if grep -E "${world}\.sdf|round630_(validated|state|command)|parameter_bridge" \
      "$output/${embodiment}_post_cleanup_processes.txt" | grep -v 'grep -E'; then
    echo "component leaked after ${embodiment} cleanup" >&2
    return 1
  fi
}

run_one arm6_gripper arm_reach 151 "/world/arm_reach/model/arm6_gripper/joint_state" \
  "/world/arm_reach/model/arm6_gripper/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model" \
  "/worldmodel/arm/shoulder_pan/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/shoulder_lift/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/elbow/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_1/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_2/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_3/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"

run_one mobile_manipulator mobile_push 152 "/world/mobile_push/model/mobile_manipulator/joint_state" \
  "/world/mobile_push/model/mobile_manipulator/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model" \
  "/worldmodel/mobile/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist"
