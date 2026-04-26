"""Main Qt window: profile list, key grid, key editor, status bar."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStatusBar,
    QTabBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from scriptdeck.actions import (
    describe_actions as _describe_actions,
    list_scripts as _list_scripts,
    scripts_dir as _scripts_dir,
)
from scriptdeck.core import Profile, action_from_dict
from scriptdeck.core.models import Key, Page
from scriptdeck.core.store import ProfileStore
from scriptdeck.gui.action_form import build_action_form
from scriptdeck.gui.controller import DeviceController
from scriptdeck.gui.image_render import render_key_image

logger = logging.getLogger(__name__)


_TEXTAREA_HINTS = ("script", "command", "code", "body")


def _widget_for(python_type: str, field_name: str) -> str:
    """Map an action's declared param type to an action_form widget kind."""
    if python_type == "bool":
        return "checkbox"
    if python_type == "int":
        return "spinbox"
    if python_type == "str" and any(h in field_name.lower() for h in _TEXTAREA_HINTS):
        return "textedit"
    return "lineedit"  # str / float / list / unknown


def _normalize_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Flatten describe_actions() entries into the shape build_action_form expects.

    Source: {type_name, display_name, param_schema: {name: {type, default, options_source?}}}.
    Target: {type, label, fields: [{name, label, widget, default, _python_type, _options_source}]}.
    """
    type_name = entry["type_name"]
    fields: list[dict[str, Any]] = []
    for name, spec in entry["param_schema"].items():
        ptype = spec["type"]
        default = spec.get("default")
        if default is None:
            default = "" if ptype in {"str", "float"} else (0 if ptype == "int" else False)
        fields.append(
            {
                "name": name,
                "label": name.replace("_", " ").title(),
                "widget": _widget_for(ptype, name),
                "default": default,
                "_python_type": ptype,
                "_options_source": spec.get("options_source"),
            }
        )
    return {"type": type_name, "label": entry["display_name"], "fields": fields}


def _action_meta() -> list[dict[str, Any]]:
    """Return normalized action metadata for the GUI."""
    return [_normalize_entry(m) for m in _describe_actions()]


def _coerce_param(value: Any, python_type: str) -> Any:
    """Coerce a form-supplied value to the field's declared python type."""
    if python_type == "int":
        return int(value)
    if python_type == "float":
        return float(value) if value != "" else 0.0
    if python_type == "bool":
        return bool(value)
    return value  # str / unknown


def _action_type_label(action_type: str) -> str:
    for m in _action_meta():
        if m.get("type") == action_type:
            return str(m.get("label", action_type))
    return action_type


def _meta_for_type(action_type: str) -> dict[str, Any]:
    for m in _action_meta():
        if m.get("type") == action_type:
            return m
    return {"type": action_type, "label": action_type, "fields": []}


