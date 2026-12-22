"""Audio Player view integrating AudioManager for local cached WAV playback and export."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.audio_manager import AudioManager


def _format_ms(ms: int) -> str:
    total_s = max(0, int(ms // 1000))
    mins, secs = divmod(total_s, 60)
    return f"{mins:02d}:{secs:02d}"


class AudioPlayerView(QWidget):
    """Dedicated audio player screen for WAV playback and Windows export."""

    status_message = Signal(str)

    def __init__(self, audio_manager: AudioManager, default_download_dir_fn, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.audio_manager = audio_manager
        self._default_download_dir_fn = default_download_dir_fn
        self._is_seeking = False
        self._build_ui()
        self._connect_audio()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        title = QLabel("Audio Player")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Play cached 24 kHz WAV recordings offline or export them to Windows")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        self.banner = QLabel("No audio file loaded. Generate speech or select a recording from History.")
        self.banner.setObjectName("StatusBanner")
        self.banner.setProperty("kind", "info")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        self.filename_label = QLabel("No file loaded")
        self.filename_label.setObjectName("SectionTitle")
        layout.addWidget(self.filename_label)

        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.setEnabled(False)
        self.seek_slider.sliderPressed.connect(self._on_seek_pressed)
        self.seek_slider.sliderReleased.connect(self._on_seek_released)
        layout.addWidget(self.seek_slider)

        time_row = QHBoxLayout()
        self.pos_label = QLabel("00:00")
        self.dur_label = QLabel("00:00")
        time_row.addWidget(self.pos_label)
        time_row.addStretch(1)
        time_row.addWidget(self.dur_label)
        layout.addLayout(time_row)

        controls = QHBoxLayout()
        self.play_btn = QPushButton("Play")
        self.play_btn.setObjectName("PrimaryButton")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(self._on_play)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.audio_manager.pause)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.audio_manager.stop)

        self.export_btn = QPushButton("Download / Export WAV")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self._on_export)

        controls.addWidget(self.play_btn)
        controls.addWidget(self.pause_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch(1)
        controls.addWidget(self.export_btn)
        layout.addLayout(controls)

        root.addWidget(card)
        root.addStretch(1)

    def _connect_audio(self) -> None:
        self.audio_manager.position_changed.connect(self._on_position_changed)
        self.audio_manager.duration_changed.connect(self._on_duration_changed)
        self.audio_manager.playback_state_changed.connect(self._on_state_changed)
        self.audio_manager.error_occurred.connect(self._on_audio_error)

    def _set_banner(self, kind: str, text: str) -> None:
        self.banner.setProperty("kind", kind)
        self.banner.setText(text)
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)

    def load_wav(self, wav_path: str | Path, auto_play: bool = False) -> bool:
        try:
            validated = self.audio_manager.load_file(wav_path)
            self.filename_label.setText(f"Loaded: {validated.name}")
            self.seek_slider.setEnabled(True)
            self.play_btn.setEnabled(True)
            self.pause_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
            self.export_btn.setEnabled(True)
            self._set_banner("success", f"Ready to play `{validated.name}` ({validated.stat().st_size / 1024:.1f} KB).")
            if auto_play:
                self.audio_manager.play()
            return True
        except Exception as exc:
            self._set_banner("error", f"Could not load WAV: {exc}")
            return False

    def _on_play(self) -> None:
        try:
            self.audio_manager.play()
        except Exception as exc:
            self._set_banner("error", f"Playback error: {exc}")

    def _on_seek_pressed(self) -> None:
        self._is_seeking = True

    def _on_seek_released(self) -> None:
        self._is_seeking = False
        self.audio_manager.seek(self.seek_slider.value())

    def _on_position_changed(self, pos_ms: int) -> None:
        self.pos_label.setText(_format_ms(pos_ms))
        if not self._is_seeking:
            self.seek_slider.setValue(pos_ms)

    def _on_duration_changed(self, dur_ms: int) -> None:
        self.dur_label.setText(_format_ms(dur_ms))
        self.seek_slider.setRange(0, max(0, dur_ms))

    def _on_state_changed(self, state: QMediaPlayer.PlaybackState) -> None:
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.status_message.emit("Playing audio...")
        elif state == QMediaPlayer.PlaybackState.PausedState:
            self.status_message.emit("Playback paused.")
        else:
            self.status_message.emit("Playback stopped.")

    def _on_audio_error(self, msg: str) -> None:
        self._set_banner("error", f"Audio playback error: {msg}")

    def _on_export(self) -> None:
        if self.audio_manager.current_file is None:
            return
        default_dir = Path(self._default_download_dir_fn())
        default_dir.mkdir(parents=True, exist_ok=True)
        suggested = str(default_dir / self.audio_manager.current_file.name)
        dest, _ = QFileDialog.getSaveFileName(self, "Save WAV File", suggested, "WAV Audio (*.wav)")
        if not dest:
            return
        try:
            exported = self.audio_manager.export_wav(self.audio_manager.current_file, dest)
            self._set_banner("success", f"Exported WAV to: {exported}")
        except Exception as exc:
            self._set_banner("error", f"Export failed: {exc}")
