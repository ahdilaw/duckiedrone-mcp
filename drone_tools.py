"""ROS 2 Trigger adapter. Run only in the isolated Duckiedrone simulator."""
import os
import rclpy
from std_srvs.srv import Trigger
from mission import ACTIONS

PREFIX = f"/{os.environ.get('DUCKIE_ROBOT', 'vdi')}/pid_controller_node"


class Drone:
    def __init__(self):
        self.node = rclpy.create_node('duckiedrone_mcp_worker')

    def call(self, action):
        if action not in ACTIONS:
            raise ValueError('Unsupported action')
        client = self.node.create_client(Trigger, f'{PREFIX}/{action}')
        try:
            if not client.wait_for_service(timeout_sec=5.0):
                raise RuntimeError(f'Service unavailable: {PREFIX}/{action}')
            future = client.call_async(Trigger.Request())
            rclpy.spin_until_future_complete(self.node, future, timeout_sec=8.0)
            if not future.done():
                raise TimeoutError('Service response timed out; action outcome unknown. Do not retry automatically.')
            response = future.result()
            if response is None:
                raise RuntimeError('Empty response; action outcome unknown')
            return {'success': bool(response.success), 'message': str(response.message)}
        finally:
            self.node.destroy_client(client)

    def close(self):
        self.node.destroy_node()
