import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, SetEnvironmentVariable
from launch_ros.actions import Node

def generate_launch_description():
    # Paket dizinlerini bul
    pkg_montaj = get_package_share_directory('montaj')
    urdf_file = os.path.join(pkg_montaj, 'urdf', 'montaj.urdf')

    # En kritik satir: Gazebo'ya meshlerin (3D modellerin) nerede oldugunu soyluyoruz!
    set_env_vars_resources = SetEnvironmentVariable(
        name='GAZEBO_MODEL_PATH',
        value=os.path.join(pkg_montaj, '..')
    )

    with open(urdf_file, 'r') as infp:
        robot_description = infp.read()

    rsp_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description}]
    )

    gazebo = ExecuteProcess(
        cmd=['gazebo', '--verbose', '-s', 'libgazebo_ros_factory.so'],
        output='screen'
    )

    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-entity', 'altay_robotaxi', '-file', urdf_file, '-x', '0', '-y', '0', '-z', '0.5'],
        output='screen'
    )

    return LaunchDescription([
        set_env_vars_resources, # Bu satir yolu Gazebo'ya gonderir
        rsp_node,
        gazebo,
        spawn_entity
    ])
