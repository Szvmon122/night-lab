"""
bot.py — Telegram bot do triggerowania TASK-ów night-lab z telefonu.

Sekrety (w ~/.night-lab/secrets/.env):
- TG_BOT_TOKEN        — token od BotFather
- TG_ALLOWED_CHAT_IDS — chat_id po przecinku; pusty = tryb setup (tylko /start odpowiada)
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB_ROOT / "04_implementations" / "POC-001-ui"))
sys.path.insert(0, str(LAB_ROOT / "07_scripts"))

import frontmatter  # noqa: E402
from lib import backlog, runner  # noqa: E402
from lib.paths import WORKSPACE_ROOT  # noqa: E402
import secret_store  # noqa: E402

from telegram import Update  # noqa: E402
from telegram.constants import ParseMode  # noqa: E402
from telegram.ext import (  # noqa: E402
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# httpx/httpcore na INFO logują pełne URL-e Telegram API z tokenem w ścieżce.
# Wyciszamy do WARNING — i tak nie niosą wartości diagnostycznej w bocie.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger("night-lab-bot")


def _parse_chat_ids(raw: str | None) -> set[int]:
    if not raw:
        return set()
    out: set[int] = set()
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.add(int(part))
        except ValueError:
            log.warning("Pomijam nieparsowalny chat_id: %r", part)
    return out


def _authorized(chat_id: int, allowed: set[int]) -> bool:
    return chat_id in allowed


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    allowed: set[int] = ctx.bot_data["allowed"]
    if not allowed:
        msg = (
            f"night-lab bot online — tryb setup (whitelist pusty).\n"
            f"Twój chat_id: {chat_id}\n\n"
            f"Dodaj TG_ALLOWED_CHAT_IDS={chat_id} do "
            f"~/.night-lab/secrets/.env i zrestartuj bota."
        )
    elif chat_id in allowed:
        msg = f"night-lab bot online. Twój chat_id: {chat_id}. /help dla komend."
    else:
        msg = f"Brak dostępu. Twój chat_id: {chat_id}."
    await update.message.reply_text(msg)


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    await update.message.reply_text(
        "Komendy:\n"
        "/list [now|next|someday|all] — TASK-i z backloga\n"
        "/run <TASK-NNN> — uruchom TASK\n"
        "/status — aktywne procesy + worker cron\n"
        "/log <TASK-NNN> [n=30] — ostatnie n linii logu\n"
        "/cancel <TASK-NNN> — wyślij SIGTERM\n"
    )


async def cmd_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    args = ctx.args or []
    flt = args[0].lower() if args else "backlog"
    tasks = backlog.list_tasks()
    if flt == "all":
        items = tasks
    elif flt in ("now", "next", "someday"):
        items = [t for t in tasks if t["priority"] == flt and t["status"] == "backlog"]
    else:
        items = [t for t in tasks if t["status"] == "backlog"]

    if not items:
        await update.message.reply_text("Brak TASK-ów spełniających kryteria.")
        return

    order = {"now": 0, "next": 1, "someday": 2}
    items.sort(key=lambda t: (order.get(t["priority"], 9), t["id"]))

    lines = ["Backlog:"]
    for t in items[:30]:
        try:
            track = frontmatter.load(t["file"]).get("track", "") or "-"
        except Exception:
            track = "-"
        lines.append(
            f"- {t['id']} [{t['priority']}/{t['status']}] {track} - {t['title']}"
        )
    if len(items) > 30:
        lines.append(f"...i {len(items) - 30} więcej.")
    await update.message.reply_text("\n".join(lines))


async def cmd_run(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    if not ctx.args:
        await update.message.reply_text("Użycie: /run TASK-NNN")
        return
    task_id = ctx.args[0].upper()
    try:
        pid = runner.start(task_id)
    except runner.AlreadyRunning as e:
        await update.message.reply_text(f"[warn] {e}")
        return
    except Exception as e:
        await update.message.reply_text(
            f"[error] Bład startu: {secret_store.redact(str(e))}"
        )
        return
    await update.message.reply_text(
        f"[run] {task_id} wystartował (pid={pid}). /log {task_id} aby śledzić."
    )


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    active: list[str] = []
    if WORKSPACE_ROOT.exists():
        for pf in WORKSPACE_ROOT.glob("TASK-*/run.pid"):
            tid = pf.parent.name
            pid = runner.active_pid(tid)
            if pid:
                active.append(f"- {tid} pid={pid}")

    worker_pid_file = WORKSPACE_ROOT / "worker.pid"
    worker_line = "-"
    if worker_pid_file.exists():
        try:
            wpid = int(worker_pid_file.read_text().strip())
            worker_line = (
                f"pid={wpid} ({'żywy' if runner.is_running(wpid) else 'martwy'})"
            )
        except (ValueError, OSError):
            pass

    text = (
        "Status:\n"
        f"Worker (cron): {worker_line}\n"
        "Aktywne TASK-i:\n"
        + ("\n".join(active) if active else "  (brak)")
    )
    await update.message.reply_text(text)


async def cmd_log(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    if not ctx.args:
        await update.message.reply_text("Użycie: /log TASK-NNN [n=30]")
        return
    task_id = ctx.args[0].upper()
    n = 30
    if len(ctx.args) >= 2:
        try:
            n = max(1, min(200, int(ctx.args[1])))
        except ValueError:
            pass
    path = runner.log_file(task_id)
    if not path.exists():
        await update.message.reply_text(
            f"Brak logu dla {task_id} (workspace mógł zostać sprzątnięty)."
        )
        return
    body = "\n".join(runner.tail(path).splitlines()[-n:]) or "(pusty log)"
    body = secret_store.redact(body)
    if len(body) > 3800:
        body = body[-3800:]
    await update.message.reply_text(f"```\n{body}\n```", parse_mode=ParseMode.MARKDOWN)


async def cmd_cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    if not ctx.args:
        await update.message.reply_text("Użycie: /cancel TASK-NNN")
        return
    task_id = ctx.args[0].upper()
    pid = runner.active_pid(task_id)
    if not pid:
        await update.message.reply_text(f"{task_id} nie biegnie.")
        return
    runner.stop(pid)
    await update.message.reply_text(f"[stop] SIGTERM wysłany do grupy pid={pid}.")


async def fallback(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not _authorized(update.effective_chat.id, ctx.bot_data["allowed"]):
        return
    await update.message.reply_text("Nie rozpoznaję. /help dla listy komend.")


def main() -> None:
    secret_store.load()
    token = secret_store.require("TG_BOT_TOKEN")
    allowed = _parse_chat_ids(secret_store.get("TG_ALLOWED_CHAT_IDS"))
    log.info("Whitelist chat_id: %d wpisów", len(allowed))

    app: Application = ApplicationBuilder().token(token).build()
    app.bot_data["allowed"] = allowed

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("run", cmd_run))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("log", cmd_log))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(MessageHandler(filters.COMMAND, fallback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback))

    # Python 3.14 nie tworzy już domyślnego event loopa; PTB 21.x na to liczy.
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())

    log.info("Bot start (long polling).")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
