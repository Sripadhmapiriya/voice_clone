"""Main application window with sidebar navigation, QStackedWidget, and async workers."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QThreadPool
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.api_client import ApiClient, ApiClientError, validate_wav_filename
from app.audio_manager import AudioManager, validate_wav_file
from app.config import ConfigManager
from app.credentials import CredentialStore
from app.ui.dashboard_view import DashboardView
from app.ui.history_view import HistoryView
from app.ui.player_view import AudioPlayerView
from app.ui.profiles_view import ProfilesView
from app.ui.settings_view import SettingsView
from app.ui.studio_view import StudioView
from app.ui.theme import DARK_STYLESHEET, make_nav_icon
from app.workers import FunctionWorker


class MainWindow(QMainWindow):
    """Freelance Factory - Tamil Voice Studio desktop shell."""

    NAV_ITEMS = [
        ("dashboard", "Dashboard"),
        ("profiles", "Voice Profiles"),
        ("studio", "Voiceover Studio"),
        ("player", "Audio Player"),
        ("history", "Generation History"),
        ("settings", "Settings"),
    ]

    def __init__(
        self,
        config_manager: ConfigManager | None = None,
        credential_store: CredentialStore | None = None,
        audio_manager: AudioManager | None = None,
        auto_connect: bool = True,
    ) -> None:
        super().__init__()
        self.config_manager = config_manager or ConfigManager()
        self.credential_store = credential_store or CredentialStore()
        self.audio_manager = audio_manager or AudioManager(self)
        self.thread_pool = QThreadPool.globalInstance()
        self._active_workers: set[FunctionWorker] = set()

        self.setWindowTitle("Freelance Factory – Tamil Voice Studio")
        self.setMinimumSize(1080, 720)
        self.resize(1240, 800)
        self.setStyleSheet(DARK_STYLESHEET)

        self._build_shell()
        self._connect_signals()
        self.navigate_to("dashboard")

        if auto_connect:
            self.startup_check()

    def _build_shell(self) -> None:
        container = QWidget()
        container.setObjectName("MainContainer")
        self.setCentralWidget(container)

        main_layout = QHBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(14, 20, 14, 16)
        sb_layout.setSpacing(6)

        brand_title = QLabel("Freelance Factory")
        brand_title.setObjectName("BrandTitle")
        brand_sub = QLabel("TAMIL VOICE STUDIO")
        brand_sub.setObjectName("BrandSubtitle")
        sb_layout.addWidget(brand_title)
        sb_layout.addWidget(brand_sub)
        sb_layout.addSpacing(16)

        self.nav_buttons: dict[str, QPushButton] = {}
        for key, label in self.NAV_ITEMS:
            btn = QPushButton(f"  {label}")
            btn.setObjectName("NavButton")
            btn.setIcon(make_nav_icon(key))
            btn.setProperty("active", False)
            btn.clicked.connect(lambda _checked=False, k=key: self.navigate_to(k))
            sb_layout.addWidget(btn)
            self.nav_buttons[key] = btn

        sb_layout.addStretch(1)

        self.conn_indicator = QLabel("Status: Offline")
        self.conn_indicator.setObjectName("StatusBanner")
        self.conn_indicator.setProperty("kind", "warning")
        self.conn_indicator.setWordWrap(True)
        sb_layout.addWidget(self.conn_indicator)
        main_layout.addWidget(sidebar)

        # Stacked content
        self.stack = QStackedWidget()
        self.dashboard_view = DashboardView()
        self.profiles_view = ProfilesView()
        self.studio_view = StudioView()
        self.player_view = AudioPlayerView(self.audio_manager, lambda: self.config_manager.load().default_download_dir)
        self.history_view = HistoryView()
        self.settings_view = SettingsView(self.config_manager, self.credential_store)

        self.views: dict[str, QWidget] = {
            "dashboard": self.dashboard_view,
            "profiles": self.profiles_view,
            "studio": self.studio_view,
            "player": self.player_view,
            "history": self.history_view,
            "settings": self.settings_view,
        }
        for key, _label in self.NAV_ITEMS:
            self.stack.addWidget(self.views[key])

        main_layout.addWidget(self.stack, 1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def _connect_signals(self) -> None:
        self.dashboard_view.refresh_requested.connect(self.refresh_dashboard)
        self.dashboard_view.open_studio_requested.connect(lambda: self.navigate_to("studio"))

        self.profiles_view.refresh_requested.connect(lambda: self.refresh_profiles(refresh_drive=True))
        self.profiles_view.add_profile_requested.connect(self.create_profile)
        self.profiles_view.rename_profile_requested.connect(self.rename_profile)
        self.profiles_view.delete_profile_requested.connect(self.delete_profile)

        self.studio_view.refresh_profiles_requested.connect(lambda: self.refresh_profiles(refresh_drive=True))
        self.studio_view.generate_requested.connect(self.generate_speech)
        self.studio_view.play_result_requested.connect(lambda fn: self.retrieve_audio(fn, auto_play=True, switch_to_player=False))
        self.studio_view.download_result_requested.connect(self.export_audio_by_filename)
        self.studio_view.open_in_player_requested.connect(lambda fn: self.retrieve_audio(fn, auto_play=True, switch_to_player=True))

        self.player_view.status_message.connect(self.status_bar.showMessage)

        self.history_view.refresh_requested.connect(self.refresh_history)
        self.history_view.play_requested.connect(lambda fn: self.retrieve_audio(fn, auto_play=True, switch_to_player=False, from_history=True))
        self.history_view.download_requested.connect(lambda fn: self.export_audio_by_filename(fn, from_history=True))
        self.history_view.open_in_player_requested.connect(lambda fn: self.retrieve_audio(fn, auto_play=True, switch_to_player=True, from_history=True))

        self.settings_view.settings_saved.connect(self.refresh_dashboard)
        self.settings_view.test_connection_requested.connect(self.test_connection)

    def navigate_to(self, key: str) -> None:
        if key not in self.views:
            return
        self.stack.setCurrentWidget(self.views[key])
        for btn_key, btn in self.nav_buttons.items():
            btn.setProperty("active", btn_key == key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _set_connection_indicator(self, kind: str, text: str) -> None:
        self.conn_indicator.setProperty("kind", kind)
        self.conn_indicator.setText(text)
        self.conn_indicator.style().unpolish(self.conn_indicator)
        self.conn_indicator.style().polish(self.conn_indicator)

    def _make_api_client(self, url_override: str | None = None, key_override: str | None = None) -> ApiClient:
        cfg = self.config_manager.load()
        url = (url_override if url_override is not None else cfg.backend_url).strip()
        key = (key_override if key_override is not None else (self.credential_store.get_api_key() or "")).strip()
        return ApiClient(
            base_url=url,
            api_key=key,
            connect_timeout_s=cfg.connect_timeout_s,
            request_timeout_s=cfg.request_timeout_s,
        )

    def _run_worker(
        self,
        fn: Callable[..., Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None],
        *args: Any,
        **kwargs: Any,
    ) -> FunctionWorker:
        worker = FunctionWorker(fn, *args, **kwargs)
        self._active_workers.add(worker)

        def _cleanup_and_ok(res: Any) -> None:
            self._active_workers.discard(worker)
            on_success(res)

        def _cleanup_and_err(exc: Exception) -> None:
            self._active_workers.discard(worker)
            on_error(exc)

        worker.signals.finished.connect(_cleanup_and_ok)
        worker.signals.error.connect(_cleanup_and_err)
        self.thread_pool.start(worker)
        return worker

    def startup_check(self) -> None:
        cfg = self.config_manager.load()
        has_key = self.credential_store.has_api_key()
        if not cfg.backend_url or not has_key:
            msg = "Setup required: open Settings to configure the Colab HTTPS URL and Session API Key."
            self.dashboard_view.set_offline(msg)
            self._set_connection_indicator("warning", "Status: Setup Required")
            self.status_bar.showMessage(msg)
            return
        self.refresh_dashboard()

    def refresh_dashboard(self) -> None:
        self.dashboard_view.set_loading()

        def _task() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
            client = self._make_api_client()
            health = client.health()
            profiles = list(client.list_profiles().get("profiles", []))
            history = list(client.list_history().get("history", []))
            return health, profiles, history

        def _ok(res: tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]) -> None:
            health, profiles, history = res
            self.dashboard_view.update_from_backend(health, profiles, history)
            self.profiles_view.update_profiles(profiles)
            self.studio_view.set_profiles(profiles)
            self.history_view.update_history(history)
            self._set_connection_indicator("success", f"Status: Connected ({health.get('gpu_name', 'GPU')})")
            self.status_bar.showMessage("Backend connected.")

        def _err(exc: Exception) -> None:
            self.dashboard_view.set_offline(str(exc))
            self._set_connection_indicator("error", "Status: Offline")
            self.status_bar.showMessage(f"Backend offline: {exc}")

        self._run_worker(_task, _ok, _err)

    def test_connection(self, url: str, key: str) -> None:
        def _task() -> dict[str, Any]:
            client = self._make_api_client(url_override=url)
            return client.health()

        def _ok(health: dict[str, Any]) -> None:
            gpu = health.get("gpu_name", "GPU")
            ready = health.get("model_ready", False)
            self.settings_view.set_test_result(
                True,
                f"Connection successful! GPU: {gpu} | Model Ready: {ready} | Profiles: {health.get('profile_count', 0)}",
            )
            self._set_connection_indicator("success", f"Status: Connected ({gpu})")

        def _err(exc: Exception) -> None:
            self.settings_view.set_test_result(False, str(exc))
            self._set_connection_indicator("error", "Status: Offline")

        self._run_worker(_task, _ok, _err)

    def refresh_profiles(self, refresh_drive: bool = False) -> None:
        self.profiles_view.set_busy(True, "Refreshing voice profiles from Colab backend...")

        def _task() -> list[dict[str, Any]]:
            client = self._make_api_client()
            return list(client.list_profiles(refresh=refresh_drive).get("profiles", []))

        def _ok(profiles: list[dict[str, Any]]) -> None:
            self.profiles_view.update_profiles(profiles)
            self.studio_view.set_profiles(profiles)

        def _err(exc: Exception) -> None:
            self.profiles_view.set_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def create_profile(self, name: str, audio_path: str, transcript: str, consent: bool) -> None:
        def _task() -> tuple[dict[str, Any], list[dict[str, Any]]]:
            client = self._make_api_client()
            created = client.create_profile(name, audio_path, transcript, consent)
            profiles = list(client.list_profiles().get("profiles", []))
            return created, profiles

        def _ok(res: tuple[dict[str, Any], list[dict[str, Any]]]) -> None:
            _created, profiles = res
            self.profiles_view.clear_add_form()
            self.profiles_view.update_profiles(profiles, status_msg=f"Registered voice profile '{name}'.")
            self.studio_view.set_profiles(profiles)

        def _err(exc: Exception) -> None:
            self.profiles_view.set_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def rename_profile(self, old_name: str, new_name: str) -> None:
        def _task() -> list[dict[str, Any]]:
            client = self._make_api_client()
            client.rename_profile(old_name, new_name)
            return list(client.list_profiles().get("profiles", []))

        def _ok(profiles: list[dict[str, Any]]) -> None:
            self.profiles_view.rename_input.clear()
            self.profiles_view.update_profiles(profiles, status_msg=f"Renamed '{old_name}' to '{new_name}'.")
            self.studio_view.set_profiles(profiles)

        def _err(exc: Exception) -> None:
            self.profiles_view.set_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def delete_profile(self, name: str) -> None:
        def _task() -> list[dict[str, Any]]:
            client = self._make_api_client()
            client.delete_profile(name)
            return list(client.list_profiles().get("profiles", []))

        def _ok(profiles: list[dict[str, Any]]) -> None:
            self.profiles_view.update_profiles(profiles, status_msg=f"Deleted profile '{name}'.")
            self.studio_view.set_profiles(profiles)

        def _err(exc: Exception) -> None:
            self.profiles_view.set_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def generate_speech(self, profile_name: str, text: str, seed: int) -> None:
        if not profile_name or not text.strip():
            self.studio_view.set_generation_error("Voice selection and Tamil text are required.")
            return

        def _task() -> tuple[dict[str, Any], list[dict[str, Any]]]:
            client = self._make_api_client()
            result = client.generate_speech(profile_name, text, seed=seed)
            fname = str(result.get("filename", ""))
            if fname:
                cache_dest = self.audio_manager.cache_path_for(fname)
                client.download_audio(fname, cache_dest)
            history = list(client.list_history().get("history", []))
            return result, history

        def _ok(res: tuple[dict[str, Any], list[dict[str, Any]]]) -> None:
            result, history = res
            self.studio_view.set_generation_success(result)
            self.history_view.update_history(history)
            fname = str(result.get("filename", ""))
            if fname:
                cache_path = self.audio_manager.cache_path_for(fname)
                if cache_path.is_file():
                    self.player_view.load_wav(cache_path, auto_play=False)

        def _err(exc: Exception) -> None:
            self.studio_view.set_generation_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def refresh_history(self) -> None:
        self.history_view.set_loading()

        def _task() -> dict[str, Any]:
            return self._make_api_client().list_history()

        def _ok(payload: dict[str, Any]) -> None:
            self.history_view.update_history(list(payload.get("history", [])), str(payload.get("warning", "")))

        def _err(exc: Exception) -> None:
            self.history_view.set_error(str(exc))

        self._run_worker(_task, _ok, _err)

    def retrieve_audio(
        self,
        filename: str,
        auto_play: bool = True,
        switch_to_player: bool = False,
        from_history: bool = False,
    ) -> None:
        try:
            safe = validate_wav_filename(filename)
        except ApiClientError as exc:
            QMessageBox.warning(self, "Invalid Filename", str(exc))
            return

        cache_path = self.audio_manager.cache_path_for(safe)
        if cache_path.is_file():
            try:
                validate_wav_file(cache_path)
                self.player_view.load_wav(cache_path, auto_play=auto_play)
                if switch_to_player:
                    self.navigate_to("player")
                return
            except Exception:
                pass

        self.status_bar.showMessage(f"Downloading {safe}...")

        def _task() -> Path:
            client = self._make_api_client()
            if from_history:
                return client.download_history_audio(safe, cache_path)
            return client.download_audio(safe, cache_path)

        def _ok(local_path: Path) -> None:
            self.player_view.load_wav(local_path, auto_play=auto_play)
            if switch_to_player:
                self.navigate_to("player")
            self.status_bar.showMessage(f"Loaded {safe}")

        def _err(exc: Exception) -> None:
            QMessageBox.warning(self, "Audio Retrieval Failed", str(exc))
            self.status_bar.showMessage(f"Failed to retrieve {safe}")

        self._run_worker(_task, _ok, _err)

    def export_audio_by_filename(self, filename: str, from_history: bool = False) -> None:
        try:
            safe = validate_wav_filename(filename)
        except ApiClientError as exc:
            QMessageBox.warning(self, "Invalid Filename", str(exc))
            return

        default_dir = Path(self.config_manager.load().default_download_dir)
        default_dir.mkdir(parents=True, exist_ok=True)
        dest, _ = QFileDialog.getSaveFileName(self, "Save WAV File", str(default_dir / safe), "WAV Audio (*.wav)")
        if not dest:
            return

        cache_path = self.audio_manager.cache_path_for(safe)
        if cache_path.is_file():
            try:
                exported = self.audio_manager.export_wav(cache_path, dest)
                self.status_bar.showMessage(f"Saved WAV to {exported}")
                return
            except Exception:
                pass

        def _task() -> Path:
            client = self._make_api_client()
            if from_history:
                downloaded = client.download_history_audio(safe, cache_path)
            else:
                downloaded = client.download_audio(safe, cache_path)
            return self.audio_manager.export_wav(downloaded, dest)

        def _ok(exported: Path) -> None:
            self.status_bar.showMessage(f"Saved WAV to {exported}")

        def _err(exc: Exception) -> None:
            QMessageBox.warning(self, "Download Failed", str(exc))

        self._run_worker(_task, _ok, _err)

    def closeEvent(self, event: QCloseEvent) -> None:
        self.audio_manager.unload()
        self.thread_pool.waitForDone(2000)
        super().closeEvent(event)
