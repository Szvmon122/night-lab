# HANDOFF — POC-002 Telegram bot

**Status:** szkielet gotowy, niepuszczony jeszcze na żywym tokenie.

## Stan

- `bot.py` — handler `/start /help /list /run /status /log /cancel`, polling, whitelist chat_id z `TG_ALLOWED_CHAT_IDS`.
- Reuse `runner.py` + `backlog.py` z POC-001-ui przez `sys.path` (LAB_ROOT/04_implementations/POC-001-ui).
- Token i whitelist czytane z `~/.night-lab/secrets/.env` przez `secret_store`.
- Brak persystentnego procesu — w README pokazany szablon systemd user service.

> Uwaga: w tej publicznej wersji repo nie ma POC-001-ui (oddzielny prototyp UI). Aby `bot.py` zadziałał end-to-end musisz dostarczyć moduły `lib.backlog`, `lib.runner` i `lib.paths` (alternatywnie zaimplementować je w oparciu o `07_scripts/worker.py` + pidfile w `WORKSPACE_ROOT`).

## Co użytkownik musi zrobić (one-time)

1. BotFather → token.
2. Dorzucić `TG_BOT_TOKEN=...` i pusty `TG_ALLOWED_CHAT_IDS=` do `.env`.
3. `bash run.sh`, w Telegramie `/start` → bot odda `chat_id`.
4. Wpisać `chat_id` do `TG_ALLOWED_CHAT_IDS`, restart.

## Smoke-test (do zrobienia)

- [ ] `/start` w trybie setup → bot zwraca chat_id.
- [ ] Whitelist set, restart → `/start` z innego chat_id = silence.
- [ ] `/list` zwraca TASK-i z backloga (sortowanie now → next → someday).
- [ ] `/run TASK-NNN` — pid pojawia się w `/tmp/night-lab/TASK-NNN/run.pid`, `bash run_task.sh TASK-NNN` startuje.
- [ ] Drugi `/run` na biegnący TASK → odmowa (`AlreadyRunning`).
- [ ] `/log TASK-NNN` zwraca tail; jeśli `.env` zawiera np. `DB_EXAMPLE_PASS=abc`, ciąg `abc` nie pojawia się w odpowiedzi.
- [ ] `/cancel TASK-NNN` zabija grupę procesów.

## Incydenty

- **Pierwsze uruchomienie:** token Telegrama wyciekł do logu przez httpx (loguje URL `api.telegram.org/bot<TOKEN>/...` na poziomie INFO). Token zrevoke'owany u BotFathera. Fix: `logging.getLogger("httpx").setLevel(WARNING)` na starcie bota. `secret_store._install_log_redaction` siedzi na root loggerze — Python nie stosuje filtrów loggerów przy propagacji, więc redact filter ich nie łapał. Długoterminowo: przenieść filter z loggera na wszystkie handlery (poza scope POC).

## TODO / otwarte

1. **Notyfikacja end-of-task** — bot mógłby wysłać "TASK-NNN done" po zakończeniu. Wymaga albo: (a) demona pollującego pidfile'e i porównującego z poprzednim stanem, (b) hooka w `run_task.sh` który po zakończeniu woła Telegram API (potrzebny token w PROMPT-cie — leakage risk), (c) sentinel file (`done.flag`) i bot scanuje. Opcja (c) najbezpieczniejsza.
2. **`/digest TASK-NNN`** — zwraca link/preview ostatniego digestu z `05_digest/<track>/<data>/<HHMM>-<TASK>.md`. Trzeba znaleźć właściwy plik po `TASK` (rglob).
3. **`/list` filtr po tracku** — `/list track=example-track`.
4. **`/sync`** — wywołanie `python 07_scripts/sync_backlog.py` (symetryczny przycisk z UI POC-em).
5. **Whitelist z pliku zamiast env** — gdyby było wielu użytkowników z różnymi rolami (read vs run).
6. **Webhook zamiast polling** — wymaga publicznego URL (cloudflared tunnel + HTTPS). Nie potrzebne przy 1 użytkowniku.
7. **Brak limitu częstości** — bot nie ma rate-limitu na `/run`. Pidfile chroni przed równoległym startem tego samego TASK-a, ale różne TASK-i można strzelać masowo. Małe ryzyko (whitelist = 1 osoba).

## Zależności architektoniczne

- `lib.runner.start()` z POC-001-ui — jeśli zmienia się kontrakt (np. dodanie wymaganego argumentu), bot pada przy `/run`.
- `lib.backlog.list_tasks()` — to samo dla `/list`.
- `WORKSPACE_ROOT = /tmp/night-lab` (z `lib.paths`) — jeśli kiedyś zmieni się ścieżka, oba POC-i przejdą razem.
- `secret_store.SECRETS_DIR = ~/.night-lab/secrets/` — wspólna polityka sekretów z resztą projektu.
