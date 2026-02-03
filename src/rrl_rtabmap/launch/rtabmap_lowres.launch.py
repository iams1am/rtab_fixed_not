#!/usr/bin/env python3
"""
RTAB-Map with LOW BANDWIDTH camera settings for USB 2.0

This fixes the "Frame Corrupted" errors by using very low resolution.
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, TimerAction
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    set_gtk_path = SetEnvironmentVariable('GTK_PATH', '')
    
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)
    
    imu_port = LaunchConfiguration('imu_port', default='/dev/ttyUSB1')

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen'
    )

    # RealSense with VERY LOW settings for USB 2.0
    realsense_node = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        name='camera',
        namespace='camera',
        parameters=[{
            # VERY LOW resolution and frame rate for USB 2.0
            'depth_module.depth_profile': '424x240x6',  # Very low resolution
            'rgb_camera.color_profile': '424x240x6',    # Match depth
            'enable_color': True,
            'enable_depth': True,
            'enable_infra1': False,
            'enable_infra2': False,
            'enable_gyro': False,
            'enable_accel': False,
            'align_depth.enable': True,
            'pointcloud.enable': False,
            'publish_tf': False,
            'tf_publish_rate': 0.0,
            'depth_module.emitter_enabled': 1,
            'clip_distance': 4.0,
            # Reduce USB bandwidth
            'depth_module.enable_auto_exposure': True,
            'rgb_camera.enable_auto_exposure': True,
        }],
        output='screen'
    )

    # IMU Driver
    imu_driver = Node(
        package='wit_ros2_imu',
        executable='wit_ros2_imu',
        name='imu_driver',
        parameters=[{
            'port': imu_port,
            'baud': 9600,
        }],
        output='screen'
    )

    # RF2O Odometry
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
            'freq': 10.0,
        }],
        output='screen'
    )

    # RTAB-Map parameters
    rtabmap_params = {
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_scan': True,
        'approx_sync': True,
        'sync_queue_size': 30,
        'topic_queue_size': 30,
        'qos': 1,
        'qos_image': 1,
        'qos_camera_info': 1,
        
        'tf_delay': 0.1,
        'tf_tolerance': 0.5,
        'wait_for_transform': 2.0,
        
        # Visual features for loop closure
        'Reg/Strategy': '0',
        'Reg/Force3DoF': 'false',
        
        'Kp/DetectorStrategy': '8',
        'Kp/MaxFeatures': '300',
        'Kp/MaxDepth': '4.0',
        'Kp/MinDepth': '0.3',
        'Kp/NndrRatio': '0.9',
        
        'Vis/FeatureType': '8',
        'Vis/MaxFeatures': '300',
        'Vis/MaxDepth': '4.0',
        'Vis/MinInliers': '8',
        
        'Rtabmap/DetectionRate': '0.5',  # Slower rate
        'Rtabmap/LoopThr': '0.09',
        
        'RGBD/ProximityBySpace': 'true',
        
        'Mem/IncrementalMemory': 'true',
        'Mem/STMSize': '20',
        
        'Grid/FromDepth': 'true',
        'Grid/3D': 'true',
        'Grid/RangeMax': '3.0',
    }

    # RTAB-Map node (delayed start)
    rtabmap_node = TimerAction(
        period=5.0,
        actions=[
            Node(
                package='rtabmap_slam',
                executable='rtabmap',
                name='rtabmap',
                output='screen',
                parameters=[rtabmap_params],
                remappings=[
                    ('rgb/image', '/camera/camera/color/image_raw'),
                    ('rgb/camera_info', '/camera/camera/color/camera_info'),
                    ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
                    ('scan', '/scan'),
                    ('odom', '/odom'),
                ],
                arguments=['--delete_db_on_start'],
            )
        ]
    )

    # RTAB-Map visualization (more delayed)
    rtabmap_viz = TimerAction(
        period=8.0,
        actions=[
            Node(
                package='rtabmap_viz',
                executable='rtabmap_viz',
                name='rtabmap_viz',
                output='screen',
                parameters=[rtabmap_params],
                remappings=[
                    ('rgb/image', '/camera/camera/color/image_raw'),
                    ('rgb/camera_info', '/camera/camera/color/camera_info'),
                    ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
                    ('scan', '/scan'),
                    ('odom', '/odom'),
                ],
            )
        ]
    )

    return LaunchDescription([
        set_gtk_path,
        DeclareLaunchArgument('imu_port', default_value='/dev/ttyUSB1'),
        
        robot_state_publisher,
        realsense_node,
        imu_driver,
        rf2o_node,
        rtabmap_node,
        rtabmap_viz,
    ])
