cmake_minimum_required(VERSION 3.8)
project(collecedata)

find_package(ament_cmake REQUIRED)

install(PROGRAMS
  scripts/photo_cp.py
  scripts/photo_people.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.launch.py"
)

ament_package()
