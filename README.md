# night-lab

> **Osobista fabryka pomysłów.** Wrzucasz luźną koncepcję z telefonu, w nocy budzi się agent, miele ją w cyklach i rano czeka na Ciebie gotowy raport albo działający POC.

**Status:** MVP. Działa scaffold + Telegram bot + headless Claude Code w pętli cron-owej. Pełnej autonomii „od pomysłu do wdrożonego POC-a" jeszcze nie ma — kierunek opisany niżej.

---

## Skąd to się wzięło

Stoję w korku. Wpada mi do głowy hipoteza, którą chciałbym sprawdzić na danych z naszego produktu — albo pomysł na mały POC, który warto by skleić. Klasycznie: notatka w telefonie, którą za dwa tygodnie znajdę bez kontekstu i nigdy nie zrealizuję.

Albo: wieczór, kończę dzień, mam pięć rzeczy do przemyślenia. Spać czy siedzieć? Spać, ale wtedy te pięć rzeczy znowu odpływa.

**night-lab odwraca ten układ.**

Otwieram bota na Telegramie, w trzech zdaniach opisuję pomysł, dodaję tag `now`. Bot zapisuje go jako TASK w backlogu. O 02:00 cron budzi workera. Worker bierze pierwszy pasujący TASK, deleguje go do headless Claude Code z briefem „przeczytaj konstytucję projektu, przeczytaj TASK, wykonaj, zapisz raport, posprzątaj". Claude robi research, pisze kod, odpala zapytanie do bazy, składa raport z TL;DR i diagramami, generuje wnioski i listę otwartych pytań — i wraca do `IDLE`.

Rano przy kawie czytam digest (≤300 słów), w razie potrzeby pełen raport (~10 minut), decyduję co dalej. **Czas dyrektora od konieczności bycia operatorem zostaje odzyskany.**

Docelowo: ten sam mechanizm dla POC-ów. „Sprawdź czy da się zrobić X w technologii Y" → rano klikalny prototyp + HANDOFF z opisem co działa, czego brak, jakie kompromisy zostały podjęte.

## Po co to publikuję

Pokazać **jak myślę o budowaniu rzeczy z AI**, kiedy ma się traktować model jak pracownika, a nie jak autouzupełniacz:

- **Kontrakt zamiast promptu.** TASK to plik markdown z frontmatterem (`track`, `priority`, `status`, `mode`). Worker rozumie tylko frontmatter, resztę interpretuje Claude. Zmiana modelu = zero zmian w workerze.
- **Konstytucja zamiast instrukcji do każdego promptu.** `CLAUDE.md` siedzi w katalogu projektu, Claude Code wciąga ją do kontekstu przy każdym nowym czacie. Decyzje architektoniczne, polityki bezpieczeństwa, konwencje nazewnictwa — zawsze obecne, nigdy nie do powtórzenia.
- **Bezpieczeństwo zaprojektowane, nie dolepione.** Sekrety nigdy nie trafiają do `os.environ`, do logów, do raportów. Bazy operacyjne tylko read-only z `LIMIT` i `statement_timeout`. Dane efemeryczne — sprzątanie w `finally`, żeby disk nie kumulował.
- **Asynchronia jako default.** Trigger może być cron, Telegram, terminal, cokolwiek — worker tego nie wie i nie musi.

---

## Co potrafi dzisiaj (MVP)

| Możliwość | Status | Gdzie w repo |
|---|---|---|
| Backlog TASK-ów z frontmatterem + auto-generowane tabele | ✅ | `01_backlog/`, `07_scripts/sync_backlog.py` |
| Worker pickujący zadania z cron-a (sloty 02/04/06) | ✅ | `07_scripts/worker.py` |
| Headless Claude Code wykonujący TASK z briefu | ✅ | `07_scripts/run_task.sh` |
| Bezpieczny read-only klient bazowy (SELECT-only, redact, timeout) | ✅ | `07_scripts/db_client.py` |
| In-memory secret store z `SecretStr` i logging filter | ✅ | `07_scripts/secret_store.py` |
| Telegram bot do triggera/statusu/logów z telefonu | ✅ | `04_implementations/POC-002-telegram-bot/` |
| Szablony raportów + przykładowy run end-to-end | ✅ | `_templates/`, `02_runs/example-track/...` |
| Pełny pipeline pomysł → POC z auto-debugiem | ⏳ roadmap | — |
| Notyfikacja end-of-task do Telegrama | ⏳ roadmap | — |
| UI webowy (Streamlit) jako alternatywa dla bota | 🧪 prywatny POC-001 | — |

### Przykładowy run end-to-end

