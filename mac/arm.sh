#!/usr/bin/env bash
# OPERATOR ONLY: switch PX4 to OFFBOARD and arm. The LLM cannot do this.
# Waits (up to 10 s) until PX4 actually reports armed + OFFBOARD, so takeoff isn't sent too early.
ROBOT=${DUCKIE_ROBOT:-drone}; D="$(dirname "$0")"
"$D/ros.sh" "ros2 service call /$ROBOT/pid_controller_node/arm std_srvs/srv/Trigger" | grep -oE "message='[^']*'"
"$D/ros.sh" 'source /opt/ros/jazzy/setup.bash; python3 - <<PY
import rclpy, time
from mavros_msgs.msg import State
rclpy.init(); n = rclpy.create_node("arm_wait"); s = {}
n.create_subscription(State, "/mavros/state", lambda m: s.update(a=m.armed, m=m.mode), 10)
end = time.monotonic() + 10
while time.monotonic() < end and not (s.get("a") and s.get("m") == "OFFBOARD"):
    rclpy.spin_once(n, timeout_sec=0.1)
ok = s.get("a") and s.get("m") == "OFFBOARD"
print("ARMED in OFFBOARD - ready for takeoff" if ok else "NOT READY: armed=%s mode=%s -> run mac/reset-px4.sh" % (s.get("a"), s.get("m")))
raise SystemExit(0 if ok else 1)
PY'
