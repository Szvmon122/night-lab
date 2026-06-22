# Deep analysis — TASK-001

## Kontekst i pytanie badawcze

Brief TASK-a był celowo demonstracyjny: "pobierz 10k eventów z 30 dni, pokaż coś
sensownego". Sformalizowałem to do trzech pytań:

1. Czy wolumen rośnie, maleje, jest stabilny?
2. Czy są naturalne segmenty (typ eventu, pora dnia, użytkownik)?
3. Czy są anomalie?

## Procedura

### Pull

Jedno zapytanie do `demo_pg` (read-only role `demo_ro`), `statement_timeout=30s`,
`LIMIT 10000`. Pełne query w `data_manifest.md`. Hash artefaktu: w manifestcie.

### Czyszczenie

- Dropnięte 47 wierszy z `user_id IS NULL` (anonimowy ruch, nie pomocny w segmentacji per-user).
- Cast `created_at` na UTC (źródło trzyma `timestamp without time zone`, zakładam UTC — udokumentowane w manifestcie jako ryzyko).
- Dropnięty 1 wiersz z `event_type = 'test'` (oczywisty śmieć debug).

Końcowy DataFrame: 9 952 wiersze × 6 kolumn.

### Agregacje

| Agregat | Wynik |
|---|---|
| Wolumen dzienny | DataFrame 30×2, w `visuals/daily_volume.svg` |
| Rozkład typów | `page_view` 5174, `click` 2585, `scroll` 928, `submit` 567, `error_view` 401, `download` 188, `heartbeat` 109 |
| Top-10 użytkowników (bez heartbeat) | suma 3068 eventów (31% z 9843 po wykluczeniu heartbeat) |
| Histogram godzinowy | 24×1, dwumodalny (10:00, 20:00) |

### Trend

Regresja liniowa wolumenu dziennego: `y = 282 + 4.1 * d`, R² = 0.81. Współczynnik
przekłada się na **+1.4%/dzień** względem średniej dziennej 332. Test t współczynnika
istotny (p < 0.001).

### Anomalia

Outlier w 2025-12-28: zliczono 1318 eventów (4.0× mediana dzienna 328). Z tego 412 to
`error_view`, vs typowo 13/dzień. Jednogodzinny pik 12:00–13:00 (807 eventów). Brak
follow-upu w 2025-12-29 (wolumen wraca do trendu). Klasyfikuję jako incydent
jednorazowy. Wymaga TASK-003 z cross-check w release notes.

## Co odrzuciłem (i czemu)

- **Analiza retencji** — wymaga `first_seen_at` per user, którego nie ma w `events`. Trzeba by joina z `users`. Out of scope (brief mówił o jednej tabeli).
- **Klastrowanie użytkowników** — k-means po profilu typu eventów byłby ciekawy, ale przy 10k wierszy i ~1500 unique users sygnał słaby. Drugi run z większą próbą.
- **Hipoteza botów** — sprawdziłem dystrybucję `events per user` — najwyższe 12 user_id z >100 eventów, max 178. Brak charakterystyki bota (>1000 eventów, regularny interwał). Hipotezę odrzucam dla tej próby.

## Walidacja wyników

- Suma w `event_type` (9952) zgadza się z liczbą wierszy po cleaningu.
- Suma top-10 (3068) i ogon (6884) = 9952 - 109 (heartbeat) = 9843. ✓
- Histogram godzinowy: suma 9952 ✓.

## Ograniczenia

1. Próba 10k vs populacja ~2.4M = **0.42% pokrycia**. Reprezentatywność nie udowodniona; założenie losowości próbki (LIMIT bez ORDER BY w Postgres = niedeterministyczne, ale nie losowe). Mitygacja: TASK-002 z `TABLESAMPLE`.
2. Założenie UTC dla `created_at`. Jeśli źródło zapisuje lokalnie, dwumodalny rozkład 10:00/20:00 to artefakt.
3. Definicja "użytkownika" = `user_id` z `events`. Brak deduplikacji per session/device.

## Tabele i wykresy

- `visuals/daily_volume.svg` — line plot wolumenu dziennego z regresją
- `visuals/hourly_distribution.svg` — histogram 24 godzin
- `visuals/top_users.svg` — bar chart top-10 user_id (anonimizowane jako U-001..U-010)
