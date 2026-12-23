"""HTTPX client for the Freelance Factory Colab FastAPI backend."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from app.config import normalize_backend_url


ALLOWED_UPLOAD_EXTS = {".wav", ".mp3", ".m4a"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
SAFE_WAV_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.wav$")


class ApiClientError(Exception):
    """Base error for backend API communication."""


class AuthenticationError(ApiClientError):
    """Raised on HTTP 401/403 or missing session token."""


class BackendConnectionError(ApiClientError):
    """Raised when the Colab tunnel is unreachable or disconnected."""


class RequestTimeoutError(ApiClientError):
    """Raised when an API request exceeds its timeout."""


class NotFoundError(ApiClientError):
    """Raised on HTTP 404."""


class ValidationError(ApiClientError):
    """Raised on invalid local inputs or HTTP 400/413/422."""


class ServerError(ApiClientError):
    """Raised on HTTP 500/503 backend errors."""


def validate_wav_filename(filename: str) -> str:
    """Validate that a WAV filename is safe and contains no path traversal."""
    cleaned = (filename or "").strip()
    if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise ValidationError("Invalid WAV filename.")
    if not SAFE_WAV_NAME_RE.fullmatch(cleaned):
        raise ValidationError("Filename must be a safe .wav name.")
    return cleaned


class ApiClient:
    """Synchronous HTTPX client (intended to be called from QRunnable workers)."""

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        connect_timeout_s: float = 15.0,
        request_timeout_s: float = 180.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = normalize_backend_url(base_url)
        if not self.base_url:
            raise ValidationError("Backend URL is not configured.")
        self._api_key = (api_key or "").strip()
        self._timeout = httpx.Timeout(request_timeout_s, connect=connect_timeout_s)
        self._transport = transport

    def __repr__(self) -> str:
        return f"ApiClient(base_url={self.base_url!r}, authenticated={bool(self._api_key)})"

    def _build_headers(self) -> dict[str, str]:
        if not self._api_key:
            raise AuthenticationError("Session API key is missing. Configure it in Settings.")
        return {"Authorization": f"Bearer {self._api_key}"}

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            headers=self._build_headers(),
            timeout=self._timeout,
            transport=self._transport,
        )

    def _parse_json(self, response: httpx.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except Exception as exc:
            raise ServerError(f"Backend returned invalid JSON (HTTP {response.status_code}).") from exc
        if not isinstance(data, dict):
            raise ServerError("Backend returned unexpected JSON structure.")
        return data

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        detail = ""
        try:
            payload = response.json()
            if isinstance(payload, dict):
                detail = str(payload.get("detail", "")).strip()
        except Exception:
            detail = ""
        msg = detail or f"HTTP {response.status_code}"
        if response.status_code in {401, 403}:
            raise AuthenticationError(f"Authentication failed: {msg}")
        if response.status_code == 404:
            raise NotFoundError(msg)
        if response.status_code in {400, 413, 422}:
            raise ValidationError(msg)
        if response.status_code in {502, 504, 530}:
            raise BackendConnectionError(
                f"Colab Cloudflare tunnel is unreachable or expired (HTTP {response.status_code}). "
                "Re-run Colab Cells 7-9 and update the URL and API key in Settings."
            )
        if response.status_code == 524:
            raise RequestTimeoutError(
                "Cloudflare stopped waiting, but Colab may still be working. "
                "Refresh in a minute, or use a shorter script."
            )
        raise ServerError(msg)

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            with self._client() as client:
                response = client.request(method, path, **kwargs)
            self._raise_for_status(response)
            return response
        except ApiClientError:
            raise
        except httpx.TimeoutException as exc:
            raise RequestTimeoutError("Request timed out waiting for the Colab backend.") from exc
        except httpx.ConnectError as exc:
            raise BackendConnectionError("Could not connect to the Colab backend URL.") from exc
        except httpx.HTTPError as exc:
            raise BackendConnectionError(f"Network error communicating with backend: {type(exc).__name__}") from exc

    def health(self) -> dict[str, Any]:
        return self._parse_json(self._request("GET", "/api/health"))

    def list_profiles(self, refresh: bool = False) -> dict[str, Any]:
        params = {"refresh": "true"} if refresh else None
        return self._parse_json(self._request("GET", "/api/profiles", params=params))

    def create_profile(
        self,
        profile_name: str,
        audio_file_path: str | Path,
        ref_text: str,
        consent: bool,
    ) -> dict[str, Any]:
        name = (profile_name or "").strip()
        transcript = (ref_text or "").strip()
        src = Path(audio_file_path)
        if not consent:
            raise ValidationError("Explicit permission consent is required.")
        if not name:
            raise ValidationError("Profile name is required.")
        if not transcript:
            raise ValidationError("Reference transcript is required.")
        if not src.is_file():
            raise ValidationError("Selected audio file does not exist.")
        if src.suffix.lower() not in ALLOWED_UPLOAD_EXTS:
            raise ValidationError("Unsupported audio format. Choose WAV, MP3, or M4A.")
        if src.stat().st_size > MAX_UPLOAD_BYTES:
            raise ValidationError("Audio file exceeds 25 MB upload limit.")

        with src.open("rb") as fh:
            files = {"audio_file": (src.name, fh, "application/octet-stream")}
            data = {
                "profile_name": name,
                "ref_text": transcript,
                "consent": "true" if consent else "false",
            }
            resp = self._request("POST", "/api/profiles", data=data, files=files)
        return self._parse_json(resp)

    def rename_profile(self, profile_name: str, new_name: str) -> dict[str, Any]:
        old_clean = (profile_name or "").strip()
        new_clean = (new_name or "").strip()
        if not old_clean or not new_clean:
            raise ValidationError("Both current and new profile names are required.")
        resp = self._request("PATCH", f"/api/profiles/{quote(old_clean, safe='')}", json={"new_name": new_clean})
        return self._parse_json(resp)

    def delete_profile(self, profile_name: str) -> dict[str, Any]:
        clean = (profile_name or "").strip()
        if not clean:
            raise ValidationError("Profile name is required.")
        return self._parse_json(self._request("DELETE", f"/api/profiles/{quote(clean, safe='')}"))

    def generate_speech(self, profile_name: str, text: str, seed: int = 20261024) -> dict[str, Any]:
        name = (profile_name or "").strip()
        text_clean = (text or "").strip()
        if not name:
            raise ValidationError("Voice profile selection is required before generation.")
        if not text_clean:
            raise ValidationError("Tamil text cannot be empty.")
        resp = self._request(
            "POST",
            "/api/generate",
            json={"profile_name": name, "text": text_clean, "seed": int(seed)},
        )
        return self._parse_json(resp)

    def _download_wav_endpoint(self, endpoint: str, dest_path: str | Path) -> Path:
        target = Path(dest_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        resp = self._request("GET", endpoint)
        if len(resp.content) <= 44 or not resp.content.startswith(b"RIFF"):
            raise ServerError("Backend returned an invalid WAV payload.")
        target.write_bytes(resp.content)
        return target

    def download_audio(self, filename: str, dest_path: str | Path) -> Path:
        safe = validate_wav_filename(filename)
        return self._download_wav_endpoint(f"/api/audio/{safe}", dest_path)

    def list_history(self) -> dict[str, Any]:
        return self._parse_json(self._request("GET", "/api/history"))

    def download_history_audio(self, filename: str, dest_path: str | Path) -> Path:
        safe = validate_wav_filename(filename)
        return self._download_wav_endpoint(f"/api/history/{safe}", dest_path)
