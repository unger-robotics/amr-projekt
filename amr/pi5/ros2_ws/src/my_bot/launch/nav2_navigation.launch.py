#!/usr/bin/env python3
"""
Nav2-Launch fuer ROS 2 Jazzy ohne collision_monitor, docking_server und route_server.

Arbeitspaket WP-J, Entscheidung E-J4: navigation_launch.py aus nav2_bringup 1.3.x
startet zusaetzlich collision_monitor, docking_server und route_server. Diese
Datei startet dieselben Knoten wie bis Dezember 2026 unter Humble:

  controller_server, smoother_server, planner_server, behavior_server,
  bt_navigator, waypoint_follower, velocity_smoother, lifecycle_manager

Kette der Geschwindigkeitsbefehle (Twist, enable_stamped_cmd_vel: false):

  controller_server --cmd_vel_nav--> velocity_smoother --cmd_vel_topic-->
  behavior_server   --cmd_vel_nav--^

Unter Jazzy publiziert der velocity_smoother auf cmd_vel_smoothed; erst der
collision_monitor erzeugt daraus cmd_vel. Ohne collision_monitor wird
cmd_vel_smoothed hier direkt auf cmd_vel_topic umgeleitet. full_stack.launch.py
setzt cmd_vel_topic auf /nav_cmd_vel, wenn cliff_safety_node aktiv ist, sonst
auf /cmd_vel. Damit gibt es genau einen Publisher fuer Fahrbefehle aus Nav2.

Aufbau nach nav2_bringup/launch/navigation_launch.py (Nav2 1.3.14, Apache-2.0),
ohne Namespace- und Composition-Varianten.

Verwendung (eingebunden von full_stack.launch.py):
  ros2 launch my_bot nav2_navigation.launch.py params_file:=<...> cmd_vel_topic:=/nav_cmd_vel
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetParameter
from launch_ros.descriptions import ParameterFile
from nav2_common.launch import RewrittenYaml

LIFECYCLE_NODES = [
    "controller_server",
    "smoother_server",
    "planner_server",
    "behavior_server",
    "velocity_smoother",
    "bt_navigator",
    "waypoint_follower",
]


def generate_launch_description():
    use_sim_time = LaunchConfiguration("use_sim_time")
    autostart = LaunchConfiguration("autostart")
    params_file = LaunchConfiguration("params_file")
    cmd_vel_topic = LaunchConfiguration("cmd_vel_topic")
    log_level = LaunchConfiguration("log_level")

    remappings = [("/tf", "tf"), ("/tf_static", "tf_static")]

    # allow_substs: $(find-pkg-share ...) in der Parameterdatei (N1)
    configured_params = ParameterFile(
        RewrittenYaml(
            source_file=params_file,
            root_key="",
            param_rewrites={"autostart": autostart},
            convert_types=True,
        ),
        allow_substs=True,
    )

    def nav2_node(package, executable, extra_remappings=()):
        return Node(
            package=package,
            executable=executable,
            name=executable,
            output="screen",
            parameters=[configured_params],
            arguments=["--ros-args", "--log-level", log_level],
            remappings=remappings + list(extra_remappings),
        )

    nodes = GroupAction(
        actions=[
            SetParameter("use_sim_time", use_sim_time),
            nav2_node("nav2_controller", "controller_server", [("cmd_vel", "cmd_vel_nav")]),
            nav2_node("nav2_smoother", "smoother_server"),
            nav2_node("nav2_planner", "planner_server"),
            nav2_node("nav2_behaviors", "behavior_server", [("cmd_vel", "cmd_vel_nav")]),
            nav2_node("nav2_bt_navigator", "bt_navigator"),
            nav2_node("nav2_waypoint_follower", "waypoint_follower"),
            nav2_node(
                "nav2_velocity_smoother",
                "velocity_smoother",
                [("cmd_vel", "cmd_vel_nav"), ("cmd_vel_smoothed", cmd_vel_topic)],
            ),
            Node(
                package="nav2_lifecycle_manager",
                executable="lifecycle_manager",
                name="lifecycle_manager_navigation",
                output="screen",
                arguments=["--ros-args", "--log-level", log_level],
                parameters=[{"autostart": autostart}, {"node_names": LIFECYCLE_NODES}],
            ),
        ]
    )

    return LaunchDescription(
        [
            SetEnvironmentVariable("RCUTILS_LOGGING_BUFFERED_STREAM", "1"),
            DeclareLaunchArgument("use_sim_time", default_value="False"),
            DeclareLaunchArgument("autostart", default_value="True"),
            DeclareLaunchArgument(
                "params_file", description="Nav2-Parameterdatei (nav2_params.yaml)"
            ),
            DeclareLaunchArgument(
                "cmd_vel_topic",
                default_value="/cmd_vel",
                description="Ausgang der Kette: /nav_cmd_vel mit cliff_safety_node, sonst /cmd_vel",
            ),
            DeclareLaunchArgument("log_level", default_value="info"),
            nodes,
        ]
    )
