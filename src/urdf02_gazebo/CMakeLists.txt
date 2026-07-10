cmake_minimum_required(VERSION 3.8)
project(urdf02_gazebo)

find_package(ament_cmake REQUIRED)
find_package(gazebo REQUIRED)

add_library(traffic_light_cycle_plugin SHARED
  plugins/traffic_light_cycle_plugin.cpp
)
target_include_directories(traffic_light_cycle_plugin PRIVATE
  ${GAZEBO_INCLUDE_DIRS}
)
target_link_libraries(traffic_light_cycle_plugin
  ${GAZEBO_LIBRARIES}
)

install(TARGETS traffic_light_cycle_plugin
  LIBRARY DESTINATION lib
)

install(DIRECTORY urdf worlds models
  DESTINATION share/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.launch.py"
)

ament_package()
