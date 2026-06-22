"""
task_runner.py — orkiestracja zadania nocnego.

Cykl:
  1. wczytaj TASK-NNN-*.md (frontmatter + sekcja `Dane potrzebne`)
  2. utwórz /tmp/night-lab/<task-id>/pull/
  3. pobierz dane do Parquet (read-only, z LIMIT)
  4. (analiza — robi Claude w innej części flow)
  5. zapisz data_manifest.md w 02_runs/<track>/<data>/<task-id>/
  6. FINALLY: shutil.rmtree('/tmp/night-lab/<task-id>/')

To jest szkielet — pełna implementacja po dorzuceniu pierwszych źródeł danych.
"""
from __future__ import annotations

import hashlib
import os
import shutil
from datetime import date
from pathlib import Path
from typing import Any

import polars as pl

from db_client import safe_select

LAB_ROOT = Path(__file__).resolve().parent.parent
NOTES_ROOT = Path(os.getenv("NOTES_ROOT", str(Path.home() / "notes")))
WORKSPACE_ROOT = Path("/tmp/night-lab")


def make_workspace(task_id: str) -> Path:
    ws = WORKSPACE_ROOT / task_id
    (ws / "pull").mkdir(parents=True, exist_ok=True)
    return ws


def cleanup_workspace(task_id: str) -> None:
    ws = WORKSPACE_ROOT / task_id
    if ws.exists():
        shutil.rmtree(ws, ignore_errors=True)


def pull_to_parquet(
    source_id: str,
    table: str,
    sql: str,
    out_path: Path,
    max_rows: int | None = None,
) -> dict[str, Any]:
    """Pobiera dane do Parquet, zwraca metadane do manifestu."""
    rows = list(safe_select(source_id, sql, max_rows=max_rows))
    if not rows:
        df = pl.DataFrame()
    else:
        df = pl.from_dicts(rows)
    df.write_parquet(out_path)

    h = hashlib.sha256(out_path.read_bytes()).hexdigest()[:16]
    return {
        "source_id": source_id,
        "table": table,
        "sql": sql,
        "rows": df.height,
        "columns": df.columns,
        "file": out_path.name,
        "sha256_16": h,
    }


def write_manifest(task_id: str, entries: list[dict[str, Any]], track: str) -> Path:
    if not track:
        raise ValueError("track wymagany (slug z frontmattera TASK-a, np. 'example-track')")
    today = date.today().isoformat()
    out_dir = NOTES_ROOT / "02_runs" / track / today / task_id
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = out_dir / "data_manifest.md"

    lines = [
        f"# Data Manifest — {task_id}",
        "",
        f"Data: {today}",
        "",
        "> Lista danych pobranych podczas tego zadania. Same dane zostały usunięte z `/tmp/night-lab/`.",
        "",
    ]
    for e in entries:
        lines += [
            f"## {e['source_id']} / {e['table']}",
            "",
            f"- Plik (skasowany): `{e['file']}`",
            f"- Wierszy: {e['rows']}",
            f"- Kolumny: {', '.join(e['columns'])}",
            f"- SHA256[:16]: `{e['sha256_16']}`",
            "",
            "```sql",
            e["sql"],
            "```",
            "",
        ]
    manifest.write_text("\n".join(lines), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print("task_runner: szkielet. Wywołuj funkcje z innego modułu lub testów.")
