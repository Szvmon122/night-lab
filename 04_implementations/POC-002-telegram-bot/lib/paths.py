import os
from pathlib import Path

LAB_ROOT = Path(os.environ.get("LAB_ROOT", str(Path.home() / "src" / "night-lab")))
WIKI_ROOT = Path(os.environ.get("NIGHT_LAB_WIKI", str(Path.home() / "notes")))

BACKLOG = LAB_ROOT / "01_backlog" / "BACKLOG.md"
TASKS_DIR = LAB_ROOT / "01_backlog" / "tasks"
TEMPLATES_DIR = LAB_ROOT / "_templates"
DATASOURCES_YML = LAB_ROOT / "config" / "datasources.yml"
SCHEMAS_DIR = LAB_ROOT / "06_data" / "schemas"
SCRIPTS_DIR = LAB_ROOT / "07_scripts"
RUN_TASK_SH = SCRIPTS_DIR / "run_task.sh"

RUNS_DIR = WIKI_ROOT / "02_runs"
DIGEST_DIR = WIKI_ROOT / "05_digest"

WORKSPACE_ROOT = Path("/tmp/night-lab")