Żeby zobaczyć jak wygląda cały cykl bez instalowania niczego, prześledź [TASK-001](01_backlog/tasks/TASK-001-example-pull-and-report.md) (brief) → [REPORT.md](02_runs/example-track/2026-01-01/TASK-001/REPORT.md) (8-minutowe TL;DR + Mermaid + wnioski + decyzje + ryzyka) → [deep_analysis.md](02_runs/example-track/2026-01-01/TASK-001/deep_analysis.md) (procedura, walidacja, ograniczenia) → [data_manifest.md](02_runs/example-track/2026-01-01/TASK-001/data_manifest.md) (SQL z placeholderami, SHA artefaktu — **bez surowych danych**) → [koncepcja w wiki](03_wiki/concepts/event-volume-baseline.md) (utrwalony baseline) → [digest](05_digest/example-track/2026-01-01/0214-TASK-001.md).

To jest wynik nominalnego ranego runu workera. Dane fikcyjne, ale struktura i kontrakty — produkcyjne.

---

## Architektura

```mermaid
flowchart TB
  subgraph Trigger["Trigger — skąd kop"]
    CRON["cron 02/04/06"]
    TG["Telegram bot<br/>(/run TASK-NNN z telefonu)"]
    CLI["bash run_task.sh<br/>(manual)"]
  end

  subgraph Engine ["Engine — ~/src/night-lab/"]
    WORKER["worker.py<br/>lock + scheduler"]
    RUNNER["run_task.sh<br/>claude -p (headless)"]
    BACKLOG[("01_backlog/<br/>TASK-NNN-*.md")]
    SCRIPTS["07_scripts/<br/>secret_store · db_client<br/>task_runner · sync_backlog"]
  end

  subgraph Runtime["Runtime — agent w pętli"]
    CLAUDE["Claude Code<br/>(read CLAUDE.md, plan, execute)"]
    WORKSPACE["/tmp/night-lab/TASK-NNN/<br/>ephemeral pull + log"]
    DB[("read-only DB<br/>SELECT · LIMIT · timeout")]
  end

  subgraph Output ["Output — ~/notes/ (markdown vault)"]
    RUNS["02_runs/track/data/TASK/<br/>REPORT · deep_analysis · visuals"]
    DIGEST["05_digest/track/data/<br/>HHMM-TASK.md"]
    WIKI["03_wiki/concepts/<br/>trwała wiedza"]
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

**Kluczowe decyzje projektowe:**

- **Trigger jest pluggable.** Worker nie wie czy uruchomił go cron, bot, czy człowiek. Dzięki temu Telegram bot z `POC-002` współistnieje z cron-em bez konfliktu — pidfile w `/tmp/night-lab/worker.pid` chroni przed nakładającymi się slotami.
- **Output jest osobno od silnika.** Kod w git, runtime output w `~/notes/` (np. Nextcloud/Syncthing). Commit do publicznego repo nigdy nie wciąga raportu z prawdziwymi danymi klienta. *W tym repo trzymam je razem tylko dla showcase'u.*
- **Workspace jest jednorazowy.** Pull do `/tmp/night-lab/<TASK>/pull/events.parquet`, analiza w polars, sprzątanie w `finally`. Brak persystentnego data warehouse → brak pokus do ad-hoc query → brak driftu „czy dane są świeże".

---

## Bezpieczeństwo sekretów

Centralny moduł `07_scripts/secret_store.py` z twardymi inwariantami:

| Inwariant | Mechanizm |
|---|---|
| Sekrety nie wchodzą do `os.environ` | `load()` trzyma je w prywatnym dict-cie procesu; subprocessy ich nie dziedziczą |
| Walidacja perms przy starcie | folder 700, plik 600, owner = bieżący user, **never root** → odmowa startu |
| `SecretStr` nie da się wydrukować | `repr()` i `str()` zwracają `***`, więc traceback nie pokaże hasła |
| Logi automatycznie redagowane | filter na root loggerze podmienia znane wartości na `***REDACTED***` |
| URL do bazy nie persystuje | `db_client._build_url` składa go dosłownie przed `create_engine()`, exception messages przechodzą przez `redact()` |
| Pre-commit blokuje wyciek | `.gitleaks.toml` z dodatkowymi regułami na własne wzorce zmiennych |

**Lekcja, która kosztowała token:** pierwsze uruchomienie Telegram bota zalogowało token przez `httpx` (`api.telegram.org/bot<TOKEN>/...` na poziomie INFO). Token revoke'owany w 30 sekund u BotFathera. Fix: `logging.getLogger("httpx").setLevel(WARNING)` przy starcie. Wniosek: redact filter na root loggerze nie łapie wszystkiego — Python nie stosuje filtrów przy propagacji. Trzeba albo instalować filter na każdym handlerze, albo wyciszać hałaśliwe loggery.

---

## Telegram bot — trigger w kieszeni

```
/list             → co worker weźmie w następnym slocie
/run TASK-NNN     → odpalenie ad-hoc (pidfile chroni przed dubletem)
/status           → co teraz biegnie, czy worker żyje
/log TASK-NNN     → tail loga z secret_store.redact() na wyjściu
/cancel TASK-NNN  → SIGTERM do grupy procesów
```

Whitelista `chat_id` z env. **Nieznane chat_id dostają silence** — bot nie zdradza nawet faktu istnienia. Long polling (bez webhooka — nie potrzebuję publicznego URL przy jednym użytkowniku). Działa z `systemd --user` w WSL.

---

## Struktura katalogów

```
night-lab/                       ← silnik (to repo)
  CLAUDE.md                      ← konstytucja, którą czyta Claude przy każdym czacie
  01_backlog/                    ← TASK-NNN-*.md + BACKLOG.md (auto-generated)
  04_implementations/            ← POC-NNN-*/ (Telegram bot tutaj)
  06_data/schemas/               ← DDL cache (bezpieczne, bez danych)
  07_scripts/                    ← worker · secret_store · db_client · ...
  _templates/                    ← TASK / REPORT / DEEP_ANALYSIS / POC_README
  config/datasources.example.yml ← deklaracja źródeł (nazwy env var, nie wartości)
  .gitleaks.toml                 ← pre-commit hook na sekrety

