import copy
import os

from PySide6 import QtWidgets, QtCore, QtGui

from . import build_step_options
from ....core.utilities import build_utilities as buildU
from ....core.utilities import guide_utilities as guideU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(build_step_options)
reload(buildU)
reload(guideU)
reload(sceneU)

# Steps exporting one file per rig data: their Export button has a rig data menu.
RIG_DATA_EXPORT_STEPS = ("guides",)

STATUS_COLORS = {
    "idle": "#888", "running": "#e0c058", "ok": "#5fd68a", "warning": "#e0a030", "error": "#e05555", "skipped": "#888"
}
STATUS_SYMBOLS = {"idle": "", "running": "...", "ok": "✓", "warning": "!", "error": "✗", "skipped": "-"}

KIND_COLORS = {"data": "#7fb4e0", "rig": "#e0c058", "check": "#b49ae0", "clean": "#e08a7f", "script": "#7fe0b4", "code": "#7fe0b4"}

COLUMNS = ("Step", "Version / Options", "Files", "", "", "", "Status")


def _tool_button(text, tooltip, parent):
    button = QtWidgets.QToolButton(parent)
    button.setText(text)
    button.setToolTip(tooltip)
    button.setAutoRaise(True)
    button.setFixedWidth(22)
    return button


# ==========================================================
# BUILD STEP ROW
# ==========================================================

