cmake_minimum_required(VERSION 3.8)
project(yolo_ros)

find_package(ament_cmake REQUIRED)

install(PROGRAMS
  scripts/camera_catch.py
  scripts/cp.py
  scripts/people_count.py
  scripts/smart_community_backend.py
  scripts/traffic_light_recognizer.py
  scripts/yolo_test.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  FILES_MATCHING PATTERN "*.launch.py"
)

install(DIRECTORY models
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
