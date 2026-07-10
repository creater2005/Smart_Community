from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='com',
            executable='main.py',
            name='main_node',
            output='screen',
        ),
    ])
