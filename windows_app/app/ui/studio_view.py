"""Voiceover Studio view — primary workspace for Tamil TTS generation."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


PLACEHOLDER_VOICE = "-- Select a Voice Profile --"


class StudioView(QWidget):
    """Main Tamil Voiceover Studio screen with mandatory voice selection."""

    refresh_profiles_requested = Signal()
    generate_requested = Signal(str, str, int)
    play_result_requested = Signal(str)
    download_result_requested = Signal(str)
    open_in_player_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._is_generating = False
        self._last_filename: str = ""
        self._build_ui()
        self._update_controls()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Voiceover Studio")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Select a registered voice profile, enter Tamil or English script, and generate 24 kHz studio audio")
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)
        root.addLayout(header)

        self.banner = QLabel("Select a voice profile and enter Tamil text to enable generation.")
        self.banner.setObjectName("StatusBanner")
        self.banner.setProperty("kind", "info")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        # Voice selection card
        voice_card = QFrame()
        voice_card.setObjectName("Card")
        vc_layout = QHBoxLayout(voice_card)
        vc_layout.setContentsMargins(16, 14, 16, 14)
        vc_layout.setSpacing(12)

        vc_label = QLabel("Voice Profile (Required)")
        vc_label.setObjectName("SectionTitle")
        self.voice_combo = QComboBox()
        self.voice_combo.addItem(PLACEHOLDER_VOICE, None)
        self.voice_combo.currentIndexChanged.connect(self._on_voice_changed)

        self.selected_badge = QLabel("No voice selected")
        self.selected_badge.setObjectName("PageSubtitle")

        self.refresh_voices_btn = QPushButton("Refresh Voices")
        self.refresh_voices_btn.clicked.connect(self.refresh_profiles_requested.emit)

        vc_layout.addWidget(vc_label)
        vc_layout.addWidget(self.voice_combo, 1)
        vc_layout.addWidget(self.selected_badge)
        vc_layout.addWidget(self.refresh_voices_btn)
        root.addWidget(voice_card)

        # Script editor card
        editor_card = QFrame()
        editor_card.setObjectName("Card")
        ed_layout = QVBoxLayout(editor_card)
        ed_layout.setContentsMargins(16, 16, 16, 16)
        ed_layout.setSpacing(10)

        ed_top = QHBoxLayout()
        ed_title = QLabel("Tamil / Bilingual Script")
        ed_title.setObjectName("SectionTitle")
        self.char_count_label = QLabel("0 characters")
        self.char_count_label.setObjectName("PageSubtitle")
        self.clear_btn = QPushButton("Clear Text")
        self.clear_btn.clicked.connect(self._on_clear_text)
        ed_top.addWidget(ed_title)
        ed_top.addStretch(1)
        ed_top.addWidget(self.char_count_label)
        ed_top.addWidget(self.clear_btn)
        ed_layout.addLayout(ed_top)

        self.text_editor = QPlainTextEdit()
        self.text_editor.setPlaceholderText("வணக்கம் நண்பர்களே! உங்கள் தமிழ் உரையை இங்கே உள்ளிடவும்...")
        self.text_editor.setMinimumHeight(170)
        self.text_editor.textChanged.connect(self._on_text_changed)
        ed_layout.addWidget(self.text_editor, 1)

        controls_row = QHBoxLayout()
        controls_row.addWidget(QLabel("Seed:"))
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(0, 2_147_483_647)
        self.seed_spin.setValue(20261024)
        controls_row.addWidget(self.seed_spin)
        controls_row.addStretch(1)

        self.generate_btn = QPushButton("Generate Voice")
        self.generate_btn.setObjectName("PrimaryButton")
        self.generate_btn.setMinimumWidth(160)
        self.generate_btn.clicked.connect(self._on_generate_clicked)
        controls_row.addWidget(self.generate_btn)
        ed_layout.addLayout(controls_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        ed_layout.addWidget(self.progress_bar)

        root.addWidget(editor_card, 1)

        # Result card
        result_card = QFrame()
        result_card.setObjectName("Card")
        res_layout = QHBoxLayout(result_card)
        res_layout.setContentsMargins(16, 14, 16, 14)
        res_layout.setSpacing(10)

        res_info = QVBoxLayout()
        self.result_title = QLabel("No audio generated in this session yet")
        self.result_title.setObjectName("SectionTitle")
        self.result_meta = QLabel("Generated WAV details will appear here after synthesis.")
        self.result_meta.setObjectName("PageSubtitle")
        res_info.addWidget(self.result_title)
        res_info.addWidget(self.result_meta)
        res_layout.addLayout(res_info, 1)

        self.play_btn = QPushButton("Play Audio")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(lambda: self.play_result_requested.emit(self._last_filename))

        self.download_btn = QPushButton("Download WAV")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(lambda: self.download_result_requested.emit(self._last_filename))

        self.open_player_btn = QPushButton("Open in Audio Player")
        self.open_player_btn.setEnabled(False)
        self.open_player_btn.clicked.connect(lambda: self.open_in_player_requested.emit(self._last_filename))

        res_layout.addWidget(self.play_btn)
        res_layout.addWidget(self.download_btn)
        res_layout.addWidget(self.open_player_btn)
        root.addWidget(result_card)

    def _set_banner(self, kind: str, text: str) -> None:
        self.banner.setProperty("kind", kind)
        self.banner.setText(text)
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)

    def selected_profile(self) -> str | None:
        val = self.voice_combo.currentData()
        return str(val) if val else None

    def set_profiles(self, profiles: list[dict[str, Any]]) -> None:
        prev = self.selected_profile()
        self.voice_combo.blockSignals(True)
        self.voice_combo.clear()
        self.voice_combo.addItem(PLACEHOLDER_VOICE, None)
        for p in profiles:
            name = str(p.get("profile_name", "")).strip()
            if name:
                self.voice_combo.addItem(name, name)
        if prev:
            idx = self.voice_combo.findData(prev)
            self.voice_combo.setCurrentIndex(idx if idx >= 0 else 0)
        else:
            self.voice_combo.setCurrentIndex(0)
        self.voice_combo.blockSignals(False)
        self._on_voice_changed()

    def _on_voice_changed(self) -> None:
        sel = self.selected_profile()
        self.selected_badge.setText(f"Active: {sel}" if sel else "No voice selected")
        self._update_controls()

    def _on_text_changed(self) -> None:
        length = len(self.text_editor.toPlainText())
        self.char_count_label.setText(f"{length} character{'s' if length != 1 else ''}")
        self._update_controls()

    def _on_clear_text(self) -> None:
        self.text_editor.clear()

    def _update_controls(self) -> None:
        can_generate = (
            not self._is_generating
            and self.selected_profile() is not None
            and bool(self.text_editor.toPlainText().strip())
        )
        self.generate_btn.setEnabled(can_generate)

    def set_generating(self, active: bool) -> None:
        self._is_generating = active
        self.progress_bar.setVisible(active)
        self.voice_combo.setEnabled(not active)
        self.refresh_voices_btn.setEnabled(not active)
        self._update_controls()
        if active:
            sel = self.selected_profile() or ""
            self._set_banner("info", f"Synthesizing Tamil speech using '{sel}' on Colab T4 GPU...")

    def set_generation_success(self, payload: dict[str, Any]) -> None:
        self.set_generating(False)
        filename = str(payload.get("filename", ""))
        self._last_filename = filename
        audio_s = payload.get("audio_s", "--")
        wall_s = payload.get("wall_s", "--")
        profile_name = payload.get("profile_name", "")
        self.result_title.setText(f"Generated: {filename}")
        self.result_meta.setText(f"Voice: {profile_name} | Duration: {audio_s}s | Render time: {wall_s}s")
        self.play_btn.setEnabled(bool(filename))
        self.download_btn.setEnabled(bool(filename))
        self.open_player_btn.setEnabled(bool(filename))
        self._set_banner("success", f"Generation complete ({audio_s}s audio) using '{profile_name}'.")

    def set_generation_error(self, message: str) -> None:
        self.set_generating(False)
        self._set_banner("error", f"Generation failed: {message}")

    def _on_generate_clicked(self) -> None:
        profile = self.selected_profile()
        text = self.text_editor.toPlainText().strip()
        if not profile:
            self._set_banner("error", "Please select a registered voice profile before generating.")
            return
        if not text:
            self._set_banner("error", "Please enter Tamil text to synthesize.")
            return
        self.set_generating(True)
        self.generate_requested.emit(profile, text, int(self.seed_spin.value()))
