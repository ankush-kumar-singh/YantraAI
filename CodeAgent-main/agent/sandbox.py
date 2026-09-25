# sandbox.py 
# macOS uses seatbelt. Linux uses bubblewrap if available. Falls back to plain subprocess.
# No network. Write access only inside the current run's workspace (runctx).
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from . import config, runctx


def _profile(project: Path) -> str:
    return f"""(version 1)
(deny default)
(allow process-exec process-fork signal)
(allow file-read*)
(allow sysctl-read)
(deny network*)
(allow file-write* (subpath "{project}") (literal "/dev/null"))
"""


def wrap(command, project: Path = None):
    project = project or runctx.get_workspace()
    if sys.platform == "darwin":
        fd, profile_path = tempfile.mkstemp(prefix="agent_", suffix=".sb")
        with os.fdopen(fd, "w") as f:
            f.write(_profile(project))
        return ["sandbox-exec", "-f", profile_path, "/bin/sh", "-c", command]
    if sys.platform.startswith("linux") and shutil.which("bwrap"):
        return ["bwrap",
                "--ro-bind", "/", "/",
                "--bind", str(project), str(project),
                "--dev", "/dev", "--proc", "/proc",
                "--unshare-net", "--die-with-parent",
                "/bin/sh", "-c", command]
    return None


def run(command, timeout=None, project: Path = None):
    project = project or runctx.get_workspace()
    sandboxed = wrap(command, project)
    return subprocess.run(
        sandboxed or command,
        shell=sandboxed is None,
        capture_output=True, text=True,
        timeout=timeout or config.SANDBOX_TIMEOUT,
        cwd=str(project) if sandboxed is None else None,
    )
