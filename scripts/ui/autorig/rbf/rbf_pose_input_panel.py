from PySide6 import QtWidgets, QtCore

import maya.cmds as cmds

from . import rbf_common
from ....core import log

from importlib import reload

reload(rbf_common)
reload(log)


# ==========================================================
# RBF POSE VALUES PANELS
# ==========================================================
#
#   Values of the selected pose, one row per plug: Plug | Pose (editable, written on the node at once, the other
#   side of the pose kept) | Current (what the plug gives now).
#       RbfPoseInputPanel   - pose INPUTS, one row per driver (ex: corrective RBFs: drivers = vectorProduct outputs,
#                             not posable by hand: type the values, or 'Use Current' after posing the rig)
#       RbfPoseOutputPanel  - pose OUTPUTS, one row per driven plug (sculpt a pose by values)
#   Buttons:
#       Use Current   - pose values = current plug values (the other side untouched)
#       Refresh       - re-read the pose and the current values
#

class RbfPoseValuesPanel(QtWidgets.QFrame):

    TITLE = "POSE VALUES"
    KEY = "input"          # pose key edited: "input" (drivers) / "output" (driven)
    DECIMALS = 4

    def __init__(self, parent=None):
        """Initialize the panel (values of one pose of one RBF node)."""
        super().__init__(parent)

        self.rbf = None
        self.pose_index = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        self.set_pose(None, None)

    # ------------------------------------------------------
    # SIDE (overridden)
    # ------------------------------------------------------

    def get_plugs(self):
        """Plugs of the edited side, in pose order (None for an unconnected input)."""
        raise NotImplementedError

    def get_current_values(self, plugs):
        """Current value of each plug (None when missing)."""

        values = []

        for plug in plugs:
            try:
                values.append(float(cmds.getAttr(plug)) if plug and cmds.objExists(plug) else None)
            except Exception:
                values.append(None)

        return values

    def write_values(self, values):
        """Pose 'KEY' values = 'values', the other side kept. Returns True on success."""

        pose = self.rbf.get_pose(self.pose_index)

        inputs = list(values) if self.KEY == "input" else pose["input"]
        outputs = list(values) if self.KEY == "output" else pose["output"]

        return rbf_common.run(self.rbf.update_pose, self.pose_index, inputs, outputs) is not None

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.title = QtWidgets.QLabel(self.TITLE)

        self.table = QtWidgets.QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Plug", "Pose", "Current"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)

        self.use_current_button = QtWidgets.QPushButton("Use Current")
        self.use_current_button.setToolTip("Valeurs de la pose = valeurs actuelles des plugs (l'autre côté inchangé).")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setToolTip("Relit la pose et les valeurs actuelles.")

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 5, 0, 0)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.use_current_button)
        header.addWidget(self.refresh_button)

        layout.addLayout(header)
        layout.addWidget(self.table)

    def create_connections(self):

        self.use_current_button.clicked.connect(self.use_current)
        self.refresh_button.clicked.connect(self.refresh)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def set_pose(self, rbf, index):
        """Show the values of pose 'index' of 'rbf' (RbfSolver), empty and disabled without one."""

        self.rbf = rbf
        self.pose_index = index if rbf is not None else None

        self.setEnabled(self.pose_index is not None)
        self.refresh()

    def refresh(self):

        """Rebuild the rows: plug, pose value (spin box), current value."""

        self.table.setRowCount(0)

        if self.rbf is None or self.pose_index is None or self.pose_index not in self.rbf.pose_indices():
            return

        pose_values = self.rbf.get_pose(self.pose_index)[self.KEY]
        plugs = self.get_plugs()
        current = self.get_current_values(plugs)

        for row in range(max(len(plugs), len(pose_values))):

            self.table.insertRow(row)

            plug = plugs[row] if row < len(plugs) and plugs[row] else f"{self.KEY}[{row}]"

            plug_item = QtWidgets.QTableWidgetItem(plug)
            plug_item.setFlags(QtCore.Qt.ItemIsEnabled)
            plug_item.setToolTip(plug)

            spin = QtWidgets.QDoubleSpinBox()
            spin.setDecimals(self.DECIMALS)
            spin.setRange(-1e6, 1e6)
            spin.setSingleStep(0.05)
            spin.setKeyboardTracking(False)
            spin.setValue(pose_values[row] if row < len(pose_values) else 0.0)
            spin.valueChanged.connect(lambda value, r=row: self.value_changed(r, value))

            value = current[row] if row < len(current) else None

            current_item = QtWidgets.QTableWidgetItem("-" if value is None else f"{value:.{self.DECIMALS}f}")
            current_item.setFlags(QtCore.Qt.ItemIsEnabled)

            self.table.setItem(row, 0, plug_item)
            self.table.setCellWidget(row, 1, spin)
            self.table.setItem(row, 2, current_item)

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def value_changed(self, row, value):

        if self.rbf is None or self.pose_index is None:
            return

        values = list(self.rbf.get_pose(self.pose_index)[self.KEY])

        while len(values) <= row:
            values.append(0.0)

        values[row] = value

        if self.write_values(values):
            log.info(f"{self.rbf.name} : pose {self.pose_index}, {self.KEY}[{row}] = {value:.{self.DECIMALS}f}.")

    def use_current(self):

        if self.rbf is None or self.pose_index is None:
            log.warning("Sélectionne une pose.")
            return

        pose_values = self.rbf.get_pose(self.pose_index)[self.KEY]
        current = self.get_current_values(self.get_plugs())

        # Missing plugs keep their pose value.
        values = [
            value if value is not None else (pose_values[row] if row < len(pose_values) else 0.0)
            for row, value in enumerate(current)
        ]

        if self.write_values(values):
            log.success(f"{self.rbf.name} : {self.KEY}s de la pose {self.pose_index} = valeurs actuelles.")
            self.refresh()


class RbfPoseInputPanel(RbfPoseValuesPanel):

    """Inputs of the selected pose, one row per driver."""

    TITLE = "POSE INPUTS (drivers)"
    KEY = "input"

    def get_plugs(self):
        return self.rbf.get_drivers()

    def get_current_values(self, plugs):
        """What the solver reads (input[]), also for unconnected inputs."""

        values = self.rbf.get_driver_values()

        return [values[row] if row < len(values) else None for row in range(len(plugs))]


class RbfPoseOutputPanel(RbfPoseValuesPanel):

    """Outputs of the selected pose, one row per driven plug."""

    TITLE = "POSE OUTPUTS (driven)"
    KEY = "output"

    def get_plugs(self):
        return self.rbf.get_driven()