class BuildStepRow(QtCore.QObject):

    """
    One build step (dict of build_utilities.new_step): check | version + files (data steps) or option
    summary | Export (data) | Options | order (up / down / menu) | Run | status.

    Every widget is created as a child of 'widget_parent' (the grid of the steps panel): never shown
    as a separate window. apply_step() updates an existing row (no rebuild when a config is loaded).
    """

    runRequested = QtCore.Signal(str)
    exportRequested = QtCore.Signal(str)
    moveRequested = QtCore.Signal(str, int)         # id, -1 / +1
    moveToPhaseRequested = QtCore.Signal(str, str)  # id, phase
    duplicateRequested = QtCore.Signal(str)
    copyAsCodeRequested = QtCore.Signal(str)        # id: new editable Python Code step from this base step
    removeRequested = QtCore.Signal(str)
    changed = QtCore.Signal()

    def __init__(self, step, folder_getter, widget_parent, parent=None):
        super().__init__(parent)

        self.id = step["id"]
        self.key = step["type"]
        self.info = buildU.step_info(self.key)
        self.folder_getter = folder_getter
        self.widget_parent = widget_parent
        self.problem_nodes = []                 # nodes of the last check (warning / error)
        self.cached_files = []                  # .json of the selected version (refresh_versions)

        self.build_widgets()
        self.apply_step(step)
        self.set_status("idle")

    def apply_step(self, step):
        """Values of the step dict on the row (no signal)."""

        self.label = step.get("label") or ""
        self.options = dict(buildU.default_options(self.key))
        self.options.update(copy.deepcopy(step.get("options") or {}))
        self.unchecked = set(step.get("unchecked") or [])                   # file names of the version left out
        self.extra = [path for path in step.get("extra") or [] if path]     # external .json (full paths)
        self.export_unchecked = set(step.get("export_unchecked") or [])     # rig data NOT exported (guides)

        self.checkbox.blockSignals(True)
        self.checkbox.setChecked(bool(step.get("enabled", True)))
        self.checkbox.blockSignals(False)

        self.refresh_versions(select=step.get("version") or buildU.LATEST)
        self.update_export_tooltip()
        self.update_label()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def is_data(self):
        return self.info["kind"] == "data"

    def build_widgets(self):

        parent = self.widget_parent

        self.checkbox = QtWidgets.QCheckBox(parent)
        self.checkbox.setStyleSheet(f"QCheckBox {{ font-weight: bold; color: {KIND_COLORS.get(self.info['kind'], '#ddd')}; }}")
        self.checkbox.toggled.connect(lambda state: self.changed.emit())

        # Version + files (data) / summary of the options (others)
        if self.is_data():
            self.version_combo = QtWidgets.QComboBox(parent)
            self.version_combo.setMinimumWidth(110)
            self.version_combo.currentIndexChanged.connect(lambda index: self.version_changed())

            self.files_button = QtWidgets.QToolButton(parent)
            self.files_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
            self.files_button.setMinimumWidth(100)
            self.files_menu = QtWidgets.QMenu(self.files_button)
            self.files_menu.aboutToShow.connect(lambda: self.build_files_menu())
            self.files_button.setMenu(self.files_menu)
            self.summary_label = None
        else:
            self.version_combo = None
            self.files_button = None
            self.summary_label = QtWidgets.QLabel(parent)
            self.summary_label.setStyleSheet("color: #8a8a8a;")
            self.summary_label.setMinimumWidth(110)

        # Export (data)
        if self.key in RIG_DATA_EXPORT_STEPS:
            # Click = export, arrow = choose the rig data exported (one file each in the version).
            self.export_button = QtWidgets.QToolButton(parent)
            self.export_button.setText("Export")
            self.export_button.setPopupMode(QtWidgets.QToolButton.MenuButtonPopup)
            self.export_menu = QtWidgets.QMenu(self.export_button)
            self.export_menu.aboutToShow.connect(lambda: self.build_export_menu())
            self.export_button.setMenu(self.export_menu)
        elif buildU.can_export(self.key):
            self.export_button = QtWidgets.QPushButton("Export", parent)
            self.export_button.setToolTip("Exporte la scène dans une NOUVELLE version de cette étape.")
            self.export_menu = None
        else:
            self.export_button = None
            self.export_menu = None

        if self.export_button:
            self.export_button.clicked.connect(lambda: self.exportRequested.emit(self.id))

        # Options
        self.options_button = QtWidgets.QPushButton("⚙", parent)
        self.options_button.setFixedWidth(28)
        self.options_button.setToolTip(
            "Options et code de l'étape (code en lecture seule pour une étape de base : Copy as Python Code)"
            if not self.info["custom"] else "Options et code de l'étape (modifiable)"
        )
        self.options_button.clicked.connect(lambda: self.edit_options())

        # Order
        self.order_widget = QtWidgets.QWidget(parent)
        order = QtWidgets.QHBoxLayout(self.order_widget)
        order.setContentsMargins(0, 0, 0, 0)
        order.setSpacing(0)

        self.up_button = _tool_button("▲", "Monter (passe dans la phase d'avant en haut de la phase)", self.order_widget)
        self.up_button.clicked.connect(lambda: self.moveRequested.emit(self.id, -1))
        self.down_button = _tool_button("▼", "Descendre (passe dans la phase d'après en bas de la phase)", self.order_widget)
        self.down_button.clicked.connect(lambda: self.moveRequested.emit(self.id, 1))

        self.menu_button = _tool_button("⋮", "Déplacer, dupliquer, supprimer", self.order_widget)
        self.menu_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        self.row_menu = QtWidgets.QMenu(self.menu_button)
        self.row_menu.aboutToShow.connect(lambda: self.build_row_menu())
        self.menu_button.setMenu(self.row_menu)

        order.addWidget(self.up_button)
        order.addWidget(self.down_button)
        order.addWidget(self.menu_button)

        # Run / status
        self.run_button = QtWidgets.QPushButton("Run", parent)
        self.run_button.setToolTip("Lance seulement cette étape.")
        self.run_button.clicked.connect(lambda: self.runRequested.emit(self.id))

        self.status_label = QtWidgets.QLabel("", parent)
        self.status_label.setWordWrap(True)
        self.status_label.setMinimumWidth(180)

    def widgets(self):
        """One widget (or None) per column of COLUMNS. Data steps: version, files; others: summary over 2 columns."""

        middle = [self.version_combo, self.files_button] if self.is_data() else [self.summary_label, None]

        return [self.checkbox] + middle + [self.export_button, self.options_button, self.order_widget,
                                           self.run_button, self.status_label]

    def all_widgets(self):
        return [widget for widget in self.widgets() if widget is not None]

    def set_visible(self, state):
        for widget in self.all_widgets():
            widget.setVisible(state)

    def delete(self):
        # hide + deleteLater (setParent(None) would make each widget a top level window for a moment)
        for widget in self.all_widgets():
            widget.hide()
            widget.deleteLater()

        self.deleteLater()

    def update_label(self):
        label = buildU.step_label(self.to_step())
        custom = " (code modifiable)" if self.info["custom"] else " (code de base, lecture seule)"

        self.checkbox.setText(label)
        self.checkbox.setToolTip(f"{self.info['label']}{custom} - {self.info['description']}")
        self.update_summary()

    def update_summary(self):
        if not self.summary_label:
            return

        # Text given by the step class (summary() of the steps folder).
        try:
            text = buildU.step_summary(self.key, self.options)
        except Exception as error:
            text = f"options invalides ({error})"

        tooltip = self.options.get("path") or self.options.get("code") or ""

        self.summary_label.setText(text)
        self.summary_label.setToolTip(tooltip if isinstance(tooltip, str) else "")

    # ------------------------------------------------------
    # OPTIONS / MENU
    # ------------------------------------------------------

    def edit_options(self):
        dialog = build_step_options.BuildStepOptionsDialog(self.to_step(), self.folder(), self.options_button.window())

        if dialog.exec() != QtWidgets.QDialog.Accepted:
            return

        self.label = dialog.label()
        self.options.update(dialog.options())
        self.update_label()
        self.changed.emit()

        if dialog.copy_requested:
            self.copyAsCodeRequested.emit(self.id)

    def build_row_menu(self):
        menu = self.row_menu
        menu.clear()

        move = menu.addMenu("Move to phase")

        for phase, label, _ in buildU.PHASES:
            move.addAction(label).triggered.connect(lambda checked=False, p=phase: self.moveToPhaseRequested.emit(self.id, p))

        copy_code = menu.addAction("Copy as Python Code")
        copy_code.setToolTip("Nouvelle étape Python Code modifiable avec le code (et les options) de cette étape.")
        copy_code.setEnabled(not self.info["custom"])
        copy_code.triggered.connect(lambda: self.copyAsCodeRequested.emit(self.id))

        duplicate = menu.addAction("Duplicate")
        duplicate.setEnabled(not self.info["unique"])
        duplicate.triggered.connect(lambda: self.duplicateRequested.emit(self.id))

        select = menu.addAction(f"Select Problems ({len(self.problem_nodes)})")
        select.setEnabled(bool(self.problem_nodes))
        select.triggered.connect(lambda: sceneU.select(self.problem_nodes, check=True))

        menu.addSeparator()
        menu.addAction("Remove").triggered.connect(lambda: self.removeRequested.emit(self.id))

    # ------------------------------------------------------
    # VERSIONS
    # ------------------------------------------------------

    def folder(self):
        return self.folder_getter() or ""

    def version(self):
        return self.version_combo.currentData() if self.is_data() else None

    def refresh_versions(self, select=None):
        """Version combo: 'Latest (vNNN)' then every version, newest first. Selection kept."""

        if not self.is_data():
            return

        current = select or self.version() or buildU.LATEST
        folder = self.folder()
        versions = buildU.list_versions(folder, self.key) if folder else []
        latest = versions[-1] if versions else None

        self.version_combo.blockSignals(True)

        try:
            self.version_combo.clear()
            self.version_combo.addItem(f"Latest ({latest})" if latest else "Latest (none)", buildU.LATEST)

            for version in reversed(versions):
                self.version_combo.addItem(version, version)

            index = self.version_combo.findData(current)
            self.version_combo.setCurrentIndex(index if index != -1 else 0)
        finally:
            self.version_combo.blockSignals(False)

        self.version_files_changed()

    def version_changed(self):
        self.version_files_changed()
        self.changed.emit()

    def version_files_changed(self):
        """Read the files of the selected version once (cached), then tooltip + files button."""

        self.cached_files = buildU.list_version_files(self.folder(), self.key, self.version()) if self.folder() else []
        self.update_version_tooltip()
        self.update_files_button()

    def update_version_tooltip(self):
        info = buildU.version_info(self.folder(), self.key, self.version()) if self.folder() else {}

        if not info:
            self.version_combo.setToolTip("Aucune info de version.")
            return

        lines = [f"{info.get('version')}  -  {info.get('date', '')}", info.get("summary", "")]

        if info.get("comment"):
            lines.append(f"Comment : {info['comment']}")
        if info.get("scene"):
            lines.append(f"Scene : {info['scene']}")

        self.version_combo.setToolTip("\n".join(line for line in lines if line))

    # ------------------------------------------------------
    # FILES
    # ------------------------------------------------------

    def version_files(self):
        """.json of the selected version (cached by refresh_versions / version change)."""

        return list(self.cached_files)

    def files(self):
        """Checked .json of the version, then the external files."""

        if not self.is_data():
            return []

        files = [path for path in self.version_files() if os.path.basename(path) not in self.unchecked]
        return files + [path for path in self.extra if path not in files]

    def update_files_button(self):
        if not self.files_button:
            return

        files = self.files()
        total = len(self.cached_files) + len(self.extra)

        self.files_button.setText(f"{len(files)} / {total} file(s)")
        self.files_button.setToolTip("\n".join(files) if files else "Aucun fichier : Export ou Add Files...")

    def build_files_menu(self):
        """Checkable .json of the version, external files, add / open folder."""

        menu = self.files_menu
        menu.clear()

        version_files = self.version_files()
        directory = buildU.version_dir(self.folder(), self.key, self.version())

        if version_files:
            menu.addSection(os.path.basename(directory) if directory else "Version")

            for path in version_files:
                name = os.path.basename(path)
                action = menu.addAction(name)
                action.setCheckable(True)
                action.setChecked(name not in self.unchecked)
                action.toggled.connect(lambda state, n=name: self.set_file_checked(n, state))
        else:
            menu.addAction("Aucun .json dans cette version").setEnabled(False)

        if self.extra:
            menu.addSection("External")

            for path in self.extra:
                action = menu.addAction(f"Remove  {os.path.basename(path)}")
                action.setToolTip(path)
                action.triggered.connect(lambda checked=False, p=path: self.remove_extra(p))

        menu.addSeparator()
        menu.addAction("Add Files...").triggered.connect(lambda: self.add_extra())

        open_action = menu.addAction("Open Version Folder")
        open_action.setEnabled(bool(directory and os.path.isdir(directory)))
        open_action.triggered.connect(lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(directory)))

    def set_file_checked(self, name, state):
        if state:
            self.unchecked.discard(name)
        else:
            self.unchecked.add(name)

        self.update_files_button()
        self.changed.emit()

    def add_extra(self):
        cls = buildU.dataU.get_type(self.key)
        start = buildU.data_folder(self.folder()).import_dir(self.key) if buildU.is_initialized(self.folder()) else self.folder()

        paths, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self.files_button, f"{cls.LABEL} : .json", start, cls.file_filter()
        )

        for path in paths:
            if path not in self.extra:
                self.extra.append(path)

        if paths:
            self.update_files_button()
            self.changed.emit()

    def remove_extra(self, path):
        if path in self.extra:
            self.extra.remove(path)
            self.update_files_button()
            self.changed.emit()

    # ------------------------------------------------------
    # EXPORT RIG DATA (guides)
    # ------------------------------------------------------

    def export_rig_datas(self):
        """Rig data of the scene checked for the export (every one not unchecked)."""

        return [rig for rig in guideU.list_rig_data() if rig not in self.export_unchecked]

    def build_export_menu(self):
        """Checkable rig data of the scene + All / None."""

        menu = self.export_menu
        menu.clear()

        rigs = guideU.list_rig_data()

        if not rigs:
            menu.addAction("Aucun rig data dans la scène").setEnabled(False)
            return

        menu.addSection("Rig data à exporter")

        for rig in rigs:
            action = menu.addAction(rig)
            action.setCheckable(True)
            action.setChecked(rig not in self.export_unchecked)
            action.toggled.connect(lambda state, r=rig: self.set_rig_exported(r, state))

        menu.addSeparator()
        menu.addAction("All").triggered.connect(lambda: self.set_all_rigs_exported(True))
        menu.addAction("None").triggered.connect(lambda: self.set_all_rigs_exported(False))

    def set_rig_exported(self, rig, state):
        if state:
            self.export_unchecked.discard(rig)
        else:
            self.export_unchecked.add(rig)

        self.update_export_tooltip()
        self.changed.emit()

    def set_all_rigs_exported(self, state):
        if state:
            self.export_unchecked.clear()
        else:
            self.export_unchecked = set(guideU.list_rig_data())

        self.update_export_tooltip()
        self.changed.emit()

    def update_export_tooltip(self):
        if self.key not in RIG_DATA_EXPORT_STEPS:
            return

        scene_rigs = guideU.list_rig_data()
        rigs = [rig for rig in scene_rigs if rig not in self.export_unchecked]
        total = len(scene_rigs)

        self.export_button.setText(f"Export ({len(rigs)}/{total})" if total else "Export")
        self.export_button.setToolTip(
            "Nouvelle version : un fichier '<rig>.guides.json' par rig data coché.\n"
            "Flèche : choisir les rig data.\n\n" + ("\n".join(rigs) if rigs else "Aucun rig data coché.")
        )

    # ------------------------------------------------------
    # CONFIG / STATUS
    # ------------------------------------------------------

    def is_enabled(self):
        return self.checkbox.isChecked()

    def to_step(self):
        """Step dict (build_utilities.new_step format) of the row."""

        step = {
            "id": self.id,
            "type": self.key,
            "enabled": self.checkbox.isChecked(),
            "label": self.label,
            "options": copy.deepcopy(self.options),
        }

        if self.is_data():
            step.update(version=self.version(), unchecked=sorted(self.unchecked), extra=list(self.extra))

        if self.key in RIG_DATA_EXPORT_STEPS:
            step["export_unchecked"] = sorted(self.export_unchecked)

        return step

    def set_running(self, state):
        self.run_button.setEnabled(not state)

        for widget in (self.export_button, self.options_button, self.order_widget):
            if widget is not None:
                widget.setEnabled(not state)

    def set_status(self, state, text=""):
        self.status_label.setText(f"{STATUS_SYMBOLS[state]}  {text}".strip())
        self.status_label.setStyleSheet(f"color: {STATUS_COLORS[state]};")
        self.status_label.setToolTip(text)
