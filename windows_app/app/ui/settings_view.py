"""Settings view for Colab HTTPS URL, Windows Credential Manager API key, and connection test."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.config import AppConfig, ConfigManager, normalize_backend_url
from app.credentials import CredentialStore


class SettingsView(QWidget):
    """Configures Colab backend URL, secure API key, and local download folder."""

    settings_saved = Signal()
    test_connection_requested = Signal(str, str)

    def __init__(
        self,
        config_manager: ConfigManager,
        credential_store: CredentialStore,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config_manager = config_manager
        self.credential_store = credential_store
        self._build_ui()
        self.load_current_settings()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Configure the Colab Cloudflare Tunnel URL and store your Session API Key in Windows Credential Manager")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        self.banner = QLabel("Enter your Colab HTTPS Tunnel URL and Session API Key, then click Test Connection.")
        self.banner.setObjectName("StatusBanner")
        self.banner.setProperty("kind", "info")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        # Backend configuration card
        backend_card = QFrame()
        backend_card.setObjectName("Card")
        bc_layout = QVBoxLayout(backend_card)
        bc_layout.setContentsMargins(18, 18, 18, 18)
        bc_layout.setSpacing(10)

        bc_title = QLabel("Colab Backend Configuration")
        bc_title.setObjectName("SectionTitle")
        bc_layout.addWidget(bc_title)

        bc_layout.addWidget(QLabel("Backend HTTPS URL (from Colab Cell 9)"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://your-tunnel-url.trycloudflare.com")
        bc_layout.addWidget(self.url_input)

        bc_layout.addWidget(QLabel("Default Windows WAV Export Folder"))
        dir_row = QHBoxLayout()
        self.download_dir_input = QLineEdit()
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse_download_dir)
        dir_row.addWidget(self.download_dir_input, 1)
        dir_row.addWidget(browse_btn)
        bc_layout.addLayout(dir_row)

        timeout_row = QHBoxLayout()
        timeout_row.addWidget(QLabel("Generation Timeout (seconds):"))
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(30, 600)
        self.timeout_spin.setValue(180)
        timeout_row.addWidget(self.timeout_spin)
        timeout_row.addStretch(1)
        bc_layout.addLayout(timeout_row)

        btn_row = QHBoxLayout()
        self.save_cfg_btn = QPushButton("Save Configuration")
        self.save_cfg_btn.setObjectName("PrimaryButton")
        self.save_cfg_btn.clicked.connect(self._on_save_config)

        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self._on_test_connection)
        btn_row.addWidget(self.save_cfg_btn)
        btn_row.addWidget(self.test_btn)
        btn_row.addStretch(1)
        bc_layout.addLayout(btn_row)
        root.addWidget(backend_card)

        # Authentication card
        auth_card = QFrame()
        auth_card.setObjectName("Card")
        ac_layout = QVBoxLayout(auth_card)
        ac_layout.setContentsMargins(18, 18, 18, 18)
        ac_layout.setSpacing(10)

        ac_title = QLabel("API Authentication (Windows Credential Manager)")
        ac_title.setObjectName("SectionTitle")
        ac_layout.addWidget(ac_title)

        key_row = QHBoxLayout()
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("Paste Session API Key from Colab Cell 9")
        self.toggle_key_btn = QPushButton("Show")
        self.toggle_key_btn.setCheckable(True)
        self.toggle_key_btn.toggled.connect(self._on_toggle_key)
        key_row.addWidget(self.api_key_input, 1)
        key_row.addWidget(self.toggle_key_btn)
        ac_layout.addLayout(key_row)

        key_btns = QHBoxLayout()
        self.save_key_btn = QPushButton("Save API Key Securely")
        self.save_key_btn.setObjectName("PrimaryButton")
        self.save_key_btn.clicked.connect(self._on_save_key)

        self.clear_key_btn = QPushButton("Clear Stored Key")
        self.clear_key_btn.setObjectName("DangerButton")
        self.clear_key_btn.clicked.connect(self._on_clear_key)
        key_btns.addWidget(self.save_key_btn)
        key_btns.addWidget(self.clear_key_btn)
        key_btns.addStretch(1)
        ac_layout.addLayout(key_btns)

        guidance = QLabel(
            "Note: Colab Cloudflare Quick Tunnel URLs and Session API Keys expire when the Colab runtime stops. "
            "If you see connection or 401/403 errors, re-run Colab Cell 8 & 9 and update these values."
        )
        guidance.setObjectName("PageSubtitle")
        guidance.setWordWrap(True)
        ac_layout.addWidget(guidance)

        root.addWidget(auth_card)
        root.addStretch(1)

    def _set_banner(self, kind: str, text: str) -> None:
        self.banner.setProperty("kind", kind)
        self.banner.setText(text)
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)

    def load_current_settings(self) -> None:
        cfg = self.config_manager.load()
        self.url_input.setText(cfg.backend_url)
        self.download_dir_input.setText(cfg.default_download_dir)
        self.timeout_spin.setValue(int(cfg.request_timeout_s))
        stored_key = self.credential_store.get_api_key()
        self.api_key_input.setText(stored_key or "")

    def _browse_download_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Default WAV Export Folder", self.download_dir_input.text())
        if folder:
            self.download_dir_input.setText(folder)

    def _on_toggle_key(self, checked: bool) -> None:
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
        self.toggle_key_btn.setText("Hide" if checked else "Show")

    def _on_save_config(self) -> None:
        try:
            url = normalize_backend_url(self.url_input.text())
            if not url:
                raise ValueError("Please enter a valid HTTPS backend URL.")
            dl_dir = self.download_dir_input.text().strip()
            if not dl_dir:
                raise ValueError("Default download directory cannot be empty.")
            Path(dl_dir).mkdir(parents=True, exist_ok=True)
            cfg = AppConfig(
                backend_url=url,
                default_download_dir=dl_dir,
                request_timeout_s=float(self.timeout_spin.value()),
            )
            self.config_manager.save(cfg)
            self.url_input.setText(cfg.backend_url)
            self._set_banner("success", "Configuration saved to %APPDATA% (no secrets stored in config.json).")
            self.settings_saved.emit()
        except Exception as exc:
            self._set_banner("error", f"Invalid configuration: {exc}")

    def _on_save_key(self) -> None:
        try:
            self.credential_store.save_api_key(self.api_key_input.text())
            self._set_banner("success", "Session API key saved securely in Windows Credential Manager.")
            self.settings_saved.emit()
        except Exception as exc:
            self._set_banner("error", f"Could not save API key: {exc}")

    def _on_clear_key(self) -> None:
        confirm = QMessageBox.question(
            self,
            "Clear Stored API Key",
            "Remove the saved Colab Session API Key from Windows Credential Manager?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        self.credential_store.delete_api_key()
        self.api_key_input.clear()
        self._set_banner("warning", "Stored API key removed from Windows Credential Manager.")
        self.settings_saved.emit()

    def _on_test_connection(self) -> None:
        self.test_btn.setEnabled(False)
        self._set_banner("info", "Testing connection to Colab backend...")
        self.test_connection_requested.emit(self.url_input.text().strip(), self.api_key_input.text().strip())

    def set_test_result(self, success: bool, message: str) -> None:
        self.test_btn.setEnabled(True)
        self._set_banner("success" if success else "error", message)
