cmake_minimum_required(VERSION 3.20)
project(BoundedMultimodeBehaviorConsumer C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(bounded_multimode_behavior_consumer main.c)
target_link_libraries(bounded_multimode_behavior_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
if(MSVC)
  target_compile_options(bounded_multimode_behavior_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(bounded_multimode_behavior_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
