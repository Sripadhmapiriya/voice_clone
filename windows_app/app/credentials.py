"""Secure credential storage using Windows Credential Manager via keyring."""

from __future__ import annotations

import keyring
from keyring.errors import PasswordDeleteError


SERVICE_NAME = "FreelanceFactoryTamilVoiceStudio"
API_KEY_ACCOUNT = "colab_session_api_key"


class CredentialStore:
    """Manages the Colab session Bearer token in Windows Credential Manager."""

    def __init__(self, service_name: str = SERVICE_NAME, account_name: str = API_KEY_ACCOUNT) -> None:
        self.service_name = service_name
        self.account_name = account_name

    def _delete_legacy_target(self) -> None:
        """Remove conflicting legacy TargetName==service_name entry if present on Windows."""
        try:
            import win32ctypes.pywin32.win32cred as win32cred

            win32cred.CredDelete(self.service_name, 1)
        except Exception:
            pass

    def save_api_key(self, api_key: str) -> None:
        cleaned = (api_key or "").strip()
        if not cleaned:
            raise ValueError("API key cannot be empty.")
        if cleaned == self.account_name:
            raise ValueError("Enter the actual Session API Key from Colab, not the account label.")
        self._delete_legacy_target()
        keyring.set_password(self.service_name, self.account_name, cleaned)

    def get_api_key(self) -> str | None:
        token = keyring.get_password(self.service_name, self.account_name)
        return token.strip() if token else None

    def has_api_key(self) -> bool:
        return bool(self.get_api_key())

    def delete_api_key(self) -> None:
        self._delete_legacy_target()
        try:
            keyring.delete_password(self.service_name, self.account_name)
        except PasswordDeleteError:
            pass
