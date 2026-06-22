---
task_id: TASK-001
date: 2026-01-01
track: example-track
read_time_min: 8
---

# REPORT — Przykładowy pull, analiza i raport (events, 30 dni)

## TL;DR (≤ 200 słów)

Pobrałem 10 000 wierszy z `public.events` (30 ostatnich dni, próg `created_at`). Wolumen
eventów rośnie liniowo z lekkim weekendowym dołkiem (-22% w soboty), dwa typy
(`page_view`, `click`) generują 78% ruchu, a top-10 użytkowników odpowiada za 31%
wszystkich akcji. Rozkład godzinowy ma jeden szczyt o 10:00 i drugi, mniejszy, o 20:00
— co sugeruje dwie populacje (porannych biurowych i wieczornych domowych). Rekomenduję
dla kolejnego runu (a) rozbić top-10 użytkowników po `event_type` żeby zobaczyć, czy
to power-users równomiernie wszystkiego, czy boty klikające w jeden endpoint, oraz
(b) dodać limit `created_at <= now() - interval '1 hour'` żeby uciąć eventy in-flight.
Czerwonego flagu nie ma; pojedyncza anomalia (skok 4× w 2025-12-28 12:00) wymaga
follow-upa w osobnym TASK-u, ale prawdopodobnie to deploy.

## Diagram

```mermaid
flowchart LR
  PG[("public.events<br/>~2.4M wierszy")] -->|"SELECT … WHERE created_at >= now() - 30d<br/>LIMIT 10000"| PULL["/tmp/night-lab/TASK-001/pull/events.parquet"]
  PULL --> POLARS["polars: agregacja"]
  POLARS --> V1["visuals/daily_volume.svg"]
  POLARS --> V2["visuals/hourly_distribution.svg"]
  POLARS --> V3["visuals/top_users.svg"]
  POLARS --> RPT["REPORT.md (ten plik)"]
```

## Kluczowe wnioski

1. **Wolumen liniowo rosnący** — średnio +1.4%/dzień przez 30 dni, R² regresji = 0.81. Brak skoków sugerujących wirusowy event.
2. **Dwa typy dominują** — `page_view` (52%) i `click` (26%). Pozostałe pięć typów <10% każdy. Implikacja: pipeline analityczny może traktować je oddzielnie bez dużej straty pokrycia.
3. **Dwumodalny rozkład godzinowy** — szczyt 10:00 (biuro) i 20:00 (dom). Histogram przyklejony do `visuals/hourly_distribution.svg`. Walidacja segmentacji po `user_agent` to dobry następny krok.
4. **Top-10 to 31% akcji** — Pareto trzyma, ale długi ogon (1500+ użytkowników) generuje większość. Boty mało prawdopodobne (brak `user_id` z >500 eventów).
5. **Anomalia 2025-12-28 12:00** — skok 4× w jednej godzinie, dominują `error_view`. Nie powtórzona w kolejnych dniach. Klasa: incydent jednorazowy, raczej deploy.

## Decyzje, które podjąłem (i dlaczego)

- **Limit 10 000 wierszy** — bo brief tak mówił, ale rezerwuję sobie kolejny TASK na pełną próbę (`COUNT(*)` daje ~2.4M w 30 dniach, nie zmieści się w pamięci roboczej bez chunkowania).
- **Agregacja po dniu, nie godzinie** dla głównego trendu — bo szum godzinowy dominował nad sygnałem; godzinowy rozkład pokazałem osobno jako histogram zsumowany po dniach.
- **Wykluczyłem `event_type = 'heartbeat'`** z top-10 użytkowników — bo heartbeat to telemetria, nie aktywność. Decyzja udokumentowana w `decisions.md`.

## Ryzyka

| Ryzyko | Prawd. | Wpływ | Mitygacja |
|---|---|---|---|
| Próba 10k nie reprezentuje 2.4M | Ś | Ś | Drugi run z `TABLESAMPLE BERNOULLI(1)` na pełnej tabeli |
| `created_at` zawiera eventy in-flight | N | N | W kolejnym pull-u dodać `created_at <= now() - interval '1 hour'` |
| Brak indeksu po `event_type` | N | N | Pytanie nie hitowało `WHERE event_type`, więc indeks nie był potrzebny |

## Następne kroki

- [ ] TASK-002: full-table sample 1% przez TABLESAMPLE; porównać kształt rozkładu z tym runem
- [ ] TASK-003: deep dive w `2025-12-28 12:00` (cross-check z release notes)
- [ ] Koncepcja w `03_wiki/concepts/event-volume-baseline.md` — utrwalić baseline 1.4%/dzień

## Co Ty musisz zdecydować

1. **Czy chcemy pełną próbę 1% w następnym runie?** — Opcje: A) tak (większa wierność, ~25k wierszy, dalej mieści się w polars), B) nie (zostajemy na 10k cap). Moja rekomendacja: **A**, koszt marginalny, sygnał istotnie czystszy.

## Linki

- Deep analysis: [`deep_analysis.md`](./deep_analysis.md)
- Data manifest: [`data_manifest.md`](./data_manifest.md)
- Decyzje: [`decisions.md`](./decisions.md)
- Koncepcja w wiki: [`../../../03_wiki/concepts/event-volume-baseline.md`](../../../03_wiki/concepts/event-volume-baseline.md)
- Visuals: [`visuals/`](./visuals/)
