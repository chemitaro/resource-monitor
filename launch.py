"""Emit a user-specific LaunchAgent plist to stdout. No installation side effects."""

import os
import plistlib
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
env = {
    k: os.environ[k]
    for k in (
        "PATH",
        "MONITOR_ADDRESS",
        "MONITOR_PORT",
        "MONITOR_STATE",
        "MONITOR_PROJECT",
    )
    if k in os.environ
}
plistlib.dump(
    dict(
        Label="local.resource-monitor",
        ProgramArguments=[sys.executable, str(root / "monitor.py")],
        WorkingDirectory=str(root),
        EnvironmentVariables=env,
        RunAtLoad=True,
        KeepAlive=True,
        ThrottleInterval=15,
    ),
    sys.stdout.buffer,
)
