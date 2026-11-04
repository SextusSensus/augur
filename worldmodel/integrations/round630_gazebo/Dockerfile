FROM ros@sha256:1dfbed5c7ae2dcbe90f8689476adaac21c8da866738f44dec45c01669d91c40b

ARG ROS_GZ_SIM_VERSION=1.0.22-1noble.20260615.173223
ARG ROS_GZ_BRIDGE_VERSION=1.0.22-1noble.20260615.142443
ARG ROS_GZ_INTERFACES_VERSION=1.0.22-1noble.20260615.112415

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      "ros-jazzy-ros-gz-sim=${ROS_GZ_SIM_VERSION}" \
      "ros-jazzy-ros-gz-bridge=${ROS_GZ_BRIDGE_VERSION}" \
      "ros-jazzy-ros-gz-interfaces=${ROS_GZ_INTERFACES_VERSION}" \
      ros-jazzy-sdformat-urdf \
 && rm -rf /var/lib/apt/lists/*

COPY models /opt/worldmodel/round630/models
COPY worlds /opt/worldmodel/round630/worlds
COPY scripts /opt/worldmodel/round630/scripts
RUN chmod 0555 /opt/worldmodel/round630/scripts/*.sh

COPY --from=round629 . /ws/src
COPY ros_ws/src /ws/src
RUN bash -lc "source /opt/ros/jazzy/setup.bash && colcon --log-base /ws/log build --base-paths /ws/src --build-base /ws/build --install-base /ws/install"

ENV GZ_SIM_RESOURCE_PATH=/opt/worldmodel/round630/models:/opt/worldmodel/round630/worlds
ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
