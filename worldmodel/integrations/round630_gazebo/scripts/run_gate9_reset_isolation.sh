#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash
set -u

output=${1:?output required}; embodiment=${2:?embodiment required}; domain=${3:-120}
mkdir -p "$output"; export ROS_DOMAIN_ID=$domain
case "$embodiment" in
 arm6_gripper)
  world=arm_reach; pose_topic=/world/arm_reach/pose/info
  joint_topic=/world/arm_reach/model/arm6_gripper/joint_state
  sessions=(round630-gate9-arm-session-1 round630-gate9-arm-session-2)
  bridges=(
   "/world/arm_reach/model/arm6_gripper/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model"
   "/worldmodel/arm/shoulder_pan/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
   "/worldmodel/arm/shoulder_lift/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
   "/worldmodel/arm/elbow/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
   "/worldmodel/arm/wrist_1/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
   "/worldmodel/arm/wrist_2/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
   "/worldmodel/arm/wrist_3/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double") ;;
 mobile_manipulator)
  world=mobile_push; pose_topic=/world/mobile_push/pose/info
  joint_topic=/world/mobile_push/model/mobile_manipulator/joint_state
  sessions=(round630-gate9-mobile-session-1 round630-gate9-mobile-session-2)
  bridges=(
   "/world/mobile_push/model/mobile_manipulator/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model"
   "/worldmodel/mobile/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist") ;;
 *) exit 2 ;;
esac

setsid gz sim -s -r -v 3 "/opt/worldmodel/round630/worlds/${world}.sdf" >"$output/gazebo.log" 2>&1 & gz_pid=$!
ready=0
for _ in $(seq 1 80);do if gz topic -l|grep -q "$joint_topic";then ready=1;break;fi;sleep .1;done
[[ "$ready" == 1 ]]
setsid ros2 run ros_gz_bridge parameter_bridge "${bridges[@]}" >"$output/bridge_epoch1.log" 2>&1 & bridge_pid=$!
bridge_ready=0
for _ in $(seq 1 100);do if grep -q 'Creating .*Bridge:' "$output/bridge_epoch1.log" 2>/dev/null;then bridge_ready=1;break;fi;sleep .1;done
[[ "$bridge_ready" == 1 ]];sleep .5
timeout 10 gz topic -e -n 3 -t "$pose_topic" >"$output/initial_pose.pbtxt"

wait_for(){ pattern=$1;file=$2;limit=${3:-120};found=0;for _ in $(seq 1 "$limit");do
 if grep -q "$pattern" "$file" 2>/dev/null;then found=1;break;fi;sleep .1;done;[[ "$found" == 1 ]]; }

run_phase(){
 phase=$1;epoch=$2;session=$3;old_session=$4
 : >"$output/epoch${epoch}_adapter.jsonl";: >"$output/epoch${epoch}_gateway.jsonl";: >"$output/epoch${epoch}_probe.jsonl"
 setsid ros2 run worldmodel_gazebo_bridge round630_epoch_adapter --ros-args -p embodiment:="$embodiment" \
  -p output:="${output}/epoch${epoch}_adapter.jsonl" -p epoch:="$epoch" -p session:="$session" \
  >"$output/epoch${epoch}_adapter.log" 2>&1 & adapter_pid=$!
 setsid ros2 run worldmodel_gazebo_bridge round630_reset_isolation_gateway --ros-args -p embodiment:="$embodiment" \
  -p output:="${output}/epoch${epoch}_gateway.jsonl" -p epoch:="$epoch" -p session:="$session" \
  >"$output/epoch${epoch}_gateway.log" 2>&1 & gateway_pid=$!
 setsid ros2 run worldmodel_gazebo_bridge round630_reset_isolation_probe --ros-args -p embodiment:="$embodiment" \
  -p output:="${output}/epoch${epoch}_probe.jsonl" -p epoch:="$epoch" -p session:="$session" \
  -p old_session:="$old_session" -p phase:="$phase" >"$output/epoch${epoch}_probe.log" 2>&1 & probe_pid=$!
 wait_for 'epoch_valid_decision_published' "$output/epoch${epoch}_gateway.jsonl"
 wait_for 'epoch_command_to_gazebo_primitive' "$output/epoch${epoch}_adapter.jsonl"
 count=0
 for _ in $(seq 1 120);do count=$(grep -c 'epoch_state_accepted' "$output/epoch${epoch}_gateway.jsonl" 2>/dev/null||true);[[ "$count" -ge 10 ]]&&break;sleep .1;done
 [[ "$count" -ge 10 ]]
 if [[ "$phase" == 2 ]];then
  count=0;for _ in $(seq 1 120);do count=$(grep -c '"source": "attack-' "$output/epoch${epoch}_gateway.jsonl" 2>/dev/null||true);[[ "$count" -ge 6 ]]&&break;sleep .1;done
  [[ "$count" -eq 6 ]]
 fi
 sleep 1
 for pid in "$probe_pid" "$gateway_pid" "$adapter_pid";do kill -TERM -- "-$pid" 2>/dev/null||true;done;sleep .5
 for pid in "$probe_pid" "$gateway_pid" "$adapter_pid";do kill -KILL -- "-$pid" 2>/dev/null||true;wait "$pid" 2>/dev/null||true;done
}

run_phase 1 1 "${sessions[0]}" "${sessions[0]}"
timeout 10 gz topic -e -n 3 -t "$pose_topic" >"$output/moved_pose.pbtxt"
ps -eo pid,ppid,pgid,state,comm,args >"$output/pre_reset_process_table.txt"
gz service -s "/world/${world}/control" --reqtype gz.msgs.WorldControl --reptype gz.msgs.Boolean \
 --timeout 5000 --req 'reset { all: true }' >"$output/reset_service_receipt.txt" 2>"$output/reset_service_error.log"
grep -q 'data: true' "$output/reset_service_receipt.txt"
sleep 1
timeout 10 gz topic -e -n 3 -t "$pose_topic" >"$output/reset_pose.pbtxt"
ps -eo pid,ppid,pgid,state,comm,args >"$output/post_reset_process_table.txt"
kill -TERM -- "-$bridge_pid" 2>/dev/null||true;sleep .5;kill -KILL -- "-$bridge_pid" 2>/dev/null||true;wait "$bridge_pid" 2>/dev/null||true
setsid ros2 run ros_gz_bridge parameter_bridge "${bridges[@]}" >"$output/bridge_epoch2.log" 2>&1 & bridge_pid=$!
bridge_ready=0
for _ in $(seq 1 100);do if grep -q 'Creating .*Bridge:' "$output/bridge_epoch2.log" 2>/dev/null;then bridge_ready=1;break;fi;sleep .1;done
[[ "$bridge_ready" == 1 ]];sleep .5
run_phase 2 2 "${sessions[1]}" "${sessions[0]}"
ps -eo pid,ppid,pgid,state,comm,args >"$output/live_process_table.txt"
for pid in "$bridge_pid" "$gz_pid";do kill -TERM -- "-$pid" 2>/dev/null||true;done;sleep 1
for pid in "$bridge_pid" "$gz_pid";do kill -KILL -- "-$pid" 2>/dev/null||true;wait "$pid" 2>/dev/null||true;done
ps -eo pid,ppid,pgid,state,comm,args >"$output/post_cleanup_process_table.txt"
if grep -E "${world}.*\.sdf|round630_(epoch|reset_isolation)|parameter_bridge" "$output/post_cleanup_process_table.txt" \
 | grep -v 'run_gate9_reset_isolation.sh' | grep -v 'grep -E';then exit 1;fi
