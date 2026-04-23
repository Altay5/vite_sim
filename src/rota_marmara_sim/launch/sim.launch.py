import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node
import xacro

def generate_launch_description():
    pkg_dir = get_package_share_directory('rota_marmara_sim')

    # 1. Gazebo'yu bizim dünyamızla başlat
    world_file = os.path.join(pkg_dir, 'worlds', 'rota_world.world')
    gazebo = ExecuteProcess(
        cmd=['gazebo', '--verbose', world_file, '-s', 'libgazebo_ros_factory.so'],
        output='screen'
    )

    # 2. XACRO dosyasını oku ve URDF'e çevir
    xacro_file = os.path.join(pkg_dir, 'urdf', 'rota_car.xacro')
    doc = xacro.process_file(xacro_file)
    robot_description = {'robot_description': doc.toxml()}

    # 3. Robot State Publisher (ROS'un aracın iskeletini tanıması için)
    rsp = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description]
    )

# 4. Aracı Gazebo'ya spawn et (Belirlenen milimetrik başlangıç noktası)
    spawn = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description', 
            '-entity', 'rota_car', 
            '-x', '12.31',   # İleri/Geri konumu
            '-y', '22.01',   # Sağ/Sol konumu
            '-z', '0.2',     # Havadan yavaşça düşmesi için hafif yükseklik
            '-Y', '3.14'     # Burnunun yola bakması için Yaw açısı (Yaklaşık 180 derece)
        ],
        output='screen'
    )

    return LaunchDescription([gazebo, rsp, spawn])
