"""Environment-backed application settings with safe public defaults."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator

from noc_assurance.models import AppMode

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseModel):
    app_mode: AppMode = AppMode.SAFE_DEMO
    llm_provider: str = "offline"
    enable_external_llm: bool = False
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = Field(default=20, gt=0, le=60)
    llm_max_retries: int = Field(default=1, ge=0, le=2)
    max_llm_calls_per_session: int = Field(default=5, ge=0, le=10)
    max_llm_calls_per_server: int = Field(default=25, ge=0, le=500)
    llm_max_completion_tokens: int = Field(default=400, ge=200, le=2000)

    @field_validator("llm_provider")
    @classmethod
    def valid_provider(cls, value: str) -> str:
        if value not in {"offline", "openai_compatible"}:
            raise ValueError("LLM_PROVIDER must be offline or openai_compatible")
        return value

    @property
    def external_llm_ready(self) -> bool:
        return bool(
            self.app_mode == AppMode.ONLINE
            and self.enable_external_llm
            and self.llm_provider == "openai_compatible"
            and self.llm_base_url
            and self.llm_api_key
            and self.llm_model
        )

    @classmethod
    def from_mapping(cls, values: Mapping[str, Any] | None = None) -> Settings:
        source: Mapping[str, Any] = values or os.environ
        return cls(
            app_mode=str(source.get("APP_MODE", "safe_demo")).lower(),
            llm_provider=str(source.get("LLM_PROVIDER", "offline")).lower(),
            enable_external_llm=_as_bool(source.get("ENABLE_EXTERNAL_LLM", False)),
            llm_base_url=str(source.get("LLM_BASE_URL", "")),
            llm_api_key=str(source.get("LLM_API_KEY", "")),
            llm_model=str(source.get("LLM_MODEL", "")),
            llm_timeout_seconds=float(source.get("LLM_TIMEOUT_SECONDS", 20)),
            llm_max_retries=int(source.get("LLM_MAX_RETRIES", 1)),
            max_llm_calls_per_session=int(source.get("MAX_LLM_CALLS_PER_SESSION", 5)),
            max_llm_calls_per_server=int(source.get("MAX_LLM_CALLS_PER_SERVER", 25)),
            llm_max_completion_tokens=int(source.get("LLM_MAX_COMPLETION_TOKENS", 400)),
        )


def _as_bool(value: Any) -> bool:
    return str(value).lower() in {"1", "true", "yes", "on"}


def load_yaml(name: str) -> dict[str, Any]:
    path = ROOT / "config" / name
    with path.open(encoding="utf-8") as handle:
        result = yaml.safe_load(handle)
    if not isinstance(result, dict):
        raise ValueError(f"{name} must contain a mapping")
    return result
