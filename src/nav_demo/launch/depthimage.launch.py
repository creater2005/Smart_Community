from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='depthimage_to_laserscan',
            executable='depthimage_to_laserscan_node',
            name='depthimage_to_laserscan',
            remappings=[('image', '/camera/depth/image_raw')],
            parameters=[{'output_frame': 'camera'}],
            output='screen',
        ),
    ])
