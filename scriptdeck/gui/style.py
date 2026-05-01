"""Application-wide QSS theme.

A single dark stylesheet applied at startup via ``QApplication.setStyleSheet``.
Kept as a constant so it's easy to override or tweak.
"""

from __future__ import annotations

THEME_QSS = """
* {
    font-family: -apple-system, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    color: #e6e6ea;
}

QMainWindow, QWidget {
    background-color: #1c1d22;
}

QSplitter::handle {
    background: #15161a;
    width: 1px;
}

#Sidebar, #EditorPanel {
    background-color: #232429;
    border: none;
}

#SidebarHeader, #EditorHeader {
    color: #9fa3ad;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 4px 2px 8px 2px;
}

#PageBar {
    background: transparent;
}

QTabBar::tab {
    background: #2b2d33;
    color: #c2c5cd;
    padding: 6px 14px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    border: 1px solid #2b2d33;
}

QTabBar::tab:selected {
    background: #3a3d46;
    color: #ffffff;
    border-color: #4a90e2;
}

QTabBar::tab:hover { background: #34373f; }

QPushButton {
    background-color: #2e3038;
    color: #e6e6ea;
    border: 1px solid #3a3d46;
    border-radius: 6px;
    padding: 6px 12px;
}

QPushButton:hover { background-color: #383b44; }
QPushButton:pressed { background-color: #2a2c33; }
QPushButton:disabled { color: #6a6d76; }

QPushButton#PrimaryButton {
    background-color: #4a90e2;
    border-color: #4a90e2;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#PrimaryButton:hover { background-color: #5b9eea; }
QPushButton#PrimaryButton:pressed { background-color: #3a7fcc; }

QPushButton#DangerButton {
    background-color: transparent;
    color: #e57373;
    border: 1px solid #523036;
}
QPushButton#DangerButton:hover {
    background-color: #3a2024;
    color: #ff8a80;
}

QPushButton#GhostButton {
    background-color: transparent;
    border: 1px solid #3a3d46;
}
QPushButton#GhostButton:hover { background-color: #2a2c33; }

QPushButton#KeyButton {
    background-color: #15161a;
    border: 2px solid #2a2c33;
    border-radius: 10px;
    padding: 0;
}
QPushButton#KeyButton:hover { border-color: #3d4150; }
QPushButton#KeyButton:checked {
    border-color: #4a90e2;
    background-color: #1c2230;
}

QPushButton#ProfileItem {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: left;
}
QPushButton#ProfileItem:hover { background-color: #2a2c33; }
QPushButton#ProfileItem:checked {
    background-color: #2e4258;
    border-color: #4a90e2;
    color: #ffffff;
}

QLineEdit, QTextEdit, QSpinBox, QComboBox {
    background-color: #15161a;
    color: #e6e6ea;
    border: 1px solid #2a2c33;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #4a90e2;
    selection-color: #ffffff;
}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus {
    border-color: #4a90e2;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView {
    background-color: #232429;
    color: #e6e6ea;
    border: 1px solid #3a3d46;
    selection-background-color: #4a90e2;
    selection-color: #ffffff;
    outline: 0;
}

QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px;
    border-radius: 4px;
    border: 1px solid #3a3d46;
    background: #15161a;
}
QCheckBox::indicator:checked { background: #4a90e2; border-color: #4a90e2; }

QSlider::groove:horizontal {
    height: 4px;
    background: #2a2c33;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #4a90e2;
    width: 14px; height: 14px;
    margin: -6px 0;
    border-radius: 7px;
}
QSlider::handle:horizontal:hover { background: #5b9eea; }

QStatusBar {
    background-color: #15161a;
    color: #9fa3ad;
    border-top: 1px solid #2a2c33;
}
QStatusBar QPushButton { padding: 3px 10px; font-size: 12px; }

QLabel#FieldLabel {
    color: #9fa3ad;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding-top: 4px;
}

QLabel#HintLabel {
    color: #8b8e96;
    background: #1a1b1f;
    border: 1px solid #2a2c33;
    border-radius: 6px;
    padding: 8px 10px;
}

QLabel#ImagePreview {
    background: #15161a;
    border: 1px dashed #3a3d46;
    border-radius: 6px;
    color: #5e6168;
    qproperty-alignment: AlignCenter;
}

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #3a3d46;
    border-radius: 5px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover { background: #4a4d56; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QToolTip {
    color: #e6e6ea;
    background-color: #2b2d33;
    border: 1px solid #3a3d46;
    padding: 4px 8px;
    border-radius: 4px;
}
"""
