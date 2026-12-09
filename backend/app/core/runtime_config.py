"""Runtime model settings that an admin can change without editing secrets.

API keys stay in the environment. Only non-secret fields are persisted to
``RUNTIME_CONFIG_PATH`` (default ``data/runtime_config.json``).
"""

import json
import logging
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)

# Fields an admin may change. Secrets are intentionally absent.
_FIELDS = (
    "OPENAI_COMPATIBLE_BASE_URL",
    "AI_MODEL",
    "AI_TEMPERATURE",
    "AI_AVAILABLE_MODELS",
    "EMBEDDING_MODEL",
    "EMBEDDING_DIM",
    "WEB_SEARCH_ENABLED",
)


class ModelConfigUpdate(BaseModel):
    """Partial update for the admin model form."""

    base_url: str | None = None
    ai_model: str | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)
    available_models: list[str] | None = None
    embedding_model: str | None = None
    embedding_dim: int | None = Field(default=None, ge=0)
    web_search_enabled: bool | None = None


def _path() -> Path:
    override = getattr(settings, "RUNTIME_CONFIG_PATH", None)
    if override:
        return Path(override)
    return Path("data/runtime_config.json")


def _read() -> dict[str, Any]:
    path = _path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Ignoring unreadable runtime config %s: %s", path, exc)
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: data[key] for key in _FIELDS if key in data}


def apply_runtime_overrides() -> None:
    """Load the persisted file onto the process settings object."""
    for key, value in _read().items():
        setattr(settings, key, value)


def snapshot() -> dict[str, Any]:
    """Public view of the current model settings. Never includes API keys."""
    dim = settings.EMBEDDING_DIM or settings.rag.embeddings_config.dim
    return {
        "base_url": settings.OPENAI_COMPATIBLE_BASE_URL,
        "ai_model": settings.AI_MODEL,
        "temperature": settings.AI_TEMPERATURE,
        "available_models": list(settings.AI_AVAILABLE_MODELS),
        "embedding_model": settings.EMBEDDING_MODEL,
        "embedding_dim": dim,
        "web_search_enabled": settings.WEB_SEARCH_ENABLED,
        "tavily_configured": bool(settings.TAVILY_API_KEY),
        "restart_required_for": ["embedding_model", "embedding_dim"],
    }


def update_model_config(payload: ModelConfigUpdate) -> dict[str, Any]:
    """Persist a partial update and apply it to the running process."""
    mapping = {
        "base_url": "OPENAI_COMPATIBLE_BASE_URL",
        "ai_model": "AI_MODEL",
        "temperature": "AI_TEMPERATURE",
        "available_models": "AI_AVAILABLE_MODELS",
        "embedding_model": "EMBEDDING_MODEL",
        "embedding_dim": "EMBEDDING_DIM",
        "web_search_enabled": "WEB_SEARCH_ENABLED",
    }
    current = _read()
    changes = payload.model_dump(exclude_unset=True)
    for public, private in mapping.items():
        if public in changes and changes[public] is not None:
            current[private] = changes[public]
            setattr(settings, private, changes[public])
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return snapshot()
