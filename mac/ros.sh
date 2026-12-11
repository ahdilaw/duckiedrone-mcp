#!/usr/bin/env bash
# Run a ROS 2 command inside the controller container on the dts virtual drone.
# Usage: mac/ros.sh 'ros2 service call /drone/pid_controller_node/arm std_srvs/srv/Trigger'
ROBOT=${DUCKIE_ROBOT:-drone}
exec docker exec -i dts-virtual-$ROBOT docker exec -i mcp-pid-controller bash -c \
  "source /opt/ros/jazzy/setup.bash; source /code/install/setup.bash; $*"
