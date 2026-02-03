#!/usr/bin/env python3
"""
FULL SYSTEM LAUNCH - Single launch file for complete RTAB-Map 3D mapping.

Run this ALONE after starting the RPLidar separately.

Components:
1. Robot State Publisher (TF tree)
2. RealSense D435i Camera
3. WIT IMU
4. RF2O Laser Odometry
5. RTAB-Map SLAM + Visualization
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, TimerAction
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # Package directory
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    # Fix GTK library conflict
    set_gtk_path = SetEnvironmentVariable('GTK_PATH', '')
    
    # URDF file
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)
    
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    imu_port = LaunchConfiguration('imu_port', default='/dev/ttyUSB1')

    # ============================================
    # 1. Robot State Publisher (TF tree from URDF)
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
    # 2. RealSense D435i Camera - LOW RES for USB 2.0
    # ============================================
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
            'enable_gyro': False,
            'enable_accel': False,
            # LOW RESOLUTION for USB 2.0 stability
            'depth_module.depth_profile': '424x240x6',
            'rgb_camera.color_profile': '424x240x6',
            'align_depth.enable': True,
            'pointcloud.enable': False,
            'publish_tf': False,
            'tf_publish_rate': 0.0,
            'depth_module.emitter_enabled': 1,
            'clip_distance': 4.0,
        }],
        output='screen'
    )

    # ============================================
    # 3. WIT IMU Driver
    # ============================================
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

    # ============================================
    # 4. RF2O Laser Odometry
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
            'freq': 20.0,
        }],
        output='screen'
    )

    # ============================================
    # 5. RTAB-Map SLAM Parameters
    # ============================================
    rtabmap_parameters = {
        # Frame configuration
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        'approx_sync': True,
        'sync_queue_size': 10,
        'topic_queue_size': 10,
        'qos': 2,  # Best effort for camera
        'qos_image': 2,
        'qos_camera_info': 2,
        
        # TF settings
        'tf_delay': 0.05,
        'tf_tolerance': 0.2,
        'wait_for_transform': 1.0,
        
        # External odometry
        'odom_sensor_sync': False,
        
        # Registration - VISUAL ONLY for loop closure
        'Reg/Strategy': '0',  # 0 = Visual features only
        'Reg/Force3DoF': 'false',
        
        # Visual features - MORE for better matching
        'Kp/DetectorStrategy': '8',
        'Kp/MaxFeatures': '500',
        'Kp/MaxDepth': '5.0',
        'Kp/MinDepth': '0.3',
        'Kp/NndrRatio': '0.9',
        
        'Vis/FeatureType': '8',
        'Vis/MaxFeatures': '500',
        'Vis/MaxDepth': '5.0',
        'Vis/MinDepth': '0.3',
        'Vis/MinInliers': '10',  # Lower = easier to match
        'Vis/InlierDistance': '0.15',
        
        # Loop closure - MORE SENSITIVE
        'Rtabmap/DetectionRate': '1.0',
        'Rtabmap/LoopThr': '0.09',  # Lower threshold
        'Rtabmap/LoopRatio': '0.0',
        
        # Graph
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/AngularUpdate': '0.1',
        'RGBD/LinearUpdate': '0.1',
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/OptimizeFromGraphEnd': 'false',
        
        # Memory
        'Mem/IncrementalMemory': 'true',
        'Mem/STMSize': '30',
        
        # Optimizer
        'Optimizer/Strategy': '1',
        'Optimizer/Iterations': '50',
        
        # Grid
        'Grid/Sensor': '1',
        'Grid/3D': 'true',
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.3',
        'Grid/RangeMax': '4.0',
        'Grid/FromDepth': 'true',
    }

    # ============================================
    # 6. RTAB-Map Node
    # ============================================
    rtabmap_node = Node(
        package='rtabmap_slam',
        executable='rtabmap',
        name='rtabmap',
        output='screen',
        parameters=[rtabmap_parameters],
        remappings=[
            ('rgb/image', '/camera/camera/color/image_raw'),
            ('rgb/camera_info', '/camera/camera/color/camera_info'),
            ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
            ('scan', '/scan'),
            ('odom', '/odom'),
        ],
        arguments=['--delete_db_on_start'],
    )

    # ============================================
    # 7. RTAB-Map Visualization (delayed start)
    # ============================================
    rtabmap_viz_node = TimerAction(
        period=3.0,  # Wait 3 seconds for other nodes to start
        actions=[
            Node(
                package='rtabmap_viz',
                executable='rtabmap_viz',
                name='rtabmap_viz',
                output='screen',
                parameters=[rtabmap_parameters],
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
        
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('imu_port', default_value='/dev/ttyUSB1'),
        
        # Start in order
        robot_state_publisher,
        realsense_node,
        imu_driver,
        rf2o_node,
        rtabmap_node,
        rtabmap_viz_node,
    ])
