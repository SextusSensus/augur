cmake_minimum_required(VERSION 3.21)
project(WorldModelObservedAttachmentMemoryConsumer LANGUAGES C)
find_package(WorldModelActionFilter 1.96 REQUIRED CONFIG)
add_executable(observed_attachment_memory_consumer main.c)
target_compile_features(observed_attachment_memory_consumer PRIVATE c_std_17)
target_link_libraries(observed_attachment_memory_consumer PRIVATE WorldModel::worldmodel_action_filter)
add_custom_command(TARGET observed_attachment_memory_consumer POST_BUILD
  COMMAND ${CMAKE_COMMAND} -E copy_if_different
    $<TARGET_FILE:WorldModel::worldmodel_action_filter>
    $<TARGET_FILE_DIR:observed_attachment_memory_consumer>)
if(MSVC)
  target_compile_options(observed_attachment_memory_consumer PRIVATE /W4 /WX)
else()
  target_compile_options(observed_attachment_memory_consumer PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()
