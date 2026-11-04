cmake_minimum_required(VERSION 3.21)
project(WorldModelSimultaneousMulticontactSceneConsumer LANGUAGES C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(simultaneous_multicontact_scene_consumer main.c)
target_compile_features(simultaneous_multicontact_scene_consumer PRIVATE c_std_17)
target_link_libraries(simultaneous_multicontact_scene_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET simultaneous_multicontact_scene_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:simultaneous_multicontact_scene_consumer>)
if(MSVC)
  target_compile_options(simultaneous_multicontact_scene_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(simultaneous_multicontact_scene_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
