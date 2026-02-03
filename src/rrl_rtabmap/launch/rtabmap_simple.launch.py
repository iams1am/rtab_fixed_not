#!/usr/bin/env python3
"""
RTAB-Map Simple Launch - Minimal setup for reliable 3D mapping.

This launch file starts ONLY RTAB-Map components.
Other sensors should be started SEPARATELY to avoid conflicts.

USAGE:
1. Terminal 1: ros2 launch rplidar_ros rplidar_a3_launch.py
2. Terminal 2: ros2 launch realsense2_camera rs_launch.py depth_module.depth_profile:=640x480x6 rgb_camera.color_profile:=640x480x6 align_depth.enable:=true pointcloud.enable:=false
3. Terminal 3: ros2 launch rrl_rtabmap rf2o_only.launch.py
4. Terminal 4: ros2 launch rrl_rtabmap rtabmap_simple.launch.py
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    # Fix GTK conflict
    set_gtk_path = SetEnvironmentVariable('GTK_PATH', '')
    
    # URDF
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{'robot_description': robot_description}],
        output='screen'
    )

    # RTAB-Map parameters - simple and robust
    rtabmap_params = {
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_scan': True,
        'approx_sync': True,
        'sync_queue_size': 20,
        'topic_queue_size': 20,
        'qos': 1,
        'qos_image': 1,
        'qos_camera_info': 1,
        
        # Longer wait for transforms (USB 2.0 delays)
        'tf_delay': 0.1,
        'tf_tolerance': 0.5,
        'wait_for_transform': 2.0,
        
        # Registration - USE VISUAL FEATURES for loop closure
        'Reg/Strategy': '0',  # 0 = Visual only (best for camera-based loop closure)
        'Reg/Force3DoF': 'false',  # Allow 6DoF for better visual matching
        
        # Visual feature detection for loop closure - INCREASED
        'Kp/DetectorStrategy': '8',  # GFTT/BRIEF
        'Kp/MaxFeatures': '500',     # More features for matching
        'Kp/MaxDepth': '5.0',
        'Kp/MinDepth': '0.3',
        'Kp/NndrRatio': '0.9',       # Higher ratio = more matches accepted
        
        'Vis/FeatureType': '8',
        'Vis/MaxFeatures': '500',
        'Vis/MaxDepth': '5.0',
        'Vis/MinDepth': '0.3',
        'Vis/MinInliers': '10',      # Lower threshold = easier to match
        'Vis/InlierDistance': '0.15',
        
        # Loop closure - MORE SENSITIVE
        'Rtabmap/DetectionRate': '1.0',
        'Rtabmap/LoopThr': '0.09',   # Lower = more loop closure candidates
        'Rtabmap/LoopRatio': '0.0',
        
        # Proximity detection
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityPathMaxNeighbors': '10',
        
        # Memory
        'Mem/IncrementalMemory': 'true',
        'Mem/STMSize': '30',
        'Mem/RehearsalSimilarity': '0.2',  # Keep more distinct images
        
        # Grid from depth
        'Grid/FromDepth': 'true',
        'Grid/3D': 'true',
        'Grid/RangeMax': '4.0',
    }

    # RTAB-Map node
    rtabmap_node = Node(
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

    # RTAB-Map visualization
    rtabmap_viz = Node(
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

    return LaunchDescription([
        set_gtk_path,
        robot_state_publisher,
        rtabmap_node,
        rtabmap_viz,
    ])
