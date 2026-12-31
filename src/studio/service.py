"""Optional per-login macOS app server. It never schedules or submits work."""

import http.client
import json
import os
from pathlib import Path
import plistlib
import socket
import subprocess
import sys
import time
import uuid

from . import HOME, PORT


def label_for(root):
    return "local.castle.studio." + uuid.uuid5(uuid.NAMESPACE_URL, str(root)).hex[:10]


def plist(root):
    log = root / "build/studio/server.log"
    return plistlib.dumps(
        dict(
            Label=label_for(root),
            WorkingDirectory=str(root),
            RunAtLoad=True,
            KeepAlive=True,
            ThrottleInterval=12,
            ProcessType="Background",
            Umask=0o077,
            ProgramArguments=[
                str(root / ".venv/bin/python"),
                "-B",
                "-u",
                "-m",
                "src.studio",
                "serve",
            ],
            StandardOutPath=str(log),
            StandardErrorPath=str(log),
        )
    )


def ping(port=PORT):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        conn.request("GET", "/api/ping")
        resp = conn.getresponse()
        return (
            resp.status == 200
            and json.loads(resp.read(2000)).get("service") == "castle-studio"
        )
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def manage(root, action):
    if action == "status":
        online = ping()
        print(HOME, "online" if online else "offline")
        return
    if sys.platform != "darwin":
        raise SystemExit("Use make studio-serve in the foreground on this platform.")
    label = label_for(root)
    folder = Path.home() / "Library/LaunchAgents"
    path = folder / (label + ".plist")
    domain = f"gui/{os.getuid()}"
    target = f"{domain}/{label}"
    spec = plist(root)
    if path.is_symlink() or (path.exists() and path.read_bytes() != spec):
        raise SystemExit(f"Unrecognised service definition. Preserved {path}.")

    def ctl(*args, check=True):
        return subprocess.run(
            ["/bin/launchctl", *args], check=check, capture_output=not check
        )

    running = ctl("print", target, check=False).returncode == 0
    if action == "stop":
        if running:
            ctl("bootout", target)
        if path.exists():
            # Retain the exact definition locally, outside the login directory.
            path.rename(
                root / "build/studio" / f"{label}-{time.time_ns()}.plist.disabled"
            )
        print("Castle Studio stopped. Automatic start disabled.")
        return
    if not (root / ".venv/bin/python").is_file():
        raise SystemExit("Install the project environment first.")
    (root / "build/studio").mkdir(parents=True, exist_ok=True)
    if not running:
        for port in (PORT, PORT + 1):
            with socket.socket() as check:
                check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                check.bind(("127.0.0.1", port))
        folder.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("xb") as f:
                f.write(spec)
            path.chmod(0o600)
        ctl("bootstrap", domain, str(path))
    elif action == "restart" or not ping():
        ctl("kickstart", "-k", target)
    for _ in range(40):
        if ping():
            print(f"Castle Studio · {HOME} · starts at login")
            return
        time.sleep(0.25)
    raise SystemExit("Studio did not respond. Inspect build/studio/server.log.")


if __name__ == "__main__":
    raise SystemExit("Use python -m src.studio")
