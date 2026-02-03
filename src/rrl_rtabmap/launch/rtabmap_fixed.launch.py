#!/usr/bin/env python3
"""
RTAB-Map SLAM - FIXED Configuration for Handheld/Tripod Mapping
Uses RF2O odometry from lidar + visual features for loop closure

KEY FIXES:
1. Uses TF for odometry (from RF2O via odom->base_link transform)
2. Large sync tolerance for mismatched sensor rates
3. Optimized parameters for indoor mapping
4. Better loop closure settings
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node


def generate_launch_description():
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    localization = LaunchConfiguration('localization', default='false')
    database_path = LaunchConfiguration('database_path', default='~/.ros/rtabmap.db')

    # RTAB-Map SLAM parameters - OPTIMIZED
    rtabmap_parameters = {
        # ===========================================
        # FRAME CONFIGURATION
        # Must match your TF tree exactly!
        # ===========================================
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',      # RF2O publishes odom->base_link TF
        'map_frame_id': 'map',
        'publish_tf': True,            # Publishes map->odom
        
        # ===========================================
        # SUBSCRIPTIONS
        # ===========================================
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_rgbd': False,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        
        # ===========================================
        # SYNCHRONIZATION - CRITICAL!
        # Your camera is 15fps, lidar is ~10Hz
        # ===========================================
        'approx_sync': True,
        'approx_sync_max_interval': 0.5,   # 500ms - VERY tolerant
        'topic_queue_size': 30,
        'sync_queue_size': 100,
        'wait_for_transform': 2.0,         # Wait for TF
        
        'use_sim_time': use_sim_time,
        
        # ===========================================
        # DETECTION RATE
        # Lower = more stable, higher = more detail
        # ===========================================
        'Rtabmap/DetectionRate': '1.0',    # 1 Hz - stable
        
        # ===========================================
        # FEATURE DETECTION (for loop closure)
        # ===========================================
        'Kp/DetectorStrategy': '6',        # GFTT - good for indoor
        'Kp/MaxFeatures': '500',
        'Kp/MaxDepth': '5.0',              # 5m max depth
        'Kp/MinDepth': '0.3',              # 30cm min (camera limit)
        
        # ===========================================
        # VISUAL LOOP CLOSURE
        # ===========================================
        'Vis/MinInliers': '15',            # Min feature matches
        'Vis/InlierDistance': '0.1',
        'Vis/MaxDepth': '5.0',
        'Vis/FeatureType': '6',            # GFTT
        'Vis/MaxFeatures': '500',
        
        # ===========================================
        # LOOP CLOSURE THRESHOLD
        # Lower = more loop closures (can be wrong)
        # Higher = fewer but more reliable
        # ===========================================
        'Rtabmap/LoopThr': '0.11',
        
        # ===========================================
        # GRAPH OPTIMIZER
        # ===========================================
        'Optimizer/Strategy': '1',         # g2o
        'Optimizer/Iterations': '50',
        'Optimizer/Slam2D': 'false',       # Full 3D
        'Optimizer/Robust': 'true',        # Robust to outliers
        'Optimizer/VarianceIgnored': 'false',
        
        # ===========================================
        # ICP FOR LASER SCAN REGISTRATION
        # ===========================================
        'Icp/Strategy': '1',               # libpointmatcher
        'Icp/MaxCorrespondenceDistance': '0.2',
        'Icp/VoxelSize': '0.05',
        'Icp/PointToPlane': 'true',
        'Icp/PointToPlaneK': '20',
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.001',
        'Icp/MaxTranslation': '0.3',
        'Icp/MaxRotation': '0.52',         # ~30 degrees
        
        # ===========================================
        # REGISTRATION STRATEGY
        # 0=Visual, 1=ICP, 2=Visual+ICP
        # ===========================================
        'Reg/Strategy': '1',               # ICP only - more reliable with lidar
        'Reg/Force3DoF': 'false',
        
        # ===========================================
        # GRID MAP (2D occupancy)
        # ===========================================
        'Grid/Sensor': '0',                # 0=Laser only for 2D grid
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.2',
        'Grid/RangeMax': '12.0',           # Lidar range
        'Grid/3D': 'true',                 # Build 3D map too
        'Grid/RayTracing': 'true',
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/MinGroundHeight': '0.02',
        'Grid/MaxGroundHeight': '0.1',
        
        # ===========================================
        # MEMORY
        # ===========================================
        'Mem/RehearsalSimilarity': '0.5',  # Similarity to keep nodes
        'Mem/STMSize': '30',               # Short-term memory
        'Mem/NotLinkedNodesKept': 'false',
        
        # ===========================================
        # RGB-D PROCESSING
        # ===========================================
        'RGBD/NeighborLinkRefining': 'true',   # Refine local links
        'RGBD/ProximityBySpace': 'true',       # Loop closure by proximity
        'RGBD/ProximityByTime': 'false',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/AngularUpdate': '0.1',           # ~6 degrees
        'RGBD/LinearUpdate': '0.1',            # 10cm
        'RGBD/OptimizeFromGraphEnd': 'false',
        'RGBD/OptimizeMaxError': '3.0',        # Max error before rejecting
        'RGBD/CreateOccupancyGrid': 'true',
        'RGBD/MaxOdomCacheSize': '2000',
    }

    # Topic remappings
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom'),  # Not actually used for subscription, but keeps consistent
    ]

    # RTAB-Map SLAM Node (Mapping)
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

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap.db'),
        
        rtabmap_slam_node,
        rtabmap_localization_node,
    ])
