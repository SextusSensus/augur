from setuptools import find_packages, setup

PACKAGE = "worldmodel_gazebo_bridge"
setup(
    name=PACKAGE, version="0.1.0", packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE]),
        ("share/" + PACKAGE, ["package.xml"]),
    ],
    install_requires=["setuptools"], zip_safe=True,
    maintainer="WorldModel maintainers", maintainer_email="maintainers@example.invalid",
    description="Round 630 validated Gazebo transport adapter", license="Apache-2.0",
    entry_points={"console_scripts": [
        "round630_command_source = worldmodel_gazebo_bridge.transport_nodes:command_main",
        "round630_validated_adapter = worldmodel_gazebo_bridge.transport_nodes:adapter_main",
        "round630_state_sink = worldmodel_gazebo_bridge.transport_nodes:sink_main",
        "round630_lifecycle_reasoner = worldmodel_gazebo_bridge.transport_nodes:reasoner_main",
        "round630_lifecycle_gateway = worldmodel_gazebo_bridge.transport_nodes:gateway_main",
        "round630_reach_push_task_policy = worldmodel_gazebo_bridge.transport_nodes:task_policy_main",
        "round630_safety_gateway = worldmodel_gazebo_bridge.safety_fault_nodes:gateway_main",
        "round630_fault_injector = worldmodel_gazebo_bridge.safety_fault_nodes:injector_main",
        "round630_epoch_adapter = worldmodel_gazebo_bridge.reset_isolation_nodes:adapter_main",
        "round630_reset_isolation_gateway = worldmodel_gazebo_bridge.reset_isolation_nodes:gateway_main",
        "round630_reset_isolation_probe = worldmodel_gazebo_bridge.reset_isolation_nodes:probe_main",
    ]},
)
