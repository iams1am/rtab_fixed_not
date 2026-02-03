#!/usr/bin/env python3
"""
Sensors Bringup Launch File
Launches: Robot State Publisher, RPLidar A3, RealSense D435i, WIT IMU, RF2O Odometry
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, GroupAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, Command
from launch.conditions import IfCondition
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # Package directories
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    pkg_rplidar_ros = get_package_share_directory('rplidar_ros')
    
    # URDF file for TF tree
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)
    
    # Launch arguments
    use_lidar = LaunchConfiguration('use_lidar', default='true')
    use_camera = LaunchConfiguration('use_camera', default='true')
    use_imu = LaunchConfiguration('use_imu', default='true')
    use_odometry = LaunchConfiguration('use_odometry', default='true')
    
    # Serial ports (adjust based on your setup)
    lidar_port = LaunchConfiguration('lidar_port', default='/dev/ttyUSB0')
    imu_port = LaunchConfiguration('imu_port', default='/dev/imu_usb')

    # ============================================
    # Robot State Publisher (TF tree from URDF)
    # ============================================
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'publish_frequency': 50.0,
        }],
        output='screen'
    )

    # ============================================
    # RPLidar A3 Node
    # ============================================
    rplidar_node = Node(
        package='rplidar_ros',
        executable='rplidar_node',
        name='rplidar_node',
        parameters=[{
            'channel_type': 'serial',
            'serial_port': lidar_port,
            'serial_baudrate': 256000,  # A3 baudrate
            'frame_id': 'laser',
            'inverted': False,
            'angle_compensate': True,
            'scan_mode': 'Sensitivity'
        }],
        output='screen',
        condition=IfCondition(use_lidar)
    )

    # ============================================
    # RealSense D435i Camera
    # ============================================
    realsense_config = os.path.join(pkg_rrl_rtabmap, 'config', 'realsense_d435i.yaml')
    
    realsense_node = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        name='camera',
        namespace='camera',
        parameters=[{
            'enable_color': True,
            'enable_depth': True,
            'enable_infra1': False,
            'enable_infra2': False,
            'enable_gyro': True,
            'enable_accel': True,
            'unite_imu_method': 2,
            'depth_module.depth_profile': '640x480x15',  # Lower fps for USB 2.0
            'rgb_camera.color_profile': '640x480x15',    # Match depth fps
            'align_depth.enable': True,
            'pointcloud.enable': False,
            # IMPORTANT: Disable TF publishing from camera - we use URDF instead
            'publish_tf': False,
            'tf_publish_rate': 0.0,
            'depth_module.emitter_enabled': 1,
            'initial_reset': True,
            'clip_distance': 6.0,  # Conservative depth limit
            # Frame IDs - must match URDF
            'base_frame_id': 'camera_link',
            'depth_optical_frame_id': 'camera_depth_optical_frame',
            'color_optical_frame_id': 'camera_color_optical_frame',
        }],
        output='screen',
        condition=IfCondition(use_camera)
    )

    # ============================================
    # WIT IMU Driver
    # ============================================
    imu_node = Node(
        package='wit_ros2_imu',
        executable='wit_ros2_imu',
        name='imu_driver',
        parameters=[{
            'port': imu_port,
            'baud': 115200
        }],
        remappings=[
            ('/wit/imu', '/imu/data_raw')
        ],
        output='screen',
        condition=IfCondition(use_imu)
    )

    # ============================================
    # IMU Filter (Madgwick) - improves IMU data
    # ============================================
    imu_filter_config = os.path.join(pkg_rrl_rtabmap, 'config', 'imu_filter.yaml')
    
    imu_filter_node = Node(
        package='imu_filter_madgwick',
        executable='imu_filter_madgwick_node',
        name='imu_filter',
        parameters=[{
            'use_mag': False,
            'world_frame': 'enu',
            'publish_tf': False,
            'gain': 0.1,
        }],
        remappings=[
            ('/imu/data_raw', '/imu/data_raw'),
            ('/imu/data', '/imu/data')
        ],
        output='screen',
        condition=IfCondition(use_imu)
    )

    # ============================================
    # RF2O Laser Odometry
    # ============================================
    rf2o_node = Node(
        package='rf2o_laser_odometry',
        executable='rf2o_laser_odometry_node',
        name='rf2o_laser_odometry',
        parameters=[{
            'laser_scan_topic': '/scan',
            'odom_topic': '/odom',
            'publish_tf': True,
            'base_frame_id': 'base_link',
            'odom_frame_id': 'odom',
            'init_pose_from_topic': '',
            'freq': 20.0
        }],
        output='screen',
        condition=IfCondition(use_odometry)
    )

    # Declare launch arguments
    declare_use_lidar = DeclareLaunchArgument(
        'use_lidar', default_value='true',
        description='Enable RPLidar A3'
    )
    
    declare_use_camera = DeclareLaunchArgument(
        'use_camera', default_value='true',
        description='Enable RealSense D435i'
    )
    
    declare_use_imu = DeclareLaunchArgument(
        'use_imu', default_value='true',
        description='Enable WIT IMU'
    )
    
    declare_use_odometry = DeclareLaunchArgument(
        'use_odometry', default_value='true',
        description='Enable RF2O Laser Odometry'
    )
    
    declare_lidar_port = DeclareLaunchArgument(
        'lidar_port', default_value='/dev/ttyUSB0',
        description='RPLidar serial port'
    )
    
    declare_imu_port = DeclareLaunchArgument(
        'imu_port', default_value='/dev/imu_usb',
        description='IMU serial port'
    )

    return LaunchDescription([
        # Declare arguments
        declare_use_lidar,
        declare_use_camera,
        declare_use_imu,
        declare_use_odometry,
        declare_lidar_port,
        declare_imu_port,
        
        # Robot State Publisher (TF tree)
        robot_state_publisher,
        
        # Sensor nodes
        rplidar_node,
        realsense_node,
        imu_node,
        imu_filter_node,
        rf2o_node,
    ])
