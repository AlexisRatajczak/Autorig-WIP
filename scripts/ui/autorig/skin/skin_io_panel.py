import os

from PySide6 import QtWidgets, QtCore

from ....core.skin import skin_io
from ....core.utilities import data_utilities as dataU
from .. import data_dialogs
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(sceneU)
reload(skin_io)
reload(dataU)
reload(data_dialogs)


# ==========================================================
# SKIN IMPORT / EXPORT PANEL
# ==========================================================

class SkinIOPanel(QtWidgets.QWidget):

    """
    Export the skin weights (for every joint of the skin, its weight on each vertex) of the
    selected / every skinned mesh, import them back: all meshes or the checked ones,
    on the mesh of the file or on another mesh with the same vertex count.
    """

    skinImported = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.import_data = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.update_mode_ui()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        # EXPORT
        self.export_selected = QtWidgets.QRadioButton("Selected meshes")
        self.export_all = QtWidgets.QRadioButton("All skinned meshes")
        self.export_selected.setChecked(True)

        self.export_group = QtWidgets.QButtonGroup(self)
        self.export_group.addButton(self.export_selected)
        self.export_group.addButton(self.export_all)

        self.export_button = QtWidgets.QPushButton("Export Skin...")

        # IMPORT
        self.file_field = QtWidgets.QLineEdit()
        self.file_field.setReadOnly(True)
        self.file_field.setPlaceholderText("No .json loaded")

        self.browse_button = QtWidgets.QPushButton("Browse...")
        self.browse_button.setFixedWidth(80)

        self.info_label = QtWidgets.QLabel("")
        self.info_label.setWordWrap(True)

        self.mode_all = QtWidgets.QRadioButton("All meshes")
        self.mode_selected = QtWidgets.QRadioButton("Selected meshes")
        self.mode_all.setChecked(True)

        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.addButton(self.mode_all)
        self.mode_group.addButton(self.mode_selected)

        self.mesh_search = QtWidgets.QLineEdit()
        self.mesh_search.setPlaceholderText("Search meshes...")
        self.mesh_search.setClearButtonEnabled(True)

        self.mesh_list = QtWidgets.QListWidget()
        self.mesh_list.setFixedHeight(160)
        self.mesh_list.setToolTip("Meshes du fichier : coche ceux à importer (grisés = absents de la scène).")

        self.check_all_button = QtWidgets.QPushButton("All")
        self.check_none_button = QtWidgets.QPushButton("None")
        self.check_selection_button = QtWidgets.QPushButton("From Scene")
        self.check_selection_button.setToolTip("Coche uniquement les meshes sélectionnés dans Maya.")

        self.selection_widget = QtWidgets.QWidget()

        self.target_field = QtWidgets.QLineEdit()
        self.target_field.setPlaceholderText("Mesh du fichier")
        self.target_field.setToolTip(
            "Vide : chaque skin va sur le mesh du fichier.\n"
            "Rempli : le skin (un seul mesh importé) va sur ce mesh, même nombre de vertex."
        )
        self.target_pick_button = QtWidgets.QPushButton("<<")
        self.target_pick_button.setFixedWidth(32)
        self.target_pick_button.setToolTip("Prend le mesh sélectionné dans Maya.")

        self.normalize_checkbox = QtWidgets.QCheckBox("Normalize weights")
        self.normalize_checkbox.setChecked(True)
        self.normalize_checkbox.setToolTip("Chaque vertex ramené à un total de 1 (utile si des joints manquent).")

        self.import_button = QtWidgets.QPushButton("Import Skin")
        self.import_button.setEnabled(False)

        self.report_label = QtWidgets.QLabel("")
        self.report_label.setWordWrap(True)

    def build_layout(self):

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        root.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)

        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # EXPORT
        export_box = QtWidgets.QFrame()
        export_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        export_layout = QtWidgets.QVBoxLayout(export_box)

        export_layout.addWidget(self._title("EXPORT SKIN WEIGHTS"))
        export_layout.addWidget(self.export_selected)
        export_layout.addWidget(self.export_all)
        export_layout.addWidget(self.export_button)

        layout.addWidget(export_box)

        # IMPORT
        import_box = QtWidgets.QFrame()
        import_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        import_layout = QtWidgets.QVBoxLayout(import_box)

        import_layout.addWidget(self._title("IMPORT SKIN WEIGHTS"))

        file_row = QtWidgets.QHBoxLayout()
        file_row.addWidget(self.file_field)
        file_row.addWidget(self.browse_button)
        import_layout.addLayout(file_row)

        import_layout.addWidget(self.info_label)
        import_layout.addWidget(self.mode_all)
        import_layout.addWidget(self.mode_selected)

        selection_layout = QtWidgets.QVBoxLayout(self.selection_widget)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        selection_layout.addWidget(self.mesh_search)
        selection_layout.addWidget(self.mesh_list)

        check_row = QtWidgets.QHBoxLayout()
        check_row.addWidget(self.check_all_button)
        check_row.addWidget(self.check_none_button)
        check_row.addWidget(self.check_selection_button)
        selection_layout.addLayout(check_row)

        import_layout.addWidget(self.selection_widget)

        target_row = QtWidgets.QHBoxLayout()
        target_row.addWidget(QtWidgets.QLabel("On mesh"))
        target_row.addWidget(self.target_field, 1)
        target_row.addWidget(self.target_pick_button)
        import_layout.addLayout(target_row)

        import_layout.addWidget(self.normalize_checkbox)
        import_layout.addWidget(self.import_button)
        import_layout.addWidget(self.report_label)

        layout.addWidget(import_box)
        layout.addStretch()

    @staticmethod
    def _title(text):
        label = QtWidgets.QLabel(text)
        label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet("font-weight: bold;")
        return label

    def create_connections(self):

        self.export_button.clicked.connect(self.export_skins)
        self.browse_button.clicked.connect(self.browse_json)
        self.import_button.clicked.connect(self.import_skins)

        self.mode_all.toggled.connect(self.update_mode_ui)
        self.mode_selected.toggled.connect(self.update_mode_ui)
        self.mesh_search.textChanged.connect(self.apply_search)
        self.check_all_button.clicked.connect(lambda: self.set_all_checked(True))
        self.check_none_button.clicked.connect(lambda: self.set_all_checked(False))
        self.check_selection_button.clicked.connect(self.check_from_scene)
        self.target_pick_button.clicked.connect(self.pick_target)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def update_mode_ui(self, *_):
        self.selection_widget.setVisible(self.mode_selected.isChecked())

    @staticmethod
    def selected_meshes():
        """Mesh transforms of the Maya selection (a shape or a vertex gives its transform), full paths."""

        return sceneU.selected_transforms(shape_types="mesh")

    def populate_mesh_list(self, data):
        """Checkable meshes of the file; missing from the scene = greyed and unchecked."""

        self.mesh_list.clear()

        for name, skin, count, joints in data.entries():
            exists = sceneU.exists(name)

            label = f"{name}   ({len(joints)} jnt)" + ("" if exists else "   (missing)")
            item = QtWidgets.QListWidgetItem(label)
            item.setData(QtCore.Qt.UserRole, name)
            item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.Checked if exists else QtCore.Qt.Unchecked)
            item.setToolTip(f"{skin}  -  {count} vertex\n" + ", ".join(joints))

            if not exists:
                item.setForeground(QtCore.Qt.gray)

            self.mesh_list.addItem(item)

        self.apply_search()

    def list_items(self):
        return [self.mesh_list.item(row) for row in range(self.mesh_list.count())]

    def apply_search(self, *_):
        text = self.mesh_search.text().strip().lower()

        for item in self.list_items():
            item.setHidden(bool(text) and text not in item.data(QtCore.Qt.UserRole).lower())

    def set_all_checked(self, state):
        for item in self.list_items():
            if not item.isHidden():
                item.setCheckState(QtCore.Qt.Checked if state else QtCore.Qt.Unchecked)

    def check_from_scene(self):
        selected = {node.split("|")[-1] for node in self.selected_meshes()}

        if not selected:
            log.warning("Sélectionne des meshes dans Maya.")
            return

        for item in self.list_items():
            name = item.data(QtCore.Qt.UserRole).split("|")[-1]
            item.setCheckState(QtCore.Qt.Checked if name in selected else QtCore.Qt.Unchecked)

    def checked_meshes(self):
        return [
            item.data(QtCore.Qt.UserRole) for item in self.list_items()
            if item.checkState() == QtCore.Qt.Checked
        ]

    def pick_target(self):
        meshes = self.selected_meshes()

        if not meshes:
            log.warning("Sélectionne un mesh.")
            return

        self.target_field.setText(sceneU.selected_transforms(shape_types="mesh", long=False)[0])

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def export_skins(self):
        """Export the selected (or every) skinned mesh, read before the file dialog."""

        if self.export_all.isChecked():
            meshes = skin_io.list_skinned_meshes()
            name = None
        else:
            meshes = [mesh for mesh in self.selected_meshes() if skin_io.find_skin_cluster(mesh)]
            name = meshes[0].split('|')[-1] if len(meshes) == 1 else None

        name = name or os.path.splitext(os.path.basename(sceneU.scene_name()))[0] or "scene"
        default_name = dataU.SkinData.file_name(name)

        if not meshes:
            log.warning("Aucun mesh skinné à exporter (sélectionne des meshes avec un skinCluster).")
            return

        target = data_dialogs.ask_export(self, dataU.SkinData, data_dialogs.character_name(name), "Export Skin Weights")

        if not target:
            return

        try:
            data = dataU.SkinData.from_scene({"meshes": meshes})
            path = target.commit(data)
        except Exception as error:
            target.cancel()
            log.warning(f"Export failed: {error}")
            return

        self.report_label.setText(f"Exported {data.summary()} -> {os.path.basename(path)}")

    def browse_json(self):
        """Load a skin .json: summary + mesh list."""

        path = data_dialogs.ask_import(self, dataU.SkinData, "Import Skin Weights")

        if not path:
            return

        self.import_data = None
        self.file_field.clear()
        self.info_label.setText("")
        self.report_label.setText("")
        self.mesh_list.clear()
        self.import_button.setEnabled(False)

        try:
            data = dataU.SkinData.read(path)
        except Exception as error:
            log.warning(f"Could not read '{path}': {error}")
            return

        if not data.meshes():
            log.warning(f"'{os.path.basename(path)}' has no skin weights.")
            return

        self.import_data = data
        self.file_field.setText(path)
        self.populate_mesh_list(data)
        self.import_button.setEnabled(True)

        entries = data.entries()
        found = sum(1 for name, _, _, _ in entries if sceneU.exists(name))
        self.info_label.setText(f"Meshes: {len(entries)}    In scene: {found}")

    def import_skins(self):
        """Import all meshes or the checked ones, in one undo chunk."""

        if not self.import_data:
            log.warning("Load a .json first.")
            return

        meshes = None

        if self.mode_selected.isChecked():
            meshes = self.checked_meshes()

            if not meshes:
                log.warning("Coche au moins un mesh.")
                return

        target = self.target_field.text().strip() or None

        if target:
            count = len(meshes) if meshes is not None else len(self.import_data.meshes())

            if count != 1:
                log.warning("'On mesh' : coche un seul mesh à importer (mode Selected meshes).")
                return

            if not sceneU.exists(target):
                log.warning(f"'{target}' n'existe pas.")
                return

        report = sceneU.run_undo(
            "Import Skin Weights", self.import_data.import_scene,
            meshes=meshes, target_mesh=target, normalize=self.normalize_checkbox.isChecked(),
        )

        if report is None:
            return

        lines = [
            f"Applied: {len(report['applied'])}",
            f"Skipped: {len(report['skipped'])}",
        ]
        lines += [f"! {warning}" for warning in report["warnings"]]
        self.report_label.setText("\n".join(lines))

        self.skinImported.emit()
