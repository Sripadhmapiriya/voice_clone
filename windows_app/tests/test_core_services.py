"""Unit tests for Stage 3B Step 1 & 2 core services (no live Colab calls)."""

from __future__ import annotations

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from PySide6.QtCore import QEventLoop, QThreadPool, QTimer
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.api_client import (
    ApiClient,
    AuthenticationError,
    BackendConnectionError,
    ValidationError,
    validate_wav_filename,
)
from app.audio_manager import AudioManager, validate_wav_file
from app.config import AppConfig, ConfigManager, normalize_backend_url
from app.credentials import CredentialStore
from app.workers import FunctionWorker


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


class TestCoreServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qt_app = QApplication.instance() or QApplication([])

    def test_dependency_imports(self) -> None:
        import PyInstaller  # noqa: F401
        import PySide6  # noqa: F401
        import PySide6.QtMultimedia  # noqa: F401
        import httpx as _httpx  # noqa: F401
        import keyring as _keyring  # noqa: F401

    def test_config_save_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            mgr = ConfigManager(config_path=cfg_path)
            cfg = AppConfig(
                backend_url="https://example.trycloudflare.com/",
                default_download_dir=str(Path(tmp) / "downloads"),
                connect_timeout_s=12.0,
                request_timeout_s=210.0,
            )
            mgr.save(cfg)
            raw = json.loads(cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(raw["backend_url"], "https://example.trycloudflare.com")
            self.assertNotIn("api_key", raw)
            loaded = mgr.load()
            self.assertEqual(loaded.backend_url, "https://example.trycloudflare.com")
            self.assertEqual(loaded.request_timeout_s, 210.0)

    def test_url_normalization_and_internal_rejection(self) -> None:
        self.assertEqual(
            normalize_backend_url("  https://test-host.trycloudflare.com///  "),
            "https://test-host.trycloudflare.com",
        )
        with self.assertRaises(ValueError):
            normalize_backend_url("https://abc.codatalab-user-runtimes.internal")
        with self.assertRaises(ValueError):
            normalize_backend_url("http://remote-host.trycloudflare.com")

    def test_credential_save_retrieve_delete(self) -> None:
        store = CredentialStore(
            service_name="FreelanceFactoryTamilVoiceStudio_UnitTest",
            account_name="unit_test_key",
        )
        try:
            store.save_api_key("test-secret-value-123")
            self.assertTrue(store.has_api_key())
            self.assertEqual(store.get_api_key(), "test-secret-value-123")
            store.delete_api_key()
            self.assertFalse(store.has_api_key())
            self.assertIsNone(store.get_api_key())
        finally:
            store.delete_api_key()

    def test_auth_header_and_no_secret_exposure(self) -> None:
        secret = "super-secret-token-xyz"
        client = ApiClient(base_url="https://example.trycloudflare.com", api_key=secret)
        headers = client._build_headers()
        self.assertEqual(headers["Authorization"], f"Bearer {secret}")
        self.assertNotIn(secret, repr(client))

        missing_client = ApiClient(base_url="https://example.trycloudflare.com", api_key="")
        with self.assertRaises(AuthenticationError) as ctx:
            missing_client._build_headers()
        self.assertNotIn(secret, str(ctx.exception))

        def mock_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(403, json={"detail": "Invalid API key."})

        bad_client = ApiClient(
            base_url="https://example.trycloudflare.com",
            api_key=secret,
            transport=httpx.MockTransport(mock_handler),
        )
        with self.assertRaises(AuthenticationError) as err_ctx:
            bad_client.health()
        self.assertNotIn(secret, str(err_ctx.exception))

        def tunnel_down_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(530, text="Cloudflare Tunnel error 1033")

        down_client = ApiClient(
            base_url="https://example.trycloudflare.com",
            api_key=secret,
            transport=httpx.MockTransport(tunnel_down_handler),
        )
        with self.assertRaises(BackendConnectionError) as down_ctx:
            down_client.health()
        self.assertIn("530", str(down_ctx.exception))

    def test_filename_validation_and_traversal_rejection(self) -> None:
        self.assertEqual(validate_wav_filename("20261222_060128_sri.wav"), "20261222_060128_sri.wav")
        for bad in ("", "../secret.wav", "dir/file.wav", "dir\\file.wav", "audio.mp3", "bad;name.wav"):
            with self.assertRaises(ValidationError):
                validate_wav_filename(bad)

    def test_wav_validation_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            valid_wav = tmp_path / "sample.wav"
            valid_wav.write_bytes(make_valid_wav_bytes())
            self.assertEqual(validate_wav_file(valid_wav), valid_wav)

            tiny_wav = tmp_path / "tiny.wav"
            tiny_wav.write_bytes(b"RIFF" + b"\x00" * 10)
            with self.assertRaises(ValueError):
                validate_wav_file(tiny_wav)

            bad_header = tmp_path / "bad.wav"
            bad_header.write_bytes(b"NOTWAV" * 20)
            with self.assertRaises(ValueError):
                validate_wav_file(bad_header)

            mgr = AudioManager(cache_dir=tmp_path / "cache")
            exported = mgr.export_wav(valid_wav, tmp_path / "out" / "exported")
            self.assertTrue(exported.is_file())
            self.assertEqual(exported.suffix, ".wav")
            mgr.load_file(exported)
            self.assertEqual(mgr.current_file, exported)
            mgr.unload()

    def test_worker_success_and_error(self) -> None:
        pool = QThreadPool.globalInstance()

        # Success case
        loop = QEventLoop()
        results = []
        worker_ok = FunctionWorker(lambda x, y: x + y, 3, 4)
        worker_ok.signals.finished.connect(lambda res: (results.append(res), loop.quit()))
        pool.start(worker_ok)
        QTimer.singleShot(3000, loop.quit)
        loop.exec()
        self.assertEqual(results, [7])

        # Exception case
        loop2 = QEventLoop()
        errors = []

        def fail_fn() -> None:
            raise RuntimeError("boom")

        worker_err = FunctionWorker(fail_fn)
        worker_err.signals.error.connect(lambda exc: (errors.append(exc), loop2.quit()))
        pool.start(worker_err)
        QTimer.singleShot(3000, loop2.quit)
        loop2.exec()
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], RuntimeError)


if __name__ == "__main__":
    unittest.main(verbosity=2)
