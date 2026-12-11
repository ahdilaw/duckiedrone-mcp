#!/usr/bin/env bash
# Reconnect PX4 SITL to Duckiematrix. Use when: "Arming denied", "not armed in OFFBOARD",
# "already armed" after landing, or PX4 log shows "BARO/MAG STALE" / "ekf2 missing data".
# Step 1 re-attaches the drone to the engine (macOS needs -e <Mac IP>; dts's own lookup uses Linux `ip`).
set -u
ROBOT=${DUCKIE_ROBOT:-drone}; O=dts-virtual-$ROBOT
IP=$(ipconfig getifaddr en0 || ipconfig getifaddr en1)
"$(dirname "$0")/ros.sh" "ros2 service call /$ROBOT/pid_controller_node/disarm std_srvs/srv/Trigger" >/dev/null 2>&1
dts matrix attach -e "$IP" "$ROBOT" map_0/vehicle_0 2>&1 | grep -E "robot should now connect|ERROR"
sleep 5
docker exec $O docker restart mavlink-proxy >/dev/null; sleep 5
docker exec $O docker restart dt-px4 >/dev/null
S=$SECONDS; until docker exec $O docker logs --since 45s dt-px4 2>&1 | grep -q "Ready for takeoff" || [ $((SECONDS-S)) -gt 90 ]; do sleep 3; done
if docker exec $O docker logs --since 45s dt-px4 2>&1 | grep -q "Ready for takeoff"; then
  # Sim-only: give the LLM up to 60 s between operator arming and takeoff (PX4 default auto-disarm is 10 s).
  docker exec $O docker exec ros2-mavros bash -c "source /opt/ros/jazzy/setup.bash; timeout -s KILL 20 ros2 param set /mavros/param COM_DISARM_PRFLT 60.0" 2>/dev/null | grep -q successful && echo "auto-disarm window: 60 s"
  echo "PX4 READY"; else
  echo "PX4 NOT READY:"; docker exec $O docker logs --since 45s dt-px4 2>&1 | grep -E "Preflight Fail|STALE|poll timeout" | tail -2
  echo "-> run mac/restart-sim.sh (engine + renderer), then this script again"; exit 1; fi
