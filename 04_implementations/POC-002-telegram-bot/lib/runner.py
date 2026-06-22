import os
import signal
import subprocess
from pathlib import Path

from .paths import LAB_ROOT, RUN_TASK_SH, WORKSPACE_ROOT


def log_file(task_id: str) -> Path:
    return WORKSPACE_ROOT / task_id / "run.log"


def pid_file(task_id: str) -> Path:
    return WORKSPACE_ROOT / task_id / "run.pid"


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def active_pid(task_id: str) -> int | None:
    pf = pid_file(task_id)
    if not pf.exists():
        return None
    try:
        pid = int(pf.read_text().strip())
    except (ValueError, OSError):
        return None
    if is_running(pid):
        return pid
    pf.unlink(missing_ok=True)
    return None


class AlreadyRunning(RuntimeError):
    pass


def start(task_id: str) -> int:
    existing = active_pid(task_id)
    if existing is not None:
        raise AlreadyRunning(f"TASK {task_id} already running (pid={existing}).")
    workspace = WORKSPACE_ROOT / task_id
    workspace.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        ["bash", str(RUN_TASK_SH), task_id],
        cwd=str(LAB_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    pid_file(task_id).write_text(str(proc.pid))
    return proc.pid


def stop(pid: int) -> None:
    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass


def tail(path: Path, max_bytes: int = 200_000) -> str:
    if not path.exists():
        return ""
    size = path.stat().st_size
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(size - max_bytes)
        return f.read().decode("utf-8", errors="replace")
