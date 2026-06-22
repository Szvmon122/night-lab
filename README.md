# night-lab

Osobisty, autonomiczny "agent 24h" dla solo developera / analityka pracującego z [Claude Code](https://docs.anthropic.com/en/docs/claude-code). Pomyślany jako prywatne laboratorium do organizacji własnej pracy analitycznej: w nocy pracuje z crona, w dzień ręcznie z terminala albo zdalnie z telefonu przez Telegram bota.

> Nie jest to framework ani produkt do dystrybucji — to scaffold, który publikuję jako showcase architektury i higieny bezpieczeństwa wokół LLM-owego agenta.

## Co to jest

Mam backlog rzeczy do przemyślenia, danych do przerobienia i POC-ów do skleienia. Każdy taki kawałek pracy opisuję jako TASK (markdown + frontmatter). Worker — odpalany w nocy z `cron` — wybiera pierwsze pasujące zadanie z backlogu, deleguje wykonanie do Claude Code (`claude -p ...`), zbiera wynik (raport + diagramy + manifest danych) i odkłada do markdownowego vaulta z notatkami.

Filozofia:

- **TASK jako kontrakt** — frontmatter (`track`, `priority`, `mode`, `status`) plus brief w markdownie. Worker rozumie tylko frontmatter; resztę interpretuje Claude.
- **Dane efemeryczne** — żadnego lokalnego data warehouse. Pull per zadanie do `/tmp/`, analiza w pamięci, sprzątanie w `finally`.
- **AI-native workflow** — `CLAUDE.md` w roli "konstytucji" projektu: każdy nowy czat zaczyna od jej przeczytania, więc decyzje architektoniczne i polityki bezpieczeństwa są zawsze obecne w kontekście.
- **Sekrety jak ładunki wybuchowe** — nigdy w `os.environ`, nigdy w logach, nigdy w raportach. In-memory store z owijką `SecretStr` (repr/str = `***`) plus filtr redagujący na root loggerze.

## Architektura

```mermaid
flowchart TB
  subgraph Trigger
    CRON["cron 02/04/06"]
    TG["Telegram bot — mobilny trigger"]
    CLI["bash run_task.sh — manual"]
  end

  subgraph Engine ["~/src/night-lab/"]
    WORKER["worker.py — lock + scheduler"]
    RUNNER["run_task.sh — claude -p"]
    BACKLOG[("01_backlog/<br/>TASK-NNN-*.md")]
    SCRIPTS["07_scripts/<br/>secret_store, db_client,<br/>task_runner, sync_backlog"]
  end

  subgraph Runtime
    CLAUDE["Claude Code headless"]
    WORKSPACE["/tmp/night-lab/TASK-NNN/<br/>ephemeral pull + log"]
    DB[("read-only DB<br/>SELECT only, LIMIT, timeout")]
  end

  subgraph Output ["~/notes/"]
    RUNS["02_runs/track/data/TASK/<br/>REPORT.md + deep_analysis.md + visuals/"]
    DIGEST["05_digest/track/data/HHMM-TASK.md"]
    WIKI["03_wiki/concepts/"]
  end

  CRON --> WORKER
  TG --> RUNNER
  CLI --> RUNNER
  WORKER --> BACKLOG
  WORKER --> RUNNER
  RUNNER --> CLAUDE
  CLAUDE --> SCRIPTS
  SCRIPTS --> WORKSPACE
  SCRIPTS --> DB
  CLAUDE --> RUNS
  CLAUDE --> DIGEST
  CLAUDE --> WIKI
  WORKSPACE -. "cleanup finally" .-> CLEANUP["/dev/null"]
```

Najważniejsze komponenty:

- **`07_scripts/worker.py`** — wybiera pierwszy TASK z `priority: now`, `status: backlog`, `mode: background`; przygotowuje folder runa; deleguje do `run_task.sh`. Pidfile `/tmp/night-lab/worker.pid` chroni przed nakładaniem slotów cron.
- **`07_scripts/run_task.sh`** — odpala `claude -p` w trybie nieinteraktywnym z briefem (czytaj CLAUDE.md, czytaj TASK, zrób, zapisz, posprzątaj).
- **`07_scripts/secret_store.py`** — loader sekretów z `~/.night-lab/secrets/.env` z walidacją uprawnień (folder 700, plik 600, nie-root); `SecretStr`; redact filter; `wipe()`.
- **`07_scripts/db_client.py`** — `safe_select()` opakowujący SQLAlchemy: tylko `SELECT`/`WITH`, twarde `statement_timeout`, auto-LIMIT jeśli zapomniany, redact wszystkiego co może wyciec z tracebacka.
- **`07_scripts/sync_backlog.py`** — generuje tabele w `BACKLOG.md` (active/done/blocked) z frontmatterów. Nadpisuje tylko sekcje między markerami `<!-- AUTO:... -->`.
- **`04_implementations/POC-002-telegram-bot/`** — bot na long-pollingu z whitelistą `chat_id`, redakcją sekretów w odpowiedzi `/log`, command set: `/list /run /status /log /cancel`.

## Struktura katalogów

```
~/src/night-lab/             ← silnik (kod, scripts, backlog, POCs)
  CLAUDE.md                  ← konstytucja projektu
  01_backlog/                ← TASK-NNN-*.md + BACKLOG.md (auto-generated)
  04_implementations/        ← POC-NNN-*/ (kod prototypów)
  06_data/schemas/           ← DDL cache (bezpieczne, bez danych)
  07_scripts/                ← worker, secret_store, db_client, ...
  _templates/                ← TASK.md / REPORT.md / DEEP_ANALYSIS.md / POC_README.md
  config/datasources.yml     ← deklaracja źródeł (nazwy env var, NIE wartości)
  .gitleaks.toml             ← pre-commit hook na sekrety

~/notes/                     ← markdown vault (raporty, koncepcje, digest)
  02_runs/<track>/<data>/<TASK>/
    REPORT.md
    deep_analysis.md
    data_manifest.md
    decisions.md
    visuals/
  03_wiki/concepts/
  03_wiki/glossary.md
  05_digest/<track>/<data>/<HHMM>-<TASK>.md

~/.night-lab/secrets/.env    ← chmod 600, folder chmod 700; jedyne źródło sekretów
```

W normalnym użyciu te dwie lokalizacje są rozdzielone: kod żyje pod git-em w `~/src/night-lab/`, wiki/raporty w osobnym vaulcie markdown (np. synchronizowanym przez Nextcloud/Syncthing/iCloud), żeby commit do publicznego repo nigdy nie wciągał runtime outputu.

**W tym repo** trzymam `02_runs/`, `03_wiki/`, `05_digest/` razem ze silnikiem — dla kompletności showcase'u. Konkretnie: jest jeden przykładowy run end-to-end ([TASK-001](01_backlog/tasks/TASK-001-example-pull-and-report.md) → [REPORT](02_runs/example-track/2026-01-01/TASK-001/REPORT.md) → [koncepcja w wiki](03_wiki/concepts/event-volume-baseline.md) → [digest](05_digest/example-track/2026-01-01/0214-TASK-001.md)), żeby było widać jak wygląda cały cykl pracy agenta.

## Bezpieczeństwo sekretów

Sekrety to oddzielny moduł z twardymi inwariantami:

- **Lokalizacja:** `~/.night-lab/secrets/.env` — poza repozytorium, poza vaultem notatek.
- **Walidacja przy starcie:** plik 600, folder 700, owner = bieżący user, nigdy nie-root. Niespełnione → odmowa startu.
- **Brak `os.environ`:** sekrety trafiają do prywatnego dict w pamięci procesu. Subprocessy ich nie odziedziczą.
- **`SecretStr`:** `repr()`/`str()` zwracają `***`. Traceback nie pokaże wartości.
- **Logging filter:** root logger dostaje filtr który podmienia znane wartości na `***REDACTED***` przed wypisaniem.
- **`db_client._build_url`** — URL z hasłem budowany dosłownie przed `create_engine()`, nie trzymany w żadnej zmiennej długoterminowo, exception messages przechodzą przez `redact()`.
- **`.gitleaks.toml`** — pre-commit hook blokuje commit gdy w stage pojawi się coś co wygląda na hasło/token.

## Telegram bot

`POC-002-telegram-bot/` — odpalam z systemd user service, działa w tle w WSL. Daje mi z telefonu:

- `/list now` — co worker weźmie w kolejnym slocie cron.
- `/run TASK-NNN` — odpalenie zadania ad-hoc (pidfile chroni przed równoległym uruchomieniem tego samego TASK-a).
- `/status` — co teraz biegnie + czy żyje worker.
- `/log TASK-NNN 50` — tail loga, z `secret_store.redact()` na końcu — żadne hasło z `.env` nie trafi do Telegrama nawet jeśli ktoś je niefortunnie zalogował.
- `/cancel TASK-NNN` — SIGTERM do grupy procesów.

Whitelista `chat_id` (env `TG_ALLOWED_CHAT_IDS`). Nieznane chat_id dostają silence — bot nie zdradza nawet faktu istnienia.

Historia: pierwsze uruchomienie wyciekło token przez `httpx` logger (`api.telegram.org/bot<TOKEN>/...` na INFO). Token od razu zrevoke'owany u BotFathera, fix: `logging.getLogger("httpx").setLevel(WARNING)` przy starcie. Lekcja: `secret_store` redact filter siedzi na root loggerze, ale Python nie stosuje filtrów przy propagacji — trzeba je instalować również na handlerach albo wyciszać hałaśliwe loggery.

## Stack

- **Python 3.12+** — `polars` (nie pandas), `duckdb`, `sqlalchemy 2.x`, `psycopg`, `pymysql`, `pyarrow`, `python-frontmatter`, `python-telegram-bot 21.x`.
- **Claude Code (CLI)** — headless mode (`claude -p`) z `--permission-mode bypassPermissions` (środowisko zaufane, własny user).
- **Cron** (sloty 02/04/06) + pidfile lock — najprostsza możliwa orkiestracja.
- **WSL2 / Arch Linux** na Windows 11 — domyślne środowisko, ale skrypty są POSIX-y, powinny chodzić na każdym Linuksie.
- **Mermaid** w markdownie dla diagramów; `matplotlib`/`plotly` dla wykresów PNG/SVG do `visuals/`.

## Status

Scaffold + POC-002 (Telegram bot). Repozytorium prezentuje **architekturę i konwencje**, nie kompletny działający produkt — TASK-i i pliki konfiguracyjne źródeł danych z mojej prywatnej wersji są celowo wycięte. Aby uruchomić u siebie musisz:

1. Założyć `~/.night-lab/secrets/.env` z odpowiednimi zmiennymi (chmod 600).
2. Stworzyć `config/datasources.yml` z deklaracją swoich źródeł (nazwy env var, nie wartości).
3. Dodać własne TASK-i do `01_backlog/tasks/` i `01_backlog/BACKLOG.md` z markerami `<!-- AUTO:active:start -->` itd.
4. Skonfigurować `crontab` na sloty workera.
5. (Opcjonalnie) odpalić Telegram bota i wpisać `chat_id` do whitelisty.
