from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='collecedata',
            executable='photo_people.py',
            name='image_saver_node',
            output='screen',
        ),
    ])
