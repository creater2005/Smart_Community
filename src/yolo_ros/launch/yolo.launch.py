import os
import shutil

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.actions import OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch.substitutions import PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def get_workspace_dir(package_share):
    return os.environ.get(
        'DEMO05_WORKSPACE',
        os.path.abspath(os.path.join(package_share, '..', '..', '..', '..')),
    )


def reset_output_dir(context, *args, **kwargs):
    output_dir = LaunchConfiguration('output_dir').perform(context)
    os.makedirs(output_dir, exist_ok=True)
    for name in os.listdir(output_dir):
        path = os.path.join(output_dir, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.unlink(path)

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
    yolo_device = LaunchConfiguration('yolo_device')
    ocr_use_gpu = LaunchConfiguration('ocr_use_gpu')
    ocr_gpu_id = LaunchConfiguration('ocr_gpu_id')
    yolo_device_param = ParameterValue(yolo_device, value_type=str)
    ocr_use_gpu_param = ParameterValue(ocr_use_gpu, value_type=bool)
    ocr_gpu_id_param = ParameterValue(ocr_gpu_id, value_type=int)
    people_output_dir = PathJoinSubstitution([output_dir, 'people'])
    license_plate_output_dir = PathJoinSubstitution([output_dir, 'license_plate'])

    return LaunchDescription([
        DeclareLaunchArgument('output_dir', default_value=default_output_dir),
        DeclareLaunchArgument('yolo_device', default_value=os.environ.get('YOLO_DEVICE', 'auto')),
        DeclareLaunchArgument('ocr_use_gpu', default_value=os.environ.get('PADDLEOCR_USE_GPU', 'true')),
        DeclareLaunchArgument('ocr_gpu_id', default_value=os.environ.get('PADDLEOCR_GPU_ID', '0')),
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
                    'device': yolo_device_param,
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
                    'device': yolo_device_param,
                    'ocr_use_gpu': ocr_use_gpu_param,
                    'ocr_gpu_id': ocr_gpu_id_param,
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
