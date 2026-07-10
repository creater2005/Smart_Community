from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='navigation',
            executable='navigation.py',
            name='waypoint_navigator',
            output='screen',
        ),
    ])
