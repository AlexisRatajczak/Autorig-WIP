from PySide6 import QtWidgets, QtCore, QtGui


from . import rbf_common
from ....core.utilities import rbf_utilities
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(sceneU)
reload(rbf_common)
reload(rbf_utilities)
reload(log)

# ==========================================================
# RBF EDIT PANEL
# ==========================================================

class RbfEditPanel(QtWidgets.QFrame):

    # New RBF node (created, duplicated or mirrored): its name.
    rbfCreated = QtCore.Signal(str)

    # Selected RBF renamed: its new name.
    rbfRenamed = QtCore.Signal(str)

    # Driven plugs replaced (set_driven reconnects them: the pose panel leaves its edit mode).
    drivenChanged = QtCore.Signal()

    def __init__(self, parent=None):
        """Initialize the RBF edit panel: naming, copy / mirror, settings, drivers / driven of the selected node."""
        super().__init__(parent)

        self.setObjectName("RbfEditPanel")

        self.rbf = None

        # Widgets filled from the node: no write back while loading.
        self._loading = False

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        self.set_rbf("")

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):
        """Create all widgets used by the RBF edit panel."""

        self.title = QtWidgets.QLabel("RBF SETUP")

        self.current_label = QtWidgets.QLabel("No RBF selected")

        # -- naming ---------------------------------------------------
        self.name_field = QtWidgets.QLineEdit()
        self.name_field.setPlaceholderText("Base name...")

        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.addItems(rbf_utilities.SIDES)

        self.index_spin = QtWidgets.QSpinBox()
        self.index_spin.setRange(0, 99)

        self.rename_button = QtWidgets.QPushButton("Rename")

        # -- copy / mirror ----------------------------------------------
        self.mirror_label = QtWidgets.QLabel("Mirror : -")

        self.negate_field = QtWidgets.QLineEdit()
        self.negate_field.setPlaceholderText("ex: translateX, rotateY")
        self.negate_field.setToolTip(
            "Attributs dont les valeurs de pose sont inversées sur le mirror (drivers et driven).\n"
            "Vide : valeurs copiées telles quelles (ctrls / joints mirrorés en behavior)."
        )

        self.mirror_button = QtWidgets.QPushButton("Create / Update Mirror")
        self.mirror_button.setToolTip("Copie L_ <-> R_ : drivers / driven sur les objets de l'autre côté, mêmes poses.")

        self.duplicate_button = QtWidgets.QPushButton("Duplicate")
        self.duplicate_button.setToolTip("Copie (settings, drivers, poses) à l'index libre suivant. Les driven ne sont pas connectés.")

        # -- settings -------------------------------------------------

        self.kernel_combo = QtWidgets.QComboBox()
        self.kernel_combo.addItems(rbf_utilities.KERNELS)

        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItems(rbf_utilities.OUTPUT_MODES)

        self.radius_spin = QtWidgets.QDoubleSpinBox()
        self.radius_spin.setRange(0.0, 100000.0)
        self.radius_spin.setDecimals(3)
        self.radius_spin.setSingleStep(0.1)
        self.radius_spin.setSpecialValueText("Auto")

        self.regularization_spin = QtWidgets.QDoubleSpinBox()
        self.regularization_spin.setRange(0.0, 1000.0)
        self.regularization_spin.setDecimals(4)
        self.regularization_spin.setSingleStep(0.01)

        self.clamp_inputs_check = QtWidgets.QCheckBox("Clamp inputs to poses")
        self.clamp_inputs_check.setToolTip("Pas d'extrapolation au-delà des poses : la sortie reste sur la dernière pose.")

        self.clamp_check = QtWidgets.QCheckBox("Clamp weights 0-1")
        self.normalize_check = QtWidgets.QCheckBox("Normalize weights")

        # -- drivers / driven -------------------------------------------
        self.driver_list = QtWidgets.QListWidget()
        self.driver_button = QtWidgets.QPushButton("Set from channel box")

        self.driven_list = QtWidgets.QListWidget()
        self.driven_button = QtWidgets.QPushButton("Set from channel box")

    def build_layout(self):
        """Build the RBF edit panel layout."""

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        layout.addWidget(self.title)
        layout.addWidget(self.current_label)

        self.naming_box = QtWidgets.QGroupBox("Naming")
        naming_layout = QtWidgets.QHBoxLayout(self.naming_box)
        naming_layout.addWidget(self.side_combo)
        naming_layout.addWidget(self.name_field, 1)
        naming_layout.addWidget(self.index_spin)
        naming_layout.addWidget(self.rename_button)
        layout.addWidget(self.naming_box)

        self.copy_box = QtWidgets.QGroupBox("Duplicate / Mirror")
        copy_layout = QtWidgets.QGridLayout(self.copy_box)
        copy_layout.addWidget(self.mirror_label, 0, 0, 1, 2)
        copy_layout.addWidget(QtWidgets.QLabel("Negate"), 1, 0)
        copy_layout.addWidget(self.negate_field, 1, 1)
        copy_layout.addWidget(self.mirror_button, 2, 0, 1, 2)
        copy_layout.addWidget(self.duplicate_button, 3, 0, 1, 2)
        layout.addWidget(self.copy_box)

        self.settings_box = QtWidgets.QGroupBox("Settings")
        settings_layout = QtWidgets.QFormLayout(self.settings_box)
        settings_layout.addRow("Kernel", self.kernel_combo)
        settings_layout.addRow("Radius", self.radius_spin)
        settings_layout.addRow("Regularization", self.regularization_spin)
        settings_layout.addRow(self.clamp_inputs_check)
        settings_layout.addRow("Output", self.mode_combo)
        settings_layout.addRow(self.clamp_check)
        settings_layout.addRow(self.normalize_check)
        layout.addWidget(self.settings_box)

        self.plugs_box = QtWidgets.QGroupBox("Drivers / Driven")
        plugs_layout = QtWidgets.QGridLayout(self.plugs_box)
        plugs_layout.addWidget(QtWidgets.QLabel("Drivers"), 0, 0)
        plugs_layout.addWidget(QtWidgets.QLabel("Driven"), 0, 1)
        plugs_layout.addWidget(self.driver_list, 1, 0)
        plugs_layout.addWidget(self.driven_list, 1, 1)
        plugs_layout.addWidget(self.driver_button, 2, 0)
        plugs_layout.addWidget(self.driven_button, 2, 1)
        layout.addWidget(self.plugs_box, 1)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):

        self.rename_button.clicked.connect(self.rename_node)
        self.name_field.returnPressed.connect(self.rename_node)

        self.mirror_button.clicked.connect(self.mirror_node)
        self.duplicate_button.clicked.connect(self.duplicate_node)

        self.kernel_combo.currentIndexChanged.connect(self.apply_settings)
        self.mode_combo.currentIndexChanged.connect(self.apply_settings)
        self.radius_spin.valueChanged.connect(self.apply_settings)
        self.regularization_spin.valueChanged.connect(self.apply_settings)
        self.clamp_inputs_check.toggled.connect(self.apply_settings)
        self.clamp_check.toggled.connect(self.apply_settings)
        self.normalize_check.toggled.connect(self.apply_settings)

        self.driver_button.clicked.connect(self.set_drivers)
        self.driven_button.clicked.connect(self.set_driven)

    def set_rbf(self, name):

        """Show the RBF node 'name' ("" = none): settings and plugs, editing disabled without node."""

        self.rbf = rbf_utilities.RbfSolver(name) if name and sceneU.exists(name) else None

        self.current_label.setText(f"Selected : {self.rbf.name}" if self.rbf else "No RBF selected")

        for widget in (self.naming_box, self.copy_box, self.settings_box, self.plugs_box):
            widget.setEnabled(self.rbf is not None)

        self._loading = True

        try:

            self.load_naming()

            if self.rbf:

                settings = self.rbf.get_settings()

                self.kernel_combo.setCurrentText(settings["kernel"])
                self.mode_combo.setCurrentText(settings["mode"])
                self.radius_spin.setValue(settings["radius"])
                self.regularization_spin.setValue(settings["regularization"])
                self.clamp_inputs_check.setChecked(bool(settings["clamp_inputs"]))
                self.clamp_check.setChecked(bool(settings["clamp"]))
                self.normalize_check.setChecked(bool(settings["normalize"]))

            self.update_mode_widgets()
            self.load_plugs()

        finally:
            self._loading = False

    def load_naming(self):

        """Naming fields + mirror link of the node; Mirror only for a Left / Right RBF."""

        naming = self.rbf.get_naming() if self.rbf else {"base_name": "", "side": "Center", "index": 0}

        self.name_field.setText(naming["base_name"])
        self.side_combo.setCurrentText(naming["side"])
        self.index_spin.setValue(naming["index"])

        mirror = self.rbf.get_mirror() if self.rbf else None

        self.mirror_label.setText(f"Mirror : {mirror.name}" if mirror else "Mirror : -")
        self.mirror_button.setEnabled(naming["side"] in rbf_utilities.MIRROR_SIDES)

    def update_mode_widgets(self):
        """Weight options only in Pose Weights mode."""

        weights = self.mode_combo.currentText() == "Pose Weights"

        self.clamp_check.setEnabled(weights)
        self.normalize_check.setEnabled(weights)

    def load_plugs(self):

        self.driver_list.clear()
        self.driven_list.clear()

        if not self.rbf:
            return

        for index, plug in enumerate(self.rbf.get_drivers()):
            self.driver_list.addItem(f"[{index}] {plug or '-'}")

        for index, plug in enumerate(self.rbf.get_driven()):

            item = QtWidgets.QListWidgetItem(f"[{index}] {plug}")

            if not sceneU.exists(plug):
                item.setForeground(QtGui.QBrush(QtGui.QColor("#f0554c")))
                item.setToolTip("Plug introuvable")

            self.driven_list.addItem(item)

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def create_node(self, base_name, side="Center", index=0):

        """New fpRbfSolver from RbfCreatePanel (base name, side, index; next free index) with the settings widgets."""

        rbf = rbf_common.run(lambda: rbf_utilities.RbfSolver.create_named(
            base_name, side, index,
            kernel=self.kernel_combo.currentText(),
            radius=self.radius_spin.value(),
            regularization=self.regularization_spin.value(),
            mode=self.mode_combo.currentText(),
            clamp=self.clamp_check.isChecked(),
            normalize=self.normalize_check.isChecked(),
            clamp_inputs=self.clamp_inputs_check.isChecked(),
        ))

        if rbf:
            log.success(f"RBF '{rbf.name}' créé.")
            self.rbfCreated.emit(rbf.name)

    def rename_node(self):

        """Rename the node from the naming fields (next free index if the name is taken)."""

        if not self.rbf:
            return

        old_name = self.rbf.name

        name = rbf_common.run(
            self.rbf.set_naming, self.name_field.text(), self.side_combo.currentText(), self.index_spin.value()
        )

        if name is None:
            return

        if name != old_name:
            log.success(f"RBF '{old_name}' renommé '{name}'.")

        self.rbfRenamed.emit(name)

    def duplicate_node(self):

        if not self.rbf:
            return

        copy = rbf_common.run(self.rbf.duplicate)

        if copy:
            log.success(f"RBF '{self.rbf.name}' dupliqué : '{copy.name}' (driven non connectés : Set Driven).")
            self.rbfCreated.emit(copy.name)

    def mirror_node(self):

        """Create / update the Left <-> Right mirror, linked to this node."""

        if not self.rbf:
            return

        negate = [attr.strip() for attr in self.negate_field.text().replace(";", ",").split(",") if attr.strip()]

        mirror = rbf_common.run(self.rbf.create_mirror, negate)

        if not mirror:
            return

        missing = [plug for plug in mirror.get_drivers() + mirror.get_driven() if plug and not sceneU.exists(plug)]

        if missing:
            log.warning(f"Mirror '{mirror.name}' : {len(missing)} plug(s) mirror introuvable(s) : {', '.join(missing)}")

        log.success(f"Mirror '{mirror.name}' créé / mis à jour depuis '{self.rbf.name}'.")

        self.rbfCreated.emit(mirror.name)

    def apply_settings(self, *_):

        """Write every setting widget on the node (skipped while loading)."""

        self.update_mode_widgets()

        if self._loading or not self.rbf:
            return

        def apply():
            self.rbf.set_kernel(self.kernel_combo.currentText())
            self.rbf.set_output_mode(self.mode_combo.currentText())
            self.rbf.set_radius(self.radius_spin.value())
            self.rbf.set_regularization(self.regularization_spin.value())
            self.rbf.set_clamp_inputs(self.clamp_inputs_check.isChecked())
            self.rbf.set_clamp_weights(self.clamp_check.isChecked())
            self.rbf.set_normalize_weights(self.normalize_check.isChecked())

        rbf_common.run(apply)

    def set_drivers(self):

        if not self.rbf:
            return

        plugs = rbf_common.selected_channel_plugs()

        if not plugs:
            return

        if self.rbf.pose_indices():

            answer = QtWidgets.QMessageBox.question(
                self, "RBF",
                "Les poses existantes gardent leurs valeurs dans l'ordre des inputs.\nRemplacer les drivers quand même ?"
            )

            if answer != QtWidgets.QMessageBox.Yes:
                return

        if rbf_common.run(self.rbf.set_drivers, plugs) is not None:
            log.info(f"{self.rbf.name} : {len(plugs)} driver(s).")

        self.load_plugs()

    def set_driven(self):

        if not self.rbf:
            return

        plugs = rbf_common.selected_channel_plugs()

        if not plugs:
            return

        if rbf_common.run(self.rbf.set_driven, plugs) is not None:
            log.info(f"{self.rbf.name} : {len(plugs)} driven.")

        self.load_plugs()
        self.drivenChanged.emit()
