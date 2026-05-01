"""Main Qt window: profile list, key grid, key editor, status bar."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
    QStatusBar,
    QTabBar,
    QVBoxLayout,
    QWidget,
)

from scriptdeck.actions import describe_actions as _describe_actions
from scriptdeck.actions import list_scripts as _list_scripts
from scriptdeck.actions import scripts_dir as _scripts_dir
from scriptdeck.core import Profile, action_from_dict
from scriptdeck.core.models import Key, Page
from scriptdeck.core.store import ProfileStore
from scriptdeck.gui.action_form import build_action_form
from scriptdeck.gui.controller import DeviceController
from scriptdeck.gui.image_render import image_to_png_bytes, render_key_image

logger = logging.getLogger(__name__)


_TEXTAREA_HINTS = ("script", "command", "code", "body")
_KEY_BUTTON_PX = 112
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


def _widget_for(python_type: str, field_name: str) -> str:
    if python_type == "bool":
        return "checkbox"
    if python_type == "int":
        return "spinbox"
    if python_type == "str" and any(h in field_name.lower() for h in _TEXTAREA_HINTS):
        return "textedit"
    return "lineedit"


def _normalize_entry(entry: dict[str, Any]) -> dict[str, Any]:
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
    return [_normalize_entry(m) for m in _describe_actions()]


def _coerce_param(value: Any, python_type: str) -> Any:
    if python_type == "int":
        return int(value)
    if python_type == "float":
        return float(value) if value != "" else 0.0
    if python_type == "bool":
        return bool(value)
    return value


def _meta_for_type(action_type: str) -> dict[str, Any]:
    for m in _action_meta():
        if m.get("type") == action_type:
            return m
    return {"type": action_type, "label": action_type, "fields": []}


class _KeyButton(QPushButton):
    """Square key tile that accepts dropped image files and emits a context menu."""

    def __init__(
        self,
        index: int,
        on_click: Callable[[int], None],
        on_drop_image: Callable[[int, Path], None],
        on_context_menu: Callable[[int, QPushButton], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._index = index
        self._on_drop_image = on_drop_image
        self.setObjectName("KeyButton")
        self.setCheckable(True)
        self.setFixedSize(_KEY_BUTTON_PX, _KEY_BUTTON_PX)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setIconSize(QSize(_KEY_BUTTON_PX - 16, _KEY_BUTTON_PX - 16))
        self.setAcceptDrops(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.clicked.connect(lambda _checked: on_click(self._index))
        self.customContextMenuRequested.connect(
            lambda _pos, b=self, i=self._index: on_context_menu(i, b)
        )

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        md = event.mimeData()
        if md.hasUrls() and any(
            Path(u.toLocalFile()).suffix.lower() in _IMAGE_EXTS
            for u in md.urls()
            if u.isLocalFile()
        ):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue
            p = Path(url.toLocalFile())
            if p.suffix.lower() in _IMAGE_EXTS:
                self._on_drop_image(self._index, p)
                event.acceptProposedAction()
                return
        event.ignore()


class MainWindow(QMainWindow):
    """Primary application window."""

    _request_switch_profile = pyqtSignal(str)
    _device_connection_changed = pyqtSignal(bool)

    def __init__(
        self,
        controller: DeviceController,
        store: ProfileStore,
        profiles: list[Profile],
        active_profile_idx: int,
    ) -> None:
        super().__init__()
        self.setWindowTitle("ScriptDeck")
        self.resize(1240, 760)

        self._controller = controller
        self._store = store
        self._profiles = profiles
        self._active_profile_idx = active_profile_idx
        self._selected_key_idx: int | None = None
        self._grid_buttons: list[_KeyButton] = []
        self._profile_buttons: list[QPushButton] = []

        if not self._profiles:
            self._profiles.append(
                ProfileStore.default_profile_for(
                    self._controller.device.layout, name="Default"
                )
            )
            self._active_profile_idx = 0

        self._controller.switch_profile(self._profiles[self._active_profile_idx])

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.setChildrenCollapsible(False)
        self.setCentralWidget(splitter)

        splitter.addWidget(self._build_profile_sidebar())
        splitter.addWidget(self._build_center_widget())
        splitter.addWidget(self._build_editor_widget())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([220, 720, 320])

        self._build_status_bar()

        # Use a queued signal so worker-thread actions can safely request a
        # profile switch (Qt marshals the call onto the GUI thread).
        self._request_switch_profile.connect(  # type: ignore[call-arg]
            self._switch_profile_by_name_impl,
            Qt.ConnectionType.QueuedConnection,
        )
        self._device_connection_changed.connect(  # type: ignore[call-arg]
            self._on_device_connection_change_impl,
            Qt.ConnectionType.QueuedConnection,
        )
        self._controller.switch_profile_callback = self._request_switch_profile.emit

        self._refresh_profile_list()
        self._refresh_page_tabs()
        self._refresh_grid()
        self._clear_editor()

    # ------------------------------------------------------------------
    # Profile sidebar
    # ------------------------------------------------------------------
    def _build_profile_sidebar(self) -> QWidget:
        w = QWidget(self)
        w.setObjectName("Sidebar")
        w.setMinimumWidth(200)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(6)

        header = QLabel("Profiles", w)
        header.setObjectName("SidebarHeader")
        layout.addWidget(header)

        scroll = QScrollArea(w)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._profile_container = QWidget(scroll)
        self._profile_layout = QVBoxLayout(self._profile_container)
        self._profile_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._profile_layout.setContentsMargins(0, 0, 0, 0)
        self._profile_layout.setSpacing(2)
        scroll.setWidget(self._profile_container)
        layout.addWidget(scroll, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        for label, slot, name in (
            ("Add", self._on_add_profile, "PrimaryButton"),
            ("Rename", self._on_rename_profile, "GhostButton"),
            ("Delete", self._on_delete_profile, "DangerButton"),
        ):
            btn = QPushButton(label, w)
            btn.setObjectName(name)
            btn.clicked.connect(slot)
            btn_row.addWidget(btn)
        layout.addLayout(btn_row)
        return w

    def _refresh_profile_list(self) -> None:
        while self._profile_layout.count():
            item = self._profile_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._profile_buttons = []

        for idx, prof in enumerate(self._profiles):
            btn = QPushButton(prof.name, self._profile_container)
            btn.setObjectName("ProfileItem")
            btn.setCheckable(True)
            btn.setChecked(idx == self._active_profile_idx)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda _c, i=idx: self._switch_to_profile(i))
            self._profile_layout.addWidget(btn)
            self._profile_buttons.append(btn)
        self._profile_layout.addStretch()

    def _switch_to_profile(self, idx: int) -> None:
        if not 0 <= idx < len(self._profiles):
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
        prof = ProfileStore.default_profile_for(self._controller.device.layout, name=name)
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
        name, ok = QInputDialog.getText(self, "Rename Profile", "New name:", text=prof.name)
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
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        page_row = QHBoxLayout()
        page_row.setSpacing(6)
        self._page_tab_bar = QTabBar(w)
        self._page_tab_bar.setObjectName("PageBar")
        self._page_tab_bar.setExpanding(False)
        self._page_tab_bar.setDrawBase(False)
        self._page_tab_bar.currentChanged.connect(self._on_page_changed)
        page_row.addWidget(self._page_tab_bar)

        add_page_btn = QPushButton("+", w)
        add_page_btn.setObjectName("GhostButton")
        add_page_btn.setFixedWidth(32)
        add_page_btn.setToolTip("Add page")
        add_page_btn.clicked.connect(self._on_add_page)
        page_row.addWidget(add_page_btn)

        del_page_btn = QPushButton("−", w)
        del_page_btn.setObjectName("GhostButton")
        del_page_btn.setFixedWidth(32)
        del_page_btn.setToolTip("Delete page")
        del_page_btn.clicked.connect(self._on_delete_page)
        page_row.addWidget(del_page_btn)
        page_row.addStretch()
        layout.addLayout(page_row)

        self._grid_widget = QWidget(w)
        self._grid_layout = QGridLayout(self._grid_widget)
        self._grid_layout.setSpacing(12)
        self._grid_layout.setContentsMargins(0, 0, 0, 0)
        grid_wrap = QHBoxLayout()
        grid_wrap.addStretch()
        grid_wrap.addWidget(self._grid_widget, alignment=Qt.AlignmentFlag.AlignTop)
        grid_wrap.addStretch()
        layout.addLayout(grid_wrap, stretch=1)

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
        keys = [Key(index=i) for i in range(self._controller.device.layout.key_count)]
        prof.pages.append(Page(name=f"Page {len(prof.pages) + 1}", keys=keys))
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
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._grid_buttons = []

        prof = self._profiles[self._active_profile_idx]
        page = prof.current_page()
        layout = self._controller.device.layout

        for idx in range(layout.key_count):
            btn = _KeyButton(
                index=idx,
                on_click=self._select_key,
                on_drop_image=self._on_image_dropped_on_key,
                on_context_menu=self._show_key_context_menu,
                parent=self._grid_widget,
            )
            self._set_key_button_icon(btn, page.key_at(idx))
            r, c = divmod(idx, layout.cols)
            self._grid_layout.addWidget(btn, r, c)
            self._grid_buttons.append(btn)

    def _set_key_button_icon(self, btn: _KeyButton, key: Key | None) -> None:
        layout = self._controller.device.layout
        label = key.label if key else ""
        image_path = key.image_path if key else None
        img = render_key_image(layout, label, image_path)
        pixmap = QPixmap()
        pixmap.loadFromData(image_to_png_bytes(img))
        btn.setIcon(QIcon(pixmap))

    def _select_key(self, idx: int) -> None:
        self._selected_key_idx = idx
        for i, btn in enumerate(self._grid_buttons):
            btn.setChecked(i == idx)
        self._load_editor_from_key(idx)

    def _on_image_dropped_on_key(self, idx: int, path: Path) -> None:
        self._select_key(idx)
        self._edit_image.setText(str(path))
        self._update_image_preview(path)
        self._on_apply_key()

    def _show_key_context_menu(self, idx: int, btn: QPushButton) -> None:
        menu = QMenu(self)
        clear_action = QAction("Clear key", menu)
        clear_action.triggered.connect(lambda: self._clear_key(idx))
        menu.addAction(clear_action)
        menu.exec(btn.mapToGlobal(btn.rect().center()))

    def _clear_key(self, idx: int) -> None:
        self._controller.set_key(Key(index=idx))
        self._store.save(self._profiles, self._active_profile_idx)
        if 0 <= idx < len(self._grid_buttons):
            self._set_key_button_icon(self._grid_buttons[idx], Key(index=idx))
        if self._selected_key_idx == idx:
            self._load_editor_from_key(idx)

    # ------------------------------------------------------------------
    # Right: key editor
    # ------------------------------------------------------------------
    def _build_editor_widget(self) -> QWidget:
        w = QWidget(self)
        w.setObjectName("EditorPanel")
        w.setMinimumWidth(300)
        outer = QVBoxLayout(w)
        outer.setContentsMargins(14, 14, 14, 14)
        outer.setSpacing(10)

        header = QLabel("Key Editor", w)
        header.setObjectName("EditorHeader")
        outer.addWidget(header)

        self._selected_label = QLabel("No key selected", w)
        self._selected_label.setStyleSheet("color: #6a6d76;")
        outer.addWidget(self._selected_label)

        self._build_editor_label_section(w, outer)
        self._build_editor_image_section(w, outer)
        self._build_editor_action_section(w, outer)

        outer.addStretch()
        self._build_editor_button_row(w, outer)
        return w

    def _build_editor_label_section(self, parent: QWidget, outer: QVBoxLayout) -> None:
        outer.addWidget(self._field_label("Label"))
        self._edit_label = QLineEdit(parent)
        self._edit_label.setPlaceholderText("Shown on the key")
        outer.addWidget(self._edit_label)

    def _build_editor_image_section(self, parent: QWidget, outer: QVBoxLayout) -> None:
        outer.addWidget(self._field_label("Image"))
        self._image_preview = QLabel("No image", parent)
        self._image_preview.setObjectName("ImagePreview")
        self._image_preview.setFixedHeight(96)
        outer.addWidget(self._image_preview)

        img_row = QHBoxLayout()
        img_row.setSpacing(6)
        self._edit_image = QLineEdit(parent)
        self._edit_image.setPlaceholderText("/path/to/image.png — or drag onto a key")
        self._edit_image.textChanged.connect(self._on_image_text_changed)
        img_row.addWidget(self._edit_image)
        img_btn = QPushButton("Browse…", parent)
        img_btn.setObjectName("GhostButton")
        img_btn.clicked.connect(self._on_browse_image)
        img_row.addWidget(img_btn)
        clear_img_btn = QPushButton("Clear", parent)
        clear_img_btn.setObjectName("GhostButton")
        clear_img_btn.clicked.connect(lambda: self._edit_image.setText(""))
        img_row.addWidget(clear_img_btn)
        outer.addLayout(img_row)

    def _build_editor_action_section(self, parent: QWidget, outer: QVBoxLayout) -> None:
        outer.addWidget(self._field_label("Action"))
        self._edit_action_type = QComboBox(parent)
        self._action_meta_list = _action_meta()
        for m in self._action_meta_list:
            self._edit_action_type.addItem(
                str(m.get("label", m.get("type", ""))),
                m.get("type", ""),
            )
        self._edit_action_type.currentIndexChanged.connect(self._on_action_type_changed)
        outer.addWidget(self._edit_action_type)

        self._edit_form_container = QWidget(parent)
        self._edit_form_layout = QVBoxLayout(self._edit_form_container)
        self._edit_form_layout.setContentsMargins(0, 0, 0, 0)
        self._edit_form_layout.setSpacing(6)
        outer.addWidget(self._edit_form_container)

        self._edit_form_widget: QWidget | None = None
        self._edit_form_getter: Callable[[], dict[str, Any]] | None = None

    def _build_editor_button_row(self, parent: QWidget, outer: QVBoxLayout) -> None:
        button_row = QHBoxLayout()
        button_row.setSpacing(6)
        self._apply_btn = QPushButton("Apply", parent)
        self._apply_btn.setObjectName("PrimaryButton")
        self._apply_btn.clicked.connect(self._on_apply_key)
        clear_key_btn = QPushButton("Clear key", parent)
        clear_key_btn.setObjectName("DangerButton")
        clear_key_btn.clicked.connect(self._on_clear_selected_key)
        button_row.addWidget(clear_key_btn)
        button_row.addStretch()
        button_row.addWidget(self._apply_btn)
        outer.addLayout(button_row)

    def _field_label(self, text: str) -> QLabel:
        label = QLabel(text, self)
        label.setObjectName("FieldLabel")
        return label

    def _on_browse_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Key Image",
            self._edit_image.text() or "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)",
        )
        if path:
            self._edit_image.setText(path)

    def _on_image_text_changed(self, text: str) -> None:
        self._update_image_preview(Path(text) if text else None)

    def _update_image_preview(self, path: Path | None) -> None:
        if not path or not path.exists():
            self._image_preview.setPixmap(QPixmap())
            self._image_preview.setText("No image" if not path else "Not found")
            return
        pm = QPixmap(str(path))
        if pm.isNull():
            self._image_preview.setText("Cannot read image")
            return
        scaled = pm.scaled(
            220,
            96,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._image_preview.setPixmap(scaled)
        self._image_preview.setText("")

    def _on_action_type_changed(self, _index: int) -> None:
        self._rebuild_action_form()

    def _resolve_dynamic_options(self, meta: dict[str, Any]) -> dict[str, Any]:
        new_fields: list[dict[str, Any]] = []
        for original in meta.get("fields", []):
            field = dict(original)
            src = field.get("_options_source")
            if src == "scripts":
                field["options"] = _list_scripts()
                field["widget"] = "combobox"
            elif src == "profiles":
                field["options"] = [p.name for p in self._profiles]
                field["widget"] = "combobox"
            new_fields.append(field)
        return {**meta, "fields": new_fields}

    def _rebuild_action_form(self, initial_values: dict[str, Any] | None = None) -> None:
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
        if action_type == "run_script":
            path = _scripts_dir()
            if not _list_scripts():
                text = (
                    "<b>No scripts yet.</b><br>"
                    "Drop an executable into:<br>"
                    f"<code>{path}</code><br>"
                    "<small>Shebang picks the interpreter — "
                    "<code>#!/bin/bash</code>, "
                    "<code>#!/usr/bin/env python3</code>, "
                    "<code>#!/usr/bin/osascript</code>. The file is "
                    "auto-chmod +x before running.</small>"
                )
            else:
                text = (
                    f"<small>Reading scripts from <code>{path}</code>. "
                    "Shebang decides the interpreter; auto-chmod +x before running.</small>"
                )
        elif action_type == "switch_profile":
            if len(self._profiles) <= 1:
                text = (
                    "<b>Only one profile.</b><br>"
                    "<small>Add more profiles in the sidebar, then point this key at one.</small>"
                )
            else:
                text = (
                    "<small>Pressing this key will switch the active profile to "
                    "the one selected above.</small>"
                )
        else:
            return None

        label = QLabel(text)
        label.setObjectName("HintLabel")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        return label

    def _load_editor_from_key(self, idx: int) -> None:
        prof = self._profiles[self._active_profile_idx]
        key = prof.current_page().key_at(idx) or Key(index=idx)

        self._selected_label.setText(f"Editing key #{idx}")
        self._selected_label.setStyleSheet("color: #c2c5cd;")
        self._apply_btn.setEnabled(True)

        self._edit_label.setText(key.label)
        self._edit_image.setText(str(key.image_path) if key.image_path else "")
        self._update_image_preview(key.image_path)

        action_type = key.action.type_name if key.action is not None else ""
        type_idx = self._edit_action_type.findData(action_type)
        self._edit_action_type.setCurrentIndex(type_idx if type_idx >= 0 else 0)

        params: dict[str, Any] = {}
        if key.action is not None:
            try:
                params = key.action._params()
            except Exception:  # noqa: BLE001
                params = {}
        self._rebuild_action_form(initial_values=params)

    def _clear_editor(self) -> None:
        self._selected_key_idx = None
        self._selected_label.setText("No key selected")
        self._selected_label.setStyleSheet("color: #6a6d76;")
        self._edit_label.clear()
        self._edit_image.clear()
        self._update_image_preview(None)
        self._edit_action_type.setCurrentIndex(0)
        self._rebuild_action_form()
        self._apply_btn.setEnabled(False)
        for btn in self._grid_buttons:
            btn.setChecked(False)

    def _on_clear_selected_key(self) -> None:
        if self._selected_key_idx is None:
            return
        self._clear_key(self._selected_key_idx)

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
            coerced = {
                k: _coerce_param(v, type_by_name.get(k, "str")) for k, v in params.items()
            }
            try:
                action = action_from_dict({"type": action_type, **coerced})
            except Exception as exc:  # noqa: BLE001
                QMessageBox.critical(self, "Action Error", f"Failed to build action: {exc}")
                return

        key = Key(index=idx, label=label, image_path=image_path, action=action)
        self._controller.set_key(key)
        self._store.save(self._profiles, self._active_profile_idx)

        if 0 <= idx < len(self._grid_buttons):
            self._set_key_button_icon(self._grid_buttons[idx], key)

        self._status_message(f"Saved key #{idx}", 2500)

    # ------------------------------------------------------------------
    # Status bar
    # ------------------------------------------------------------------
    def _build_status_bar(self) -> None:
        self._status = QStatusBar(self)
        self.setStatusBar(self._status)

        device = self._controller.device
        self._device_label = QLabel(f"Device: {device.name}")
        self._status.addWidget(self._device_label)

        if device.supports_brightness:
            brightness_label = QLabel("Brightness", self)
            self._status.addPermanentWidget(brightness_label)
            self._brightness_slider = QSlider(Qt.Orientation.Horizontal, self)
            self._brightness_slider.setRange(0, 100)
            self._brightness_slider.setValue(100)
            self._brightness_slider.setFixedWidth(120)
            self._brightness_slider.valueChanged.connect(self._on_brightness_changed)
            self._status.addPermanentWidget(self._brightness_slider)
        else:
            self._brightness_slider = None  # type: ignore[assignment]

        scripts_btn = QPushButton("Scripts folder…", self)
        scripts_btn.setObjectName("GhostButton")
        scripts_btn.clicked.connect(self._on_open_scripts_folder)
        self._status.addPermanentWidget(scripts_btn)

        reconnect_btn = QPushButton("Reconnect", self)
        reconnect_btn.setObjectName("GhostButton")
        reconnect_btn.clicked.connect(self._on_reconnect)
        self._status.addPermanentWidget(reconnect_btn)

        # Subscribe to runtime connection changes (no-op for adapters that
        # never report any).
        device.on_connection_change(self._on_device_connection_change_threadsafe)

    def _status_message(self, text: str, ms: int = 2000) -> None:
        self._status.showMessage(text, ms)

    def _on_brightness_changed(self, value: int) -> None:
        try:
            self._controller.device.set_brightness(value)
        except Exception:  # noqa: BLE001
            logger.exception("set_brightness failed")

    def _on_reconnect(self) -> None:
        self._controller.detach()
        try:
            if not self._controller.device.is_connected:
                self._controller.device.connect()
            self._controller.attach()
            self._status_message("Reconnected", 2000)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Reconnect failed", str(exc))
            logger.exception("Reconnect failed")

    def _on_open_scripts_folder(self) -> None:
        import subprocess
        subprocess.Popen(["open", str(_scripts_dir())])

    # ------------------------------------------------------------------
    # Action-driven profile switch (called from worker thread via signal)
    # ------------------------------------------------------------------
    def switch_profile_by_name(self, name: str) -> None:
        """Request a profile switch from any thread."""
        self._request_switch_profile.emit(name)

    def _switch_profile_by_name_impl(self, name: str) -> None:
        for i, p in enumerate(self._profiles):
            if p.name == name:
                self._switch_to_profile(i)
                return
        logger.warning("switch_profile: no profile named %r", name)

    # ------------------------------------------------------------------
    # Connection-change events from the device adapter (any thread)
    # ------------------------------------------------------------------
    def _on_device_connection_change_threadsafe(self, connected: bool) -> None:
        """Adapter-facing callback. Forwards via a queued signal."""
        self._device_connection_changed.emit(connected)

    def _on_device_connection_change_impl(self, connected: bool) -> None:
        if connected:
            self._device_label.setText(f"Device: {self._controller.device.name}")
            self._status_message("Device reconnected", 3000)
        else:
            self._device_label.setText(
                f"Device: {self._controller.device.name} — disconnected"
            )
            self._status_message("Device disconnected", 0)

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        self._controller.detach()
        event.accept()
