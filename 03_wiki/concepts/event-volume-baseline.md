---
title: Baseline wolumenu eventów (example-track)
track: example-track
status: draft
sources:
  - TASK-001 (2026-01-01)
last_updated: 2026-01-01
---

# Baseline wolumenu eventów

Trwały zapis tego, co wiemy o normie ruchu w `public.events`. Aktualizowany po
każdym TASK-u, który dostarczy nowy pomiar.

## Aktualny baseline (wg TASK-001, próba 10k z 30 dni)

| Metryka | Wartość | Źródło |
|---|---|---|
| Średni wolumen dzienny | 332 eventów | [TASK-001](../../02_runs/example-track/2026-01-01/TASK-001/REPORT.md) |
| Tempo wzrostu | +1.4%/dzień (R²=0.81) | TASK-001 |
| Weekendowy dołek | -22% | TASK-001 |
| Udział `page_view` + `click` | 78% | TASK-001 |
| Top-10 user share | 31% (bez heartbeat) | TASK-001 |
| Dwumodalny rozkład godzinowy | szczyty 10:00 i 20:00 (założenie UTC) | TASK-001 |

## Otwarte pytania

- **Reprezentatywność próby.** 10k = 0.42% populacji. TASK-002 (`TABLESAMPLE 1%`) doda 2.5× pokrycia.
- **Strefa czasowa.** Zakładamy UTC dla `created_at`. Jeśli źródło zapisuje lokalnie, dwumodalny rozkład 10:00/20:00 traci interpretację.
- **Anomalia 2025-12-28 12:00.** 4× mediana, dominują `error_view`. TASK-003 (cross-check z release notes).

## Historia pomiarów

| Data | TASK | Próba | Średnia dzienna | Tempo |
|---|---|---|---|---|
| 2026-01-01 | TASK-001 | 10k / 30d | 332 | +1.4%/d |
