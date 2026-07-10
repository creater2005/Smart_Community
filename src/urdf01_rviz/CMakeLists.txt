cmake_minimum_required(VERSION 3.8)
project(urdf01_rviz)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config meshes urdf
  DESTINATION share/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.launch.py"
)

ament_package()
