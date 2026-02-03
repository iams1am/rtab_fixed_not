#!/usr/bin/env python3
"""
RTAB-Map SLAM Launch File
Launches RTAB-Map for 3D mapping with RealSense D435i + RF2O Odometry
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
    
    # RTAB-Map parameters file
    rtabmap_params_file = os.path.join(pkg_rrl_rtabmap, 'config', 'rtabmap_params.yaml')
    rviz_config = os.path.join(pkg_rrl_rtabmap, 'rviz', 'rtabmap.rviz')

    # Common RTAB-Map parameters
    rtabmap_parameters = {
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_scan': True,
        'approx_sync': True,
        'approx_sync_max_interval': 0.1,
        'queue_size': 30,
        'use_sim_time': use_sim_time,
        
        # RTAB-Map core parameters
        'Rtabmap/DetectionRate': '2.0',
        
        # Feature detection
        'Kp/DetectorStrategy': '6',  # GFTT/BRIEF
        'Kp/MaxFeatures': '500',
        'Kp/MaxDepth': '8.0',
        'Kp/MinDepth': '0.3',
        
        # Visual matching
        'Vis/MinInliers': '15',
        'Vis/InlierDistance': '0.1',
        'Vis/MaxDepth': '8.0',
        
        # Optimizer
        'Optimizer/Strategy': '1',  # g2o
        'Optimizer/Iterations': '20',
        'Optimizer/Slam2D': 'false',
        
        # ICP for scan matching
        'Icp/Strategy': '1',
        'Icp/MaxCorrespondenceDistance': '0.15',
        'Icp/VoxelSize': '0.05',
        'Icp/PointToPlane': 'true',
        'Icp/Iterations': '30',
        
        # Registration
        'Reg/Strategy': '1',  # ICP
        'Reg/Force3DoF': 'false',
        
        # Grid map
        'Grid/Sensor': '1',  # Depth camera
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.3',
        'Grid/RangeMax': '8.0',
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/3D': 'true',
        'Grid/RayTracing': 'true',
        
        # Memory
        'Mem/RehearsalSimilarity': '0.6',
        'Mem/NotLinkedNodesKept': 'false',
        
        # RGB-D
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/AngularUpdate': '0.1',
        'RGBD/LinearUpdate': '0.1',
        'RGBD/OptimizeFromGraphEnd': 'false',
        'RGBD/CreateOccupancyGrid': 'true',
    }

    # Topic remappings
    remappings = [
        ('rgb/image', '/camera/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/camera/color/camera_info'),
        ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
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
        arguments=['--delete_db_on_start'],  # Start fresh each time
        condition=UnlessCondition(localization)
    )

    # ============================================
    # RTAB-Map Localization Node (Localization Mode)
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
        parameters=[rtabmap_parameters],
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

    # ============================================
    # Point Cloud to LaserScan (optional - for 2D nav)
    # ============================================
    # Uncomment if you need 2D navigation
    # pointcloud_to_laserscan_node = Node(
    #     package='pointcloud_to_laserscan',
    #     executable='pointcloud_to_laserscan_node',
    #     name='pointcloud_to_laserscan',
    #     remappings=[
    #         ('cloud_in', '/rtabmap/cloud_map'),
    #         ('scan', '/scan_from_cloud')
    #     ],
    #     parameters=[{
    #         'target_frame': 'base_link',
    #         'transform_tolerance': 0.01,
    #         'min_height': 0.0,
    #         'max_height': 1.0,
    #         'angle_min': -3.14159,
    #         'angle_max': 3.14159,
    #         'angle_increment': 0.0087,
    #         'scan_time': 0.1,
    #         'range_min': 0.3,
    #         'range_max': 8.0,
    #         'use_inf': True,
    #     }],
    #     output='screen'
    # )

    # Declare launch arguments
    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time', default_value='false',
            description='Use simulation time'
        ),
        DeclareLaunchArgument(
            'localization', default_value='false',
            description='Run in localization mode (use existing map)'
        ),
        DeclareLaunchArgument(
            'rtabmap_viz', default_value='true',
            description='Launch RTAB-Map visualization'
        ),
        DeclareLaunchArgument(
            'rviz', default_value='false',
            description='Launch RViz'
        ),
        DeclareLaunchArgument(
            'database_path', default_value='~/.ros/rtabmap.db',
            description='Path to RTAB-Map database'
        ),
        
        # Nodes
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
        rviz_node,
    ])
