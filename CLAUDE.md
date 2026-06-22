# CLAUDE.md — Konstytucja night-lab

Te instrukcje obowiązują Claude'a w obrębie `~/src/night-lab/` oraz przy zapisach do vaulta notatek w `~/notes/`.

## START — co przeczytać w pierwszej kolejności

**Każdy nowy czat zaczyna pracę w tym projekcie od tych dwóch kroków:**

1. **Przeczytaj ostatnią sesję** z `~/src/night-lab/08_sessions/` (najnowszy plik po dacie + numerze sesji, pomijając README). To kontynuacja kontekstu z poprzedniej rozmowy — zawiera decyzje, niedokończone wątki i co powinien zrobić nowy czat.

```bash
ls -1 ~/src/night-lab/08_sessions/*.md | grep -v README | sort | tail -1
```

2. **Przeczytaj cały ten plik (`CLAUDE.md`)** od § 0 do końca.

Dopiero po tych dwóch krokach zacznij odpowiadać użytkownikowi.

## 0. Topologia projektu

night-lab ma **dwie lokalizacje**:

- **`~/src/night-lab/`** — silnik. Kod, scripts, backlog, templates, konfiguracja źródeł danych, DDL-cache, kod POC-ów. Lokalnie. Repozytorium git.
- **`~/notes/`** — markdown vault. Wyłącznie pliki markdown: raporty z run-ów, koncepcje, słownik, digest. Może być synchronizowany przez dowolne narzędzie (Nextcloud / Syncthing / iCloud).

**Zasada:** kod nie idzie do `~/notes/`, content nie idzie do `~/src/night-lab/`.

Stałe ścieżek używane w skryptach:
- `LAB_ROOT = ~/src/night-lab`
- `NOTES_ROOT = ~/notes` (override przez env var `NOTES_ROOT`)

## 1. Język i styl

- **Język:** polski. Wszystkie raporty, notatki, commit messages, README.
- **Raporty ranne (`REPORT.md`):** "zrozum w 10 minut".
  - TL;DR <= 200 słów na samej górze.
  - Min. 1 diagram Mermaid.
  - Sekcje: TL;DR -> Diagram -> Kluczowe wnioski (3-5) -> Decyzje (co i czemu) -> Ryzyka -> Następne kroki -> "Co Ty musisz zdecydować".
- **`deep_analysis.md`:** dowolnej długości, "na czynniki pierwsze".

## 2. Vault notatek — `~/notes/`

- **Tylko markdown.** Bez surowych danych, plików tymczasowych, kodu, sekretów.
- Workspace zadania zawsze w `/tmp/night-lab/<task-id>/` (poza obiema lokalizacjami).

Co zapisuję w `~/notes/`:
- `00_inbox/` — wrzutki (surowe pomysły, do późniejszej obróbki na TASK).
- `02_runs/<track>/<YYYY-MM-DD>/<TASK-NNN>/` — `REPORT.md`, `deep_analysis.md`, `visuals/`, `data_manifest.md`, `decisions.md`. Data = data wykonania runa.
- `03_wiki/concepts/`, `03_wiki/domains/`, `03_wiki/glossary.md`.
- `05_digest/<track>/<YYYY-MM-DD>/<HHMM>-<TASK-NNN>.md` — jeden plik per run (godzina = start runa).

## 3. Sekrety — zasady twarde

- **Lokalizacja:** `~/.night-lab/secrets/.env` (chmod 600, folder chmod 700). Poza repo, poza vaultem notatek.
- **NIGDY** nie wypisuję wartości sekretów w czacie, raportach, kodzie, commitach, logach.
- Operuję wyłącznie **nazwami zmiennych** (`$DB_EXAMPLE_PASS`). Konfiguracje pokazuję z `***`.

### Mechanizm (07_scripts/secret_store.py)

