import os

from PySide6 import QtWidgets, QtCore

from ....core.blendshape import blendshape_io
from ....core.utilities import data_utilities as dataU
from .. import data_dialogs
from ....core.utilities import scene_utilities as sceneU
from ....core import log
from ....core.utilities import blendshape_utilities

from importlib import reload

reload(sceneU)
reload(blendshape_io)
reload(dataU)
reload(data_dialogs)


# ==========================================================
# BLENDSHAPE IMPORT / EXPORT PANEL
# ==========================================================

class BlendshapeIOPanel(QtWidgets.QWidget):

    """
    Export the blendShapes (selected mesh or whole scene) to a .json, import them back:
    everything or only the checked targets, on the mesh of the file or on another mesh.
    """

    blendshapesImported = QtCore.Signal()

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
        self.export_selected = QtWidgets.QRadioButton("Selected mesh")
        self.export_selected.setToolTip("Les blendShapes du mesh sélectionné dans Maya.")
        self.export_all = QtWidgets.QRadioButton("All blendShapes of the scene")
        self.export_selected.setChecked(True)

        self.export_group = QtWidgets.QButtonGroup(self)
        self.export_group.addButton(self.export_selected)
        self.export_group.addButton(self.export_all)

        self.export_button = QtWidgets.QPushButton("Export BlendShapes...")

        # IMPORT
        self.file_field = QtWidgets.QLineEdit()
        self.file_field.setReadOnly(True)
        self.file_field.setPlaceholderText("No .json loaded")

        self.browse_button = QtWidgets.QPushButton("Browse...")
        self.browse_button.setFixedWidth(80)

        self.info_label = QtWidgets.QLabel("")
        self.info_label.setWordWrap(True)

        self.mode_all = QtWidgets.QRadioButton("Everything")
        self.mode_selected = QtWidgets.QRadioButton("Selected targets")
        self.mode_all.setChecked(True)

        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.addButton(self.mode_all)
        self.mode_group.addButton(self.mode_selected)

        self.target_search = QtWidgets.QLineEdit()
        self.target_search.setPlaceholderText("Search targets...")
        self.target_search.setClearButtonEnabled(True)

        self.target_tree = QtWidgets.QTreeWidget()
        self.target_tree.setHeaderHidden(True)
        self.target_tree.setFixedHeight(200)
        self.target_tree.setToolTip("Coche les blendShapes / targets à importer.")

        self.check_all_button = QtWidgets.QPushButton("All")
        self.check_none_button = QtWidgets.QPushButton("None")

        self.selection_widget = QtWidgets.QWidget()

        self.mesh_field = QtWidgets.QLineEdit()
        self.mesh_field.setPlaceholderText("Mesh du fichier")
        self.mesh_field.setToolTip(
            "Vide : chaque blendShape va sur le mesh du fichier.\n"
            "Rempli : tout est importé sur ce mesh (même nombre de vertex)."
        )
        self.mesh_pick_button = QtWidgets.QPushButton("<<")
        self.mesh_pick_button.setFixedWidth(32)
        self.mesh_pick_button.setToolTip("Prend le mesh sélectionné dans Maya.")

        self.replace_checkbox = QtWidgets.QCheckBox("Replace existing targets")
        self.replace_checkbox.setChecked(True)
        self.replace_checkbox.setToolTip("Décoché : les targets qui existent déjà sont ignorés.")

        self.weights_checkbox = QtWidgets.QCheckBox("Weights / envelope")
        self.weights_checkbox.setChecked(True)
        self.weights_checkbox.setToolTip("Remet les poids des targets et l'envelope du fichier.")

        self.connections_checkbox = QtWidgets.QCheckBox("Connections (ctrls / condition nodes)")
        self.connections_checkbox.setChecked(True)
        self.connections_checkbox.setToolTip(
            "Refait les connexions des poids du fichier : attributs des ctrls, directs ou via leurs condition "
            "nodes positif / négatif (créés ou recâblés, réglages du fichier). Une source absente est ignorée "
            "(warning). Aussi sur les targets ignorés par 'Replace'."
        )

        self.import_button = QtWidgets.QPushButton("Import BlendShapes")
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

        export_layout.addWidget(self._title("EXPORT BLENDSHAPES"))
        export_layout.addWidget(self.export_selected)
        export_layout.addWidget(self.export_all)
        export_layout.addWidget(self.export_button)

        layout.addWidget(export_box)

        # IMPORT
        import_box = QtWidgets.QFrame()
        import_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        import_layout = QtWidgets.QVBoxLayout(import_box)

        import_layout.addWidget(self._title("IMPORT BLENDSHAPES"))

        file_row = QtWidgets.QHBoxLayout()
        file_row.addWidget(self.file_field)
        file_row.addWidget(self.browse_button)
        import_layout.addLayout(file_row)

        import_layout.addWidget(self.info_label)
        import_layout.addWidget(self.mode_all)
        import_layout.addWidget(self.mode_selected)

        selection_layout = QtWidgets.QVBoxLayout(self.selection_widget)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        selection_layout.addWidget(self.target_search)
        selection_layout.addWidget(self.target_tree)

        check_row = QtWidgets.QHBoxLayout()
        check_row.addWidget(self.check_all_button)
        check_row.addWidget(self.check_none_button)
        selection_layout.addLayout(check_row)

        import_layout.addWidget(self.selection_widget)

        mesh_row = QtWidgets.QHBoxLayout()
        mesh_row.addWidget(QtWidgets.QLabel("On mesh"))
        mesh_row.addWidget(self.mesh_field, 1)
        mesh_row.addWidget(self.mesh_pick_button)
        import_layout.addLayout(mesh_row)

        import_layout.addWidget(self.replace_checkbox)
        import_layout.addWidget(self.weights_checkbox)
        import_layout.addWidget(self.connections_checkbox)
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

        self.export_button.clicked.connect(self.export_blendshapes)
        self.browse_button.clicked.connect(self.browse_json)
        self.import_button.clicked.connect(self.import_blendshapes)

        self.mode_all.toggled.connect(self.update_mode_ui)
        self.mode_selected.toggled.connect(self.update_mode_ui)
        self.target_search.textChanged.connect(self.apply_search)
        self.check_all_button.clicked.connect(lambda: self.set_all_checked(True))
        self.check_none_button.clicked.connect(lambda: self.set_all_checked(False))
        self.mesh_pick_button.clicked.connect(self.pick_mesh)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def update_mode_ui(self, *_):
        """The target tree is only shown in 'Selected targets' mode."""

        self.selection_widget.setVisible(self.mode_selected.isChecked())

    def populate_tree(self, data):
        """One checkable item per blendShape (tristate), its targets under it (all checked). 'data': BlendshapesData."""

        self.target_tree.clear()

        for node, mesh, targets in data.entries():

            node_item = QtWidgets.QTreeWidgetItem([f"{node}   ({mesh})"])
            node_item.setData(0, QtCore.Qt.UserRole, node)
            node_item.setFlags(node_item.flags() | QtCore.Qt.ItemIsUserCheckable | QtCore.Qt.ItemIsAutoTristate)
            node_item.setCheckState(0, QtCore.Qt.Checked)
            self.target_tree.addTopLevelItem(node_item)

            for alias in targets:
                item = QtWidgets.QTreeWidgetItem([alias])
                item.setData(0, QtCore.Qt.UserRole, alias)
                item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
                item.setCheckState(0, QtCore.Qt.Checked)
                node_item.addChild(item)

            node_item.setExpanded(True)

        self.apply_search()

    def tree_items(self):
        """[(node_item, [target items])]."""

        result = []

        for row in range(self.target_tree.topLevelItemCount()):
            node_item = self.target_tree.topLevelItem(row)
            result.append((node_item, [node_item.child(i) for i in range(node_item.childCount())]))

        return result

    def apply_search(self, *_):
        """Hide the targets not matching the search (a blendShape without visible target too)."""

        text = self.target_search.text().strip().lower()

        for node_item, items in self.tree_items():
            visible = 0

            for item in items:
                hidden = bool(text) and text not in item.text(0).lower()
                item.setHidden(hidden)
                visible += not hidden

            node_item.setHidden(bool(text) and not visible)

    def set_all_checked(self, state):
        """Check / uncheck the visible targets."""

        check = QtCore.Qt.Checked if state else QtCore.Qt.Unchecked

        for _, items in self.tree_items():
            for item in items:
                if not item.isHidden():
                    item.setCheckState(0, check)

    def checked_selection(self):
        """{node: [alias, ...]} of the checked targets."""

        selection = {}

        for node_item, items in self.tree_items():
            aliases = [
                item.data(0, QtCore.Qt.UserRole) for item in items
                if item.checkState(0) == QtCore.Qt.Checked
            ]

            if aliases:
                selection[node_item.data(0, QtCore.Qt.UserRole)] = aliases

        return selection

    def pick_mesh(self):
        mesh = blendshape_utilities.get_selected_mesh()

        if not mesh:
            log.warning("Sélectionne un mesh.")
            return

        self.mesh_field.setText(mesh.split("|")[-1])

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def export_blendshapes(self):
        """Export the blendShapes of the selected mesh (or of the scene), read before the file dialog."""

        if self.export_all.isChecked():
            nodes = blendshape_io.list_scene_blendshapes()
            default_name = dataU.BlendshapesData.file_name(os.path.splitext(os.path.basename(sceneU.scene_name()))[0] or "scene")
        else:
            mesh = blendshape_utilities.get_selected_mesh()

            if not mesh:
                log.warning("Sélectionne un mesh avec un blendShape.")
                return

            nodes = blendshape_io.list_scene_blendshapes(mesh)
            default_name = dataU.BlendshapesData.file_name(mesh.split('|')[-1])

        if not nodes:
            log.warning("Aucun blendShape à exporter.")
            return

        name = data_dialogs.character_name(default_name[:-len(dataU.BlendshapesData.extension())])
        target = data_dialogs.ask_export(self, dataU.BlendshapesData, name, "Export BlendShapes")

        if not target:
            return

        try:
            data = dataU.BlendshapesData.from_scene({"blendshapes": nodes})
            path = target.commit(data)
        except Exception as error:
            target.cancel()
            log.warning(f"Export failed: {error}")
            return

        lines = [f"Exported {data.summary()} -> {os.path.basename(path)}"]
        lines += [f"! {warning}" for warning in data.warnings()]
        self.report_label.setText("\n".join(lines))

    def browse_json(self):
        """Load a blendShapes .json: summary + target tree."""

        path = data_dialogs.ask_import(self, dataU.BlendshapesData, "Import BlendShapes")

        if not path:
            return

        self.import_data = None
        self.file_field.clear()
        self.info_label.setText("")
        self.report_label.setText("")
        self.target_tree.clear()
        self.import_button.setEnabled(False)

        try:
            data = dataU.BlendshapesData.read(path)
        except Exception as error:
            log.warning(f"Could not read '{path}': {error}")
            return

        if not data.nodes():
            log.warning(f"'{os.path.basename(path)}' has no blendShape.")
            return

        self.import_data = data
        self.file_field.setText(path)
        self.populate_tree(data)
        self.import_button.setEnabled(True)

        lines = []

        for node, mesh, targets in data.entries():
            state = "ok" if mesh and sceneU.exists(mesh) else "missing"
            lines.append(f"{node} : {len(targets)} target(s) on {mesh} ({state})")

        lines.append(f"{data.connection_count()} connexion(s) enregistrée(s)")

        self.info_label.setText("\n".join(lines))

    def import_blendshapes(self):
        """Import everything or the checked targets, in one undo chunk."""

        if not self.import_data:
            log.warning("Load a .json first.")
            return

        selection = None

        if self.mode_selected.isChecked():
            selection = self.checked_selection()

            if not selection:
                log.warning("Coche au moins un target.")
                return

        mesh = self.mesh_field.text().strip() or None

        if mesh and not sceneU.exists(mesh):
            log.warning(f"'{mesh}' n'existe pas.")
            return

        report = sceneU.run_undo(
            "Import BlendShapes", self.import_data.import_scene,
            selection=selection,
            base_mesh=mesh,
            replace=self.replace_checkbox.isChecked(),
            weights=self.weights_checkbox.isChecked(),
            connections=self.connections_checkbox.isChecked(),
        )

        if report is None:
            return

        lines = [
            f"Imported: {len(report['targets'])} target(s) on {len(report['nodes'])} blendShape(s)",
            f"Skipped: {len(report['skipped'])}",
            f"Connections: {len(report.get('connections') or [])}",
        ]
        lines += [f"! {warning}" for warning in report["warnings"]]
        self.report_label.setText("\n".join(lines))

        self.blendshapesImported.emit()
