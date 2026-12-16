from PySide6 import QtWidgets, QtCore

from ....core import log
from ....core.utilities import skinCluster_utilities as skinU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(skinU)
reload(sceneU)


SURFACE_ASSOCIATIONS = ("closestPoint", "rayCast", "closestComponent", "uvSpace")
INFLUENCE_ASSOCIATIONS = (
    ("Name + Closest Joint", ("name", "closestJoint")),
    ("Closest Joint", ("closestJoint",)),
    ("Name", ("name",)),
    ("One To One", ("oneToOne",)),
    ("Label + Closest Joint", ("label", "closestJoint")),
)


def selected_geometries():
    """Selected skinnable transforms (mesh / nurbs / curve / lattice), in selection order (full paths)."""

    return sceneU.selected_transforms(shape_types=skinU.SKINNABLE_TYPES)


# ==========================================================
# SKIN UTILS PANEL
# ==========================================================

class SkinUtilsPanel(QtWidgets.QWidget):

    """Basic skin tools (skinCluster_utilities): transfer skin, rename skinCluster, unused influences..."""

    skinChanged = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        # NAMING
        self.name_field = QtWidgets.QLineEdit(skinU.DEFAULT_SKIN_NAME)
        self.name_field.setToolTip("Nom des skinClusters : '{name}' = nom du mesh.")

        # TRANSFER
        self.surface_combo = QtWidgets.QComboBox()
        self.surface_combo.addItems(SURFACE_ASSOCIATIONS)

        self.influence_combo = QtWidgets.QComboBox()
        for label, values in INFLUENCE_ASSOCIATIONS:
            self.influence_combo.addItem(label, values)

        self.remove_unused_checkbox = QtWidgets.QCheckBox("Remove unused influences")
        self.remove_unused_checkbox.setChecked(True)

        self.transfer_button = QtWidgets.QPushButton("Transfer Skin")
        self.transfer_button.setMinimumHeight(30)
        self.transfer_button.setToolTip(
            "Sélectionne le mesh source puis les meshes cibles.\n"
            "Chaque cible : skin existant supprimé, skin recréé sur les joints de la source,\n"
            "skinCluster renommé, poids copiés, influences inutilisées retirées."
        )

        # TOOLS
        self.rename_button = QtWidgets.QPushButton("Rename SkinClusters")
        self.rename_button.setToolTip("Renomme le skinCluster des meshes sélectionnés avec le nom ci-dessus.")
        self.unused_button = QtWidgets.QPushButton("Remove Unused Influences")
        self.unused_button.setToolTip("Retire les joints sans poids du skin des meshes sélectionnés.")
        self.select_influences_button = QtWidgets.QPushButton("Select Influences")
        self.select_influences_button.setToolTip("Sélectionne les joints du skin des meshes sélectionnés.")
        self.unbind_button = QtWidgets.QPushButton("Unbind Skin")
        self.unbind_button.setToolTip("Supprime le skin des meshes sélectionnés (retour à la bind pose).")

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

        # NAMING
        naming_box, naming_layout = self._box("SKINCLUSTER NAME")
        naming_layout.addWidget(self.name_field)
        layout.addWidget(naming_box)

        # TRANSFER
        transfer_box, transfer_layout = self._box("TRANSFER SKIN")

        hint = QtWidgets.QLabel("Sélection : source puis cible(s).")
        hint.setStyleSheet("color: #888;")
        transfer_layout.addWidget(hint)

        form = QtWidgets.QFormLayout()
        form.addRow("Surface", self.surface_combo)
        form.addRow("Influence", self.influence_combo)
        transfer_layout.addLayout(form)

        transfer_layout.addWidget(self.remove_unused_checkbox)
        transfer_layout.addWidget(self.transfer_button)
        layout.addWidget(transfer_box)

        # TOOLS
        tools_box, tools_layout = self._box("TOOLS (SELECTED MESHES)")
        tools_layout.addWidget(self.rename_button)
        tools_layout.addWidget(self.unused_button)

        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.select_influences_button)
        row.addWidget(self.unbind_button)
        tools_layout.addLayout(row)

        layout.addWidget(tools_box)

        layout.addWidget(self.report_label)
        layout.addStretch()

    @staticmethod
    def _box(text):
        box = QtWidgets.QFrame()
        box.setFrameShape(QtWidgets.QFrame.StyledPanel)

        box_layout = QtWidgets.QVBoxLayout(box)

        title = QtWidgets.QLabel(text)
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        box_layout.addWidget(title)

        return box, box_layout

    def create_connections(self):

        self.transfer_button.clicked.connect(lambda: self.transfer_skin())
        self.rename_button.clicked.connect(lambda: self.rename_skin_clusters())
        self.unused_button.clicked.connect(lambda: self.remove_unused())
        self.select_influences_button.clicked.connect(lambda: self.select_influences())
        self.unbind_button.clicked.connect(lambda: self.unbind())

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def pattern(self):
        pattern = self.name_field.text().strip() or skinU.DEFAULT_SKIN_NAME

        if "{name}" not in pattern:
            log.warning("Le nom doit contenir '{name}' : nom par défaut utilisé.")
            return skinU.DEFAULT_SKIN_NAME

        return pattern

    def run(self, label, action):
        """action() in one undo chunk, the Maya selection kept; errors to the log."""

        try:
            return sceneU.run_undo(label, action, keep_selection=True)
        finally:
            self.skinChanged.emit()

    def selected(self, minimum=1):
        geometries = selected_geometries()

        if len(geometries) < minimum:
            log.warning("Sélectionne " + ("la source puis la ou les cibles." if minimum > 1 else "un ou plusieurs meshes."))
            return None

        return geometries

    def transfer_skin(self):
        geometries = self.selected(minimum=2)

        if not geometries:
            return

        source, targets = geometries[0], geometries[1:]
        pattern = self.pattern()
        surface = self.surface_combo.currentText()
        influence = self.influence_combo.currentData()
        remove_unused = self.remove_unused_checkbox.isChecked()

        def action():
            done = []

            for target in targets:
                skin = skinU.transfer_skin(
                    source, target,
                    pattern=pattern,
                    surface_association=surface,
                    influence_association=influence,
                    remove_unused=remove_unused,
                )

                if skin:
                    done.append(f"{target.split('|')[-1]} ({skin})")

            return done

        done = self.run("Transfer Skin", action)

        if done:
            log.success(f"Skin transféré depuis '{source.split('|')[-1]}' : {', '.join(done)}")
            self.report_label.setText(f"Transfer : {len(done)} cible(s).")

    def for_each_skinned(self, label, action):
        """action(geometry, skin) on each selected skinned geometry. Returns [(geometry, result)]."""

        geometries = self.selected()

        if not geometries:
            return []

        def run_all():
            results = []

            for geometry in geometries:
                skin = skinU.get_skin_cluster(geometry)

                if not skin:
                    log.warning(f"'{geometry.split('|')[-1]}' n'a pas de skinCluster.")
                    continue

                results.append((geometry, action(geometry, skin)))

            return results

        return self.run(label, run_all) or []

    def rename_skin_clusters(self):
        pattern = self.pattern()
        results = self.for_each_skinned("Rename SkinClusters", lambda geo, skin: skinU.rename_skin_cluster(geo, pattern))

        if results:
            self.report_label.setText("Renommés : " + ", ".join(name for _, name in results if name))

    def remove_unused(self):
        results = self.for_each_skinned("Remove Unused Influences", lambda geo, skin: skinU.remove_unused_influences(skin))

        if results:
            total = sum(len(removed) for _, removed in results)
            self.report_label.setText(f"{total} influence(s) retirée(s) sur {len(results)} skin(s).")

    def select_influences(self):
        geometries = self.selected()

        if not geometries:
            return

        joints = []

        for geometry in geometries:
            skin = skinU.get_skin_cluster(geometry)

            for joint in skinU.get_influences(skin) if skin else []:
                if joint not in joints:
                    joints.append(joint)

        if joints:
            sceneU.select(joints)
            self.report_label.setText(f"{len(joints)} influence(s) sélectionnée(s).")
        else:
            log.warning("Aucun skinCluster sur la sélection.")

    def unbind(self):
        geometries = self.selected()

        if not geometries:
            return

        answer = QtWidgets.QMessageBox.question(
            self, "Unbind Skin", f"Supprimer le skin de {len(geometries)} mesh(es) ?"
        )

        if answer != QtWidgets.QMessageBox.Yes:
            return

        count = self.run("Unbind Skin", lambda: sum(skinU.delete_skin(geometry) for geometry in geometries))

        if count is not None:
            self.report_label.setText(f"{count} skin(s) supprimé(s).")