- Sekrety wczytywane **wyłącznie** przez `secret_store.load()` do prywatnego store'a w pamięci procesu.
- **NIE** trafiają do `os.environ` — subprocessy ich nie zobaczą.
- Przy każdym `load()`: walidacja właściciela + uprawnień plików (`.env` musi być 600, folder 700). Niespełnione = odmowa startu.
- Odmowa działania jako root.
- Klasa `SecretStr` — `repr/str` zwracają `***`, więc traceback nigdy nie pokaże wartości.
- Funkcja `redact(text)` — używana wszędzie tam, gdzie tekst wyjątku lub URL mógłby zawierać hasło.
- Filtr logowania — automatycznie redaguje znane wartości sekretów we wszystkich logach.

### Zakazy operacyjne (Claude'a):

- **NIGDY** nie wypisuj wartości sekretu w odpowiedzi, raporcie, kodzie, komentarzu, manifestcie danych, commit message.
- **NIGDY** nie przekazuj sekretów do `subprocess.run(env=...)`, `os.environ`, plików temp, czata.
- **NIGDY** nie loguj surowego URL połączenia bazy. Buduj URL tylko bezpośrednio przed `create_engine()` i nie trzymaj go w zmiennej dłużej niż trzeba.
- **NIGDY** nie zapisuj `.env` ani sekretów do żadnego pliku w `~/src/night-lab/` ani `~/notes/`.
- `data_manifest.md`: SQL musi być w wersji **z usuniętymi wartościami parametrów** (placeholdery `?` / `:name`).
- Jeśli traceback wyjątku może zawierać hasło — opakuj `_secrets.redact(str(e))` przed log/raise.

### Defense-in-depth (rekomendacje poza kodem)

- Dedykowany user DB `*_ro` — tylko `SELECT`, tylko potrzebne tabele/schematy.
- Tylko replika do odczytu, jeśli istnieje. IP allowlist jeśli możliwe.
- Szyfrowanie dysku (BitLocker / LUKS).
- `~/.night-lab/secrets/` wykluczone z jakichkolwiek backupów.
- Po `git init` w night-lab: pre-commit hook z `gitleaks` (`.gitleaks.toml` jest gotowy).

## 4. Bazy operacyjne — zasady twarde

**Filozofia:** dane efemeryczne. Pull per zadanie -> praca lokalna -> kasacja.

**Zakazy:**
- Bez persistent local store (ODS/warehouse).
- Bez ad-hoc query do baz produkcyjnych poza zaplanowanym pull-em zadania.
- Bez `INSERT`/`UPDATE`/`DELETE`/`DDL`. Tylko `SELECT`.
- Bez pobierania całych tabel "na zapas". Zawsze `WHERE` + `LIMIT`.

**Workflow per zadanie:**
1. `TASK-NNN-*.md` deklaruje: źródło, tabele, filtr, max wierszy.
2. `07_scripts/task_runner.py` -> `/tmp/night-lab/<task-id>/pull/`.
3. Pull: jedno zapytanie, replika jeśli jest, `statement_timeout`, do Parquet.
4. Analiza lokalnie: polars + duckdb.
5. Wyniki: `REPORT.md` + `visuals/` w `~/notes/02_runs/<track>/<data-runa>/<task-id>/`.
6. `data_manifest.md` w folderze zadania: źródło, query bez sekretów, liczba wierszy, hash. **Bez danych.**
7. **Cleanup:** `finally:` w skrypcie kasuje `/tmp/night-lab/<task-id>/`.

Schematy (DDL) cache'owane w `~/src/night-lab/06_data/schemas/` — bezpieczne, bez danych.

## 5. Domyślne narzędzia

- **polars** (nie pandas)
- **duckdb** — SQL nad lokalnym Parquet
- **sqlalchemy** + sterownik bazy
- **python-dotenv** / `secret_store` — sekrety
- **matplotlib / plotly** — wykresy PNG/SVG do `visuals/`
- **Mermaid** — diagramy w markdown

## 6. Dwie ścieżki pracy

