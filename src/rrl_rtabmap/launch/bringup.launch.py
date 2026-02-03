#!/usr/bin/env python3
"""
Main Bringup Launch File
Launches: Robot Description (TF), Sensors, and RTAB-Map SLAM
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, PathJoinSubstitution
from launch.conditions import IfCondition
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # Package directory
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    # Launch configurations
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    localization = LaunchConfiguration('localization', default='false')
    rtabmap_viz = LaunchConfiguration('rtabmap_viz', default='true')
    rviz = LaunchConfiguration('rviz', default='false')
    
    # Sensor enables
    use_lidar = LaunchConfiguration('use_lidar', default='true')
    use_camera = LaunchConfiguration('use_camera', default='true')
    use_imu = LaunchConfiguration('use_imu', default='true')
    
    # Serial ports
    lidar_port = LaunchConfiguration('lidar_port', default='/dev/ttyUSB0')
    imu_port = LaunchConfiguration('imu_port', default='/dev/imu_usb')

    # URDF file
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    
    # Process URDF with xacro
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)

    # ============================================
    # Robot State Publisher (TF tree from URDF)
    # ============================================
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': use_sim_time,
            'publish_frequency': 50.0,
        }],
        output='screen'
    )

    # ============================================
    # Joint State Publisher (for fixed joints)
    # ============================================
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen'
    )

    # ============================================
    # Sensors Bringup
    # ============================================
    sensors_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_rrl_rtabmap, 'launch', 'sensors_bringup.launch.py')
        ),
        launch_arguments={
            'use_lidar': use_lidar,
            'use_camera': use_camera,
            'use_imu': use_imu,
            'lidar_port': lidar_port,
            'imu_port': imu_port,
        }.items()
    )

    # ============================================
    # RTAB-Map SLAM (delayed start to allow sensors to initialize)
    # ============================================
    rtabmap_launch = TimerAction(
        period=5.0,  # Wait 5 seconds for sensors to start
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(pkg_rrl_rtabmap, 'launch', 'rtabmap_slam_robust.launch.py')
                ),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                    'localization': localization,
                    'rtabmap_viz': rtabmap_viz,
                    'rviz': rviz,
                }.items()
            )
        ]
    )

    return LaunchDescription([
        # Declare arguments
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('rtabmap_viz', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('use_lidar', default_value='true'),
        DeclareLaunchArgument('use_camera', default_value='true'),
        DeclareLaunchArgument('use_imu', default_value='true'),
        DeclareLaunchArgument('lidar_port', default_value='/dev/ttyUSB0'),
        DeclareLaunchArgument('imu_port', default_value='/dev/imu_usb'),
        
        # Robot description (TF)
        robot_state_publisher,
        joint_state_publisher,
        
        # Sensors
        sensors_launch,
        
        # RTAB-Map (delayed)
        rtabmap_launch,
    ])
