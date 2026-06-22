---
id: TASK-001
title: Przykładowy TASK — pull, analiza, raport
track: example-track
priority: now
status: done
mode: background
created: 2026-01-01
completed: 2026-01-01
report: 02_runs/example-track/2026-01-01/TASK-001/REPORT.md
tags: [example, scaffold]
---

# Cel

Demonstracyjny TASK pokazujący kontrakt, jakiego oczekuje worker.
Po sklonowaniu repo i podpięciu prawdziwego źródła w `config/datasources.yml`,
ten plik może być punktem startu dla pierwszego rzeczywistego zadania.

## Dane wejściowe

- Źródło: `demo_pg` (patrz `config/datasources.example.yml`)
- Tabela: `public.events`
- Filtr: `created_at >= now() - interval '30 days'`
- Limit: 10 000 wierszy

## Co ma zrobić Claude

1. Wykonać pull przez `07_scripts/task_runner.py` do `/tmp/night-lab/TASK-001/pull/events.parquet`.
2. Analiza w polars: rozkład eventów po typie, dzienna kadencja, top-10 użytkowników.
3. Wygenerować trzy wykresy (PNG) do `visuals/`.
4. Złożyć `REPORT.md` wg `_templates/REPORT.md` — TL;DR ≤ 200 słów, diagram Mermaid,
   sekcje: Wnioski / Decyzje / Ryzyka / Następne kroki.
5. `data_manifest.md`: źródło, zapytanie (z placeholderami zamiast wartości),
   liczba wierszy, sha256 pliku Parquet. **Bez surowych danych.**
6. Cleanup `/tmp/night-lab/TASK-001/` w `finally`.

## Definicja gotowości

- [ ] `REPORT.md` w `~/notes/02_runs/example-track/<YYYY-MM-DD>/TASK-001/`
- [ ] `data_manifest.md` w tym samym folderze
- [ ] Digest w `~/notes/05_digest/example-track/<YYYY-MM-DD>/<HHMM>-TASK-001.md`
- [ ] `status: done` we frontmatterze tego pliku
- [ ] `/tmp/night-lab/TASK-001/` usunięte