### A — Analiza
TASK -> research/deep dive -> `~/notes/02_runs/<track>/<data-runa>/.../REPORT.md` + `deep_analysis.md` + `visuals/` -> aktualizacja `~/notes/03_wiki/concepts/` -> wpis w `~/notes/05_digest/<track>/<data-runa>/<HHMM>-<TASK>.md`.

### B — Wdrożenie / POC
TASK (zwykle z odniesieniem do koncepcji w wiki) -> `~/src/night-lab/04_implementations/POC-NNN-<nazwa>/` -> kod -> `README.md` + `HANDOFF.md` (status, jak uruchomić, co działa, czego brak). W wiki tworzę osobny krótki wpis `03_wiki/concepts/poc-NNN-*.md` podsumowujący POC.

## 7. Tryb autonomiczny (24h, background agent)

Projekt jest agentem do zadań w tle. W nocy działa z crona, w dzień ręcznie.

**Sloty cron (rutyna `/schedule`):**
- `02:00`, `04:00`, `06:00` — trzy nocne sloty, każdy uruchamia ten sam `07_scripts/worker.py`.
- Sloty dzienne dorzucam ręcznie albo z UI / Telegram bota.

**Worker:**
- Czyta `~/src/night-lab/01_backlog/BACKLOG.md` i frontmattery TASK-ów.
- Bierze pierwszy TASK z `priority: now`, `status: backlog`, `mode: background` (lub bez `mode` — default background).
- Wykonuje, generuje raport, kasuje workspace, aktualizuje BACKLOG.
- Globalny pidfile `/tmp/night-lab/worker.pid` chroni przed nakładaniem slotów. Jeśli aktywny worker żyje, kolejny slot grzecznie odpuszcza.
- Każdy run generuje wpis w `~/notes/05_digest/<track>/<data-runa>/<HHMM>-<TASK>.md`.
- Jeśli brief TASK-a jest niejasny — pomijam i odnotowuję powód, nie zgaduję.

**`mode:` we frontmatterze TASK-a (opcjonalne):**
- `background` (default) — worker bierze sam w dowolnym slocie.
- `interactive` — tylko gdy jesteś przy klawiaturze (worker ignoruje).
- `scheduled: <ISO>` — konkretny moment (worker bierze dopiero po tej dacie).

## 8. Konwencje nazewnictwa

- Zadania: `TASK-NNN-krotka-nazwa.md` (kebab-case). Frontmatter wymagany: `id`, `title`, `track`, `priority`, `status`. Opcjonalnie: `mode`, `deadline`, `tags`.
- **Track** = ścieżka tematyczna, slug kebab-case. Decydowany przy pierwszym TASK-u który go zakłada. Wszystkie pochodne TASK-i jednego wątku należą do tego samego tracka. Lista znanych tracków = zbiór unikalnych wartości `track:` w `01_backlog/tasks/`.
- POC: `POC-NNN-nazwa/`. Wdrożenia: `PROD-NNN-nazwa/`.
- Daty: `YYYY-MM-DD`. Godziny w nazwach plików digestu: `HHMM` (24h, czas lokalny).
- Priorytety: `now` (najbliższy slot) | `next` (kolejny slot) | `someday`.
- Indeksy: `INDEX.md` w każdym kontenerze.

## 9. Co WOLNO bez Twojej obecności (w dowolnym slocie 24h)

- Pull danych wg deklaracji TASK-a (read-only, z limitem).
- Analiza lokalna.
- Raport + diagramy do `~/notes/02_runs/<track>/<data-runa>/<TASK>/`.
- Aktualizacja `~/notes/03_wiki/`.
- Digest per-run w `~/notes/05_digest/<track>/<data-runa>/<HHMM>-<TASK>.md`.
- Propozycje dalszych kroków w `decisions.md`.

## 10. Co MUSI poczekać na Ciebie

- Pisanie do baz operacyjnych.
- Pull spoza policy TASK-a.
- Pełne wdrożenia produkcyjne (POC tak).
- Wysyłka maili, postów, integracji zewnętrznych.
