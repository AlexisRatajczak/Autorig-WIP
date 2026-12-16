from PySide6 import QtWidgets, QtCore

from ....core import log
from ....core.utilities import skinCluster_utilities as skinU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(skinU)
reload(sceneU)


class _NumberItem(QtWidgets.QTableWidgetItem):
    """Table item sorted by its numeric value."""

    def __init__(self, value, text=None):
        super().__init__(text if text is not None else str(value))
        self.value = value
        self.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)

    def __lt__(self, other):
        if isinstance(other, _NumberItem):
            return self.value < other.value
        return super().__lt__(other)


# ==========================================================
# SKIN SCAN PANEL
# ==========================================================

class SkinScanPanel(QtWidgets.QFrame):

    """
    Scan the skinCluster of a mesh: type, real max influences, every skinned joint with its
    vertex count (button to select those vertices), and a tool selecting the vertices that
    have N influences or more.
    """

    COLUMNS = ("Joint", "Vertices", "Max Weight")

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("SkinScanPanel")
        self.mesh = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.show_scan(None)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.title = QtWidgets.QLabel("SKIN SCAN")

        self.scan_button = QtWidgets.QPushButton("Scan Selection")
        self.scan_button.setFixedHeight(22)
        self.scan_button.setToolTip("Scanne le skin du mesh sélectionné dans Maya.")

        self.rescan_button = QtWidgets.QPushButton("Rescan")
        self.rescan_button.setFixedHeight(22)

        # INFOS
        self.info_labels = {}

        for key in ("mesh", "skin_cluster", "skinning_method", "normalize", "max_influences", "vertex_count", "joint_count"):
            label = QtWidgets.QLabel("-")
            label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
            self.info_labels[key] = label

        # TABLE
        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search joints...")
        self.search_field.setClearButtonEnabled(True)

        self.hide_unused_checkbox = QtWidgets.QCheckBox("Hide unused")
        self.hide_unused_checkbox.setToolTip("Cache les joints qui n'influencent aucun vertex.")

        self.table = QtWidgets.QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)
        for column in (1, 2):
            header.setSectionResizeMode(column, QtWidgets.QHeaderView.ResizeToContents)

        self.select_joints_button = QtWidgets.QPushButton("Select Joints")
        self.select_joints_button.setToolTip("Sélectionne dans Maya les joints des lignes sélectionnées.")
        self.select_rows_vertices_button = QtWidgets.QPushButton("Select Vertices")
        self.select_rows_vertices_button.setToolTip("Sélectionne les vertex de tous les joints des lignes sélectionnées.")

        # INFLUENCE COUNT TOOL
        self.comparison_combo = QtWidgets.QComboBox()
        self.comparison_combo.addItems(list(skinU.INFLUENCE_COMPARISONS))
        self.comparison_combo.setCurrentText(">")
        self.comparison_combo.setToolTip("> : plus d'influences que le nombre  |  >= : ce nombre ou plus ...")

        self.min_influences_field = QtWidgets.QSpinBox()
        self.min_influences_field.setRange(1, 64)
        self.min_influences_field.setValue(4)

        self.min_influences_button = QtWidgets.QPushButton("Select Vertices")
        self.min_influences_button.setToolTip("Sélectionne les vertex dont le nombre d'influences respecte la condition.")

        self.min_influences_label = QtWidgets.QLabel("")
        self.min_influences_label.setStyleSheet("color: #888;")

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.rescan_button)
        header.addWidget(self.scan_button)
        layout.addLayout(header)

        # INFOS
        info_box = QtWidgets.QFrame()
        info_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        info = QtWidgets.QGridLayout(info_box)
        info.setHorizontalSpacing(12)

        rows = (
            ("Mesh", "mesh", "SkinCluster", "skin_cluster"),
            ("Skinning Method", "skinning_method", "Normalize", "normalize"),
            ("Max Influences (real)", "max_influences", "Vertices", "vertex_count"),
            ("Joints", "joint_count", None, None),
        )

        for row, (label_a, key_a, label_b, key_b) in enumerate(rows):
            info.addWidget(self._key_label(label_a), row, 0)
            info.addWidget(self.info_labels[key_a], row, 1)

            if label_b:
                info.addWidget(self._key_label(label_b), row, 2)
                info.addWidget(self.info_labels[key_b], row, 3)

        info.setColumnStretch(1, 1)
        info.setColumnStretch(3, 1)
        layout.addWidget(info_box)

        # TABLE
        filter_row = QtWidgets.QHBoxLayout()
        filter_row.addWidget(self.search_field, 1)
        filter_row.addWidget(self.hide_unused_checkbox)
        layout.addLayout(filter_row)

        layout.addWidget(self.table, 1)

        table_buttons = QtWidgets.QHBoxLayout()
        table_buttons.addWidget(self.select_joints_button)
        table_buttons.addWidget(self.select_rows_vertices_button)
        layout.addLayout(table_buttons)

        # INFLUENCE COUNT TOOL
        tool_box = QtWidgets.QFrame()
        tool_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        tool = QtWidgets.QHBoxLayout(tool_box)
        tool.addWidget(QtWidgets.QLabel("Vertices with influences"))
        tool.addWidget(self.comparison_combo)
        tool.addWidget(self.min_influences_field)
        tool.addWidget(self.min_influences_button)
        tool.addWidget(self.min_influences_label, 1)
        layout.addWidget(tool_box)

    @staticmethod
    def _key_label(text):
        label = QtWidgets.QLabel(text)
        label.setStyleSheet("color: #9a9a9a;")
        return label

    def create_connections(self):

        self.scan_button.clicked.connect(lambda: self.scan_selection())
        self.rescan_button.clicked.connect(lambda: self.scan(self.mesh))
        self.search_field.textChanged.connect(lambda text: self.apply_filter())
        self.hide_unused_checkbox.toggled.connect(lambda state: self.apply_filter())
        self.select_joints_button.clicked.connect(lambda: self.select_row_joints())
        self.select_rows_vertices_button.clicked.connect(lambda: self.select_row_vertices())
        self.min_influences_button.clicked.connect(lambda: self.select_min_influences())

    # ------------------------------------------------------
    # SCAN
    # ------------------------------------------------------

    def scan_selection(self):
        """Scan the first selected mesh."""

        meshes = sceneU.selected_transforms(shape_types="mesh")

        if meshes:
            self.scan(meshes[0])
        else:
            log.warning("Sélectionne un mesh skinné.")

    def scan(self, mesh):
        """Scan 'mesh' (called by the tab when a mesh is picked in the list)."""

        if not sceneU.exists(mesh):
            self.mesh = None
            self.show_scan(None)
            return

        self.mesh = mesh

        try:
            data = skinU.scan_skin(mesh)
        except Exception as error:
            log.error(f"Skin scan : {error}")
            data = None

        self.show_scan(data)

    def show_scan(self, data):
        """Fill the infos and the table ('data' = scan_skin result, None = empty)."""

        mesh_name = self.mesh.split("|")[-1] if self.mesh else "-"

        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)

        if not data:
            for key, label in self.info_labels.items():
                label.setText("-")

            self.info_labels["mesh"].setText(mesh_name)

            if self.mesh:
                self.info_labels["skin_cluster"].setText("pas de skinCluster")

            self.set_tools_enabled(False)
            self.table.setSortingEnabled(True)
            return

        joints = data["joints"]
        used = sum(1 for joint in joints if joint["vertices"])

        self.info_labels["mesh"].setText(mesh_name)
        self.info_labels["skin_cluster"].setText(data["skin_cluster"])
        self.info_labels["skinning_method"].setText(data["skinning_method"])
        self.info_labels["normalize"].setText(data["normalize"])
        self.info_labels["max_influences"].setText(str(data["max_influences"]))
        self.info_labels["max_influences"].setToolTip(
            f"Nombre réel maximum d'influences sur un vertex (l'attribut maxInfluences vaut "
            f"{data['max_influences_attr']})."
        )
        self.info_labels["vertex_count"].setText(str(data["vertex_count"]))
        self.info_labels["joint_count"].setText(f"{len(joints)}  ({used} used, {len(joints) - used} unused)")

        self.table.setRowCount(len(joints))

        for row, joint in enumerate(joints):
            name_item = QtWidgets.QTableWidgetItem(joint["name"].split("|")[-1])
            name_item.setData(QtCore.Qt.UserRole, joint["name"])
            name_item.setToolTip(joint["name"])

            if not joint["vertices"]:
                name_item.setForeground(QtCore.Qt.gray)

            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, _NumberItem(joint["vertices"]))
            self.table.setItem(row, 2, _NumberItem(joint["max_weight"], f"{joint['max_weight']:.3f}"))

        self.table.setSortingEnabled(True)
        self.table.sortItems(1, QtCore.Qt.DescendingOrder)

        self.min_influences_field.setValue(max(1, data["max_influences_attr"]))
        self.min_influences_label.setText("")
        self.set_tools_enabled(True)
        self.apply_filter()

    def set_tools_enabled(self, state):
        for widget in (self.select_joints_button, self.select_rows_vertices_button,
                       self.min_influences_button, self.rescan_button):
            widget.setEnabled(state)

    def apply_filter(self):
        text = self.search_field.text().strip().lower()
        hide_unused = self.hide_unused_checkbox.isChecked()

        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            count_item = self.table.item(row, 1)

            if not name_item or not count_item:
                continue

            hidden = (bool(text) and text not in name_item.text().lower()) or (hide_unused and not count_item.value)
            self.table.setRowHidden(row, hidden)

    # ------------------------------------------------------
    # SELECTION TOOLS
    # ------------------------------------------------------

    def selected_row_joints(self):
        rows = sorted({index.row() for index in self.table.selectionModel().selectedRows()})
        return [self.table.item(row, 0).data(QtCore.Qt.UserRole) for row in rows if self.table.item(row, 0)]

    def select_row_joints(self):
        joints = [joint for joint in self.selected_row_joints() if sceneU.exists(joint)]

        if not joints:
            log.warning("Sélectionne des lignes du tableau.")
            return

        sceneU.select(joints)

    def select_row_vertices(self):
        joints = self.selected_row_joints()

        if not joints:
            log.warning("Sélectionne des lignes du tableau.")
            return

        self.select_vertices(joints)

    def select_vertices(self, joints):
        """Select the vertices of the mesh weighted on 'joints'."""

        if not sceneU.exists(self.mesh):
            log.warning("Scanne d'abord un mesh.")
            return

        vertices = []

        for joint in joints:
            for vertex in skinU.vertices_of_influence(self.mesh, joint):
                if vertex not in vertices:
                    vertices.append(vertex)

        sceneU.select(vertices, check=False)

        if not vertices:
            log.info("Aucun vertex sur ce(s) joint(s).")

    def select_min_influences(self):
        """Select the vertices whose influence count matches the condition (ex: > 4)."""

        if not sceneU.exists(self.mesh):
            log.warning("Scanne d'abord un mesh.")
            return

        comparison = self.comparison_combo.currentText()
        count = self.min_influences_field.value()
        vertices = skinU.vertices_by_influence_count(self.mesh, count, comparison)

        sceneU.select(vertices, check=False)

        self.min_influences_label.setText(f"{len(vertices)} vertex  (influences {comparison} {count})")
