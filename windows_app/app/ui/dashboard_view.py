"""Dashboard view displaying backend health, GPU metrics, profile count, and recent history."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class DashboardView(QWidget):
    """Overview screen for backend health, GPU status, and quick actions."""

    refresh_requested = Signal()
    open_studio_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()
        self.set_offline("Backend not connected yet. Configure Settings or click Refresh Status.")

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(16)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Live Colab T4 backend health, model readiness, and recent activity")
        subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)

        self.refresh_btn = QPushButton("Refresh Status")
        self.refresh_btn.clicked.connect(self.refresh_requested.emit)
        self.open_studio_btn = QPushButton("Open Voiceover Studio")
        self.open_studio_btn.setObjectName("PrimaryButton")
        self.open_studio_btn.clicked.connect(self.open_studio_requested.emit)
        header.addWidget(self.refresh_btn)
        header.addWidget(self.open_studio_btn)
        root.addLayout(header)

        self.status_banner = QLabel()
        self.status_banner.setObjectName("StatusBanner")
        self.status_banner.setWordWrap(True)
        root.addWidget(self.status_banner)

        metrics_grid = QGridLayout()
        metrics_grid.setSpacing(12)
        self.conn_value = self._add_metric_card(metrics_grid, 0, 0, "BACKEND CONNECTION")
        self.model_value = self._add_metric_card(metrics_grid, 0, 1, "MAYA 2 MODEL")
        self.gpu_value = self._add_metric_card(metrics_grid, 0, 2, "GPU & VRAM")
        self.profiles_value = self._add_metric_card(metrics_grid, 0, 3, "REGISTERED VOICES")
        root.addLayout(metrics_grid)

        self.recovery_card = QFrame()
        self.recovery_card.setObjectName("Card")
        rec_layout = QVBoxLayout(self.recovery_card)
        rec_layout.setContentsMargins(16, 14, 16, 14)
        rec_layout.setSpacing(6)
        rec_title = QLabel("Colab Session Expired or Limit Reached? How to Restart")
        rec_title.setObjectName("SectionTitle")
        self.recovery_steps = QLabel(
            "1. Open Freelance_Factory_Colab_Backend.ipynb in Google Colab (T4 GPU).\n"
            "2. If Colab disconnected or hit its session limit: run Section 1 -> Runtime > Restart session -> run Sections 2-9.\n"
            "   (If the Colab VM is still active and only the tunnel stopped: run Sections 7-9.)\n"
            "3. Copy the new Public HTTPS Tunnel URL and Owner API Key from Section 9.\n"
            "4. Go to Settings in this app -> Save Configuration -> Save API Key Securely -> Test Connection.\n"
            "Note: Your voice profiles, generated WAVs, and history stay safe in Google Drive."
        )
        self.recovery_steps.setObjectName("PageSubtitle")
        self.recovery_steps.setWordWrap(True)
        rec_layout.addWidget(rec_title)
        rec_layout.addWidget(self.recovery_steps)
        root.addWidget(self.recovery_card)

        history_card = QFrame()
        history_card.setObjectName("Card")
        hc_layout = QVBoxLayout(history_card)
        hc_layout.setContentsMargins(16, 16, 16, 16)
        hc_layout.setSpacing(10)

        hc_title = QLabel("Recent Generation History")
        hc_title.setObjectName("SectionTitle")
        hc_layout.addWidget(hc_title)

        self.recent_table = QTableWidget(0, 4)
        self.recent_table.setHorizontalHeaderLabels(["Timestamp", "Voice Profile", "Tamil Text", "WAV Filename"])
        self.recent_table.setAlternatingRowColors(True)
        self.recent_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.recent_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.recent_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.recent_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hc_layout.addWidget(self.recent_table)

        root.addWidget(history_card, 1)

    def _add_metric_card(self, grid: QGridLayout, row: int, col: int, label_text: str) -> QLabel:
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)
        lbl = QLabel(label_text)
        lbl.setObjectName("MetricLabel")
        val = QLabel("--")
        val.setObjectName("MetricValue")
        val.setWordWrap(True)
        layout.addWidget(lbl)
        layout.addWidget(val)
        grid.addWidget(card, row, col)
        return val

    def _set_banner(self, kind: str, text: str) -> None:
        self.status_banner.setProperty("kind", kind)
        self.status_banner.setText(text)
        self.status_banner.style().unpolish(self.status_banner)
        self.status_banner.style().polish(self.status_banner)

    def set_loading(self) -> None:
        self.refresh_btn.setEnabled(False)
        self._set_banner("info", "Checking Colab backend health, voice profiles, and history...")

    def set_offline(self, message: str) -> None:
        self.refresh_btn.setEnabled(True)
        self.conn_value.setText("Offline")
        self.model_value.setText("Unavailable")
        self.gpu_value.setText("--")
        self.profiles_value.setText("--")
        self.recovery_card.setVisible(True)
        self._set_banner("warning", message)

    def update_from_backend(
        self,
        health: dict[str, Any],
        profiles: list[dict[str, Any]],
        history: list[dict[str, Any]],
    ) -> None:
        self.refresh_btn.setEnabled(True)
        self.recovery_card.setVisible(False)
        model_ready = bool(health.get("model_ready", False))
        gpu_name = str(health.get("gpu_name") or "Unknown GPU")
        vram_alloc = health.get("vram_allocated_gb")
        vram_total = health.get("vram_total_gb")
        vram_str = f"{vram_alloc} / {vram_total} GB" if vram_alloc is not None and vram_total is not None else "N/A"

        self.conn_value.setText("Connected")
        self.model_value.setText("Ready" if model_ready else "Not Ready")
        self.gpu_value.setText(f"{gpu_name}\n({vram_str})")
        self.profiles_value.setText(str(len(profiles)))

        warnings = list(health.get("restore_warnings") or [])
        hist_warn = str(health.get("history_warning") or "").strip()
        if warnings or hist_warn:
            self._set_banner("warning", f"Connected with warnings: {'; '.join(warnings + ([hist_warn] if hist_warn else []))}")
        else:
            self._set_banner("success", f"Connected to Colab backend ({gpu_name}). Maya 2 Native is ready.")

        self.recent_table.setRowCount(0)
        for item in history[:8]:
            row = self.recent_table.rowCount()
            self.recent_table.insertRow(row)
            text = str(item.get("text", ""))
            preview = text[:60] + ("..." if len(text) > 60 else "")
            self.recent_table.setItem(row, 0, QTableWidgetItem(str(item.get("timestamp", ""))))
            self.recent_table.setItem(row, 1, QTableWidgetItem(str(item.get("profile_name", ""))))
            self.recent_table.setItem(row, 2, QTableWidgetItem(preview))
            self.recent_table.setItem(row, 3, QTableWidgetItem(str(item.get("filename", ""))))
