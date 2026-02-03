#!/usr/bin/env python3
"""
RTAB-Map SLAM - Fixed for External Odometry (RF2O)
This version ONLY uses external odometry from RF2O laser odometry
and focuses on mapping + loop closure, not visual odometry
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
    
    rviz_config = os.path.join(pkg_rrl_rtabmap, 'rviz', 'rtabmap.rviz')

    # ============================================
    # RGBD Synchronization - CRITICAL
    # ============================================
    rgbd_sync_node = Node(
        package='rtabmap_sync',
        executable='rgbd_sync',
        name='rgbd_sync',
        output='screen',
        parameters=[{
            'approx_sync': True,
            'approx_sync_max_interval': 0.1,  # 100ms tolerance
            'queue_size': 50,
            'depth_scale': 1.0,
        }],
        remappings=[
            ('rgb/image', '/camera/camera/color/image_raw'),
            ('rgb/camera_info', '/camera/camera/color/camera_info'),
            ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
            ('rgbd_image', '/rgbd_image'),
        ]
    )

    # RTAB-Map parameters - FIXED for external odometry
    rtabmap_parameters = {
        # ============================================
        # FRAME CONFIGURATION - Must match TF tree
        # ============================================
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'publish_tf': True,  # Publish map->odom transform
        
        # ============================================
        # SUBSCRIPTION - Use synchronized RGBD + laser
        # ============================================
        'subscribe_depth': False,
        'subscribe_rgb': False,
        'subscribe_rgbd': True,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        
        # ============================================
        # TIMING - Very important!
        # ============================================
        'approx_sync': True,
        'approx_sync_max_interval': 0.2,  # 200ms tolerance
        'queue_size': 50,
        'wait_for_transform': 1.0,  # Wait up to 1s for TF
        
        'use_sim_time': use_sim_time,
        
        # ============================================
        # RTAB-Map Core - Optimized for loop closure
        # ============================================
        'Rtabmap/DetectionRate': '1.0',
        'Rtabmap/TimeThr': '0.0',
        'Rtabmap/MemoryThr': '0',
        'Rtabmap/ImageBufferSize': '1',
        
        # ============================================
        # ODOMETRY - DISABLE visual odometry!
        # We use RF2O external odometry only
        # ============================================
        'odom_sensor_sync': False,
        'Odom/Strategy': '0',
        'Odom/GuessMotion': 'false',
        
        # ============================================
        # Feature Detection - for LOOP CLOSURE only
        # ============================================
        'Kp/DetectorStrategy': '8',  # ORB - good for loop closure
        'Kp/MaxFeatures': '1000',    # More features for matching
        'Kp/MaxDepth': '5.0',        # Conservative depth
        'Kp/MinDepth': '0.3',
        'Kp/NNStrategy': '1',        # KNN
        'Kp/NndrRatio': '0.8',       # Nearest neighbor ratio
        'Kp/BadSignRatio': '0.5',
        
        # ============================================
        # Visual Loop Closure Detection
        # ============================================
        'Vis/MinInliers': '20',
        'Vis/InlierDistance': '0.1',
        'Vis/MaxDepth': '5.0',
        'Vis/FeatureType': '8',  # ORB
        'Vis/MaxFeatures': '1000',
        'Vis/CorNNType': '1',
        'Vis/CorNNDR': '0.6',
        'Vis/EstimationType': '1',  # 3D->3D
        'Vis/PnPFlags': '0',
        'Vis/PnPReprojError': '2.0',
        
        # ============================================
        # Graph Optimizer
        # ============================================
        'Optimizer/Strategy': '1',  # g2o
        'Optimizer/Iterations': '50',
        'Optimizer/Slam2D': 'false',
        'Optimizer/VarianceIgnored': 'false',
        'Optimizer/Robust': 'true',
        
        # ============================================
        # ICP for Laser Scan
        # ============================================
        'Icp/Strategy': '1',
        'Icp/MaxCorrespondenceDistance': '0.1',
        'Icp/VoxelSize': '0.025',
        'Icp/PointToPlane': 'true',
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.0001',
        'Icp/MaxTranslation': '0.2',
        'Icp/MaxRotation': '0.35',
        
        # ============================================
        # Registration Strategy
        # 0=Vis only, 1=ICP only, 2=Vis+ICP
        # ============================================
        'Reg/Strategy': '2',  # Use both visual AND ICP
        'Reg/Force3DoF': 'false',
        
        # ============================================
        # Grid Map
        # ============================================
        'Grid/Sensor': '0',  # Use laser only for occupancy grid
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.2',
        'Grid/RangeMax': '10.0',
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/3D': 'true',
        'Grid/RayTracing': 'true',
        
        # ============================================
        # Memory
        # ============================================
        'Mem/RehearsalSimilarity': '0.45',  # Lower = more unique images
        'Mem/NotLinkedNodesKept': 'false',
        'Mem/STMSize': '30',
        'Mem/IncrementalMemory': 'true',
        
        # ============================================
        # RGB-D Processing - CRITICAL for stability
        # ============================================
        'RGBD/NeighborLinkRefining': 'true',
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityByTime': 'false',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/ProximityMaxGraphDepth': '50',
        'RGBD/AngularUpdate': '0.1',   # ~6 degrees
        'RGBD/LinearUpdate': '0.1',    # 10cm
        'RGBD/OptimizeFromGraphEnd': 'false',
        'RGBD/OptimizeMaxError': '3.0',
        'RGBD/CreateOccupancyGrid': 'true',
        'RGBD/MaxOdomCacheSize': '2000',
        'RGBD/LocalBundleOnLoopClosure': 'true',
        
        # ============================================
        # Loop Closure Hypothesis
        # ============================================
        'Rtabmap/LoopThr': '0.11',  # Loop closure threshold
        'Rtabmap/LoopRatio': '0.0',
    }

    # Topic remappings
    remappings = [
        ('rgbd_image', '/rgbd_image'),
        ('scan', '/scan'),
        ('odom', '/odom'),
    ]

    # ============================================
    # RTAB-Map SLAM (Mapping Mode)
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
    # RTAB-Map Localization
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
            'subscribe_scan': True,
            'subscribe_odom_info': False,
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
        
        rgbd_sync_node,
        rtabmap_slam_node,
        rtabmap_localization_node,
        rtabmap_viz_node,
    ])
