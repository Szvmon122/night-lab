from pathlib import Path
import re
import frontmatter

from .paths import TASKS_DIR


def list_tasks() -> list[dict]:
    out = []
    if not TASKS_DIR.exists():
        return out
    for p in sorted(TASKS_DIR.glob("TASK-*.md")):
        post = frontmatter.load(p)
        out.append({
            "file": p,
            "id": post.get("id") or _id_from_filename(p),
            "title": post.get("title", ""),
            "track": post.get("track", ""),
            "priority": post.get("priority", ""),
            "status": post.get("status", ""),
            "deadline": str(post.get("deadline") or ""),
            "tags": post.get("tags", []) or [],
            "content": post.content,
        })
    return out


def _id_from_filename(p: Path) -> str:
    m = re.match(r"(TASK-\d+)", p.stem)
    return m.group(1) if m else p.stem


def update_field(task_file: Path, key: str, value) -> None:
    post = frontmatter.load(task_file)
    post[key] = value
    with open(task_file, "wb") as f:
        frontmatter.dump(post, f)
