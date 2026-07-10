import os
import shutil

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node


def get_workspace_dir(package_share):
    return os.environ.get(
        'DEMO05_WORKSPACE',
        os.path.abspath(os.path.join(package_share, '..', '..', '..', '..')),
    )


def reset_output_dir(context, *args, **kwargs):
    output_dir = LaunchConfiguration('output_dir').perform(context)
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)

    for subdir in (
        'people/A',
        'people/B',
        'license_plate/original',
        'license_plate/crop',
        'license_plate/result',
    ):
        os.makedirs(os.path.join(output_dir, subdir), exist_ok=True)


def generate_launch_description():
    package_share = get_package_share_directory('yolo_ros')
    default_output_dir = os.path.join(get_workspace_dir(package_share), 'yolo_output')
    people_model_path = os.path.join(package_share, 'models', 'people.pt')
    cp_model_path = os.path.join(package_share, 'models', 'cp.pt')
    output_dir = LaunchConfiguration('output_dir')
    people_output_dir = PathJoinSubstitution([output_dir, 'people'])
    license_plate_output_dir = PathJoinSubstitution([output_dir, 'license_plate'])

    return LaunchDescription([
        DeclareLaunchArgument('output_dir', default_value=default_output_dir),
        OpaqueFunction(function=reset_output_dir),
        Node(
            package='yolo_ros',
            executable='people_count.py',
            name='multi_area_processor',
            output='screen',
            parameters=[
                {
                    'model_path': people_model_path,
                    'output_dir': people_output_dir,
                }
            ],
        ),
        Node(package='yolo_ros', executable='camera_catch.py', name='image_router_node', output='screen'),
        Node(
            package='yolo_ros',
            executable='cp.py',
            name='license_plate_recognizer',
            output='screen',
            parameters=[
                {
                    'model_path': cp_model_path,
                    'output_dir': license_plate_output_dir,
                }
            ],
        ),
        Node(
            package='yolo_ros',
            executable='traffic_light_recognizer.py',
            name='traffic_light_recognizer',
            output='screen',
        ),
        Node(
            package='yolo_ros',
            executable='smart_community_backend.py',
            name='smart_community_backend',
            output='screen',
        ),
    ])
