from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from packages.infra.logging.setup import get_log_dir


def get_today_log_path() -> Path:
    return get_log_dir() / f"spb_{datetime.now():%Y%m%d}.log"


def read_log_tail(
    lines: int = 100,
    *,
    skill_id: str | None = None,
    job_id: str | None = None,
    log_path: Path | None = None,
) -> list[str]:
    """Lê as últimas linhas do log diário, com filtro opcional."""
    path = log_path or get_today_log_path()
    if not path.exists():
        return []
    try:
        raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    tail = raw[-lines:] if len(raw) > lines else raw
    if skill_id:
        tail = [ln for ln in tail if skill_id in ln]
    if job_id:
        tail = [ln for ln in tail if job_id in ln]
    return tail


def format_log_tail(
    lines: int = 80,
    *,
    skill_id: str | None = None,
    job_id: str | None = None,
) -> str:
    entries = read_log_tail(lines, skill_id=skill_id, job_id=job_id)
    if not entries:
        return "(nenhuma entrada de log encontrada)"
    return "\n".join(entries)


def extract_job_ids_from_log(log_path: Path | None = None) -> list[str]:
    path = log_path or get_today_log_path()
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    return list(dict.fromkeys(re.findall(r"Job (?:iniciado|conclu[ií]do|falhou): ([a-f0-9-]{36})", text)))
