"""Local WAV validation, caching, export, and Qt Multimedia playback."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from app.api_client import validate_wav_filename
from app.config import APP_DIR_NAME


def get_cache_dir() -> Path:
    local_appdata = os.environ.get("LOCALAPPDATA")
    base = Path(local_appdata) if local_appdata else (Path.home() / "AppData" / "Local")
    cache_dir = base / APP_DIR_NAME / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def validate_wav_file(file_path: str | Path) -> Path:
    """Verify that a local file exists and has a valid RIFF/WAVE header."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"WAV file not found: {path}")
    if path.suffix.lower() != ".wav":
        raise ValueError("File must have a .wav extension.")
    size = path.stat().st_size
    if size <= 44:
        raise ValueError("WAV file is empty or too small.")
    with path.open("rb") as fh:
        header = fh.read(12)
    if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
        raise ValueError("File does not have a valid RIFF/WAVE header.")
    return path


class AudioManager(QObject):
    """Manages local WAV caching, export, and Qt Multimedia playback."""

    position_changed = Signal(int)
    duration_changed = Signal(int)
    playback_state_changed = Signal(object)
    error_occurred = Signal(str)

    def __init__(self, parent: QObject | None = None, cache_dir: Path | None = None) -> None:
        super().__init__(parent)
        self.cache_dir = Path(cache_dir) if cache_dir else get_cache_dir()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.current_file: Path | None = None

        self._audio_output = QAudioOutput(self)
        self._player = QMediaPlayer(self)
        self._player.setAudioOutput(self._audio_output)

        self._player.positionChanged.connect(self.position_changed.emit)
        self._player.durationChanged.connect(self.duration_changed.emit)
        self._player.playbackStateChanged.connect(self.playback_state_changed.emit)
        self._player.errorOccurred.connect(self._on_player_error)

    def _on_player_error(self, _error: QMediaPlayer.Error, error_string: str) -> None:
        self.error_occurred.emit(error_string or "Audio playback error.")

    def cache_path_for(self, filename: str) -> Path:
        safe = validate_wav_filename(filename)
        return self.cache_dir / safe

    def load_file(self, file_path: str | Path) -> Path:
        validated = validate_wav_file(file_path)
        self.current_file = validated
        self._player.setSource(QUrl.fromLocalFile(str(validated.resolve())))
        return validated

    def play(self) -> None:
        if self.current_file is None:
            raise ValueError("No WAV file is loaded.")
        self._player.play()

    def pause(self) -> None:
        self._player.pause()

    def stop(self) -> None:
        self._player.stop()

    def unload(self) -> None:
        self._player.stop()
        self._player.setSource(QUrl())
        self.current_file = None

    def seek(self, position_ms: int) -> None:
        self._player.setPosition(max(0, int(position_ms)))

    def duration_ms(self) -> int:
        return int(self._player.duration())

    def position_ms(self) -> int:
        return int(self._player.position())

    def export_wav(self, src_wav_path: str | Path, dest_path: str | Path) -> Path:
        src = validate_wav_file(src_wav_path)
        dest = Path(dest_path)
        if dest.suffix.lower() != ".wav":
            dest = dest.with_suffix(".wav")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        return validate_wav_file(dest)
