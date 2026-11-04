cmake_minimum_required(VERSION 3.20)
project(BoundedJointSceneConsumer C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(bounded_joint_scene_consumer main.c)
target_link_libraries(bounded_joint_scene_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
if(MSVC)
  target_compile_options(bounded_joint_scene_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(bounded_joint_scene_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
