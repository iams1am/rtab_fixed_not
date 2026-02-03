#!/usr/bin/env python3
"""
RTAB-Map SLAM with Built-in Visualization
Includes rtabmap_viz with proper topic connections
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

    # Common remappings for all nodes
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom'),
    ]

    # RTAB-Map SLAM parameters
    rtabmap_parameters = {
        # Frame configuration
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'publish_tf': True,
        
        # Subscriptions
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_rgbd': False,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        
        # Synchronization
        'approx_sync': True,
        'approx_sync_max_interval': 0.5,
        'topic_queue_size': 30,
        'sync_queue_size': 100,
        'wait_for_transform': 2.0,
        
        'use_sim_time': use_sim_time,
        
        # Core parameters
        'Rtabmap/DetectionRate': '1.0',
        
        # Features
        'Kp/DetectorStrategy': '6',
        'Kp/MaxFeatures': '500',
        'Kp/MaxDepth': '5.0',
        'Kp/MinDepth': '0.3',
        
        # Visual
        'Vis/MinInliers': '15',
        'Vis/MaxDepth': '5.0',
        'Vis/FeatureType': '6',
        
        # Optimizer
        'Optimizer/Strategy': '1',
        'Optimizer/Iterations': '50',
        'Optimizer/Robust': 'true',
        
        # ICP
        'Icp/Strategy': '1',
        'Icp/MaxCorrespondenceDistance': '0.2',
        'Icp/VoxelSize': '0.05',
        'Icp/PointToPlane': 'true',
        'Icp/Iterations': '30',
        
        # Registration - ICP only (more reliable with lidar)
        'Reg/Strategy': '1',
        'Reg/Force3DoF': 'false',
        
        # Grid
        'Grid/Sensor': '0',
        'Grid/CellSize': '0.05',
        'Grid/RangeMax': '12.0',
        'Grid/3D': 'true',
        
        # Memory
        'Mem/RehearsalSimilarity': '0.5',
        'Mem/STMSize': '30',
        
        # RGBD
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/AngularUpdate': '0.1',
        'RGBD/LinearUpdate': '0.1',
        'RGBD/OptimizeMaxError': '3.0',
        'RGBD/CreateOccupancyGrid': 'true',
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

    # ===========================================
    # RTAB-Map Visualization Node
    # MUST have same subscriptions as rtabmap!
    # ===========================================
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
            'subscribe_rgbd': False,
            'subscribe_scan': True,
            'subscribe_odom_info': False,
            'approx_sync': True,
            'approx_sync_max_interval': 0.5,
            'topic_queue_size': 30,
            'sync_queue_size': 30,
        }],
        remappings=remappings,
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap.db'),
        
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
    ])
