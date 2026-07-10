import os

from ament_index_python.packages import get_package_prefix
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import IncludeLaunchDescription
from launch.actions import SetEnvironmentVariable
from launch.actions import TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_share = get_package_share_directory('urdf02_gazebo')
    pkg_prefix = get_package_prefix('urdf02_gazebo')
    gazebo_share = get_package_share_directory('gazebo_ros')
    world = os.path.join(pkg_share, 'worlds', 'traffic_light_test.world')
    models_path = os.path.join(pkg_share, 'models')
    plugin_path = os.path.join(pkg_prefix, 'lib')
    gazebo_model = os.path.join(pkg_share, 'urdf', 'car_spawn.urdf')
    rviz_model = os.path.join(pkg_share, 'urdf', 'car_rviz.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', rviz_model]), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument(
            'gui',
            default_value='true',
            description='Set to false to run Gazebo without gzclient.',
        ),
        DeclareLaunchArgument(
            'spawn_car',
            default_value='true',
            description='Spawn the existing test car in front of the traffic light.',
        ),
        SetEnvironmentVariable(
            'GAZEBO_MODEL_PATH',
            [models_path, ':', EnvironmentVariable('GAZEBO_MODEL_PATH', default_value='')],
        ),
        SetEnvironmentVariable(
            'GAZEBO_PLUGIN_PATH',
            [plugin_path, ':', EnvironmentVariable('GAZEBO_PLUGIN_PATH', default_value='')],
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(gazebo_share, 'launch', 'gazebo.launch.py')),
            launch_arguments={'world': world, 'gui': LaunchConfiguration('gui')}.items(),
        ),
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
            output='screen',
            condition=IfCondition(LaunchConfiguration('spawn_car')),
        ),
        TimerAction(
            period=2.0,
            condition=IfCondition(LaunchConfiguration('spawn_car')),
            actions=[
                Node(
                    package='gazebo_ros',
                    executable='spawn_entity.py',
                    name='spawn_test_car',
                    arguments=[
                        '-file', gazebo_model,
                        '-entity', 'car',
                        '-x', '-1.2',
                        '-y', '0.0',
                        '-z', '0.0',
                        '-Y', '0.0',
                        '-timeout', '60',
                    ],
                    output='screen',
                ),
            ],
        ),
    ])
