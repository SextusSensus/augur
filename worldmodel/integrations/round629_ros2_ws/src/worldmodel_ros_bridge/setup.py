from setuptools import find_packages, setup

PACKAGE = "worldmodel_ros_bridge"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE]),
        ("share/" + PACKAGE, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="WorldModel maintainers",
    maintainer_email="maintainers@example.invalid",
    description="Fail-closed WorldModel ROS 2 bridge",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "round629_node = worldmodel_ros_bridge.live_nodes:main",
            "round629_conformance_node = worldmodel_ros_bridge.conformance_nodes:main",
            "round629_qos_probe = worldmodel_ros_bridge.qos_probe:main",
            "round629_fault_probe = worldmodel_ros_bridge.fault_probe:main",
            "round629_process_watchdog = worldmodel_ros_bridge.process_watchdog:main",
            "round629_restart_probe = worldmodel_ros_bridge.restart_probe:main",
        ],
    },
)
