#!/usr/bin/env bash
# OPERATOR EMERGENCY: land now, or kill motors with: mac/kill.sh kill
ROBOT=${DUCKIE_ROBOT:-drone}; ACTION=${1:-land}
"$(dirname "$0")/ros.sh" "ros2 service call /$ROBOT/pid_controller_node/$ACTION std_srvs/srv/Trigger" | grep -E "success|message"
