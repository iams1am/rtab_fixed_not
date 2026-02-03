#!/usr/bin/env python3
"""
RTAB-Map SLAM - Optimized for Loop Closure Detection
Fixes: drift, no loop closures [0], ICP-based registration
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node


def generate_launch_description():
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    localization = LaunchConfiguration('localization', default='false')
    database_path = LaunchConfiguration('database_path', default='~/.ros/rtabmap.db')

    # Common remappings
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom'),
    ]

    # OPTIMIZED RTAB-Map parameters for better loop closure
    rtabmap_parameters = {
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'publish_tf': True,
        
        # Subscribe to all sensor data
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_rgbd': False,
        'subscribe_scan': True,
        
        # CRITICAL: Synchronization settings
        'approx_sync': True,
        'approx_sync_max_interval': 0.2,  # Tighter sync
        'topic_queue_size': 10,
        'sync_queue_size': 10,
        'wait_for_transform': 0.5,
        
        'use_sim_time': use_sim_time,
        
        # ========================================
        # LOOP CLOSURE DETECTION - OPTIMIZED
        # ========================================
        'Rtabmap/DetectionRate': '2.0',  # More frequent detection
        'Rtabmap/TimeThr': '0',  # No time limit
        'Rtabmap/MemoryThr': '0',  # No memory limit
        
        # Visual features - use GFTT+BRIEF (more robust)
        'Kp/DetectorStrategy': '6',  # GFTT (Good Features to Track)
        'Kp/MaxFeatures': '1000',  # More features
        'Kp/MaxDepth': '8.0',  # Longer range
        'Kp/MinDepth': '0.2',
        'Kp/RoiRatios': '0.0 0.0 0.0 0.0',  # Use full image
        'Kp/NNStrategy': '1',  # KNN
        'Kp/NndrRatio': '0.8',  # Less strict matching
        
        # Visual odometry / matching
        'Vis/MinInliers': '10',  # Lower threshold for matches
        'Vis/MaxDepth': '8.0',
        'Vis/FeatureType': '6',  # GFTT
        'Vis/MaxFeatures': '1000',
        'Vis/CorType': '0',  # Features matching
        'Vis/CorNNType': '1',  # KNN
        'Vis/CorNNDR': '0.8',
        
        # ========================================
        # LOOP CLOSURE HYPOTHESIS - MORE SENSITIVE
        # ========================================
        'Rtabmap/LoopThr': '0.11',  # Lower threshold = more loop closures
        'Rtabmap/LoopRatio': '0.0',  # Disable ratio check
        
        # Memory management
        'Mem/RehearsalSimilarity': '0.3',  # Lower = keep more nodes
        'Mem/STMSize': '50',  # Larger short-term memory
        'Mem/NotLinkedNodesKept': 'true',
        'Mem/IncrementalMemory': 'true',
        'Mem/InitWMWithAllNodes': 'false',
        
        # ========================================
        # REGISTRATION - USE BOTH VISUAL AND ICP
        # ========================================
        'Reg/Strategy': '2',  # 0=Vis, 1=ICP, 2=Vis+ICP (best!)
        'Reg/Force3DoF': 'false',  # Full 6DOF
        
        # ICP settings for 2D lidar
        'Icp/Strategy': '1',  # Point-to-plane
        'Icp/MaxCorrespondenceDistance': '0.15',
        'Icp/VoxelSize': '0.03',
        'Icp/PointToPlane': 'true',
        'Icp/PointToPlaneK': '5',
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.001',
        'Icp/MaxTranslation': '0.5',
        'Icp/MaxRotation': '0.78',  # ~45 degrees
        'Icp/CorrespondenceRatio': '0.2',
        'Icp/PM': 'true',  # Use libpointmatcher
        'Icp/PMOutlierRatio': '0.7',
        
        # ========================================
        # GRAPH OPTIMIZATION - FIX DRIFT
        # ========================================
        'Optimizer/Strategy': '2',  # GTSAM (best for drift)
        'Optimizer/Iterations': '100',
        'Optimizer/Robust': 'true',
        'Optimizer/VarianceIgnored': 'false',
        
        # RGBD settings
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityByTime': 'true',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/AngularUpdate': '0.05',  # Update more often
        'RGBD/LinearUpdate': '0.05',   # Update more often
        'RGBD/OptimizeMaxError': '3.0',
        'RGBD/OptimizeFromGraphEnd': 'true',
        'RGBD/CreateOccupancyGrid': 'true',
        
        # Grid/Map settings
        'Grid/Sensor': '0',  # Laser
        'Grid/CellSize': '0.05',
        'Grid/RangeMax': '12.0',
        'Grid/RangeMin': '0.2',
        'Grid/3D': 'true',
        'Grid/MaxGroundHeight': '0.1',
        'Grid/MaxObstacleHeight': '2.0',
    }

    # RTAB-Map SLAM Node
    rtabmap_slam_node = Node(
        package='rtabmap_slam',
        executable='rtabmap',
        name='rtabmap',
        output='screen',
        parameters=[rtabmap_parameters, {
            'database_path': database_path,
        }],
        remappings=remappings,
        arguments=['--delete_db_on_start'],
        condition=UnlessCondition(localization)
    )

    # RTAB-Map Localization Node
    rtabmap_localization_node = Node(
        package='rtabmap_slam',
        executable='rtabmap',
        name='rtabmap',
        output='screen',
        parameters=[rtabmap_parameters, {
            'database_path': database_path,
            'Mem/IncrementalMemory': 'false',
            'Mem/InitWMWithAllNodes': 'true',
        }],
        remappings=remappings,
        condition=IfCondition(localization)
    )

    # RTAB-Map Visualization
    rtabmap_viz_node = Node(
        package='rtabmap_viz',
        executable='rtabmap_viz',
        name='rtabmap_viz',
        output='screen',
        parameters=[{
            'frame_id': 'base_link',
            'odom_frame_id': 'odom',
            'subscribe_depth': True,
            'subscribe_rgb': True,
            'subscribe_scan': True,
            'approx_sync': True,
            'approx_sync_max_interval': 0.2,
            'topic_queue_size': 10,
            'sync_queue_size': 10,
        }],
        remappings=remappings,
        additional_env={'LD_PRELOAD': '', 'GTK_PATH': ''},
    )

    return LaunchDescription([
        # Fix GTK issues
        SetEnvironmentVariable('GTK_PATH', ''),
        SetEnvironmentVariable('LD_PRELOAD', ''),
        
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap.db'),
        
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
    ])
