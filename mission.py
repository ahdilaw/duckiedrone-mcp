"""Mission contract shared by the host MCP server and ROS worker."""
from typing import Literal, get_args
import math
import re

Action = Literal['takeoff', 'land', 'nudge_up', 'nudge_down', 'nudge_forward', 'nudge_back', 'nudge_left', 'nudge_right']
ACTIONS = get_args(Action)
MAX_ACTIONS = 12


def validate(actions):
    if not isinstance(actions, list) or not 1 <= len(actions) <= MAX_ACTIONS:
        raise ValueError('Expected a list of 1–12 actions')
    for i, action in enumerate(actions):
        if not isinstance(action, str) or action not in ACTIONS:
            raise ValueError(f'Unknown action at step {i+1}')
        if action == 'takeoff' and i != 0:
            raise ValueError('Takeoff must be first')
        if action == 'land' and i != len(actions)-1:
            raise ValueError('Land must be last')
    return actions


def settle_delay(message):
    """Use the controller's trailing duration; this is not telemetry."""
    match = re.search(r'(\d+(?:\.\d+)?)\s*s\s*$', message)
    if not match:
        raise ValueError('Controller did not report a usable settling duration')
    seconds = float(match.group(1))
    if not math.isfinite(seconds) or not 0 <= seconds <= 30:
        raise ValueError('Controller duration outside supported range')
    return seconds + 0.5
