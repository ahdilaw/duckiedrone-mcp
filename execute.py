#!/usr/bin/env python3
"""Sequential ROS worker. No autonomous arming and no fallback setpoints."""
import os
import sys
import time
from mission import validate, settle_delay


def run(actions, call, sleep=time.sleep, output=print):
    validate(actions)
    for i, action in enumerate(actions):
        output(f'Executing: {action}')
        try:
            result = call(action)
            output(str(result))
            if not result['success']:
                output('Mission aborted. Remaining actions not sent.')
                return 2
            if i < len(actions)-1 and (action == 'takeoff' or action.startswith('nudge_')):
                extra = float(os.environ.get('DUCKIE_TAKEOFF_EXTRA', '4')) if action == 'takeoff' else 0.0
                sleep(settle_delay(result['message']) + extra)
        except Exception as exc:
            output(f'Mission aborted: {exc}. Inspect simulator before issuing more actions.')
            return 3
    output('All requested services accepted. Physical trajectory and landing not verified.')
    return 0


def main():
    try:
        actions = validate(sys.argv[1:])
    except ValueError as exc:
        print(f'Mission rejected: {exc}', flush=True)
        return 2
    if os.environ.get('DUCKIE_MCP_LIVE_SIM') != '1':
        print('Live simulation not enabled; no services called.', flush=True)
        return 2
    import rclpy
    from drone_tools import Drone
    rclpy.init(args=[])
    drone = None
    try:
        drone = Drone()
        return run(actions, drone.call, output=lambda s: print(s, flush=True))
    finally:
        if drone is not None:
            drone.close()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    sys.exit(main())
