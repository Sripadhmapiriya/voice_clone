"""Dark studio theme and programmatic vector icons for Freelance Factory - Tamil Voice Studio."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap


DARK_STYLESHEET = """
QMainWindow, QWidget#MainContainer {
    background-color: #0D1117;
    color: #E6EDF3;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}

QFrame#Sidebar {
    background-color: #131922;
    border-right: 1px solid #242E3D;
}

QLabel#BrandTitle {
    color: #F0F6FC;
    font-size: 16px;
    font-weight: 700;
}

QLabel#BrandSubtitle {
    color: #8B949E;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.5px;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #9BA7B4;
    border: none;
    border-radius: 8px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: #1B2432;
    color: #E6EDF3;
}

QPushButton#NavButton[active="true"] {
    background-color: #1F2B3E;
    color: #FFFFFF;
    border-left: 3px solid #4F7DF3;
    font-weight: 600;
}

QFrame#Card {
    background-color: #161D28;
    border: 1px solid #253042;
    border-radius: 10px;
}

QFrame#SubCard {
    background-color: #121821;
    border: 1px solid #212A39;
    border-radius: 8px;
}

QLabel#PageTitle {
    color: #F0F6FC;
    font-size: 20px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: #8B949E;
    font-size: 13px;
}

QLabel#SectionTitle {
    color: #D2DCE6;
    font-size: 14px;
    font-weight: 600;
}

QLabel#MetricValue {
    color: #F0F6FC;
    font-size: 18px;
    font-weight: 700;
}

QLabel#MetricLabel {
    color: #8B949E;
    font-size: 11px;
    font-weight: 600;
}

QLabel#StatusBanner[kind="info"] {
    background-color: #152238;
    border: 1px solid #2A436D;
    border-radius: 8px;
    color: #9CC2FF;
    padding: 10px 12px;
}

QLabel#StatusBanner[kind="success"] {
    background-color: #12281D;
    border: 1px solid #235339;
    border-radius: 8px;
    color: #6EE7A0;
    padding: 10px 12px;
}

QLabel#StatusBanner[kind="warning"] {
    background-color: #2B2210;
    border: 1px solid #5D4719;
    border-radius: 8px;
    color: #F2C96B;
    padding: 10px 12px;
}

QLabel#StatusBanner[kind="error"] {
    background-color: #2C1519;
    border: 1px solid #632730;
    border-radius: 8px;
    color: #FF8E99;
    padding: 10px 12px;
}

QLineEdit, QPlainTextEdit, QComboBox, QSpinBox {
    background-color: #0F151E;
    color: #E6EDF3;
    border: 1px solid #2A3547;
    border-radius: 7px;
    padding: 8px 10px;
    selection-background-color: #4F7DF3;
}

QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1px solid #4F7DF3;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #161D28;
    color: #E6EDF3;
    border: 1px solid #2A3547;
    selection-background-color: #2A4170;
}

QPushButton {
    background-color: #212B3B;
    color: #E6EDF3;
    border: 1px solid #303D52;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #2B384D;
}

QPushButton:disabled {
    background-color: #171D26;
    color: #556070;
    border-color: #202835;
}

QPushButton#PrimaryButton {
    background-color: #4F7DF3;
    color: #FFFFFF;
    border: 1px solid #5F89F5;
}

QPushButton#PrimaryButton:hover {
    background-color: #608AF7;
}

QPushButton#PrimaryButton:disabled {
    background-color: #1F2B42;
    color: #5E7094;
    border-color: #26344F;
}

QPushButton#DangerButton {
    background-color: #3A1B20;
    color: #FF8E99;
    border: 1px solid #6E2B35;
}

QPushButton#DangerButton:hover {
    background-color: #4D2128;
}

QTableWidget {
    background-color: #0F151E;
    alternate-background-color: #131A25;
    color: #E6EDF3;
    border: 1px solid #253042;
    border-radius: 8px;
    gridline-color: #202938;
    selection-background-color: #23375C;
}

QHeaderView::section {
    background-color: #18212E;
    color: #9BA7B4;
    border: none;
    border-bottom: 1px solid #253042;
    padding: 8px 10px;
    font-weight: 600;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #232E3F;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #4F7DF3;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QSlider::sub-page:horizontal {
    background: #7C5CFF;
    border-radius: 3px;
}

QCheckBox {
    color: #D2DCE6;
    spacing: 8px;
}

QStatusBar {
    background-color: #131922;
    color: #8B949E;
    border-top: 1px solid #242E3D;
}
"""


def make_nav_icon(kind: str, color: str = "#9BA7B4") -> QIcon:
    """Create crisp geometric monochrome icons for sidebar navigation."""
    pm = QPixmap(18, 18)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.7)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)

    if kind == "dashboard":
        painter.drawRoundedRect(2, 2, 6, 6, 1.5, 1.5)
        painter.drawRoundedRect(10, 2, 6, 6, 1.5, 1.5)
        painter.drawRoundedRect(2, 10, 6, 6, 1.5, 1.5)
        painter.drawRoundedRect(10, 10, 6, 6, 1.5, 1.5)
    elif kind == "profiles":
        painter.drawEllipse(6, 2, 6, 6)
        painter.drawArc(3, 10, 12, 10, 0, 180 * 16)
    elif kind == "studio":
        painter.drawRoundedRect(6, 2, 6, 9, 3, 3)
        painter.drawArc(4, 5, 10, 9, 180 * 16, 180 * 16)
        painter.drawLine(9, 14, 9, 16)
        painter.drawLine(6, 16, 12, 16)
    elif kind == "player":
        painter.drawEllipse(2, 2, 14, 14)
        painter.drawLine(7, 6, 12, 9)
        painter.drawLine(12, 9, 7, 12)
        painter.drawLine(7, 6, 7, 12)
    elif kind == "history":
        painter.drawEllipse(2, 2, 14, 14)
        painter.drawLine(9, 5, 9, 9)
        painter.drawLine(9, 9, 12, 11)
    elif kind == "settings":
        painter.drawEllipse(6, 6, 6, 6)
        for angle_pt in ((9, 2), (9, 15), (2, 9), (15, 9)):
            painter.drawPoint(angle_pt[0], angle_pt[1])
        painter.drawEllipse(3, 3, 12, 12)

    painter.end()
    return QIcon(pm)
