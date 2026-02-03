#!/usr/bin/env python3
"""
RTAB-Map SLAM with Direct Depth/RGB Topics + External Odometry
No rgbd_sync - direct subscription to avoid sync issues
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
    rtabmap_viz = LaunchConfiguration('rtabmap_viz', default='true')
    database_path = LaunchConfiguration('database_path', default='~/.ros/rtabmap.db')

    # RTAB-Map parameters
    rtabmap_parameters = {
        # Frame configuration
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'publish_tf': True,
        
        # ===========================================
        # Direct subscription to depth/rgb (no sync node)
        # ===========================================
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_rgbd': False,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        
        # Synchronization - CRITICAL settings
        'approx_sync': True,
        'approx_sync_max_interval': 0.5,  # 500ms - very large tolerance
        'queue_size': 100,
        'topic_queue_size': 30,
        'sync_queue_size': 100,
        'wait_for_transform': 2.0,
        
        'use_sim_time': use_sim_time,
        
        # Detection rate - slower for stability
        'Rtabmap/DetectionRate': '1.0',
        
        # Feature detection
        'Kp/DetectorStrategy': '8',  # ORB
        'Kp/MaxFeatures': '1000',
        'Kp/MaxDepth': '4.0',
        'Kp/MinDepth': '0.4',
        
        # Visual matching for loop closure
        'Vis/MinInliers': '15',
        'Vis/InlierDistance': '0.1',
        'Vis/MaxDepth': '4.0',
        'Vis/FeatureType': '8',
        'Vis/MaxFeatures': '1000',
        
        # Optimizer
        'Optimizer/Strategy': '1',
        'Optimizer/Iterations': '50',
        'Optimizer/Slam2D': 'false',
        'Optimizer/Robust': 'true',
        
        # ICP
        'Icp/Strategy': '1',
        'Icp/MaxCorrespondenceDistance': '0.15',
        'Icp/VoxelSize': '0.05',
        'Icp/PointToPlane': 'true',
        'Icp/Iterations': '30',
        
        # Registration: Visual + ICP
        'Reg/Strategy': '2',
        'Reg/Force3DoF': 'false',
        
        # Grid
        'Grid/Sensor': '0',  # Laser for 2D grid
        'Grid/CellSize': '0.05',
        'Grid/RangeMax': '12.0',
        'Grid/3D': 'true',
        
        # Memory
        'Mem/RehearsalSimilarity': '0.45',
        'Mem/STMSize': '30',
        
        # RGBD
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/AngularUpdate': '0.1',
        'RGBD/LinearUpdate': '0.1',
        'RGBD/OptimizeMaxError': '3.0',
        'RGBD/CreateOccupancyGrid': 'true',
    }

    # ===========================================
    # Direct topic remappings
    # ===========================================
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
        ('scan', '/scan'),
        ('odom', '/odom'),
    ]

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
            'queue_size': 30,
        }],
        remappings=remappings,
        condition=IfCondition(rtabmap_viz)
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='false'),
        DeclareLaunchArgument('localization', default_value='false'),
        DeclareLaunchArgument('rtabmap_viz', default_value='true'),
        DeclareLaunchArgument('database_path', default_value='~/.ros/rtabmap.db'),
        
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
    ])
