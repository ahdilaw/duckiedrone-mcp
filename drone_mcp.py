#!/usr/bin/env python3
"""MCP server: host-side validation, serialization and bounded ROS worker."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
from mission import Action, validate
from mcp.server.fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent
mcp = FastMCP('Duckiedrone')


def _image():
    if os.environ.get('SIF'):
        return Path(os.environ['SIF']).expanduser() / 'dt-ros2-core.sif'
    candidates = [Path.home()/'scratch/duckiedrone-hpc/dt-ros2-core.sif',
                  Path.home()/'scratch/duckie-sif/dt-ros2-core.sif']
    return next((p for p in candidates if p.is_file()), candidates[0])


def _locked(fn, actions):
    directory = Path.home()/'.cache/duckiedrone-mcp'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory/'mission.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 'Rejected: another MCP mission is in progress.'
        return fn(actions)


def _docker_worker(actions):
    """Local Mac/Linux path: run execute.py inside a ROS 2 container on the dts virtual robot."""
    import io, tarfile
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w') as tar:
        for name in ('mission.py', 'drone_tools.py', 'execute.py'):
            tar.add(ROOT/name, arcname=name)
    robot = os.environ.get('DUCKIE_ROBOT', 'drone')
    outer = os.environ.get('DUCKIE_DOCKER_HOST_CONTAINER', f'dts-virtual-{robot}')
    inner = os.environ.get('DUCKIE_DOCKER_WORKER', 'mcp-pid-controller')
    command = ['docker', 'exec', '-i', outer, 'docker', 'exec', '-i',
               '-e', 'DUCKIE_MCP_LIVE_SIM=1', '-e', f'DUCKIE_ROBOT={robot}',
               '-e', f"DUCKIE_TAKEOFF_EXTRA={os.environ.get('DUCKIE_TAKEOFF_EXTRA', '4')}", '-e', 'RMW_IMPLEMENTATION=rmw_zenoh_cpp',
               inner, 'bash', '-c',
               'set -e; source /opt/ros/jazzy/setup.bash; source /code/install/setup.bash; '
               'd=$(mktemp -d); tar -xf - -C "$d"; cd "$d"; exec python3 -u execute.py "$@"',
               'bash', *actions]
    try:
        proc = subprocess.run(command, input=buf.getvalue(), capture_output=True, timeout=180, check=False)
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b'').decode(errors='replace').strip()
        return f'{out}\nWorker timed out; outcome unknown. Inspect simulator before sending another command.'
    except OSError as exc:
        return f'Worker could not start: {exc}'
    stdout = proc.stdout.decode(errors='replace').strip()
    if proc.returncode:
        return f'{stdout}\nWorker exited with status {proc.returncode}. Remaining actions not sent by this worker.\n{proc.stderr.decode(errors="replace")[-2000:]}'
    return stdout or 'No controller response; inspect simulator.'


def _worker(actions):
    if os.environ.get('DUCKIE_MCP_BACKEND') == 'docker':
        return _locked(_docker_worker, actions)
    image = _image()
    if not image.is_file():
        return f'Image missing: {image}. Set SIF to the container directory.'
    # Home-directory lock coordinates all copies of this MCP server for this user.
    # It does not lock the dashboard or independently written controllers.
    directory = Path.home()/'.cache/duckiedrone-mcp'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (directory/'mission.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 'Rejected: another MCP mission is in progress.'
        env = os.environ.copy()
        for key in ('LD_PRELOAD', 'CONTROL_PLANE_API_KEY', 'OPENAI_API_KEY', 'GEMINI_API_KEY', 'ANTHROPIC_API_KEY'):
            env.pop(key, None)
        # --cleanenv isolates the worker from the host Python environment.
        env['APPTAINERENV_DUCKIE_MCP_LIVE_SIM'] = '1'
        command = ['timeout', '-k', '3s', '180s', 'apptainer', 'exec', '--cleanenv',
                   '--bind', f'{ROOT}:/agent:ro', str(image), 'bash', '-c',
                   'set -e; source /opt/ros/jazzy/setup.bash; source /code/install/setup.bash; '
                   'export RMW_IMPLEMENTATION=rmw_zenoh_cpp; exec python3 -u /agent/execute.py "$@"',
                   'bash', *actions]
        try:
            proc = subprocess.run(command, env=env, capture_output=True, text=True, check=False)
        except OSError as exc:
            return f'Worker could not start: {exc}'
        stdout = proc.stdout.strip()
        if proc.returncode in (124, 137):
            return f'{stdout}\nWorker timed out or was killed; outcome unknown. Inspect simulator before sending another command.'
        if proc.returncode:
            return f'{stdout}\nWorker exited with status {proc.returncode}. Remaining actions not sent by this worker.\n{proc.stderr[-2000:]}'
        return stdout or 'No controller response; inspect simulator.'


@mcp.tool()
def execute_mission(actions: list[Action]) -> str:
    """Execute 1–12 discrete actions on an isolated virtual Duckiedrone. Default is dry run.
    Takeoff must be first, land last. The operator must arm manually and supervise.
    Nudge actions require stable hover. Stop on rejection; never automatically retry.
    A successful response means service acceptance, not verified displacement or landing.
    """
    try:
        validate(actions)
    except ValueError as exc:
        return f'Mission rejected: {exc}'
    if os.environ.get('DUCKIE_MCP_LIVE_SIM') != '1':
        return 'DRY RUN — no ROS commands sent. Validated mission: ' + ', '.join(actions)
    return _worker(actions)


if __name__ == '__main__':
    # stdout belongs to MCP JSON-RPC; do not print banners here.
    mcp.run(transport='stdio')
