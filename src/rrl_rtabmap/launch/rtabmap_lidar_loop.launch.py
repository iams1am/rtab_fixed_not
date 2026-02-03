#!/usr/bin/env python3
"""
RTAB-Map launch file optimized for LiDAR-based loop closure detection.

Strategy:
- Odometry: RF2O laser odometry (external) + IMU for roll/pitch
- Loop Closure: ICP scan matching (LiDAR only, no visual features)
- 3D Map: RealSense D435i depth camera
- Registration: ICP only (Strategy=1), not visual features
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Parameters
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    
    # Fix GTK library conflict with snap
    set_gtk_path = SetEnvironmentVariable('GTK_PATH', '')
    
    # RTAB-Map parameters optimized for LiDAR-based loop closure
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
        
        # Use external odometry from RF2O
        'odom_sensor_sync': False,
        
        # Database
        'database_path': '~/.ros/rtabmap.db',
        'Db/Sqlite3InMemory': 'false',
        
        # ===========================================
        # CRITICAL: Use ICP ONLY for registration (no visual)
        # ===========================================
        'Reg/Strategy': '1',           # 1 = ICP only (LiDAR scan matching)
        'Reg/Force3DoF': 'true',       # Force 2D matching since LiDAR is 2D
        
        # ===========================================
        # ICP Parameters for 2D LiDAR scan matching
        # ===========================================
        'Icp/Strategy': '1',           # Point-to-plane ICP
        'Icp/VoxelSize': '0.05',       # 5cm voxel for scan
        'Icp/MaxCorrespondenceDistance': '0.2',  # 20cm max correspondence
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.0001',
        'Icp/CorrespondenceRatio': '0.1',  # Lower for 2D scans
        'Icp/PointToPlane': 'false',   # Point-to-point better for 2D
        'Icp/MaxTranslation': '0.5',
        'Icp/MaxRotation': '0.78',     # ~45 degrees
        
        # ===========================================
        # Loop closure detection parameters
        # ===========================================
        'Rtabmap/DetectionRate': '2.0',
        'Rtabmap/LoopThr': '0.11',     # Loop closure threshold
        'Rtabmap/LoopRatio': '0.0',
        'Rtabmap/TimeThr': '0',
        'Rtabmap/MemoryThr': '0',
        
        # ===========================================
        # Proximity detection for loop closure (spatial)
        # ===========================================
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityByTime': 'false',  # Disable time-based (use space only)
        'RGBD/ProximityMaxGraphDepth': '50',
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/ProximityPathFilteringRadius': '1.0',  # 1m radius for detecting revisits
        
        # Angular and linear update thresholds
        'RGBD/AngularUpdate': '0.1',   # ~6 degrees
        'RGBD/LinearUpdate': '0.1',    # 10cm
        
        # Neighbor link refining with ICP
        'RGBD/NeighborLinkRefining': 'true',
        
        # Graph optimization
        'RGBD/OptimizeFromGraphEnd': 'false',  # Optimize from start
        'RGBD/OptimizeMaxError': '3.0',
        
        # ===========================================
        # Memory management
        # ===========================================
        'Mem/IncrementalMemory': 'true',
        'Mem/InitWMWithAllNodes': 'false',
        'Mem/STMSize': '30',
        'Mem/RehearsalSimilarity': '0.3',
        'Mem/NotLinkedNodesKept': 'true',
        
        # ===========================================
        # Visual features - DISABLED for loop closure
        # (only used for 3D map generation)
        # ===========================================
        'Kp/MaxFeatures': '0',         # Disable keypoint extraction for loop closure
        'Vis/MaxFeatures': '0',        # Disable visual features
        
        # ===========================================
        # Optimizer settings
        # ===========================================
        'Optimizer/Strategy': '1',     # g2o (more stable than GTSAM for 2D)
        'Optimizer/Iterations': '50',
        'Optimizer/Robust': 'true',
        'Optimizer/VarianceIgnored': 'false',
        
        # ===========================================
        # Grid/Map generation (using depth camera)
        # ===========================================
        'Grid/Sensor': '0',            # Use laser scan for 2D grid
        'Grid/3D': 'true',
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.2',
        'Grid/RangeMax': '12.0',
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/MaxGroundHeight': '0.1',
        'Grid/FromDepth': 'true',      # Generate 3D map from depth
        
        # Occupancy grid from depth
        'GridGlobal/UpdateError': '0.01',
    }
    
    # RTAB-Map SLAM node
    rtabmap_node = Node(
        package='rtabmap_slam',
        executable='rtabmap',
        name='rtabmap',
        output='screen',
        parameters=[rtabmap_parameters, {'use_sim_time': use_sim_time}],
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
    rtabmap_viz_node = Node(
        package='rtabmap_viz',
        executable='rtabmap_viz',
        name='rtabmap_viz',
        output='screen',
        parameters=[rtabmap_parameters, {'use_sim_time': use_sim_time}],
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
        
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use simulation time'
        ),
        
        rtabmap_node,
        rtabmap_viz_node,
    ])
