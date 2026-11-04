cmake_minimum_required(VERSION 3.8)
project(worldmodel_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/ContractIdentity.msg"
  "msg/ContractAnnouncement.msg"
  "msg/TypedVector.msg"
  "msg/StateFrame.msg"
  "msg/ActionProposal.msg"
  "msg/CommandDecision.msg"
  "msg/Acknowledgement.msg"
  "msg/Outcome.msg"
  "msg/Heartbeat.msg"
  "msg/FaultAudit.msg"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
