cmake_minimum_required(VERSION 3.21)
project(WorldModelSustainedMulticontactStateConsumer LANGUAGES C)

find_package(WorldModelActionFilter CONFIG REQUIRED)
add_executable(sustained_multicontact_state_consumer main.c)
target_compile_features(sustained_multicontact_state_consumer PRIVATE c_std_17)
target_link_libraries(sustained_multicontact_state_consumer
  PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET sustained_multicontact_state_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:sustained_multicontact_state_consumer>)
if(MSVC)
  target_compile_options(sustained_multicontact_state_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(sustained_multicontact_state_consumer
    PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
