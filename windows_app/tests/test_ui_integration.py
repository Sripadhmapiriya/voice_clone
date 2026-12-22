"""Comprehensive UI and integration tests for Stage 3B Step 3 (non-destructive)."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api_client import ApiClient, BackendConnectionError
from app.audio_manager import AudioManager
from app.config import ConfigManager
from app.credentials import CredentialStore
from app.ui.main_window import MainWindow


def make_valid_wav_bytes(num_samples: int = 2400) -> bytes:
    data_size = num_samples * 2
    riff_size = 36 + data_size
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        riff_size,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        24000,
        48000,
        2,
        16,
        b"data",
        data_size,
    )
    return header + (b"\x00\x00" * num_samples)


class TestDesktopUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def _make_window(self, tmp_dir: Path, auto_connect: bool = False) -> MainWindow:
        cfg_mgr = ConfigManager(config_path=tmp_dir / "config.json")
        cred_store = CredentialStore(
            service_name="FreelanceFactoryTamilVoiceStudio_UITest",
            account_name="ui_test_key",
        )
        audio_mgr = AudioManager(cache_dir=tmp_dir / "cache")
        return MainWindow(
            config_manager=cfg_mgr,
            credential_store=cred_store,
            audio_manager=audio_mgr,
            auto_connect=auto_connect,
        )

    def test_startup_navigation_and_offline_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win = self._make_window(Path(tmp), auto_connect=True)
            try:
                # 1 & 13: Offline startup without config/credentials
                self.assertIn("Setup required", win.dashboard_view.status_banner.text())
                # 2: Navigation across all 6 screens
                for key in ("dashboard", "profiles", "studio", "player", "history", "settings"):
                    win.navigate_to(key)
                    self.assertIs(win.stack.currentWidget(), win.views[key])
            finally:
                win.audio_manager.unload()
                win.close()
                self.app.processEvents()

    def test_settings_persistence_and_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            win = self._make_window(tmp_path)
            try:
                sv = win.settings_view
                sv.url_input.setText("https://demo-tunnel.trycloudflare.com/")
                sv.download_dir_input.setText(str(tmp_path / "exports"))
                sv.timeout_spin.setValue(240)
                sv._on_save_config()

                raw = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
                self.assertEqual(raw["backend_url"], "https://demo-tunnel.trycloudflare.com")
                self.assertNotIn("api_key", raw)

                sv.api_key_input.setText("ui-test-session-token")
                sv._on_save_key()
                self.assertEqual(win.credential_store.get_api_key(), "ui-test-session-token")
            finally:
                win.credential_store.delete_api_key()
                win.close()

    def test_studio_mandatory_voice_tamil_input_and_loading_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win = self._make_window(Path(tmp))
            try:
                studio = win.studio_view
                # 7: Mandatory voice selection (starts unselected, button disabled)
                self.assertIsNone(studio.selected_profile())
                self.assertFalse(studio.generate_btn.isEnabled())

                # 6: Populate profiles
                profiles = [{"profile_name": "sri", "clone_id": "ff_sri_d0aec5", "ref_text": "வணக்கம்", "registered": True}]
                studio.set_profiles(profiles)
                win.profiles_view.update_profiles(profiles)
                self.assertEqual(win.profiles_view.profiles_table.rowCount(), 1)
                self.assertIsNone(studio.selected_profile())
                self.assertFalse(studio.generate_btn.isEnabled())

                # 8: Tamil Unicode input without voice -> still disabled
                tamil_text = "வணக்கம் நண்பர்களே! இது ஒரு சோதனை."
                studio.text_editor.setPlainText(tamil_text)
                self.assertIn(str(len(tamil_text)), studio.char_count_label.text())
                self.assertFalse(studio.generate_btn.isEnabled())

                # Select voice -> now enabled
                studio.voice_combo.setCurrentIndex(1)
                self.assertEqual(studio.selected_profile(), "sri")
                self.assertTrue(studio.generate_btn.isEnabled())

                # 9: Loading state disables repeated submission
                studio.set_generating(True)
                self.assertFalse(studio.generate_btn.isEnabled())
                self.assertFalse(studio.voice_combo.isEnabled())

                studio.set_generation_error("Simulated timeout")
                self.assertTrue(studio.generate_btn.isEnabled())
                self.assertTrue(studio.voice_combo.isEnabled())
            finally:
                win.audio_manager.unload()
                win.close()
                self.app.processEvents()

    def test_dashboard_history_playback_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            win = self._make_window(tmp_path)
            try:
                # 5 & 12: Dashboard & History updates
                health = {"model_ready": True, "gpu_name": "Tesla T4", "vram_allocated_gb": 5.5, "vram_total_gb": 14.6, "profile_count": 1}
                profiles = [{"profile_name": "sri", "clone_id": "ff_sri_d0aec5", "ref_text": "வணக்கம்", "registered": True}]
                history = [
                    {
                        "timestamp": "2026-12-22 06:01:28",
                        "profile_name": "sri",
                        "text": "வணக்கம் நண்பர்களே",
                        "filename": "20261222_060128_sri.wav",
                        "audio_available": True,
                    },
                    {
                        "timestamp": "2026-12-22 06:00:00",
                        "profile_name": "sri",
                        "text": "Missing audio test",
                        "filename": "missing.wav",
                        "audio_available": False,
                    },
                ]
                win.dashboard_view.update_from_backend(health, profiles, history)
                self.assertEqual(win.dashboard_view.conn_value.text(), "Connected")
                self.assertEqual(win.dashboard_view.model_value.text(), "Ready")

                win.history_view.update_history(history)
                self.assertEqual(win.history_view.table.rowCount(), 2)
                win.history_view.table.selectRow(1)
                self.assertFalse(win.history_view.play_btn.isEnabled())
                win.history_view.table.selectRow(0)
                self.assertTrue(win.history_view.play_btn.isEnabled())

                # 10 & 11: Real WAV playback load & export
                wav_file = tmp_path / "cache" / "20261222_060128_sri.wav"
                wav_file.parent.mkdir(parents=True, exist_ok=True)
                wav_file.write_bytes(make_valid_wav_bytes())
                self.assertTrue(win.player_view.load_wav(wav_file, auto_play=False))
                self.assertTrue(win.player_view.play_btn.isEnabled())
                self.assertTrue(win.player_view.export_btn.isEnabled())

                exported = win.audio_manager.export_wav(wav_file, tmp_path / "exported_sri.wav")
                self.assertTrue(exported.is_file())
            finally:
                win.audio_manager.unload()
                win.close()
                self.app.processEvents()

    def test_backend_mock_and_worker_exception_handling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            win = self._make_window(tmp_path)
            try:
                # 5: Mocked HTTPX backend connection
                def ok_handler(request: httpx.Request) -> httpx.Response:
                    if request.url.path == "/api/health":
                        return httpx.Response(200, json={"status": "ok", "model_ready": True, "gpu_name": "Tesla T4", "profile_count": 1})
                    return httpx.Response(404, json={"detail": "Not found"})

                client = ApiClient(
                    base_url="https://mock.trycloudflare.com",
                    api_key="mock-token",
                    transport=httpx.MockTransport(ok_handler),
                )
                self.assertTrue(client.health()["model_ready"])

                # 14: Worker exception handling via MainWindow._run_worker
                loop = QEventLoop()
                captured = []

                def failing_task() -> None:
                    raise BackendConnectionError("Simulated offline tunnel")

                win._run_worker(
                    failing_task,
                    on_success=lambda _res: loop.quit(),
                    on_error=lambda exc: (captured.append(exc), loop.quit()),
                )
                QTimer.singleShot(3000, loop.quit)
                loop.exec()
                self.assertEqual(len(captured), 1)
                self.assertIsInstance(captured[0], BackendConnectionError)
            finally:
                win.audio_manager.unload()
                win.close()
                self.app.processEvents()

    def test_connection_uses_credential_store_not_field_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            win = self._make_window(Path(tmp))
            stored_secret = "stored-owner-session-key"
            observed_auth_headers: list[str] = []
            try:
                win.credential_store.save_api_key(stored_secret)

                def handler(request: httpx.Request) -> httpx.Response:
                    observed_auth_headers.append(request.headers.get("Authorization", ""))
                    if request.headers.get("Authorization") == f"Bearer {stored_secret}":
                        return httpx.Response(
                            200,
                            json={"status": "ok", "role": "owner", "model_ready": True, "gpu_name": "Tesla T4", "profile_count": 1},
                        )
                    return httpx.Response(403, json={"detail": "Invalid API key."})

                orig_make = win._make_api_client

                def patched_make(url_override: str | None = None, key_override: str | None = None) -> ApiClient:
                    client = orig_make(url_override=url_override, key_override=key_override)
                    client._transport = httpx.MockTransport(handler)
                    return client

                win._make_api_client = patched_make  # type: ignore[method-assign]

                # Even with empty or outdated text in the Settings password field, Test Connection must use CredentialStore
                for field_val in ("", "outdated-wrong-key"):
                    win.settings_view.url_input.setText("https://mock.trycloudflare.com")
                    win.settings_view.api_key_input.setText(field_val)
                    loop = QEventLoop()
                    orig_set_result = win.settings_view.set_test_result

                    def _on_res(ok: bool, msg: str) -> None:
                        orig_set_result(ok, msg)
                        loop.quit()

                    win.settings_view.set_test_result = _on_res  # type: ignore[method-assign]
                    win.settings_view._on_test_connection()
                    QTimer.singleShot(3000, loop.quit)
                    loop.exec()
                    win.settings_view.set_test_result = orig_set_result  # type: ignore[method-assign]
                    self.assertIn("Connection successful", win.settings_view.banner.text())
                    self.assertNotIn(stored_secret, win.settings_view.banner.text())

                self.assertEqual(observed_auth_headers, [f"Bearer {stored_secret}", f"Bearer {stored_secret}"])
            finally:
                win.credential_store.delete_api_key()
                win.audio_manager.unload()
                win.close()
                self.app.processEvents()


if __name__ == "__main__":
    unittest.main(verbosity=2)
