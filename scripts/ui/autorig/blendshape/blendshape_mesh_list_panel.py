from PySide6 import QtWidgets, QtCore, QtGui

import maya.cmds as cmds

from ....core import log
from ....core.utilities import blendshape_utilities
from ....core.utilities import scene_utilities as sceneU
from ....core.blendshape import blendshape_workflow

from importlib import reload

reload(sceneU)
reload(blendshape_utilities)
reload(blendshape_workflow)


class MeshPanel(QtWidgets.QFrame):

    meshSelected = QtCore.Signal(str)

    BLENDSHAPE_COLOR = "#5fd68a"
    PLAIN_COLOR = "#c8c8c8"

    def __init__(self, parent=None):
        """Initialize the mesh panel and build its interface."""
        super().__init__(parent)

        self.setObjectName("MeshPanel")
        self.build_widgets()
        self.build_layout()
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):
        """Create all widgets used by the mesh panel."""

        self.title = QtWidgets.QLabel("MESHES")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)

        self.select_from_scene_button = QtWidgets.QPushButton("Select From Scene")
        self.select_from_scene_button.setFixedHeight(22)
        self.select_from_scene_button.setToolTip(
            "Prend le mesh sélectionné dans la scène Maya : le sélectionne dans la liste et affiche ses blendShapes."
        )

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search meshes...")

        self.blendshape_only_checkbox = QtWidgets.QCheckBox("Blendshapes only")
        self.blendshape_only_checkbox.setToolTip("N'affiche que les meshes qui ont un blendShape.")

        self.mesh_list = QtWidgets.QListWidget()

    def build_layout(self):
        """Build the mesh panel layout."""

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.select_from_scene_button)
        header.addWidget(self.refresh_button)

        layout.addLayout(header)
        layout.addWidget(self.search_field)
        layout.addWidget(self.blendshape_only_checkbox)
        layout.addWidget(self.mesh_list)

        self.search_field.textChanged.connect(self.filter_meshes)
        self.blendshape_only_checkbox.toggled.connect(self.filter_meshes)
        self.refresh_button.clicked.connect(self.refresh)
        self.select_from_scene_button.clicked.connect(self.select_from_scene)
        self.mesh_list.itemClicked.connect(self.on_item_clicked)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def refresh(self):
        """Re-scan the scene's meshes and rebuild the list."""

        self.mesh_list.clear()

        meshes = self.list_meshes()

        meshes.sort(
            key=lambda mesh: (not mesh["has_blendshape"], mesh["short_name"].lower())
        )

        for mesh in meshes:

            has_blendshape = mesh["has_blendshape"]
            label = f"◆ {mesh['short_name']}" if has_blendshape else mesh["short_name"]

            item = QtWidgets.QListWidgetItem(label)

            item.setData(QtCore.Qt.UserRole, mesh["full_path"])
            item.setData(QtCore.Qt.UserRole + 1, has_blendshape)

            color = self.BLENDSHAPE_COLOR if has_blendshape else self.PLAIN_COLOR
            item.setForeground(QtGui.QBrush(QtGui.QColor(color)))

            if has_blendshape:
                font = item.font()
                font.setBold(True)
                item.setFont(font)

            self.mesh_list.addItem(item)

        self.filter_meshes()

    def filter_meshes(self, *_):
        """Filter visible meshes: search text (short name) + 'Blendshapes only'."""

        text = self.search_field.text().strip().lower()
        blendshape_only = self.blendshape_only_checkbox.isChecked()

        for index in range(self.mesh_list.count()):

            item = self.mesh_list.item(index)
            full_path = item.data(QtCore.Qt.UserRole) or ""
            short_name = full_path.split("|")[-1]

            hidden = text not in short_name.lower() or (blendshape_only and not item.data(QtCore.Qt.UserRole + 1))
            item.setHidden(hidden)

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def list_meshes(self):
        """
        Return [{'full_path', 'short_name', 'has_blendshape'}, ...] for every
        "real" mesh transform in the scene - target/shape duplicates (see
        blendshape_workflow.TARGET_MESH_SUFFIX) are excluded, they're not
        meshes to build a rig on.
        """

        transforms = [
            transform for transform in sceneU.transforms_with_shapes("mesh")
            if not blendshape_workflow.is_target_mesh(transform)
        ]

        meshes = []

        for transform in transforms:

            has_blendshape = blendshape_utilities.has_blendshape(transform)

            meshes.append({
                "full_path": transform,
                "short_name": transform.split("|")[-1],
                "has_blendshape": has_blendshape,
            })

        return meshes

    def find_item(self, full_path):
        """List item of the mesh 'full_path', or None."""

        for index in range(self.mesh_list.count()):

            item = self.mesh_list.item(index)

            if item.data(QtCore.Qt.UserRole) == full_path:
                return item

        return None

    @staticmethod
    def get_scene_selected_mesh():
        """Mesh transform (full path) of the first selected transform / mesh shape / component, or None."""

        for node in cmds.ls(selection=True, objectsOnly=True, long=True) or []:

            if cmds.nodeType(node) == "mesh":
                parents = cmds.listRelatives(node, parent=True, fullPath=True) or []
                if parents:
                    return parents[0]
                continue

            if cmds.listRelatives(node, shapes=True, type="mesh", fullPath=True, noIntermediate=True):
                return node

        return None

    def select_from_scene(self):

        """
        Mesh selected in the Maya scene (first mesh transform, or the mesh of a selected shape / component):
        selected and shown in the list (list refreshed if it is missing, filters cleared if they hide it),
        its blendShapes shown (meshSelected). Warning without mesh or for a target mesh.
        """

        mesh = self.get_scene_selected_mesh()

        if not mesh:
            log.warning("Sélectionne un mesh dans la scène.")
            return

        if blendshape_workflow.is_target_mesh(mesh):
            log.warning(f"'{mesh.split('|')[-1]}' est un mesh de target, pas un mesh de la liste.")
            return

        item = self.find_item(mesh)

        if item is None:
            self.refresh()
            item = self.find_item(mesh)

        if item is None:
            log.warning(f"'{mesh.split('|')[-1]}' n'est pas dans la liste des meshes.")
            return

        if item.isHidden():
            self.search_field.clear()
            self.blendshape_only_checkbox.setChecked(False)

        self.mesh_list.setCurrentItem(item)
        self.mesh_list.scrollToItem(item, QtWidgets.QAbstractItemView.PositionAtCenter)

        self.meshSelected.emit(mesh)

    def on_item_clicked(self, item):
        """Select the clicked mesh in the Maya scene (via its full path)."""

        full_path = item.data(QtCore.Qt.UserRole)

        if sceneU.select([full_path]):
            self.meshSelected.emit(full_path)
