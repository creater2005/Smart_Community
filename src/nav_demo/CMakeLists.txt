cmake_minimum_required(VERSION 3.8)
project(nav_demo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config map param
  DESTINATION share/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.launch.py"
)

ament_package()
