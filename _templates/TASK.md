---
id: TASK-NNN
title: <krótki tytuł>
track: <slug-kebab-case>        # np. example-track; nowy track gdy temat się nie mieści w istniejących
path: ANALIZA                   # ANALIZA | POC | WDROŻENIE
priority: someday               # now | next | someday
mode: background                # background (default, worker bierze sam) | interactive | scheduled: <ISO>
estimated_effort: M             # S | M | L | XL
created: YYYY-MM-DD
deadline: null
status: backlog                 # backlog | in_progress | done | blocked
tags: []
---

# <Tytuł zadania>

## Po co (motywacja)

<Dlaczego chcę to zrobić, jaki problem rozwiązuje, jaką decyzję mi to ułatwi>

## Cel

<Konkretny, mierzalny rezultat. "Chcę zrozumieć X" / "Chcę POC działający lokalnie">

## Kontekst

<Co trzeba wiedzieć, linki do `03_wiki/`, linki zewnętrzne>

## Kryteria sukcesu (definition of done)

- [ ] <kryterium 1>
- [ ] <kryterium 2>

## Ograniczenia / czego NIE robić

- <np. "nie ruszaj produkcji X">
- <np. "nie pobieraj więcej niż 100k wierszy">

## Dane potrzebne (jeśli dotyczy)

```yaml
sources:
  - name: example_db            # musi istnieć w config/datasources.yml
    tables:
      - name: example_table
        filter: "active = TRUE AND deleted_date IS NULL"
        columns: [id, login, created_date]
        max_rows: 50000
```

## Oczekiwany format wyjścia

- [ ] REPORT.md (10-min, TL;DR ≤200 słów, min. 1 Mermaid)
- [ ] deep_analysis.md
- [ ] diagramy w visuals/
- [ ] wpis w `03_wiki/concepts/<nazwa>.md` (jeśli wnosi koncepcję wartą utrwalenia)
- [ ] (jeśli POC) działający kod w `04_implementations/POC-NNN-*/`
- [ ] digest w `05_digest/<track>/<data-runa>/<HHMM>-<TASK>.md`

## Czas maks.

<np. "2h CPU", "do rana", "nie więcej niż 500k tokenów">

## Otwarte pytania (jeśli już je mam)

- ?
