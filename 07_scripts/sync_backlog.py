#!/usr/bin/env python3
"""Synchronizuje tabele w 01_backlog/BACKLOG.md z frontmatteram TASK-ow.

Generator nadpisuje WYLACZNIE zawartosc miedzy markerami:
  <!-- AUTO:active:start --> ... <!-- AUTO:active:end -->
  <!-- AUTO:done:start --> ... <!-- AUTO:done:end -->
  <!-- AUTO:blocked:start --> ... <!-- AUTO:blocked:end -->

Jesli markerow brak: blad i zero zmian (safety dla recznych edycji BACKLOG.md).
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import sys
from pathlib import Path

import frontmatter

LAB_ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = LAB_ROOT / "01_backlog" / "tasks"
BACKLOG_PATH = LAB_ROOT / "01_backlog" / "BACKLOG.md"
NOTES_ROOT = Path(os.getenv("NOTES_ROOT", str(Path.home() / "notes")))
RUNS_ROOT = NOTES_ROOT / "02_runs"

PRIORITY_ORDER = {
    "now": 0,
    "next": 1,
    "someday": 2,
    # legacy (do migracji)
    "tonight": 0,
    "this_week": 1,
    "soon": 1,
    "backlog": 3,
    "": 9,
}

SECTIONS = ("active", "done", "blocked")


def _id_from_filename(p: Path) -> str:
    m = re.match(r"(TASK-\d+)", p.stem)
    return m.group(1) if m else p.stem


def load_tasks() -> list[dict]:
    out = []
    if not TASKS_DIR.exists():
        return out
    for p in sorted(TASKS_DIR.glob("TASK-*.md")):
        post = frontmatter.load(p)
        out.append({
            "file": p,
            "id": post.get("id") or _id_from_filename(p),
            "title": post.get("title", ""),
            "track": (post.get("track") or "").strip(),
            "path": post.get("path", ""),
            "priority": (post.get("priority") or "").strip(),
            "status": (post.get("status") or "").strip(),
            "effort": post.get("estimated_effort", ""),
            "deadline": str(post.get("deadline") or ""),
            "completed": str(post.get("completed") or ""),
            "tags": post.get("tags", []) or [],
            "blocked_reason": post.get("blocked_reason", ""),
        })
    return out


def find_report_link(task_id: str, track: str = "") -> str | None:
    """Najnowszy REPORT.md dla TASK-a w 02_runs/<track>/<data>/<TASK>/.

    Jezeli track podany — szukamy tylko pod tym trackiem. Jezeli nie — przeszukujemy
    wszystkie tracki (legacy / brak frontmattera).
    """
    if not RUNS_ROOT.exists():
        return None
    if track:
        track_dirs = [RUNS_ROOT / track]
    else:
        track_dirs = [p for p in RUNS_ROOT.iterdir() if p.is_dir()]
    candidates = []
    for tdir in track_dirs:
        if not tdir.exists():
            continue
        for date_dir in tdir.iterdir():
            if not date_dir.is_dir():
                continue
            report = date_dir / task_id / "REPORT.md"
            if report.exists():
                candidates.append((date_dir.name, report))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return str(candidates[0][1])


def _task_rel_path(t: dict) -> str:
    return f"tasks/{t['file'].name}"


def _md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def render_active(tasks: list[dict]) -> str:
    rows = [t for t in tasks if t["status"] not in ("done", "blocked")]
    rows.sort(key=lambda t: (
        PRIORITY_ORDER.get(t["priority"], 9),
        t["deadline"] or "9999-99-99",
        t["id"],
    ))
    header = "| ID | Tytuł | Track | Path | Priority | Effort | Deadline | Tags |\n"
    header += "|---|---|---|---|---|---|---|---|\n"
    if not rows:
        return header + "| _(brak aktywnych)_ | | | | | | | |\n"
    out = [header]
    for t in rows:
        tags = ", ".join(t["tags"]) if t["tags"] else ""
        out.append(
            f"| [{t['id']}]({_task_rel_path(t)}) "
            f"| {_md_escape(t['title'])} "
            f"| {_md_escape(t['track'])} "
            f"| {_md_escape(t['path'])} "
            f"| {_md_escape(t['priority'])} "
            f"| {_md_escape(t['effort'])} "
            f"| {_md_escape(t['deadline'])} "
            f"| {_md_escape(tags)} |\n"
        )
    return "".join(out)


def render_done(tasks: list[dict]) -> str:
    rows = [t for t in tasks if t["status"] == "done"]
    rows.sort(key=lambda t: (t["completed"] or "0000-00-00", t["id"]), reverse=True)
    header = "| ID | Tytuł | Track | Completed | Raport |\n|---|---|---|---|---|\n"
    if not rows:
        return header + "| _(brak)_ | | | | |\n"
    out = [header]
    for t in rows:
        report = find_report_link(t["id"], t["track"])
        report_cell = f"[REPORT]({report})" if report else "_(brak)_"
        out.append(
            f"| [{t['id']}]({_task_rel_path(t)}) "
            f"| {_md_escape(t['title'])} "
            f"| {_md_escape(t['track'])} "
            f"| {_md_escape(t['completed'])} "
            f"| {report_cell} |\n"
        )
    return "".join(out)


def render_blocked(tasks: list[dict]) -> str:
    rows = [t for t in tasks if t["status"] == "blocked"]
    rows.sort(key=lambda t: t["id"])
    header = "| ID | Tytuł | Powód |\n|---|---|---|\n"
    if not rows:
        return header + "| _(brak)_ | | |\n"
    out = [header]
    for t in rows:
        out.append(
            f"| [{t['id']}]({_task_rel_path(t)}) "
            f"| {_md_escape(t['title'])} "
            f"| {_md_escape(t['blocked_reason'])} |\n"
        )
    return "".join(out)


def _section_pattern(name: str) -> re.Pattern:
    return re.compile(
        rf"(<!-- AUTO:{name}:start -->)(.*?)(<!-- AUTO:{name}:end -->)",
        re.DOTALL,
    )


def replace_section(text: str, name: str, new_body: str) -> str:
    pat = _section_pattern(name)
    replacement = f"<!-- AUTO:{name}:start -->\n{new_body}<!-- AUTO:{name}:end -->"
    return pat.sub(lambda m: replacement, text)


def check_markers(text: str) -> list[str]:
    missing = []
    for name in SECTIONS:
        if not _section_pattern(name).search(text):
            missing.append(name)
    return missing


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync BACKLOG.md z frontmatterow TASK-ow.")
    ap.add_argument("--dry-run", action="store_true", help="Pokaz diff, nic nie zapisuj.")
    args = ap.parse_args()

    if not BACKLOG_PATH.exists():
        print(f"BLAD: brak {BACKLOG_PATH}", file=sys.stderr)
        return 2

    original = BACKLOG_PATH.read_text(encoding="utf-8")
    missing = check_markers(original)
    if missing:
        print(
            "BLAD: w BACKLOG.md brakuje markerow dla sekcji: "
            + ", ".join(missing),
            file=sys.stderr,
        )
        print(
            "Dodaj recznie pary <!-- AUTO:<nazwa>:start --> ... <!-- AUTO:<nazwa>:end --> "
            "wokol odpowiednich tabel i odpal ponownie.",
            file=sys.stderr,
        )
        return 3

    tasks = load_tasks()
    new_text = original
    new_text = replace_section(new_text, "active", render_active(tasks))
    new_text = replace_section(new_text, "done", render_done(tasks))
    new_text = replace_section(new_text, "blocked", render_blocked(tasks))

    if new_text == original:
        print("Bez zmian — BACKLOG.md aktualny.")
        return 0

    if args.dry_run:
        diff = difflib.unified_diff(
            original.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile="BACKLOG.md (obecne)",
            tofile="BACKLOG.md (po sync)",
        )
        sys.stdout.writelines(diff)
        print("\n[dry-run] nic nie zapisano.")
        return 0

    BACKLOG_PATH.write_text(new_text, encoding="utf-8")
    print(f"Zapisano: {BACKLOG_PATH}")
    print(f"Tasks: {len(tasks)} (aktywne/done/blocked liczone w tabelach).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
