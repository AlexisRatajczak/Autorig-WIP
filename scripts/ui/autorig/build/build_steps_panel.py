from PySide6 import QtWidgets, QtCore

from . import build_step_row
from ....core import log
from ....core.utilities import build_utilities as buildU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(build_step_row)
reload(log)
reload(buildU)
reload(sceneU)


PHASE_COLORS = {
    "import": "#4a6f8f", "prebuild": "#6f5a8f", "build": "#8f7a3a", "postbuild": "#3a8f6a", "clean": "#8f4a4a",
}


# ==========================================================
# PHASE HEADER
# ==========================================================

class BuildPhaseHeader(QtWidgets.QFrame):

    """Header of a main phase: collapse | phase check | description | + Add | Run Phase."""

    toggled = QtCore.Signal(bool)
    collapsedChanged = QtCore.Signal(bool)
    addRequested = QtCore.Signal(str)       # step type
    runRequested = QtCore.Signal()

    def __init__(self, phase, parent):
        super().__init__(parent)

        info = buildU.phase_info(phase)
        self.phase = phase
        self.collapsed = False
        self.unique_used = lambda key: None     # set by the panel: phase label using a unique type, or None

        self.setObjectName("phaseHeader")
        self.setStyleSheet(
            f"#phaseHeader {{ background: {PHASE_COLORS.get(phase, '#555')}; border-radius: 3px; }}"
            "#phaseHeader QLabel, #phaseHeader QCheckBox { background: transparent; }"
        )

        self.collapse_button = QtWidgets.QToolButton()
        self.collapse_button.setAutoRaise(True)
        self.collapse_button.setArrowType(QtCore.Qt.DownArrow)
        self.collapse_button.clicked.connect(lambda: self.set_collapsed(not self.collapsed, emit=True))

        self.checkbox = QtWidgets.QCheckBox(info["label"].upper())
        self.checkbox.setChecked(True)
        self.checkbox.setStyleSheet("font-weight: bold; font-size: 12px;")
        self.checkbox.setToolTip("Phase lancée par BUILD (décoché : toutes ses étapes sont sautées).")
        self.checkbox.toggled.connect(lambda state: self.toggled.emit(state))

        self.description = QtWidgets.QLabel(info["description"])
        self.description.setStyleSheet("color: #d8d8d8; font-size: 10px;")

        self.count_label = QtWidgets.QLabel("")
        self.count_label.setStyleSheet("color: #e8e8e8; font-size: 10px;")

        self.add_button = QtWidgets.QToolButton()
        self.add_button.setText("+ Add Step")
        self.add_button.setPopupMode(QtWidgets.QToolButton.InstantPopup)
        self.add_button.setToolTip("Ajoute une étape à la phase (étapes de base retirées, scripts custom).")
        self.add_menu = QtWidgets.QMenu(self.add_button)
        self.add_menu.aboutToShow.connect(lambda: self.build_add_menu())
        self.add_button.setMenu(self.add_menu)

        self.run_button = QtWidgets.QPushButton("Run Phase")
        self.run_button.setToolTip("Lance les étapes cochées de cette phase, dans l'ordre.")
        self.run_button.clicked.connect(lambda: self.runRequested.emit())

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(4, 3, 4, 3)
        layout.addWidget(self.collapse_button)
        layout.addWidget(self.checkbox)
        layout.addWidget(self.description)
        layout.addStretch()
        layout.addWidget(self.count_label)
        layout.addWidget(self.add_button)
        layout.addWidget(self.run_button)

    def set_collapsed(self, state, emit=False):
        self.collapsed = bool(state)
        self.collapse_button.setArrowType(QtCore.Qt.RightArrow if self.collapsed else QtCore.Qt.DownArrow)

        if emit:
            self.collapsedChanged.emit(self.collapsed)

    def set_count(self, checked, total):
        self.count_label.setText(f"{checked}/{total}")

    def build_add_menu(self):
        """Types of this phase, custom types, then the types of the other phases (submenu)."""

        menu = self.add_menu
        menu.clear()

        own, custom, others = [], [], []

        for key in buildU.addable_types(self.phase):
            phase = buildU.step_info(key)["phase"]

            if phase is None:
                custom.append(key)
            elif phase == self.phase:
                own.append(key)
            else:
                others.append(key)

        def add(target, key):
            info = buildU.step_info(key)
            used = self.unique_used(key) if info["unique"] else None
            action = target.addAction(info["label"] + (f"   (déjà dans {used})" if used else ""))
            action.setToolTip(info["description"])
            action.setEnabled(not used)
            action.triggered.connect(lambda checked=False, k=key: self.addRequested.emit(k))

        if own:
            menu.addSection(buildU.phase_info(self.phase)["label"])
            for key in own:
                add(menu, key)

        menu.addSection("Custom")
        for key in custom:
            add(menu, key)

        if others:
            sub = menu.addMenu("Autres phases")
            for key in others:
                add(sub, key)


