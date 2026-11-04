cmake_minimum_required(VERSION 3.21)
project(WorldModelActionFilterConsumer LANGUAGES C)
find_package(WorldModelActionFilter 1.0 CONFIG REQUIRED)
add_executable(worldmodel_sdk_example main.c)
target_compile_features(worldmodel_sdk_example PRIVATE c_std_17)
target_link_libraries(worldmodel_sdk_example PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET worldmodel_sdk_example POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:worldmodel_sdk_example>)
if(MSVC)
  target_compile_options(worldmodel_sdk_example PRIVATE /W4 /WX)
else()
  target_compile_options(worldmodel_sdk_example PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
