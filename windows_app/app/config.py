"""Non-secret application configuration persisted in %APPDATA%."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse


APP_DIR_NAME = "FreelanceFactoryTamilVoiceStudio"
FORBIDDEN_CONFIG_KEYS = {"api_key", "token", "bearer", "password", "secret"}


def get_config_dir() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else (Path.home() / "AppData" / "Roaming")
    return base / APP_DIR_NAME


def get_default_download_dir() -> Path:
    return Path.home() / "Downloads" / APP_DIR_NAME


def normalize_backend_url(url: str) -> str:
    """Validate and normalize the Colab backend base URL."""
    cleaned = (url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError("Backend URL must be a valid URL starting with https://")
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "http" and host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Remote backend URLs must use https://")
    if host.endswith(".internal"):
        raise ValueError("Internal Colab runtime hostnames (*.internal) are not reachable from Windows.")
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"


@dataclass
class AppConfig:
    backend_url: str = ""
    default_download_dir: str = ""
    connect_timeout_s: float = 15.0
    request_timeout_s: float = 180.0

    def __post_init__(self) -> None:
        if not self.default_download_dir:
            self.default_download_dir = str(get_default_download_dir())
        if self.backend_url:
            self.backend_url = normalize_backend_url(self.backend_url)
        self.connect_timeout_s = max(1.0, float(self.connect_timeout_s))
        self.request_timeout_s = max(10.0, float(self.request_timeout_s))


class ConfigManager:
    """Loads and saves non-secret application settings to config.json."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = Path(config_path) if config_path else (get_config_dir() / "config.json")

    def load(self) -> AppConfig:
        if not self.config_path.is_file():
            return AppConfig()
        try:
            raw = json.loads(self.config_path.read_text(encoding="utf-8"))
        except Exception:
            return AppConfig()
        if not isinstance(raw, dict):
            return AppConfig()
        return AppConfig(
            backend_url=str(raw.get("backend_url", "")),
            default_download_dir=str(raw.get("default_download_dir", "")) or str(get_default_download_dir()),
            connect_timeout_s=float(raw.get("connect_timeout_s", 15.0)),
            request_timeout_s=float(raw.get("request_timeout_s", 180.0)),
        )

    def save(self, config: AppConfig) -> Path:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(config)
        for key in list(payload.keys()):
            if key.lower() in FORBIDDEN_CONFIG_KEYS:
                payload.pop(key, None)
        self.config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return self.config_path