class MainWindow(QMainWindow):
    """Primary application window."""

    def __init__(
        self,
        controller: DeviceController,
        store: ProfileStore,
        profiles: list[Profile],
        active_profile_idx: int,
    ) -> None:
        super().__init__()
        self.setWindowTitle("ScriptDeck")
        self.resize(1200, 700)

        self._controller = controller
        self._store = store
        self._profiles = profiles
        self._active_profile_idx = active_profile_idx
        self._selected_key_idx: int | None = None

        # Ensure at least one profile exists
        if not self._profiles:
            layout = self._controller.device.layout
            self._profiles.append(
                ProfileStore.default_profile_for(layout, name="Default")
            )
            self._active_profile_idx = 0

        self._controller.switch_profile(self._profiles[self._active_profile_idx])

        # ---- Central splitter ----
        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.setCentralWidget(splitter)

        # Left: profile list
        self._profile_sidebar = self._build_profile_sidebar()
        splitter.addWidget(self._profile_sidebar)
        splitter.setStretchFactor(0, 0)

        # Center: pages + grid
        self._center_widget = self._build_center_widget()
        splitter.addWidget(self._center_widget)
        splitter.setStretchFactor(1, 1)

        # Right: key editor
        self._editor_widget = self._build_editor_widget()
        splitter.addWidget(self._editor_widget)
        splitter.setStretchFactor(2, 0)

        # ---- Status bar ----
        self._status = QStatusBar(self)
        self.setStatusBar(self._status)
        self._status.addWidget(QLabel(f"Device: {self._controller.device.name}"))
        scripts_btn = QPushButton("Scripts folder…", self)
        scripts_btn.clicked.connect(self._on_open_scripts_folder)
        self._status.addPermanentWidget(scripts_btn)
        reconnect_btn = QPushButton("Reconnect", self)
        reconnect_btn.clicked.connect(self._on_reconnect)
        self._status.addPermanentWidget(reconnect_btn)

        # Let actions reach back into us (SwitchProfileAction needs this).
        self._controller.switch_profile_callback = self.switch_profile_by_name

        self._refresh_profile_list()
        self._refresh_page_tabs()
        self._refresh_grid()

    # ------------------------------------------------------------------
    # Profile sidebar
    # ------------------------------------------------------------------
    def _build_profile_sidebar(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)

        layout.addWidget(QLabel("Profiles", w))

        self._profile_list = QTabWidget(w)
        self._profile_list.setTabPosition(QTabWidget.TabPosition.West)
        # Actually we want a list, not tabs. Use a simple list widget via
        # custom button list for simplicity.
        # Re-implement as a list of buttons inside a scroll area.
        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        self._profile_container = QWidget(scroll)
        self._profile_layout = QVBoxLayout(self._profile_container)
        self._profile_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self._profile_container)
        layout.addWidget(scroll)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Add", w)
        add_btn.clicked.connect(self._on_add_profile)
        ren_btn = QPushButton("Rename", w)
        ren_btn.clicked.connect(self._on_rename_profile)
        del_btn = QPushButton("Delete", w)
        del_btn.clicked.connect(self._on_delete_profile)
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(ren_btn)
        btn_layout.addWidget(del_btn)
        layout.addLayout(btn_layout)

        return w

    def _refresh_profile_list(self) -> None:
        # Clear existing buttons
        while self._profile_layout.count():
            item = self._profile_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for idx, prof in enumerate(self._profiles):
            btn = QPushButton(prof.name, self._profile_container)
            btn.setCheckable(True)
            btn.setChecked(idx == self._active_profile_idx)
            btn.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed,
            )

            def _clicked(_checked: bool, i: int = idx) -> None:
                self._switch_to_profile(i)

            btn.clicked.connect(_clicked)
            self._profile_layout.addWidget(btn)
        self._profile_layout.addStretch()

    def _switch_to_profile(self, idx: int) -> None:
        if idx < 0 or idx >= len(self._profiles):
            return
        self._active_profile_idx = idx
        self._controller.switch_profile(self._profiles[idx])
        self._refresh_profile_list()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._clear_editor()

    def _on_add_profile(self) -> None:
        name, ok = QInputDialog.getText(self, "New Profile", "Profile name:")
        if not ok or not name:
            return
        layout = self._controller.device.layout
        prof = ProfileStore.default_profile_for(layout, name=name)
        self._profiles.append(prof)
        self._active_profile_idx = len(self._profiles) - 1
        self._controller.switch_profile(prof)
        self._store.save(self._profiles, self._active_profile_idx)
        self._refresh_profile_list()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._clear_editor()

    def _on_rename_profile(self) -> None:
        if not self._profiles:
            return
        prof = self._profiles[self._active_profile_idx]
        name, ok = QInputDialog.getText(
            self, "Rename Profile", "New name:", text=prof.name
        )
        if not ok or not name:
            return
        prof.name = name
        self._store.save(self._profiles, self._active_profile_idx)
        self._refresh_profile_list()

    def _on_delete_profile(self) -> None:
        if len(self._profiles) <= 1:
            QMessageBox.warning(self, "Delete Profile", "Cannot delete the last profile.")
            return
        reply = QMessageBox.question(
            self,
            "Delete Profile",
            "Delete the current profile?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._profiles.pop(self._active_profile_idx)
        self._active_profile_idx = max(0, self._active_profile_idx - 1)
        self._controller.switch_profile(self._profiles[self._active_profile_idx])
        self._store.save(self._profiles, self._active_profile_idx)
        self._refresh_profile_list()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._clear_editor()

    # ------------------------------------------------------------------
    # Center: pages + grid
    # ------------------------------------------------------------------
    def _build_center_widget(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)

        # Page tabs row
        page_row = QHBoxLayout()
        self._page_tab_bar = QTabBar(w)
        self._page_tab_bar.setExpanding(False)
        self._page_tab_bar.currentChanged.connect(self._on_page_changed)
        page_row.addWidget(self._page_tab_bar)

        add_page_btn = QPushButton("+", w)
        add_page_btn.setFixedWidth(32)
        add_page_btn.setToolTip("Add page")
        add_page_btn.clicked.connect(self._on_add_page)
        page_row.addWidget(add_page_btn)

        del_page_btn = QPushButton("−", w)
        del_page_btn.setFixedWidth(32)
        del_page_btn.setToolTip("Delete page")
        del_page_btn.clicked.connect(self._on_delete_page)
        page_row.addWidget(del_page_btn)
        page_row.addStretch()
        layout.addLayout(page_row)

        # Key grid
        self._grid_widget = QWidget(w)
        self._grid_layout = QGridLayout(self._grid_widget)
        self._grid_layout.setSpacing(8)
        layout.addWidget(self._grid_widget, stretch=1)

        return w

    def _refresh_page_tabs(self) -> None:
        self._page_tab_bar.blockSignals(True)
        while self._page_tab_bar.count():
            self._page_tab_bar.removeTab(0)
        prof = self._profiles[self._active_profile_idx]
        for page in prof.pages:
            self._page_tab_bar.addTab(page.name)
        self._page_tab_bar.setCurrentIndex(prof.active_page)
        self._page_tab_bar.blockSignals(False)

    def _on_page_changed(self, index: int) -> None:
        if index < 0:
            return
        prof = self._profiles[self._active_profile_idx]
        prof.active_page = index
        self._controller.apply_profile()
        self._refresh_grid()
        self._clear_editor()

    def _on_add_page(self) -> None:
        prof = self._profiles[self._active_profile_idx]
        layout = self._controller.device.layout
        keys = [Key(index=i) for i in range(layout.key_count)]
        page = Page(name=f"Page {len(prof.pages) + 1}", keys=keys)
        prof.pages.append(page)
        prof.active_page = len(prof.pages) - 1
        self._store.save(self._profiles, self._active_profile_idx)
        self._refresh_page_tabs()
        self._controller.apply_profile()
        self._refresh_grid()
        self._clear_editor()

    def _on_delete_page(self) -> None:
        prof = self._profiles[self._active_profile_idx]
        if len(prof.pages) <= 1:
            QMessageBox.warning(self, "Delete Page", "Cannot delete the last page.")
            return
        reply = QMessageBox.question(
            self,
            "Delete Page",
            "Delete the current page?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        prof.pages.pop(prof.active_page)
        prof.active_page = max(0, prof.active_page - 1)
        self._store.save(self._profiles, self._active_profile_idx)
        self._refresh_page_tabs()
        self._controller.apply_profile()
        self._refresh_grid()
        self._clear_editor()

    def _refresh_grid(self) -> None:
        # Clear old buttons
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        prof = self._profiles[self._active_profile_idx]
        page = prof.current_page()
        layout = self._controller.device.layout
        cols = layout.cols

        self._grid_buttons: list[QPushButton] = []
        for idx in range(layout.key_count):
            btn = QPushButton(self._grid_widget)
            btn.setFixedSize(120, 120)
            btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            btn.setCheckable(True)

            key = page.key_at(idx)
            label = key.label if key else ""
            image_path = key.image_path if key else None
            png = render_key_image(layout, label, image_path)
            pixmap = QPixmap()
            pixmap.loadFromData(png)
            btn.setIcon(QIcon(pixmap))
            btn.setIconSize(btn.size() - btn.iconSize())

            def _clicked(_checked: bool, i: int = idx) -> None:
                self._select_key(i)

            btn.clicked.connect(_clicked)
            r, c = divmod(idx, cols)
            self._grid_layout.addWidget(btn, r, c)
            self._grid_buttons.append(btn)

        # Fix icon sizes consistently
        for btn in self._grid_buttons:
            btn.setIconSize(btn.size() - btn.iconSize())

    def _select_key(self, idx: int) -> None:
        self._selected_key_idx = idx
        for i, btn in enumerate(self._grid_buttons):
            btn.setChecked(i == idx)
        self._load_editor_from_key(idx)

    # ------------------------------------------------------------------
    # Right: key editor
    # ------------------------------------------------------------------
    def _build_editor_widget(self) -> QWidget:
        w = QWidget(self)
        w.setMinimumWidth(280)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(8, 8, 8, 8)

        layout.addWidget(QLabel("Key Editor", w))

        # Label
        self._edit_label = QLineEdit(w)
        layout.addWidget(QLabel("Label:", w))
        layout.addWidget(self._edit_label)

        # Image path
        img_row = QHBoxLayout()
        self._edit_image = QLineEdit(w)
        img_row.addWidget(self._edit_image)
        img_btn = QPushButton("Browse…", w)
        img_btn.clicked.connect(self._on_browse_image)
        img_row.addWidget(img_btn)
        layout.addWidget(QLabel("Image:", w))
        layout.addLayout(img_row)

        # Action type
        layout.addWidget(QLabel("Action type:", w))
        self._edit_action_type = QComboBox(w)
        self._action_meta_list = _action_meta()
        for m in self._action_meta_list:
            self._edit_action_type.addItem(
                str(m.get("label", m.get("type", ""))),
                m.get("type", ""),
            )
        self._edit_action_type.currentIndexChanged.connect(self._on_action_type_changed)
        layout.addWidget(self._edit_action_type)

        # Dynamic params form
        self._edit_form_container = QWidget(w)
        self._edit_form_layout = QVBoxLayout(self._edit_form_container)
        self._edit_form_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._edit_form_container)

        self._edit_form_widget: QWidget | None = None
        self._edit_form_getter: Callable[[], dict[str, Any]] | None = None

        apply_btn = QPushButton("Apply", w)
        apply_btn.clicked.connect(self._on_apply_key)
        layout.addWidget(apply_btn)
        layout.addStretch()

        return w

    def _on_browse_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Key Image",
            self._edit_image.text() or "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if path:
            self._edit_image.setText(path)

    def _on_action_type_changed(self, _index: int) -> None:
        self._rebuild_action_form()

    def _resolve_dynamic_options(self, meta: dict[str, Any]) -> dict[str, Any]:
        """Walk meta fields, replacing any `_options_source` with a live combobox."""
        new_fields: list[dict[str, Any]] = []
        for f in meta.get("fields", []):
            f = dict(f)
            src = f.get("_options_source")
            if src == "scripts":
                f["options"] = _list_scripts()
                f["widget"] = "combobox"
            elif src == "profiles":
                f["options"] = [p.name for p in self._profiles]
                f["widget"] = "combobox"
            new_fields.append(f)
        return {**meta, "fields": new_fields}

    def _rebuild_action_form(self, initial_values: dict[str, Any] | None = None) -> None:
        # Clear old form
        while self._edit_form_layout.count():
            item = self._edit_form_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._edit_form_widget = None
        self._edit_form_getter = None

        action_type = self._edit_action_type.currentData()
        meta = self._resolve_dynamic_options(_meta_for_type(action_type))
        widget, getter = build_action_form(
            self._edit_form_container, meta, initial_values=initial_values
        )
        self._edit_form_widget = widget
        self._edit_form_getter = getter
        self._edit_form_layout.addWidget(widget)

        hint = self._action_hint(action_type)
        if hint is not None:
            self._edit_form_layout.addWidget(hint)

    def _action_hint(self, action_type: str) -> QLabel | None:
        """Build a contextual help label shown beneath the action params form."""
        if action_type == "run_script":
            path = _scripts_dir()
            if not _list_scripts():
                text = (
                    "<b>No scripts yet.</b><br>"
                    "Drop an executable file into:<br>"
                    f"<code>{path}</code><br>"
                    "<small>The shebang line decides the interpreter — e.g. "
                    "<code>#!/bin/bash</code>, "
                    "<code>#!/usr/bin/env python3</code>, "
                    "<code>#!/usr/bin/osascript</code>. The file is auto-chmod +x "
                    "before running. Use the <i>Scripts folder…</i> button below "
                    "to open the directory in Finder.</small>"
                )
            else:
                text = (
                    f"<small>Reading scripts from <code>{path}</code>. "
                    "The shebang line decides the interpreter; the file is "
                    "auto-chmod +x before running.</small>"
                )
        elif action_type == "switch_profile":
            if len(self._profiles) <= 1:
                text = (
                    "<b>Only one profile.</b><br>"
                    "<small>Add more profiles in the sidebar (left), then point "
                    "this key at one to switch profiles on press.</small>"
                )
            else:
                text = (
                    "<small>Pressing this key will switch the active profile to "
                    "the one selected above.</small>"
                )
        else:
            return None

        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setStyleSheet("color: gray; padding: 4px 0;")
        return label

    def _load_editor_from_key(self, idx: int) -> None:
        prof = self._profiles[self._active_profile_idx]
        page = prof.current_page()
        key = page.key_at(idx)
        if key is None:
            key = Key(index=idx)

        self._edit_label.setText(key.label)
        self._edit_image.setText(str(key.image_path) if key.image_path else "")

        # Action type
        action_type = ""
        if key.action is not None:
            action_type = key.action.type_name
        type_idx = self._edit_action_type.findData(action_type)
        if type_idx >= 0:
            self._edit_action_type.setCurrentIndex(type_idx)
        else:
            self._edit_action_type.setCurrentIndex(0)

        params: dict[str, Any] = {}
        if key.action is not None:
            try:
                params = key.action._params()
            except Exception:  # noqa: BLE001
                params = {}
        self._rebuild_action_form(initial_values=params)

    def _clear_editor(self) -> None:
        self._selected_key_idx = None
        self._edit_label.clear()
        self._edit_image.clear()
        self._edit_action_type.setCurrentIndex(0)
        self._rebuild_action_form()
        for btn in self._grid_buttons:
            btn.setChecked(False)

    def _on_apply_key(self) -> None:
        if self._selected_key_idx is None:
            return
        idx = self._selected_key_idx

        label = self._edit_label.text()
        image_text = self._edit_image.text()
        image_path = Path(image_text) if image_text else None

        action_type = self._edit_action_type.currentData()
        action = None
        if action_type and self._edit_form_getter is not None:
            params = self._edit_form_getter()
            type_meta = _meta_for_type(action_type)
            type_by_name = {
                str(f["name"]): str(f.get("_python_type", "str"))
                for f in type_meta.get("fields", [])
            }
            coerced = {k: _coerce_param(v, type_by_name.get(k, "str")) for k, v in params.items()}
            action_dict: dict[str, Any] = {"type": action_type, **coerced}
            try:
                action = action_from_dict(action_dict)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.critical(
                    self,
                    "Action Error",
                    f"Failed to build action: {exc}",
                )
                return

        key = Key(index=idx, label=label, image_path=image_path, action=action)
        self._controller.set_key(key)

        # Persist profiles
        self._store.save(self._profiles, self._active_profile_idx)

        # Refresh the specific button icon
        if 0 <= idx < len(self._grid_buttons):
            png = render_key_image(
                self._controller.device.layout, label, image_path
            )
            pixmap = QPixmap()
            pixmap.loadFromData(png)
            self._grid_buttons[idx].setIcon(QIcon(pixmap))

    # ------------------------------------------------------------------
    # Reconnect
    # ------------------------------------------------------------------
    def _on_reconnect(self) -> None:
        self._controller.detach()
        try:
            if not self._controller.device.is_connected:
                self._controller.device.connect()
            self._controller.attach()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Reconnect failed", str(exc))
            logger.exception("Reconnect failed")

    # ------------------------------------------------------------------
    # Open scripts folder in Finder
    # ------------------------------------------------------------------
    def _on_open_scripts_folder(self) -> None:
        import subprocess
        subprocess.Popen(["open", str(_scripts_dir())])

    # ------------------------------------------------------------------
    # Action-driven profile switch (called from worker thread)
    # ------------------------------------------------------------------
    def switch_profile_by_name(self, name: str) -> None:
        """Schedule a profile switch on the GUI thread."""
        QTimer.singleShot(0, lambda: self._switch_profile_by_name_impl(name))

    def _switch_profile_by_name_impl(self, name: str) -> None:
        for i, p in enumerate(self._profiles):
            if p.name == name:
                self._switch_to_profile(i)
                return
        logger.warning("switch_profile: no profile named %r", name)

    # ------------------------------------------------------------------
    # Close event
    # ------------------------------------------------------------------
    def closeEvent(self, event: Any) -> None:
        self._controller.detach()
        event.accept()
