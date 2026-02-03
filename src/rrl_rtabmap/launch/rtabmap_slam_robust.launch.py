#!/usr/bin/env python3
"""
RTAB-Map SLAM Launch File with Robust Synchronization
Uses rgbd_sync node for better data synchronization between sensors
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition, UnlessCondition
from launch_ros.actions import Node


def generate_launch_description():
    # Package directory
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    # Launch configurations
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    localization = LaunchConfiguration('localization', default='false')
    rtabmap_viz = LaunchConfiguration('rtabmap_viz', default='true')
    rviz = LaunchConfiguration('rviz', default='false')
    database_path = LaunchConfiguration('database_path', default='~/.ros/rtabmap.db')
    delete_db = LaunchConfiguration('delete_db', default='true')
    
    rviz_config = os.path.join(pkg_rrl_rtabmap, 'rviz', 'rtabmap.rviz')

    # ============================================
    # RGBD Synchronization Node
    # This is CRITICAL for avoiding red frames / broken maps
    # ============================================
    rgbd_sync_node = Node(
        package='rtabmap_sync',
        executable='rgbd_sync',
        name='rgbd_sync',
        output='screen',
        parameters=[{
            'approx_sync': True,
            'approx_sync_max_interval': 0.05,  # 50ms tolerance
            'queue_size': 30,
            'depth_scale': 1.0,
        }],
        remappings=[
            ('rgb/image', '/camera/camera/color/image_raw'),
            ('rgb/camera_info', '/camera/camera/color/camera_info'),
            ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
            ('rgbd_image', '/rgbd_image'),
        ]
    )

    # RTAB-Map parameters - optimized for stability
    rtabmap_parameters = {
        # Frame configuration - MUST match your TF tree
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        
        # Subscription settings
        'subscribe_depth': False,  # Using rgbd_image instead
        'subscribe_rgb': False,    # Using rgbd_image instead
        'subscribe_rgbd': True,    # Use synchronized RGBD
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        
        # Timing - VERY IMPORTANT for avoiding broken maps
        'approx_sync': True,
        'approx_sync_max_interval': 0.2,  # 200ms tolerance for rtabmap
        'queue_size': 30,
        'wait_for_transform': 0.5,  # Wait up to 0.5s for transforms
        
        'use_sim_time': use_sim_time,
        
        # ============================================
        # RTAB-Map Core Parameters
        # ============================================
        'Rtabmap/DetectionRate': '1.0',  # Lower rate = more stable
        'Rtabmap/TimeThr': '0.0',
        'Rtabmap/MemoryThr': '0',
        
        # ============================================
        # Feature Detection
        # ============================================
        'Kp/DetectorStrategy': '6',  # GFTT/BRIEF - fast and reliable
        'Kp/MaxFeatures': '400',
        'Kp/MaxDepth': '6.0',  # Conservative depth limit
        'Kp/MinDepth': '0.3',
        'Kp/RoiRatios': '0.0 0.0 0.0 0.0',  # Use full image
        
        # ============================================
        # Visual Odometry / Loop Closure
        # ============================================
        'Vis/MinInliers': '20',  # Require more inliers for robustness
        'Vis/InlierDistance': '0.1',
        'Vis/MaxDepth': '6.0',
        'Vis/FeatureType': '6',  # Match Kp detector
        'Vis/CorNNType': '1',  # FLANN for matching
        'Vis/MaxFeatures': '600',
        
        # ============================================
        # Graph Optimizer
        # ============================================
        'Optimizer/Strategy': '1',  # g2o
        'Optimizer/Iterations': '20',
        'Optimizer/Slam2D': 'false',
        'Optimizer/VarianceIgnored': 'false',
        'Optimizer/Robust': 'true',  # Robust optimization
        
        # ============================================
        # ICP (for laser scan registration)
        # ============================================
        'Icp/Strategy': '1',
        'Icp/MaxCorrespondenceDistance': '0.2',
        'Icp/VoxelSize': '0.05',
        'Icp/PointToPlane': 'true',
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.001',
        'Icp/PointToPlaneK': '20',
        'Icp/MaxTranslation': '0.3',  # Max translation per iteration
        'Icp/MaxRotation': '0.52',  # ~30 degrees
        
        # ============================================
        # Registration Strategy
        # 0=Visual only, 1=ICP only, 2=Visual+ICP
        # ============================================
        'Reg/Strategy': '2',  # Use both visual and ICP
        'Reg/Force3DoF': 'false',
        
        # ============================================
        # Grid Map Generation
        # ============================================
        'Grid/Sensor': '1',  # 0=laser, 1=depth, 2=both
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.3',
        'Grid/RangeMax': '6.0',
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/MinGroundHeight': '0.02',
        'Grid/MaxGroundHeight': '0.15',
        'Grid/3D': 'true',
        'Grid/RayTracing': 'true',
        'Grid/NormalsSegmentation': 'true',
        'Grid/ClusterRadius': '0.1',
        'Grid/MinClusterSize': '3',
        
        # ============================================
        # Memory Management
        # ============================================
        'Mem/RehearsalSimilarity': '0.5',
        'Mem/NotLinkedNodesKept': 'false',
        'Mem/STMSize': '30',  # Short-term memory size
        'Mem/DepthAsMask': 'true',
        
        # ============================================
        # RGB-D Processing
        # ============================================
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityByTime': 'false',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/AngularUpdate': '0.15',  # ~8.5 degrees
        'RGBD/LinearUpdate': '0.15',   # 15cm
        'RGBD/OptimizeFromGraphEnd': 'false',
        'RGBD/OptimizeMaxError': '2.0',  # Max error before rejecting
        'RGBD/CreateOccupancyGrid': 'true',
        'RGBD/MaxOdomCacheSize': '1000',
    }

    # Topic remappings
    remappings = [
        ('rgbd_image', '/rgbd_image'),
        ('scan', '/scan'),
        ('odom', '/odom'),
        ('imu', '/imu/data'),
    ]

    # ============================================
    # RTAB-Map SLAM Node (Mapping Mode)
    # ============================================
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

    # ============================================
    # RTAB-Map Localization Node
    # ============================================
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

    # ============================================
    # RTAB-Map Visualization
    # ============================================
    rtabmap_viz_node = Node(
        package='rtabmap_viz',
        executable='rtabmap_viz',
        name='rtabmap_viz',
        output='screen',
        parameters=[{
            'frame_id': 'base_link',
            'odom_frame_id': 'odom',
            'subscribe_rgbd': True,
            'subscribe_odom_info': False,
            'approx_sync': True,
        }],
        remappings=remappings,
        condition=IfCondition(rtabmap_viz)
    )

    # ============================================
    # RViz (optional)
    # ============================================
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config],
        output='screen',
        condition=IfCondition(rviz)
    )

    return LaunchDescription([
        # Declare arguments
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('rtabmap_viz', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='false'),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap.db'),
        DeclareLaunchArgument('delete_db', default_value='true'),
        
        # Nodes
        rgbd_sync_node,  # Start synchronization first
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
        rviz_node,
    ])
