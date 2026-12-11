#!/usr/bin/env bash
# Start altitude, optical-flow and Auto Hover controller nodes (official dt-ros2-core image) on the dts virtual drone.
# SIM-ONLY demo tuning for a slow laptop sim (tested 2026-12-10), applied as read-only mounts over the image files:
#   H_STALE 0.3 -> 1.0 s (tolerate sim stalls); conservative ~1 m nudges (NUDGE_V 0.3 m/s, RAMP 1.0 s, CRUISE 2.5 s);
#   TILT_CAP 5 -> 6 deg; height gains left STOCK (0.70 / 0.15 / 0.01 / 0.30): steadiest hover.
# Set DUCKIE_STOCK=1 to run the unmodified controller.
set -e
ROBOT=${DUCKIE_ROBOT:-drone}; O=dts-virtual-$ROBOT; IMG=duckietown/dt-ros2-core:ente-arm64v8
F=/code/build/pid_controller/pid_controller/pid_controller_node.py
Y=/code/src/dt-ros2-core/packages/robots/duckiedrone/pid_controller/config/pid_controller_node_virtual.yaml
docker exec $O docker image inspect $IMG >/dev/null 2>&1 || docker exec $O docker pull $IMG
docker exec $O sh -c "mkdir -p /data/mcp-patch
docker run --rm --entrypoint cat $IMG $F | sed -E \
  -e 's/^H_STALE = [0-9.]+ /H_STALE = 1.0 /' -e 's/^NUDGE_V = [0-9.]+ /NUDGE_V = 0.30 /' \
  -e 's/^NUDGE_RAMP = [0-9.]+ /NUDGE_RAMP = 1.0 /' -e 's/^NUDGE_CRUISE = [0-9.]+ /NUDGE_CRUISE = 2.5 /' \
  -e 's/^TILT_CAP = math.radians\(5.0\)/TILT_CAP = math.radians(6.0)/' > /data/mcp-patch/pid_controller_node.py
docker run --rm --entrypoint cat $IMG $Y > /data/mcp-patch/virtual.yaml"  # stock height gains (steadiest)
for spec in mcp-altitude:duckiedrone-altitude-node mcp-optical-flow:duckiedrone-optical-flow mcp-pid-controller:duckiedrone-pid-controller-node; do
  n=${spec%%:*}; l=${spec#*:}; extra=()
  if [ "$n" = mcp-pid-controller ] && [ "${DUCKIE_STOCK:-0}" != 1 ]; then
    extra=(-v "/data/mcp-patch/pid_controller_node.py:${F}:ro" -v "/data/mcp-patch/virtual.yaml:${Y}:ro")
  fi
  docker exec $O docker rm -f $n >/dev/null 2>&1 || true
  docker exec $O docker run -d --name $n --network host --ipc host --restart unless-stopped \
    -e VEHICLE_NAME=$ROBOT -e ROBOT_HARDWARE=virtual -e RMW_IMPLEMENTATION=rmw_zenoh_cpp -e DT_LAUNCHER=$l \
    -v /data:/data -v /var/run/avahi-daemon/socket:/var/run/avahi-daemon/socket "${extra[@]}" $IMG >/dev/null
  echo "started $n"
done
