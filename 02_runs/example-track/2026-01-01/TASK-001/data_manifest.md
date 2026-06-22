# Data manifest — TASK-001

> Manifest jest częścią raportu i siedzi w repo. **Nie zawiera danych** —
> tylko metadane: skąd, jakie zapytanie (z placeholderami), ile wierszy,
> hash artefaktu. Same dane były efemeryczne w `/tmp/night-lab/TASK-001/`
> i zostały usunięte w `finally`.

## Źródło

- **Datasource:** `demo_pg` (alias z `config/datasources.yml`)
- **Rola DB:** `demo_ro` — `SELECT` only, IP allowlist, statement_timeout 30s
- **Sekret:** `$DB_DEMO_PASS` (z `~/.night-lab/secrets/.env`, never echoed)

## Zapytanie

```sql
SELECT
  event_id,
  user_id,
  event_type,
  created_at,
  url,
  user_agent
FROM public.events
WHERE created_at >= :since
  AND event_type != 'test'
ORDER BY created_at DESC
LIMIT :max_rows;
```

Parametry zapięte przez SQLAlchemy (`:since`, `:max_rows`) — wartości NIE w manifestcie:
- `since` = `now() - interval '30 days'` (obliczone w skrypcie)
- `max_rows` = 10000 (z brief-a TASK-a)

## Wynik pull

| Pole | Wartość |
|---|---|
| Plik | `/tmp/night-lab/TASK-001/pull/events.parquet` |
| Wiersze (raw) | 10 000 |
| Wiersze (po cleaning) | 9 952 |
| Kolumny | 6 |
| Rozmiar Parquet | 412 KB (snappy) |
| SHA-256 | `f3a2c1d8b6e9...` (skrócone — pełne w log runu) |
| Pull start | 2026-01-01 02:14:03 UTC |
| Pull duration | 1.8s |

## Cleanup

- `/tmp/night-lab/TASK-001/pull/events.parquet` — usunięte 2026-01-01 02:17:41 UTC
- `/tmp/night-lab/TASK-001/` — usunięte rekurencyjnie w bloku `finally:` skryptu

## Powtarzalność

Pull powtarzalny w granicach drift-u: `LIMIT 10000` bez `ORDER BY` na pełnej tabeli daje
niedeterministyczne sortowanie po stronie Postgresa. Dodanie `ORDER BY created_at DESC`
gwarantuje ostatnie 10k wierszy chronologicznie. Wybór w tym runie: chronologiczny.
