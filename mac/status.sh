#!/usr/bin/env bash
# Show PX4 state and current height.
ROBOT=${DUCKIE_ROBOT:-drone}
"$(dirname "$0")/ros.sh" "timeout -s KILL 6 ros2 topic echo --once /mavros/state | grep -E 'connected|armed|mode'; timeout -s KILL 6 ros2 topic echo --once /$ROBOT/altitude_node/altitude | grep -E '^range'"
