"""Generation History view for browsing, playing, and downloading past WAV recordings."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class HistoryView(QWidget):
    """Displays persistent generation history from /api/history."""

    refresh_requested = Signal()
    play_requested = Signal(str)
    download_requested = Signal(str)
    open_in_player_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._history_items: list[dict[str, Any]] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Generation History")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Browse previous Tamil voiceovers saved in Google Drive and retrieve WAV files")
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)

        self.refresh_btn = QPushButton("Refresh History")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        self.banner = QLabel("Click Refresh History to load recordings from the Colab backend.")
        self.banner.setObjectName("StatusBanner")
        self.banner.setProperty("kind", "info")
        self.banner.setWordWrap(True)
        root.addWidget(self.banner)

        table_card = QFrame()
        table_card.setObjectName("Card")
        tc_layout = QVBoxLayout(table_card)
        tc_layout.setContentsMargins(16, 16, 16, 16)
        tc_layout.setSpacing(12)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Timestamp", "Voice Profile", "Generated Text", "WAV Filename", "Audio Available"])
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        tc_layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        self.play_btn = QPushButton("Play Selected")
        self.play_btn.setObjectName("PrimaryButton")
        self.play_btn.setEnabled(False)
        self.play_btn.clicked.connect(self._on_play)

        self.download_btn = QPushButton("Download Selected WAV")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self._on_download)

        self.open_player_btn = QPushButton("Open in Audio Player")
        self.open_player_btn.setEnabled(False)
        self.open_player_btn.clicked.connect(self._on_open_player)

        actions.addWidget(self.play_btn)
        actions.addWidget(self.download_btn)
        actions.addWidget(self.open_player_btn)
        actions.addStretch(1)
        tc_layout.addLayout(actions)

        root.addWidget(table_card, 1)

    def _set_banner(self, kind: str, text: str) -> None:
        self.banner.setProperty("kind", kind)
        self.banner.setText(text)
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)

    def set_loading(self) -> None:
        self.refresh_btn.setEnabled(False)
        self._set_banner("info", "Loading generation history from Colab backend...")

    def set_error(self, message: str) -> None:
        self.refresh_btn.setEnabled(True)
        self._set_banner("error", message)

    def update_history(self, items: list[dict[str, Any]], warning: str = "") -> None:
        self.refresh_btn.setEnabled(True)
        self._history_items = list(items)
        self.table.setRowCount(0)

        for item in items:
            row = self.table.rowCount()
            self.table.insertRow(row)
            ts = str(item.get("timestamp", ""))
            voice = str(item.get("profile_name", ""))
            text = str(item.get("text", ""))
            preview = text[:80] + ("..." if len(text) > 80 else "")
            fname = str(item.get("filename", ""))
            available = bool(item.get("audio_available", False))

            self.table.setItem(row, 0, QTableWidgetItem(ts))
            self.table.setItem(row, 1, QTableWidgetItem(voice))
            self.table.setItem(row, 2, QTableWidgetItem(preview))
            self.table.setItem(row, 3, QTableWidgetItem(fname))
            self.table.setItem(row, 4, QTableWidgetItem("Available" if available else "Unavailable"))

        self._on_selection_changed()
        if warning:
            self._set_banner("warning", warning)
        elif items:
            self._set_banner("success", f"Loaded {len(items)} generation record(s).")
        else:
            self._set_banner("info", "No generation history found yet.")

    def _selected_item(self) -> dict[str, Any] | None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._history_items):
            return None
        return self._history_items[row]

    def _on_selection_changed(self) -> None:
        item = self._selected_item()
        can_use = bool(item and item.get("filename") and item.get("audio_available"))
        self.play_btn.setEnabled(can_use)
        self.download_btn.setEnabled(can_use)
        self.open_player_btn.setEnabled(can_use)
        if item and not item.get("audio_available"):
            self._set_banner("warning", f"Audio file '{item.get('filename', '')}' is unavailable on the backend.")

    def _on_play(self) -> None:
        item = self._selected_item()
        if item and item.get("filename"):
            self.play_requested.emit(str(item["filename"]))

    def _on_download(self) -> None:
        item = self._selected_item()
        if item and item.get("filename"):
            self.download_requested.emit(str(item["filename"]))

    def _on_open_player(self) -> None:
        item = self._selected_item()
        if item and item.get("filename"):
            self.open_in_player_requested.emit(str(item["filename"]))
