"""Voice Profiles view for listing, uploading, renaming, and deleting Colab voice profiles."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class ProfilesView(QWidget):
    """Manage voice profiles stored on Google Drive via the Colab FastAPI backend."""

    refresh_requested = Signal()
    add_profile_requested = Signal(str, str, str, bool)
    rename_profile_requested = Signal(str, str)
    delete_profile_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Voice Profiles")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Register, rename, or remove Tamil voice cloning profiles stored in Google Drive")
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)

        self.refresh_btn = QPushButton("Refresh Profiles")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        self.banner = QLabel("Click Refresh Profiles to sync with your Colab backend.")
        self.banner.setObjectName("StatusBanner")
        self.banner.setProperty("kind", "info")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(6)
        root.addWidget(self.progress_bar)

        top_row = QHBoxLayout()
        top_row.setSpacing(14)

        # Add Voice Profile card
        add_card = QFrame()
        add_card.setObjectName("Card")
        add_layout = QVBoxLayout(add_card)
        add_layout.setContentsMargins(16, 16, 16, 16)
        add_layout.setSpacing(8)

        add_title = QLabel("Add Voice Profile")
        add_title.setObjectName("SectionTitle")
        add_layout.addWidget(add_title)

        self.new_name_input = QLineEdit()
        self.new_name_input.setPlaceholderText("Unique profile name (e.g., My Voice, Friend 1)")
        add_layout.addWidget(self.new_name_input)

        file_row = QHBoxLayout()
        self.audio_path_input = QLineEdit()
        self.audio_path_input.setPlaceholderText("Select reference recording (WAV, MP3, M4A)")
        self.audio_path_input.setReadOnly(True)
        self.browse_audio_btn = QPushButton("Browse...")
        self.browse_audio_btn.clicked.connect(self._browse_audio)
        file_row.addWidget(self.audio_path_input, 1)
        file_row.addWidget(self.browse_audio_btn)
        add_layout.addLayout(file_row)

        self.transcript_input = QPlainTextEdit()
        self.transcript_input.setPlaceholderText("Enter the exact Tamil words spoken in the reference recording...")
        self.transcript_input.setFixedHeight(78)
        add_layout.addWidget(self.transcript_input)

        self.consent_checkbox = QCheckBox("I confirm I have explicit permission to clone this voice.")
        add_layout.addWidget(self.consent_checkbox)

        self.add_btn = QPushButton("Upload & Register Profile")
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.clicked.connect(self._on_add_clicked)
        add_layout.addWidget(self.add_btn)
        top_row.addWidget(add_card, 3)

        # Rename / Delete card
        manage_card = QFrame()
        manage_card.setObjectName("Card")
        m_layout = QVBoxLayout(manage_card)
        m_layout.setContentsMargins(16, 16, 16, 16)
        m_layout.setSpacing(10)

        m_title = QLabel("Manage Existing Profile")
        m_title.setObjectName("SectionTitle")
        m_layout.addWidget(m_title)

        m_layout.addWidget(QLabel("Select Profile"))
        self.manage_combo = QComboBox()
        m_layout.addWidget(self.manage_combo)

        m_layout.addWidget(QLabel("New Profile Name"))
        self.rename_input = QLineEdit()
        self.rename_input.setPlaceholderText("Enter new name...")
        m_layout.addWidget(self.rename_input)

        btn_row = QHBoxLayout()
        self.rename_btn = QPushButton("Rename Profile")
        self.rename_btn.clicked.connect(self._on_rename_clicked)
        self.delete_btn = QPushButton("Delete Profile")
        self.delete_btn.setObjectName("DangerButton")
        self.delete_btn.clicked.connect(self._on_delete_clicked)
        btn_row.addWidget(self.rename_btn)
        btn_row.addWidget(self.delete_btn)
        m_layout.addLayout(btn_row)
        m_layout.addStretch(1)
        top_row.addWidget(manage_card, 2)

        root.addLayout(top_row)

        # Profile table
        table_card = QFrame()
        table_card.setObjectName("Card")
        tc_layout = QVBoxLayout(table_card)
        tc_layout.setContentsMargins(16, 14, 16, 14)
        tc_layout.setSpacing(8)
        tc_title = QLabel("Registered Voice Profiles")
        tc_title.setObjectName("SectionTitle")
        tc_layout.addWidget(tc_title)

        self.profiles_table = QTableWidget(0, 4)
        self.profiles_table.setHorizontalHeaderLabels(["Profile Name", "CLONE_ID", "Reference Transcript", "Status"])
        self.profiles_table.setAlternatingRowColors(True)
        self.profiles_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.profiles_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.profiles_table.verticalHeader().setVisible(False)
        self.profiles_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.profiles_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.profiles_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.profiles_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        tc_layout.addWidget(self.profiles_table)
        root.addWidget(table_card, 1)

    def _set_banner(self, kind: str, text: str) -> None:
        self.banner.setProperty("kind", kind)
        self.banner.setText(text)
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)

    def set_busy(self, busy: bool, message: str = "") -> None:
        self.progress_bar.setVisible(busy)
        for w in (self.refresh_btn, self.add_btn, self.rename_btn, self.delete_btn):
            w.setEnabled(not busy)
        if message:
            self._set_banner("info" if busy else "success", message)

    def set_error(self, message: str) -> None:
        self.set_busy(False)
        self._set_banner("error", message)

    def update_profiles(self, profiles: list[dict[str, Any]], status_msg: str = "") -> None:
        self.set_busy(False)
        current_manage = self.manage_combo.currentText()
        self.manage_combo.clear()
        self.profiles_table.setRowCount(0)

        names = []
        for p in profiles:
            name = str(p.get("profile_name", ""))
            clone_id = str(p.get("clone_id", ""))
            ref_text = str(p.get("ref_text", ""))
            registered = bool(p.get("registered", False))
            names.append(name)

            row = self.profiles_table.rowCount()
            self.profiles_table.insertRow(row)
            preview = ref_text[:80] + ("..." if len(ref_text) > 80 else "")
            self.profiles_table.setItem(row, 0, QTableWidgetItem(name))
            self.profiles_table.setItem(row, 1, QTableWidgetItem(clone_id))
            self.profiles_table.setItem(row, 2, QTableWidgetItem(preview))
            self.profiles_table.setItem(row, 3, QTableWidgetItem("Registered" if registered else "Not Registered"))

        self.manage_combo.addItems(names)
        if current_manage in names:
            self.manage_combo.setCurrentText(current_manage)

        if status_msg:
            self._set_banner("success", status_msg)
        elif profiles:
            self._set_banner("success", f"Loaded {len(profiles)} registered voice profile(s).")
        else:
            self._set_banner("warning", "No voice profiles found. Upload a reference recording to add one.")

    def clear_add_form(self) -> None:
        self.new_name_input.clear()
        self.audio_path_input.clear()
        self.transcript_input.clear()
        self.consent_checkbox.setChecked(False)

    def _browse_audio(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Reference Recording",
            "",
            "Audio Files (*.wav *.mp3 *.m4a)",
        )
        if path:
            self.audio_path_input.setText(path)

    def _on_add_clicked(self) -> None:
        name = self.new_name_input.text().strip()
        audio_path = self.audio_path_input.text().strip()
        transcript = self.transcript_input.toPlainText().strip()
        consent = self.consent_checkbox.isChecked()
        if not name:
            self._set_banner("error", "Please enter a unique profile name.")
            return
        if not audio_path:
            self._set_banner("error", "Please select a WAV, MP3, or M4A recording.")
            return
        if not transcript:
            self._set_banner("error", "Please enter the exact Tamil transcript spoken in the recording.")
            return
        if not consent:
            self._set_banner("error", "Please check the explicit consent confirmation box.")
            return
        self.set_busy(True, f"Uploading and registering '{name}'...")
        self.add_profile_requested.emit(name, audio_path, transcript, consent)

    def _on_rename_clicked(self) -> None:
        old_name = self.manage_combo.currentText().strip()
        new_name = self.rename_input.text().strip()
        if not old_name:
            self._set_banner("error", "Select a profile to rename.")
            return
        if not new_name:
            self._set_banner("error", "Enter a new profile name.")
            return
        self.set_busy(True, f"Renaming '{old_name}' to '{new_name}'...")
        self.rename_profile_requested.emit(old_name, new_name)

    def _on_delete_clicked(self) -> None:
        name = self.manage_combo.currentText().strip()
        if not name:
            self._set_banner("error", "Select a profile to delete.")
            return
        reply = QMessageBox.warning(
            self,
            "Confirm Delete Voice Profile",
            f"Are you sure you want to delete '{name}'?\n\n"
            "This permanently removes the profile and its reference recording from the backend's persistent Google Drive storage.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.set_busy(True, f"Deleting '{name}'...")
        self.delete_profile_requested.emit(name)