# ==========================================================
# BUILD STEPS PANEL
# ==========================================================

class BuildStepsPanel(QtWidgets.QWidget):

    """
    The build in main phases (Import, PreBuild, Build, PostBuild, Clean), each an ordered list of steps
    (one BuildStepRow each), with custom steps and reordering, + the build bar: New scene first,
    Stop on error, export comment, Export All, BUILD, Reset / Save / Load Config.
    """

    configChanged = QtCore.Signal()
    exported = QtCore.Signal()                  # at least one export done
    rigDataBuilt = QtCore.Signal(object)        # rig data created by the guides step
    newSceneOpened = QtCore.Signal()
    saveConfigRequested = QtCore.Signal()
    loadConfigRequested = QtCore.Signal()

    def __init__(self, folder_getter, rig_data_getter, parent=None):
        super().__init__(parent)

        self.folder_getter = folder_getter
        self.rig_data_getter = rig_data_getter
        self.running = False
        self.ready = False

        self.rows = {}                                      # id -> BuildStepRow
        self.order = {phase: [] for phase in buildU.PHASE_KEYS}     # phase -> [id]
        self.collapsed = set()
        # Fold state of the phases: from the config at the first layout, then kept across refreshes.
        self.layout_loaded = False

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        # No step yet: the tab gives the layout once (set_config) at its initialization.

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        # Parent of every header / row widget (never shown as separate windows).
        self.steps_box = QtWidgets.QFrame(self)
        self.steps_box.setFrameShape(QtWidgets.QFrame.StyledPanel)

        self.headers = {phase: BuildPhaseHeader(phase, self.steps_box) for phase in buildU.PHASE_KEYS}
        self.empty_labels = {}

        for phase, header in self.headers.items():
            header.unique_used = self.unique_used

            label = QtWidgets.QLabel("Aucune étape : + Add Step", self.steps_box)
            label.setStyleSheet("color: #777; font-style: italic; padding-left: 24px;")
            self.empty_labels[phase] = label

        self.new_scene_checkbox = QtWidgets.QCheckBox("New scene first")
        self.new_scene_checkbox.setToolTip("Ouvre une scène vide avant le build (confirmation demandée).")
        self.stop_on_error_checkbox = QtWidgets.QCheckBox("Stop on error")
        self.stop_on_error_checkbox.setChecked(True)
        self.stop_on_error_checkbox.setToolTip("Une erreur arrête le build (un warning de check ne l'arrête pas).")

        self.comment_field = QtWidgets.QLineEdit()
        self.comment_field.setPlaceholderText("Commentaire de la prochaine version exportée (optionnel)")

        self.build_button = QtWidgets.QPushButton("BUILD")
        self.build_button.setMinimumHeight(40)
        self.build_button.setToolTip("Lance toutes les étapes cochées des phases cochées, dans l'ordre.")
        font = self.build_button.font()
        font.setPointSize(11)
        font.setBold(True)
        self.build_button.setFont(font)

        self.export_all_button = QtWidgets.QPushButton("Export All")
        self.export_all_button.setMinimumHeight(40)
        self.export_all_button.setToolTip("Nouvelle version pour toutes les étapes data cochées.")

        self.reload_button = QtWidgets.QPushButton("Reload Steps")
        self.reload_button.setToolTip("Relit le dossier scripts/steps (nouvelles étapes, code des étapes modifié).")
        self.reset_button = QtWidgets.QPushButton("Reset Steps")
        self.reset_button.setToolTip("Remet les phases et les étapes par défaut (les étapes custom sont supprimées).")
        self.save_config_button = QtWidgets.QPushButton("Save Config...")
        self.load_config_button = QtWidgets.QPushButton("Load Config...")

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # STEPS: one grid for every phase (aligned columns), filled by relayout()
        self.grid = QtWidgets.QGridLayout(self.steps_box)
        self.grid.setHorizontalSpacing(6)
        self.grid.setVerticalSpacing(5)

        self.column_labels = []

        for text in build_step_row.COLUMNS:
            label = QtWidgets.QLabel(text, self.steps_box)
            label.setStyleSheet("color: #9a9a9a; font-size: 10px; font-weight: bold;")
            self.column_labels.append(label)

        layout.addWidget(self.steps_box)

        # BUILD BAR
        options = QtWidgets.QHBoxLayout()
        options.addWidget(self.new_scene_checkbox)
        options.addWidget(self.stop_on_error_checkbox)
        options.addStretch()
        options.addWidget(self.reload_button)
        options.addWidget(self.reset_button)
        options.addWidget(self.load_config_button)
        options.addWidget(self.save_config_button)
        layout.addLayout(options)

        comment_row = QtWidgets.QHBoxLayout()
        comment_row.addWidget(QtWidgets.QLabel("Comment"))
        comment_row.addWidget(self.comment_field, 1)
        layout.addLayout(comment_row)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.export_all_button, 1)
        buttons.addWidget(self.build_button, 3)
        layout.addLayout(buttons)

    def create_connections(self):

        for phase, header in self.headers.items():
            header.toggled.connect(lambda state: self.layout_changed(relayout=False))
            header.collapsedChanged.connect(lambda state, p=phase: self.set_collapsed(p, state))
            header.addRequested.connect(lambda key, p=phase: self.add_step(p, key))
            header.runRequested.connect(lambda p=phase: self.run_phase(p))

        self.build_button.clicked.connect(lambda: self.build_all())
        self.export_all_button.clicked.connect(lambda: self.export_all())
        self.reload_button.clicked.connect(lambda: self.reload_steps())
        self.reset_button.clicked.connect(lambda: self.reset_layout())
        self.save_config_button.clicked.connect(lambda: self.saveConfigRequested.emit())
        self.load_config_button.clicked.connect(lambda: self.loadConfigRequested.emit())

    # ------------------------------------------------------
    # GRID
    # ------------------------------------------------------

    def relayout(self):
        """Refill the grid: column titles, then each phase header and its rows (hidden when collapsed)."""

        self.steps_box.setUpdatesEnabled(False)

        try:
            self._relayout()
        finally:
            self.steps_box.setUpdatesEnabled(True)

        self.update_counts()

    def _relayout(self):

        while self.grid.count():
            self.grid.takeAt(0)

        columns = len(build_step_row.COLUMNS)

        for column, label in enumerate(self.column_labels):
            self.grid.addWidget(label, 0, column)

        line = 1

        for phase in buildU.PHASE_KEYS:
            header = self.headers[phase]
            collapsed = phase in self.collapsed
            header.set_collapsed(collapsed)

            self.grid.addWidget(header, line, 0, 1, columns)
            line += 1

            ids = self.order[phase]
            empty = self.empty_labels[phase]

            if not ids:
                self.grid.addWidget(empty, line, 0, 1, columns)
                line += 1

            # Visibility set once the widget is in the grid (child of steps_box).
            empty.setVisible(not ids and not collapsed)

            for step_id in ids:
                row = self.rows[step_id]
                widgets = row.widgets()
                column = 0

                while column < columns:
                    widget = widgets[column]

                    if widget is None:
                        column += 1
                        continue

                    # Non data steps: the summary takes the version + files columns.
                    span = 2 if (widget is row.summary_label and row.summary_label is not None) else 1
                    self.grid.addWidget(widget, line, column, 1, span)
                    column += span

                row.set_visible(not collapsed)
                line += 1

        self.grid.setColumnStretch(columns - 1, 1)

    def update_counts(self):
        for phase, header in self.headers.items():
            ids = self.order[phase]
            header.set_count(sum(1 for step_id in ids if self.rows[step_id].is_enabled()), len(ids))

    def set_collapsed(self, phase, state):
        if state:
            self.collapsed.add(phase)
        else:
            self.collapsed.discard(phase)

        self.relayout()
        self.configChanged.emit()

    def layout_changed(self, relayout=True):
        if relayout:
            self.relayout()
        else:
            self.update_counts()

        self.configChanged.emit()

    # ------------------------------------------------------
    # ROWS
    # ------------------------------------------------------

    def create_row(self, step):
        row = build_step_row.BuildStepRow(step, self.folder, self.steps_box, self)

        row.runRequested.connect(lambda step_id: self.run_steps([step_id]))
        row.exportRequested.connect(lambda step_id: self.export_steps([step_id]))
        row.moveRequested.connect(lambda step_id, delta: self.move_step(step_id, delta))
        row.moveToPhaseRequested.connect(lambda step_id, phase: self.move_step_to_phase(step_id, phase))
        row.duplicateRequested.connect(lambda step_id: self.duplicate_step(step_id))
        row.copyAsCodeRequested.connect(lambda step_id: self.copy_as_code(step_id))
        row.removeRequested.connect(lambda step_id: self.remove_step(step_id))
        row.changed.connect(lambda: self.layout_changed(relayout=False))

        self.rows[row.id] = row
        row.set_running(self.running)

        return row

    def phase_of(self, step_id):
        for phase, ids in self.order.items():
            if step_id in ids:
                return phase

        return None

    def unique_used(self, key):
        """Label of the phase holding the unique step type 'key', or None."""

        for phase, ids in self.order.items():
            if any(self.rows[step_id].key == key for step_id in ids):
                return buildU.phase_info(phase)["label"]

        return None

    def add_step(self, phase, key, index=None, values=None):
        info = buildU.step_info(key)

        if info["unique"] and self.unique_used(key):
            log.warning(f"{info['label']} est déjà dans la phase {self.unique_used(key)}.")
            return None

        row = self.create_row(buildU.new_step(key, **(values or {})))
        ids = self.order[phase]
        ids.insert(len(ids) if index is None else index, row.id)

        self.collapsed.discard(phase)
        self.layout_changed()
        log.info(f"Build {buildU.phase_info(phase)['label']} : étape '{buildU.step_label(row.to_step())}' ajoutée.")

        if buildU.is_custom(key) and values is None:
            row.edit_options()

        return row

    def duplicate_step(self, step_id):
        row = self.rows[step_id]
        phase = self.phase_of(step_id)
        step = row.to_step()
        values = {"enabled": step["enabled"], "options": step["options"],
                  "label": f"{step['label']} copy" if step["label"] else ""}

        self.add_step(phase, row.key, index=self.order[phase].index(step_id) + 1, values=values)

    def copy_as_code(self, step_id):
        """
        New editable Python Code step right after the base step 'step_id', with its code and options
        (build_utilities.copy_as_code). The base step is unchecked (the copy replaces it), then the copy
        is opened to edit it.
        """

        row = self.rows.get(step_id)

        if not row or row.info["custom"]:
            return

        phase = self.phase_of(step_id)

        try:
            values = buildU.copy_as_code(row.to_step())
        except Exception as error:
            log.error(f"Copy as Python Code : {error}")
            return

        copy_row = self.add_step(phase, "code", index=self.order[phase].index(step_id) + 1, values=values)

        if copy_row is None:
            return

        row.checkbox.setChecked(False)
        log.info(f"'{buildU.step_label(row.to_step())}' copiée en Python Code (l'étape de base est décochée).")
        copy_row.edit_options()

    def remove_step(self, step_id):
        row = self.rows.get(step_id)

        if not row or self.running:
            return

        label = buildU.step_label(row.to_step())
        answer = QtWidgets.QMessageBox.question(self, "Remove Step", f"Retirer l'étape '{label}' du build ?")

        if answer != QtWidgets.QMessageBox.Yes:
            return

        self.order[self.phase_of(step_id)].remove(step_id)
        self.rows.pop(step_id).delete()
        self.layout_changed()

    def move_step(self, step_id, delta):
        """Move one place up / down; at the top / bottom of a phase, go to the previous / next phase."""

        phase = self.phase_of(step_id)
        ids = self.order[phase]
        index = ids.index(step_id) + delta

        if 0 <= index < len(ids):
            ids.insert(index, ids.pop(ids.index(step_id)))
        else:
            phase_index = buildU.PHASE_KEYS.index(phase) + (1 if delta > 0 else -1)

            if not 0 <= phase_index < len(buildU.PHASE_KEYS):
                return

            target = buildU.PHASE_KEYS[phase_index]
            ids.remove(step_id)
            self.order[target].insert(0 if delta > 0 else len(self.order[target]), step_id)
            self.collapsed.discard(target)

        self.layout_changed()

    def move_step_to_phase(self, step_id, phase):
        current = self.phase_of(step_id)

        if current == phase:
            return

        self.order[current].remove(step_id)
        self.order[phase].append(step_id)
        self.collapsed.discard(phase)
        self.layout_changed()

    def reload_steps(self):
        """Re-read the steps folder, then rebuild every row with the new classes (layout kept)."""

        if self.running:
            return

        config = self.get_config()

        try:
            steps = buildU.load_steps(reload_modules=True)
        except Exception as error:
            log.error(f"Reload Steps : {error}")
            return

        # New classes: rows rebuilt (same ids), not only updated.
        for row in self.rows.values():
            row.delete()
        self.rows = {}

        self.set_layout(config)
        self.configChanged.emit()
        log.success(f"Reload Steps : {len(steps)} type(s) d'étape ({', '.join(steps)}).")

    def reset_layout(self):
        answer = QtWidgets.QMessageBox.question(
            self, "Reset Steps", "Remettre les phases et les étapes par défaut ? (étapes custom supprimées)"
        )

        if answer == QtWidgets.QMessageBox.Yes:
            self.set_layout(buildU.default_layout())
            self.configChanged.emit()

    # ------------------------------------------------------
    # STATE / CONFIG
    # ------------------------------------------------------

    def folder(self):
        return self.folder_getter() or ""

    def set_ready(self, ready):
        """Steps / build / export enabled only for an initialized folder."""

        self.ready = bool(ready)
        self.steps_box.setEnabled(self.ready)

        if not self.running:
            self.build_button.setEnabled(self.ready)
            self.export_all_button.setEnabled(self.ready)

    def refresh_versions(self):
        """Versions of every data step + rig data count of the guides export (scene may have changed)."""

        for row in self.rows.values():
            row.refresh_versions()
            row.update_export_tooltip()

    def get_config(self):
        """Layout {"format", "phases": {phase: {"enabled", "collapsed", "steps": [step]}}}."""

        phases = {}

        for phase in buildU.PHASE_KEYS:
            phases[phase] = {
                "enabled": self.headers[phase].checkbox.isChecked(),
                "collapsed": phase in self.collapsed,
                "steps": [self.rows[step_id].to_step() for step_id in self.order[phase]],
            }

        return {"format": buildU.LAYOUT_FORMAT, "phases": phases}

    def set_config(self, steps):
        """Saved layout (or the old flat {step: config}): see build_utilities.normalize_layout."""

        self.set_layout(steps)

    def set_layout(self, config):
        """
        Phases / steps of 'config'. Rows already there (same id and type) are updated in place,
        the others created / deleted: loading the same config again costs almost nothing.
        """

        layout = buildU.normalize_layout(config)
        source = ((config or {}).get("phases") or {}) if isinstance(config, dict) else {}

        old_rows = self.rows
        self.rows = {}
        self.order = {phase: [] for phase in buildU.PHASE_KEYS}
        # Phases folded by the user stay folded on a refresh / reload (the config state only on the
        # first layout).
        if not self.layout_loaded:
            self.collapsed = {phase for phase, values in source.items() if (values or {}).get("collapsed")}

        self.collapsed &= set(buildU.PHASE_KEYS)
        self.layout_loaded = True

        for phase in buildU.PHASE_KEYS:
            data = layout["phases"][phase]
            header = self.headers[phase]

            header.checkbox.blockSignals(True)
            header.checkbox.setChecked(data["enabled"])
            header.checkbox.blockSignals(False)

            for step in data["steps"]:
                row = old_rows.pop(step["id"], None)

                if row is not None and row.key == step["type"]:
                    row.blockSignals(True)
                    try:
                        row.apply_step(step)
                    finally:
                        row.blockSignals(False)
                    self.rows[row.id] = row
                else:
                    if row is not None:
                        row.delete()
                    row = self.create_row(step)

                self.order[phase].append(row.id)

        for row in old_rows.values():
            row.delete()

        self.relayout()

    def first_row(self, key):
        """First row of the step type 'key' in build order."""

        for phase in buildU.PHASE_KEYS:
            for step_id in self.order[phase]:
                if self.rows[step_id].key == key:
                    return self.rows[step_id]

        return None

    def use_version(self, key, version):
        """Build step 'key' set on 'version' (from the Data panel)."""

        row = self.first_row(key)

        if row and row.is_data():
            row.refresh_versions(select=version)
            self.configChanged.emit()
            log.info(f"Build {buildU.step_info(key)['label']} : version {version}.")

    # ------------------------------------------------------
    # RUN
    # ------------------------------------------------------

    def checked_steps(self, phases=None, ignore_phase_check=False):
        """Ids of the checked steps of the checked phases (every phase of 'phases'), in build order."""

        ids = []

        for phase in buildU.PHASE_KEYS:
            if phases and phase not in phases:
                continue

            if not ignore_phase_check and not self.headers[phase].checkbox.isChecked():
                continue

            ids.extend(step_id for step_id in self.order[phase] if self.rows[step_id].is_enabled())

        return ids

    def set_running(self, state):
        self.running = state

        for widget in (self.save_config_button, self.load_config_button, self.reset_button, self.reload_button):
            widget.setEnabled(not state)

        for widget in (self.build_button, self.export_all_button):
            widget.setEnabled(not state and self.ready)

        for header in self.headers.values():
            header.add_button.setEnabled(not state)
            header.run_button.setEnabled(not state)

        for row in self.rows.values():
            row.set_running(state)

        QtWidgets.QApplication.processEvents()

    def run_phase(self, phase):
        steps = self.checked_steps(phases=[phase], ignore_phase_check=True)

        if not steps:
            log.warning(f"{buildU.phase_info(phase)['label']} : aucune étape cochée.")
            return

        self.run_steps(steps)

    def build_all(self):
        steps = self.checked_steps()

        if not steps:
            log.warning("Coche au moins une étape.")
            return

        if self.new_scene_checkbox.isChecked():
            answer = QtWidgets.QMessageBox.question(
                self, "New Scene", "Ouvrir une scène vide avant le build ? (les changements non sauvés sont perdus)"
            )

            if answer != QtWidgets.QMessageBox.Yes:
                return

            sceneU.new_scene()
            self.newSceneOpened.emit()

        self.run_steps(steps)

    def run_steps(self, step_ids):
        """Run the steps 'step_ids' in order (one undo chunk each); stops on error if asked."""

        if self.running:
            return

        if not self.ready:
            log.warning("Initialise d'abord le dossier de build.")
            return

        self.configChanged.emit()
        self.refresh_versions()
        context = {"rig_data": self.rig_data_getter(), "folder": self.folder()}

        for step_id in step_ids:
            self.rows[step_id].set_status("idle")

        self.set_running(True)
        failed = False
        warnings = 0
        current_phase = None

        try:
            for step_id in step_ids:
                row = self.rows.get(step_id)

                if row is None:
                    continue

                phase = self.phase_of(step_id)
                label = buildU.step_label(row.to_step())

                if len(step_ids) > 1 and phase != current_phase:
                    current_phase = phase
                    log.info(f"===== {buildU.phase_info(phase)['label']} =====")

                if failed and self.stop_on_error_checkbox.isChecked():
                    row.set_status("skipped", "arrêté (erreur avant)")
                    continue

                files = row.files()
                version = buildU.resolve_version(self.folder(), row.key, row.version()) if row.is_data() else None

                row.problem_nodes = []
                row.set_status("running", f"{len(files)} fichier(s)..." if row.is_data() else "en cours...")
                QtWidgets.QApplication.processEvents()

                try:
                    with sceneU.undo_chunk(f"Build {label}"):
                        text, context = buildU.run_step(row.key, files, context, row.options, step_id=row.id)
                except Exception as error:
                    if buildU.is_step_warning(error):
                        warnings += 1
                        row.problem_nodes = list(getattr(error, "nodes", []))
                        row.set_status("warning", str(error))
                        log.warning(f"Build {label} : {error}")
                        continue

                    failed = True
                    row.problem_nodes = list(getattr(error, "nodes", None) or [])
                    row.set_status("error", str(error))
                    log.error(f"Build {label} : {error}")
                    continue

                prefix = f"[{version}] " if version else ""
                row.set_status("ok", prefix + text)
                log.success(f"Build {label} {prefix}: {text}")

                if row.key == "guides":
                    self.rigDataBuilt.emit(context.get("rig_data"))
        finally:
            self.set_running(False)

        if len(step_ids) > 1:
            end = " avec des erreurs." if failed else (f" avec {warnings} warning(s)." if warnings else ".")
            (log.warning if failed or warnings else log.success)("Build terminé" + end)

    def export_all(self):
        steps = [step_id for step_id in self.checked_steps() if buildU.can_export(self.rows[step_id].key)]

        if not steps:
            log.warning("Aucune étape exportable cochée.")
            return

        self.export_steps(steps)

    def export_steps(self, step_ids):
        """Export the scene data of the data steps 'step_ids', each in a new version folder."""

        if self.running:
            return

        if not self.ready:
            log.warning("Initialise d'abord le dossier de build.")
            return

        self.configChanged.emit()
        context = {"rig_data": self.rig_data_getter(), "folder": self.folder()}
        comment = self.comment_field.text().strip()
        done = False

        self.set_running(True)

        try:
            for step_id in step_ids:
                row = self.rows.get(step_id)

                if row is None or not buildU.can_export(row.key):
                    continue

                label = buildU.step_info(row.key)["label"]
                step_context = dict(context)

                if row.key in build_step_row.RIG_DATA_EXPORT_STEPS:
                    step_context["rig_datas"] = row.export_rig_datas()

                    if not step_context["rig_datas"]:
                        row.set_status("error", "Aucun rig data coché (flèche du bouton Export).")
                        log.warning(f"Export {label} : coche au moins un rig data.")
                        continue

                row.set_status("running", "export...")
                QtWidgets.QApplication.processEvents()

                try:
                    text, version, path = buildU.export_step(row.key, self.folder(), step_context, comment=comment)
                except Exception as error:
                    row.set_status("error", str(error))
                    log.error(f"Export {label} : {error}")
                    continue

                done = True

                # Every row of this type shows the new version.
                for other in self.rows.values():
                    if other.key == row.key:
                        other.refresh_versions(select=buildU.LATEST if other is row else None)

                row.set_status("ok", f"[{version}] {text}")
                log.success(f"Export {label} [{version}] : {text} -> {path}")
        finally:
            self.set_running(False)

        self.comment_field.clear()

        if done:
            self.exported.emit()
