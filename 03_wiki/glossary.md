# Glossary

Krótkie definicje pojęć, których używają TASK-i, raporty i koncepcje. Jeden wpis
= jedno pojęcie. Jeśli definicja rośnie ponad 3 zdania — promuj do
`03_wiki/concepts/`.

## TASK
Markdownowy plik z frontmatterem (`id`, `track`, `priority`, `status`, `mode`)
i briefem w treści. Kontrakt dla workera. Pojedyncza jednostka pracy.

## Track
Wątek tematyczny. Slug w kebab-case (`example-track`, `event-volume`).
Wszystkie pochodne TASK-i jednego pomysłu dzielą ten sam track, więc raporty
i digesty się nie mieszają.

## Run
Pojedyncze wykonanie TASK-a. Generuje katalog `02_runs/<track>/<data>/<TASK>/`
z `REPORT.md`, `deep_analysis.md`, `data_manifest.md`, `decisions.md`,
`visuals/`.

## Pull
Operacja pobrania danych z bazy do `/tmp/night-lab/<TASK>/pull/`. Read-only,
z `WHERE` i `LIMIT`, do Parquet. Kasowany w `finally`.

## Digest
Krótki (≤300 słów) podsumowanie runu w `05_digest/<track>/<data>/<HHMM>-<TASK>.md`.
Po to, żeby mieć szybką oś czasu bez czytania pełnych raportów.

## Worker
`07_scripts/worker.py`. Odpalany z `cron` (2:00 / 4:00 / 6:00). Bierze
pierwszy TASK z `priority: now`, `status: backlog`, `mode: background`,
deleguje do `run_task.sh`. Pidfile w `/tmp/night-lab/worker.pid`.

## Baseline
Trwała wartość referencyjna (np. średni wolumen dzienny) udokumentowana
w `03_wiki/concepts/<temat>-baseline.md`. Aktualizowana po każdym TASK-u,
który dostarcza nowy pomiar.

## Anomalia
Punkt w danych odbiegający od baseline o ≥3σ (lub jednoznacznie wizualnie).
W REPORT odnotowywana zawsze, ale **nie diagnozowana inline** — diagnoza
to osobny TASK.
