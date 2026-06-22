"""
db_client.py — bezpieczne połączenia z bazami operacyjnymi.

Zasady (egzekwowane w kodzie):
- sekrety wczytywane WYŁĄCZNIE przez moduł secrets (nie idą do os.environ)
- read-only: dozwolone tylko zapytania SELECT
- twardy statement_timeout
- wymuszony LIMIT jeśli brak w query
- URL z hasłem nie trafia do logów ani exception messages
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, urlparse, urlunparse

import yaml
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

import secret_store as _secrets

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "datasources.yml"

log = logging.getLogger("night-lab.db")


def _load_sources() -> dict[str, dict[str, Any]]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return {s["id"]: s for s in (cfg.get("sources") or [])}


_DRIVER_PREFIX = {
    "postgres": ("postgresql://", "postgresql+psycopg://"),
    "mysql": ("mysql://", "mysql+pymysql://"),
}


def _normalize_driver(url: str, kind: str) -> str:
    """Zamień gołe schemes (postgresql://, mysql://) na warianty z driverem SQLAlchemy."""
    if kind in _DRIVER_PREFIX:
        bare, with_driver = _DRIVER_PREFIX[kind]
        if url.startswith(bare) and not url.startswith(with_driver):
            return with_driver + url[len(bare):]
    return url


def _inject_credentials(url: str, user: str, password: str) -> str:
    """Wstrzyknij user:password do URL (jeśli już są — nadpisuje)."""
    parsed = urlparse(url)
    host = parsed.hostname or ""
    port_part = f":{parsed.port}" if parsed.port else ""
    auth = f"{quote_plus(user)}:{quote_plus(password)}"
    netloc = f"{auth}@{host}{port_part}"
    return urlunparse(parsed._replace(netloc=netloc))


def _build_url(source: dict[str, Any]) -> str:
    """Zbuduj URL połączenia. NIE LOGUJEMY tego stringa.

    Dwa tryby:
      - tryb URL: connection.url_env (sam adres) + user_env + password_env  (DBeaver-style)
      - tryb komponenty: host_env / port / database_env / user_env / password_env
    """
    conn = source["connection"]
    kind = source["kind"]

    # tryb URL
    if "url_env" in conn:
        url = _secrets.require(conn["url_env"]).strip()
        # zdejmij prefix jdbc: jeśli ktoś wkleił go z DBeavera
        if url.startswith("jdbc:"):
            url = url[len("jdbc:"):]
        url = _normalize_driver(url, kind)
        # wstrzyknij login/hasło z osobnych env vars (jeśli zdefiniowane)
        if "user_env" in conn and "password_env" in conn:
            user = _secrets.require(conn["user_env"])
            pwd = _secrets.require(conn["password_env"])
            url = _inject_credentials(url, user, pwd)
        return url

    # tryb komponenty
    user = quote_plus(_secrets.require(conn["user_env"]))
    pwd = quote_plus(_secrets.require(conn["password_env"]))
    host = _secrets.require(conn["host_env"])
    db = _secrets.require(conn["database_env"])
    port = conn.get("port")
    port_str = f":{port}" if port else ""
    if kind == "postgres":
        return f"postgresql+psycopg://{user}:{pwd}@{host}{port_str}/{db}"
    if kind == "mysql":
        return f"mysql+pymysql://{user}:{pwd}@{host}{port_str}/{db}"
    if kind == "sqlite":
        return f"sqlite:///{db}"
    raise ValueError(f"Nieobsługiwany kind: {kind}")


def get_engine(source_id: str) -> tuple[Engine, dict[str, Any]]:
    """Zwraca silnik SQLAlchemy + policy źródła."""
    _secrets.load()  # waliduje perms, ładuje .env do prywatnego store'a
    sources = _load_sources()
    if source_id not in sources:
        raise KeyError(
            f"Źródło '{source_id}' nieznane. Zdefiniuj w config/datasources.yml."
        )
    source = sources[source_id]
    policy = source.get("policy", {})
    timeout_sec = policy.get("statement_timeout_sec", 60)

    connect_args: dict[str, Any] = {}
    if source["kind"] == "postgres":
        connect_args["options"] = f"-c statement_timeout={timeout_sec * 1000}"

    try:
        url = _build_url(source)
        engine = create_engine(
            url,
            connect_args=connect_args,
            pool_pre_ping=True,
            hide_parameters=True,  # SQLAlchemy nie loguje wartości parametrów
        )
    except Exception as e:
        # przefiltruj komunikat na wypadek gdyby url/hasło wyciekło do tekstu wyjątku
        raise RuntimeError(_secrets.redact(str(e))) from None
    return engine, policy


_SELECT_RE = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_FORBIDDEN_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|TRUNCATE|ALTER|CREATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)
_LIMIT_RE = re.compile(r"\bLIMIT\s+\d+\b", re.IGNORECASE)


def safe_select(
    source_id: str,
    sql: str,
    max_rows: int | None = None,
):
    """
    Wykonaj SELECT z zabezpieczeniami. Zwraca iterator wierszy (mappingów).

    - tylko SELECT (twarda walidacja)
    - jeśli brak LIMIT w SQL, doklejany jest LIMIT z policy lub `max_rows`
    """
    engine, policy = get_engine(source_id)
    sql_stripped = sql.strip().rstrip(";")

    if not _SELECT_RE.match(sql_stripped):
        raise PermissionError("Dozwolone tylko zapytania SELECT.")
    if _FORBIDDEN_RE.search(sql_stripped):
        raise PermissionError("Wykryto operację modyfikującą — odrzucone.")

    if not _LIMIT_RE.search(sql_stripped):
        limit = max_rows or policy.get("default_max_rows", 10000)
        sql_stripped = f"{sql_stripped} LIMIT {int(limit)}"

    log.info("Executing read-only query on %s", source_id)
    try:
        with engine.connect() as conn:
            result = conn.execution_options(stream_results=True).execute(
                text(sql_stripped)
            )
            for row in result.mappings():
                yield dict(row)
    except Exception as e:
        raise RuntimeError(_secrets.redact(str(e))) from None
