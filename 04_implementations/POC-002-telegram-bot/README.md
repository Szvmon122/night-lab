# POC-002 — Telegram bot

Telegram → triggerowanie TASK-ów night-lab z telefonu.

Reuse-uje `runner.py` i `backlog.py` z POC-001-ui (te same pidfile'e, ta sama logika startu). Sekrety przez `secret_store.py` z `07_scripts/`.

## Komendy

- `/start` — powitanie, pokazuje Twój chat_id (przydatne przy setupie whitelisty).
- `/help` — lista komend.
- `/list [now|next|someday|all]` — TASK-i z backloga (default: wszystkie ze `status: backlog`).
- `/run <TASK-NNN>` — uruchamia TASK (odmawia jeśli pidfile wskazuje żywy proces).
- `/status` — aktywne TASK-i + status worker.pid (cron).
- `/log <TASK-NNN> [n=30]` — ostatnie n linii logu (max 200). `secret_store.redact()` zastosowany.
- `/cancel <TASK-NNN>` — SIGTERM grupie procesów.

## Setup (jednorazowo)

### 1. Utwórz bota w Telegramie

1. Napisz do [@BotFather](https://t.me/BotFather): `/newbot`.
2. Podaj nazwę i username (musi kończyć się na `bot`, np. `nightlab_xxx_bot`).
3. BotFather odda Ci **token** typu `123456789:AAH...`.

### 2. Dodaj token do sekretów

W `~/.night-lab/secrets/.env`:

```env
TG_BOT_TOKEN=123456789:AAH...
TG_ALLOWED_CHAT_IDS=
```

Plik musi mieć uprawnienia `chmod 600`, folder `chmod 700` (egzekwowane przez `secret_store`).

### 3. Odpal bota (tryb setup) i poznaj swój chat_id

```bash
bash ~/src/night-lab/04_implementations/POC-002-telegram-bot/run.sh
```

W Telegramie znajdź swojego bota, napisz `/start`. Bot odpowie:

> night-lab bot online — *tryb setup* (whitelist pusty).
> Twój chat_id: `123456789`.

### 4. Wpisz chat_id do whitelisty i restart

W `.env`:

```env
TG_ALLOWED_CHAT_IDS=123456789
```

Wiele osób = po przecinku: `TG_ALLOWED_CHAT_IDS=123,456,789`.

Ctrl+C, ponownie `bash run.sh`. Od teraz tylko whitelisted chat_id widzą odpowiedzi (reszta — silent).

## Uruchamianie na stałe

Najprościej — okno terminala w WSL z `bash run.sh`. Zamykasz okno → bot pada.

### Opcja: systemd user service (autostart przy logowaniu do WSL)

`~/.config/systemd/user/night-lab-bot.service`:

```ini
[Unit]
Description=night-lab Telegram bot
After=network.target

[Service]
Type=simple
ExecStart=/bin/bash %h/src/night-lab/04_implementations/POC-002-telegram-bot/run.sh
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now night-lab-bot
journalctl --user -u night-lab-bot -f
```

WSL musi być uruchomiony (np. `wsl.exe -d archlinux` z autostartu Windows lub przez działający terminal).

## Bezpieczeństwo

- Bot **nie loguje** wartości tokenu (`secret_store` ma filtr logowania).
- `/log` przepuszcza tail logu przez `secret_store.redact()` — znane sekrety są zamaskowane na `***` zanim trafią do Telegrama.
- Whitelist chat_id jest twarda: nieznane chat_id dostają silence (poza `/start`).
- Bot wykonuje **dokładnie** `bash run_task.sh <TASK-ID>` — żadnego eval/shell injection (`subprocess.Popen` z argv listą).
- `TASK-ID` z `/run` jest tylko upper-case'owany; sam `run_task.sh` waliduje istnienie pliku TASK-a.

## Co działa, czego brak

Działa: lista, run, status, log, cancel z pidfile-aware liveness; whitelist; redact w logach.
Brak: notyfikacja przy zakończeniu TASK-a (musisz sam pollować `/status`), filtrowanie po tracku, /digest <task> (link do raportu), webhook (na razie tylko polling).

Szczegóły w `HANDOFF.md`.
