"""
worker.py — punkt wejścia dla routine /schedule (cron 02/04/06).

Co robi:
  1. Sprawdza globalny pidfile /tmp/night-lab/worker.pid. Jezeli aktywny worker
     zyje, kolejny slot grzecznie odpuszcza (return 0).
  2. Parsuje 01_backlog/tasks/*.md (frontmatter z `track`, `priority`, `status`, `mode`).
  3. Bierze PIERWSZY TASK ktory pasuje: priority=now, status=backlog,
     mode=background (lub brak `mode`, default = background).
     - tryb `interactive` jest pomijany.
     - tryb `scheduled: <ISO>` jest pomijany dopoki data nie minela.
  4. Przygotowuje szkielet `<NOTES_ROOT>/02_runs/<track>/<data-runa>/<TASK>/` (data = dzisiaj).
  5. Deleguje wykonanie do `run_task.sh <TASK-ID>` (headless Claude).
  6. Po zakonczeniu usuwa pidfile.

Wszystkie sloty (worker-0200, worker-0400, worker-0600) wywoluja TEN SAM skrypt.
Pidfile chroni przed nakladaniem (jezeli slot 02:00 ciagnie sie ponad 04:00).
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import frontmatter

LAB_ROOT = Path(__file__).resolve().parent.parent
NOTES_ROOT = Path(os.getenv("NOTES_ROOT", str(Path.home() / "notes")))
TASKS_DIR = LAB_ROOT / "01_backlog" / "tasks"
RUNS_DIR = NOTES_ROOT / "02_runs"
PIDFILE = Path("/tmp/night-lab/worker.pid")


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (OSError, ProcessLookupError):
        return False
    return True


def acquire_lock() -> bool:
    PIDFILE.parent.mkdir(parents=True, exist_ok=True)
    if PIDFILE.exists():
        try:
            old = int(PIDFILE.read_text().strip())
        except ValueError:
            old = -1
        if old > 0 and _pid_alive(old):
            print(f"[worker] inny worker biega (pid={old}), odpuszczam ten slot.")
            return False
        # stale pidfile
        PIDFILE.unlink(missing_ok=True)
    PIDFILE.write_text(str(os.getpid()))
    return True


def release_lock() -> None:
    try:
        if PIDFILE.exists() and PIDFILE.read_text().strip() == str(os.getpid()):
            PIDFILE.unlink()
    except OSError:
        pass


def _is_eligible(post: frontmatter.Post) -> bool:
    if (post.get("priority") or "").strip() != "now":
        return False
    if (post.get("status") or "backlog").strip() != "backlog":
        return False
    mode = (post.get("mode") or "background").strip()
    if mode == "interactive":
        return False
    if mode.startswith("scheduled:"):
        try:
            when = datetime.fromisoformat(mode.split(":", 1)[1].strip())
        except ValueError:
            return False
        if datetime.now() < when:
            return False
    return True


def pick_next_task() -> Path | None:
    if not TASKS_DIR.exists():
        return None
    for p in sorted(TASKS_DIR.glob("TASK-*.md")):
        post = frontmatter.load(p)
        if _is_eligible(post):
            return p
    return None


def prepare_run_folder(task_path: Path) -> Path:
    post = frontmatter.load(task_path)
    track = (post.get("track") or "").strip()
    if not track:
        raise SystemExit(f"[worker] BLAD: TASK {task_path.name} nie ma pola `track:` we frontmatterze.")
    task_id = (post.get("id") or task_path.stem.split("-", 2)[0:2])
    if isinstance(task_id, list):
        task_id = "-".join(task_id)
    today = date.today().isoformat()
    run_dir = RUNS_DIR / track / today / task_id
    (run_dir / "visuals").mkdir(parents=True, exist_ok=True)
    return run_dir


def main() -> int:
    if not acquire_lock():
        return 0
    try:
        task = pick_next_task()
        if task is None:
            print("[worker] Brak zadan priority=now / mode=background. Konczy.")
            return 0
        post = frontmatter.load(task)
        task_id = post.get("id") or task.stem
        track = (post.get("track") or "").strip()
        print(f"[worker] Wybrany TASK: {task_id} (track={track}, plik={task.name})")
        run_dir = prepare_run_folder(task)
        print(f"[worker] Przygotowany folder runa: {run_dir}")
        script = LAB_ROOT / "07_scripts" / "run_task.sh"
        rc = subprocess.call(["bash", str(script), task_id])
        print(f"[worker] run_task.sh zakonczony rc={rc}")
        return rc
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
