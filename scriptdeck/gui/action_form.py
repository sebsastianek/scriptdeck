"""Dynamically build a params form from action-type metadata."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

GetValuesCallable = Callable[[], dict[str, Any]]


def build_action_form(  # noqa: PLR0915
    parent: QWidget,
    action_type_meta: dict[str, Any],
    initial_values: dict[str, Any] | None = None,
) -> tuple[QWidget, GetValuesCallable]:
    """Build a widget + getter for the fields described by *action_type_meta*.

    *action_type_meta* is expected to contain a ``fields`` key that is a list
    of dicts with at least ``name``, ``label`` and ``widget`` keys.

    Supported widgets:
    - ``lineedit``   → QLineEdit
    - ``textedit``   → QTextEdit
    - ``spinbox``    → QSpinBox
    - ``checkbox``   → QCheckBox
    - ``combobox``   → QComboBox (supply ``options`` list)
    - ``filepath``   → QLineEdit + browse button

    The returned callable produces a dict mapping field ``name`` to current
    widget value.
    """
    container = QWidget(parent)
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)

    def _make_widget(  # noqa: PLR0911
        field: dict[str, Any],
        default: Any,
        row: QWidget,
    ) -> QWidget:
        widget_type = str(field.get("widget", "lineedit"))
        if widget_type == "lineedit":
            w = QLineEdit(row)
            w.setText(str(default))
            return w
        if widget_type == "textedit":
            w = QTextEdit(row)
            w.setPlainText(str(default))
            return w
        if widget_type == "spinbox":
            w = QSpinBox(row)
            w.setRange(
                int(field.get("min", -2147483648)),
                int(field.get("max", 2147483647)),
            )
            w.setValue(int(default) if default != "" else 0)
            return w
        if widget_type == "checkbox":
            w = QCheckBox(row)
            w.setChecked(bool(default))
            return w
        if widget_type == "combobox":
            w = QComboBox(row)
            for opt in field.get("options", []):
                w.addItem(str(opt))
            idx = w.findText(str(default))
            if idx >= 0:
                w.setCurrentIndex(idx)
            return w
        if widget_type == "filepath":
            w = QLineEdit(row)
            w.setText(str(default))
            btn = QPushButton("Browse…", row)

            def _browse(_checked: bool, edit: QLineEdit = w) -> None:
                path, _ = QFileDialog.getOpenFileName(
                    container,
                    "Select file",
                    edit.text() or "",
                )
                if path:
                    edit.setText(path)

            btn.clicked.connect(_browse)
            row_layout = row.layout()
            if row_layout is not None:
                row_layout.addWidget(w)
                row_layout.addWidget(btn)
            return w
        # Fallback
        w = QLineEdit(row)
        w.setText(str(default))
        return w

    widgets: dict[str, QWidget] = {}

    fields: list[dict[str, Any]] = action_type_meta.get("fields", [])
    for field in fields:
        name = str(field["name"])
        label_text = str(field.get("label", name))
        default = field.get("default", "")
        if initial_values is not None and name in initial_values:
            default = initial_values[name]

        row = QWidget(container)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.addWidget(QLabel(label_text + ":", row))

        w = _make_widget(field, default, row)
        if field.get("widget", "lineedit") != "filepath":
            row_layout.addWidget(w)

        widgets[name] = w
        layout.addWidget(row)

    layout.addStretch()

    def get_values() -> dict[str, Any]:
        result: dict[str, Any] = {}
        for field in fields:
            name = str(field["name"])
            w = widgets[name]
            widget_type = str(field.get("widget", "lineedit"))
            if widget_type in {"lineedit", "filepath"}:
                result[name] = w.text()  # type: ignore[union-attr]
            elif widget_type == "textedit":
                result[name] = w.toPlainText()  # type: ignore[union-attr]
            elif widget_type == "spinbox":
                result[name] = w.value()  # type: ignore[union-attr]
            elif widget_type == "checkbox":
                result[name] = w.isChecked()  # type: ignore[union-attr]
            elif widget_type == "combobox":
                result[name] = w.currentText()  # type: ignore[union-attr]
            else:
                result[name] = w.text()  # type: ignore[union-attr]
        return result

    return container, get_values
