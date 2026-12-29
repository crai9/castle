"""Read macOS thermal pressure without a privileged helper or temperature guess."""

import subprocess
import sys

STATES = ("nominal", "fair", "serious", "critical")


def thermal_state():
    if sys.platform != "darwin":
        return "unknown"
    try:
        result = subprocess.run(
            [
                "/usr/bin/osascript",
                "-l",
                "JavaScript",
                "-e",
                'ObjC.import("Foundation"); Number($.NSProcessInfo.processInfo.thermalState)',
            ],
            text=True,
            capture_output=True,
            timeout=3,
            check=True,
        )
        value = int(result.stdout.strip())
        if 0 <= value < len(STATES):
            return STATES[value]
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return "unknown"


def guard_local():
    level = thermal_state()
    if level not in ("nominal", "fair"):
        raise SystemExit(
            f"Local Blender work deferred. Mac thermal state is {level}. Check again after cooling."
        )