# normalnie osobno (np. Nextcloud/Syncthing), w tym repo zincludowane dla showcase'u:
  02_runs/<track>/<data>/<TASK>/   REPORT · deep_analysis · data_manifest · decisions · visuals
  03_wiki/concepts/                trwała wiedza, baseline-y
  03_wiki/glossary.md              słownik pojęć
  05_digest/<track>/<data>/        HHMM-TASK.md

# poza repo i poza vaultem:
  ~/.night-lab/secrets/.env        chmod 600 / folder 700; jedyne źródło sekretów
```

---

## Stack

**Python 3.12+** · `polars` (nie pandas, świadomy wybór) · `duckdb` (SQL nad lokalnym Parquet) · `sqlalchemy 2.x` · `psycopg` / `pymysql` · `pyarrow` · `python-frontmatter` · `python-telegram-bot 21.x` · `matplotlib`/`plotly` dla wykresów do `visuals/`.

**Orkiestracja:** `cron` + `pidfile lock` — najprostsza możliwa rzecz, która działa. Bez Airflow/Prefect/Dagster, dopóki nie zacznę odczuwać bólu.

**Środowisko:** WSL2 / Arch Linux na Windows 11. Skrypty POSIX-y, powinny chodzić wszędzie.

**Model:** Claude Code (headless `claude -p`) jako runtime agenta. Headless wybrany świadomie — chcę żeby agent wykonał TASK i wyszedł, a nie żeby siedział w sesji interaktywnej.

---

## Roadmap

Co chcę dodać (kolejność = priorytety):

1. **Notyfikacja end-of-task** w Telegramie — sentinel file `done.flag`, bot pollujący `WORKSPACE_ROOT`, push wiadomości z linkiem do digestu. (Najsensowniejsze MVP-ulepszenie.)
2. **POC-y na żądanie** — TASK z `kind: poc` daje agentowi większy mandat: nie tylko analiza, ale `git checkout -b poc/...`, kod, testy, działający `run.sh`, HANDOFF.md z kompromisami.
3. **Self-debug loop** — agent który po failu w testach/uruchomieniu sam wraca do kodu, diagnozuje, poprawia. Limit prób + escalation do człowieka.
4. **Track-aware kontekst** — przy starcie TASK-a agent dostaje automatycznie wszystkie poprzednie REPORT-y z tego samego tracka. Continuity badawcza bez ręcznego linkowania.
5. **`/digest` w bocie** — zamiast logu po prostu zwrócić preview ostatniego digestu z `05_digest/`.

---

## Setup (jeśli chcesz spróbować u siebie)

1. `~/.night-lab/secrets/.env` (chmod 600) z `DB_*_PASS=`, `TG_BOT_TOKEN=`, `TG_ALLOWED_CHAT_IDS=`.
2. `cp config/datasources.example.yml config/datasources.yml`, opisz swoje źródła (nazwy env var, **nie** wartości).
3. Własne TASK-i do `01_backlog/tasks/` (frontmatter wg `_templates/TASK.md`).
4. `crontab -e`: `0 2,4,6 * * * /usr/bin/bash ~/src/night-lab/07_scripts/worker.sh`.
5. (Opcjonalnie) `cd 04_implementations/POC-002-telegram-bot && bash run.sh`, w Telegramie `/start`, wpisz zwrócone `chat_id` do whitelisty.

---

*Repo prywatne autora, publikowane jako artefakt portfolio. Bez licencji do reuse — można czytać i uczyć się, ale nie kopiować do swoich produktów.*
