from PySide6 import QtWidgets, QtCore


from . import rbf_common
from . import rbf_pose_input_panel
from ....core.utilities import rbf_utilities
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(sceneU)
reload(rbf_common)
reload(rbf_pose_input_panel)
reload(rbf_utilities)
reload(log)


# ==========================================================
# RBF POSE PANEL
# ==========================================================

class RbfPosePanel(QtWidgets.QFrame):

    def __init__(self, parent=None):
        """Initialize the RBF pose panel (poses of the selected RBF node)."""
        super().__init__(parent)

        self.setObjectName("RbfPosePanel")

        self.rbf = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        self.set_rbf("")

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):
        """Create all widgets used by the RBF pose panel."""

        self.title = QtWidgets.QLabel("POSES")

        self.edit_driven_button = QtWidgets.QPushButton("Edit Driven")
        self.edit_driven_button.setCheckable(True)
        self.edit_driven_button.setToolTip(
            "On : déconnecte les driven pour les poser à la main, puis Add / Update Pose. Off : reconnecte."
        )

        self.pose_table = QtWidgets.QTableWidget(0, 3)
        self.pose_table.setHorizontalHeaderLabels(["#", "Name", "On"])
        self.pose_table.verticalHeader().setVisible(False)
        self.pose_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.pose_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)

        header = self.pose_table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
        header.setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)

        self.add_pose_button = QtWidgets.QPushButton("Add Pose")
        self.update_pose_button = QtWidgets.QPushButton("Update Pose")
        self.go_to_pose_button = QtWidgets.QPushButton("Go To Pose")
        self.remove_pose_button = QtWidgets.QPushButton("Remove")

        # Input (drivers) / output (driven) values of the selected pose.
        self.pose_input_panel = rbf_pose_input_panel.RbfPoseInputPanel()
        self.pose_output_panel = rbf_pose_input_panel.RbfPoseOutputPanel()

        self.pose_values_tabs = QtWidgets.QTabWidget()
        self.pose_values_tabs.addTab(self.pose_input_panel, "Inputs (drivers)")
        self.pose_values_tabs.addTab(self.pose_output_panel, "Outputs (driven)")

    def build_layout(self):
        """Build the RBF pose panel layout."""

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.edit_driven_button)

        buttons = QtWidgets.QGridLayout()
        buttons.addWidget(self.add_pose_button, 0, 0)
        buttons.addWidget(self.update_pose_button, 0, 1)
        buttons.addWidget(self.go_to_pose_button, 1, 0)
        buttons.addWidget(self.remove_pose_button, 1, 1)

        poses = QtWidgets.QWidget()
        poses_layout = QtWidgets.QVBoxLayout(poses)
        poses_layout.setContentsMargins(0, 0, 0, 0)
        poses_layout.addWidget(self.pose_table)
        poses_layout.addLayout(buttons)

        # Poses over the input / output values of the selected one.
        splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        splitter.addWidget(poses)
        splitter.addWidget(self.pose_values_tabs)
        splitter.setSizes([300, 200])

        layout.addLayout(header)
        layout.addWidget(splitter, 1)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):

        self.edit_driven_button.toggled.connect(self.toggle_edit_driven)

        self.add_pose_button.clicked.connect(self.add_pose)
        self.update_pose_button.clicked.connect(self.update_pose)
        self.go_to_pose_button.clicked.connect(self.go_to_pose)
        self.remove_pose_button.clicked.connect(self.remove_pose)

        self.pose_table.itemChanged.connect(self.pose_item_changed)
        self.pose_table.itemSelectionChanged.connect(self.update_pose_inputs)

    def selected_pose_index(self):
        """Logical index of the selected pose row, or None (no warning)."""

        rows = self.pose_table.selectionModel().selectedRows() if self.pose_table.selectionModel() else []

        if not rows:
            return None

        item = self.pose_table.item(rows[0].row(), 0)

        return item.data(QtCore.Qt.UserRole) if item else None

    def update_pose_inputs(self):
        """Input / output panels on the selected pose."""

        index = self.selected_pose_index()

        self.pose_input_panel.set_pose(self.rbf, index)
        self.pose_output_panel.set_pose(self.rbf, index)

    def set_rbf(self, name):

        """Show the poses of the RBF node 'name' ("" = none), disabled without node."""

        self.rbf = rbf_utilities.RbfSolver(name) if name and sceneU.exists(name) else None

        self.setEnabled(self.rbf is not None)

        self.sync_edit_driven()
        self.load_poses()

    def sync_edit_driven(self):
        """Edit Driven checked when the node has driven plugs that it does not feed (edit in progress)."""

        self.edit_driven_button.blockSignals(True)
        self.edit_driven_button.setChecked(
            bool(self.rbf and self.rbf.get_driven() and not self.rbf.is_driven_connected())
        )
        self.edit_driven_button.blockSignals(False)

    def current_pose_index(self):
        """Logical index of the selected pose row, or None (warning)."""

        row = self.pose_table.currentRow()

        if row < 0:
            log.warning("Sélectionne une pose.")
            return None

        return self.pose_table.item(row, 0).data(QtCore.Qt.UserRole)

    def load_poses(self, select=None):

        """Fill the pose table (index, editable name, enable check), select pose 'select'."""

        self.pose_table.blockSignals(True)
        self.pose_table.setRowCount(0)

        poses = self.rbf.get_poses() if self.rbf else []

        for row, pose in enumerate(poses):

            self.pose_table.insertRow(row)

            index_item = QtWidgets.QTableWidgetItem(str(pose["index"]))
            index_item.setData(QtCore.Qt.UserRole, pose["index"])
            index_item.setFlags(QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled)

            name_item = QtWidgets.QTableWidgetItem(pose["name"])

            enable_item = QtWidgets.QTableWidgetItem()
            enable_item.setFlags(QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsUserCheckable)
            enable_item.setCheckState(QtCore.Qt.Checked if pose["enabled"] else QtCore.Qt.Unchecked)

            self.pose_table.setItem(row, 0, index_item)
            self.pose_table.setItem(row, 1, name_item)
            self.pose_table.setItem(row, 2, enable_item)

            if pose["index"] == select:
                self.pose_table.selectRow(row)

        self.pose_table.blockSignals(False)

        self.update_pose_inputs()

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def toggle_edit_driven(self, checked):

        if not self.rbf:
            return

        if checked:
            rbf_common.run(self.rbf.disconnect_driven)
            log.info("Driven déconnectés : pose-les à la main puis Add / Update Pose.")
        else:
            rbf_common.run(self.rbf.connect_driven)
            log.info("Driven reconnectés.")

    def add_pose(self):

        if not self.rbf:
            return

        if not self.rbf.get_drivers():
            log.warning("Définis les drivers avant d'ajouter une pose.")
            return

        index = rbf_common.run(self.rbf.add_pose)

        if index is not None:
            self.load_poses(select=index)
            log.success(f"{self.rbf.name} : pose {index} ajoutée.")

    def update_pose(self):

        index = self.current_pose_index()

        if index is None:
            return

        if rbf_common.run(self.rbf.update_pose, index) is not None:
            self.load_poses(select=index)
            log.success(f"{self.rbf.name} : pose {index} mise à jour.")

    def go_to_pose(self):

        index = self.current_pose_index()

        if index is None:
            return

        # Driven set too in edit mode (disconnected), else the RBF drives them.
        plugs = rbf_common.run(self.rbf.go_to_pose, index, self.edit_driven_button.isChecked())

        if plugs is not None:
            log.info(f"{self.rbf.name} : pose {index}, {len(plugs)} plug(s) posé(s).")

    def remove_pose(self):

        index = self.current_pose_index()

        if index is None:
            return

        rbf_common.run(self.rbf.remove_pose, index)
        self.load_poses()
        log.info(f"{self.rbf.name} : pose {index} supprimée.")

    def pose_item_changed(self, item):

        """Name edited / enable toggled in the table -> node."""

        if not self.rbf:
            return

        index = self.pose_table.item(item.row(), 0).data(QtCore.Qt.UserRole)

        if item.column() == 1:
            rbf_common.run(self.rbf.rename_pose, index, item.text())

        elif item.column() == 2:
            rbf_common.run(self.rbf.set_pose_enabled, index, item.checkState() == QtCore.Qt.Checked)
