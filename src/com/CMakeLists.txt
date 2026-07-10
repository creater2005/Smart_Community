cmake_minimum_required(VERSION 3.8)
project(com)

find_package(ament_cmake REQUIRED)

install(PROGRAMS
  scripts/main.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
