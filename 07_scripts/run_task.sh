#!/usr/bin/env bash
# run_task.sh — ręczne uruchomienie pojedynczego TASKa przez Claude Code (headless).
#
# Użycie:
#   ./07_scripts/run_task.sh TASK-001
#
# Co robi:
#   1. waliduje że TASK istnieje
#   2. aktywuje venv (żeby Claude miał polars/duckdb/db_client)
#   3. odpala `claude -p` z briefem zadania w trybie nieinteraktywnym
#   4. loguje wyjście do /tmp/night-lab/<task-id>/run.log

set -euo pipefail

TASK_ID="${1:-}"
if [[ -z "$TASK_ID" ]]; then
  echo "Użycie: $0 TASK-NNN"
  exit 1
fi

LAB_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TASK_FILE=$(find "$LAB_ROOT/01_backlog/tasks" -name "${TASK_ID}-*.md" | head -1)

if [[ -z "$TASK_FILE" || ! -f "$TASK_FILE" ]]; then
  echo "Nie znaleziono pliku TASK dla $TASK_ID w $LAB_ROOT/01_backlog/tasks/"
  exit 1
fi

WORKSPACE="/tmp/night-lab/${TASK_ID}"
mkdir -p "$WORKSPACE"
LOG="$WORKSPACE/run.log"

source "$LAB_ROOT/.venv/bin/activate"

NOTES_ROOT_DEFAULT="${NOTES_ROOT:-$HOME/notes}"

PROMPT=$(cat <<EOF
Wykonaj zadanie ${TASK_ID} z night-lab.

Najpierw przeczytaj:
1. ${LAB_ROOT}/CLAUDE.md  (konstytucja projektu — szczególnie §3 sekrety, §4 bazy, §6 ścieżki, §9-10 granice)
2. ${TASK_FILE}  (pełny brief zadania)

Potem wykonaj zadanie zgodnie z briefem. Pamiętaj:
- workspace efemeryczny: ${WORKSPACE} (w finally: kasujesz)
- raporty do notatek pod ścieżką: ${NOTES_ROOT_DEFAULT}/02_runs/<track>/<DATA-RUNA>/<TASK-ID>/
  - <track> = pole \`track:\` z frontmattera TASK-a
  - <DATA-RUNA> = data dzisiejsza (\`date +%Y-%m-%d\`), NIE \`deadline\` z briefa
- digest per-run: ${NOTES_ROOT_DEFAULT}/05_digest/<track>/<DATA-RUNA>/<HHMM>-<TASK-ID>.md
  (HHMM = godzina startu runa, 24h, czas lokalny)
- po zakończeniu zaktualizuj frontmatter TASK-a (status: done, completed: <DATA-RUNA>) i odpal sync_backlog.py
- bazę operacyjną odpytuj tylko jeśli brief tego wymaga, zawsze przez 07_scripts/db_client.safe_select

Działaj autonomicznie. Jeśli napotykasz blokery — zapisz je w decisions.md i kontynuuj z resztą.
EOF
)

echo "[$(date)] Start ${TASK_ID}" | tee "$LOG"
echo "Task file: $TASK_FILE" | tee -a "$LOG"
echo "Workspace: $WORKSPACE" | tee -a "$LOG"
echo "---" | tee -a "$LOG"

cd "$LAB_ROOT"
claude -p "$PROMPT" \
  --permission-mode bypassPermissions \
  2>&1 | tee -a "$LOG"

echo "---" | tee -a "$LOG"
echo "[$(date)] End ${TASK_ID}" | tee -a "$LOG"
