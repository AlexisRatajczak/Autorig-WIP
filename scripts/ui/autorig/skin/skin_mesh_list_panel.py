from PySide6 import QtWidgets, QtCore, QtGui

from ....core.utilities import scene_utilities as sceneU
from ....core.utilities import skinCluster_utilities as skinU

from importlib import reload

reload(sceneU)
reload(skinU)


# ==========================================================
# SKIN MESH LIST PANEL
# ==========================================================

class SkinMeshPanel(QtWidgets.QFrame):

    """Meshes of the scene, the skinned ones first (bold, colored, skinCluster + joint count in the tooltip)."""

    meshSelected = QtCore.Signal(str)

    SKIN_COLOR = "#5fd68a"
    PLAIN_COLOR = "#c8c8c8"

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("MeshPanel")
        self.build_widgets()
        self.build_layout()
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.title = QtWidgets.QLabel("MESHES")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search meshes...")
        self.search_field.setClearButtonEnabled(True)

        self.skinned_only_checkbox = QtWidgets.QCheckBox("Skinned only")

        self.mesh_list = QtWidgets.QListWidget()
        self.mesh_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)

        self.count_label = QtWidgets.QLabel("")
        self.count_label.setStyleSheet("color: #888;")

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.refresh_button)

        layout.addLayout(header)
        layout.addWidget(self.search_field)
        layout.addWidget(self.skinned_only_checkbox)
        layout.addWidget(self.mesh_list)
        layout.addWidget(self.count_label)

        self.search_field.textChanged.connect(self.filter_meshes)
        self.skinned_only_checkbox.toggled.connect(self.filter_meshes)
        self.refresh_button.clicked.connect(self.refresh)
        self.mesh_list.itemSelectionChanged.connect(self.select_in_maya)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def refresh(self):
        """Re-scan the scene meshes and rebuild the list (skinned meshes first)."""

        self.mesh_list.blockSignals(True)

        try:
            self.mesh_list.clear()

            for mesh in self.list_meshes():

                skin = mesh["skin"]
                label = f"◆ {mesh['short_name']}" if skin else mesh["short_name"]

                item = QtWidgets.QListWidgetItem(label)
                item.setData(QtCore.Qt.UserRole, mesh["full_path"])
                item.setData(QtCore.Qt.UserRole + 1, bool(skin))
                item.setForeground(QtGui.QBrush(QtGui.QColor(self.SKIN_COLOR if skin else self.PLAIN_COLOR)))

                if skin:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setToolTip(f"{skin}  -  {mesh['joints']} joint(s)")
                else:
                    item.setToolTip("Pas de skinCluster")

                self.mesh_list.addItem(item)
        finally:
            self.mesh_list.blockSignals(False)

        self.filter_meshes()

    def filter_meshes(self, *_):
        """Search on the short name (+ 'Skinned only')."""

        text = self.search_field.text().strip().lower()
        skinned_only = self.skinned_only_checkbox.isChecked()

        visible = skinned = 0

        for index in range(self.mesh_list.count()):
            item = self.mesh_list.item(index)
            short_name = (item.data(QtCore.Qt.UserRole) or "").split("|")[-1]
            has_skin = item.data(QtCore.Qt.UserRole + 1)

            hidden = (bool(text) and text not in short_name.lower()) or (skinned_only and not has_skin)
            item.setHidden(hidden)

            visible += not hidden
            skinned += bool(has_skin)

        self.count_label.setText(f"{visible} / {self.mesh_list.count()} mesh(es)  -  {skinned} skinned")

    def select_in_maya(self):
        """Select the listed meshes in Maya; the current one is sent to the tab."""

        meshes = sceneU.select([item.data(QtCore.Qt.UserRole) for item in self.mesh_list.selectedItems()])

        if meshes:
            self.meshSelected.emit(meshes[-1])

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    @staticmethod
    def list_meshes():
        """[{'full_path', 'short_name', 'skin', 'joints'}] of the scene mesh transforms, skinned first."""

        meshes = []

        for transform in sceneU.transforms_with_shapes("mesh"):
            skin = skinU.get_skin_cluster(transform)
            joints = len(skinU.get_influences(skin)) if skin else 0

            meshes.append({
                "full_path": transform,
                "short_name": transform.split("|")[-1],
                "skin": skin,
                "joints": joints,
            })

        meshes.sort(key=lambda mesh: (not mesh["skin"], mesh["short_name"].lower()))

        return meshes
