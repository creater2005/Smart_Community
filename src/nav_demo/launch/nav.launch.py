import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.actions import TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    nav_demo_share = get_package_share_directory('nav_demo')
    gazebo_launch = os.path.join(
        get_package_share_directory('urdf02_gazebo'),
        'launch',
        'demo03_env.launch.py',
    )
    nav2_launch = os.path.join(
        nav_demo_share,
        'launch',
        'nav2.launch.py',
    )
    navigation_launch = os.path.join(
        get_package_share_directory('navigation'),
        'launch',
        'navigation.launch.py',
    )

    return LaunchDescription([
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='true'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gazebo_launch),
            launch_arguments={'gui': LaunchConfiguration('gui')}.items(),
        ),
        TimerAction(
            period=8.0,
            actions=[
                IncludeLaunchDescription(
                    PythonLaunchDescriptionSource(nav2_launch),
                    launch_arguments={
                        'map': os.path.join(nav_demo_share, 'map', 'nav.yaml'),
                        'params_file': os.path.join(nav_demo_share, 'param', 'nav2_params.yaml'),
                        'rviz_config': os.path.join(nav_demo_share, 'config', 'nav.rviz'),
                        'use_sim_time': 'true',
                        'rviz': LaunchConfiguration('rviz'),
                    }.items(),
                ),
                IncludeLaunchDescription(PythonLaunchDescriptionSource(navigation_launch)),
            ],
        ),
    ])
