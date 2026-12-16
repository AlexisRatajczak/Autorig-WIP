from PySide6 import QtWidgets, QtCore

from ....core import log
from ....core.utilities import scene_utilities as sceneU
from ....core.utilities import skinCluster_utilities as skinU
from ....core.utilities import skinTools_utilities as skinToolsU

from importlib import reload

reload(log)
reload(sceneU)
reload(skinU)
reload(skinToolsU)


# ==========================================================
# MAYA 2027 SKIN TOOLS PANEL
# ==========================================================
#
#   The Skin Tools rebuilt as plain buttons in the panel (no Maya window re-parented).
#   Scene / menu / layers API calls: core/utilities/skinTools_utilities.py.
#

# ==========================================================
# SKIN TOOLS PANEL
# ==========================================================

class SkinToolsPanel(QtWidgets.QWidget):

    """Maya 2027 Skin Tools rebuilt as panel tools: target, layers, skin menu actions."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.target = None            # mesh transform
        self.api = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.update_state()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_layers()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.status_label = QtWidgets.QLabel()
        self.status_label.setWordWrap(True)

        # TARGET
        self.target_field = QtWidgets.QLineEdit()
        self.target_field.setReadOnly(True)
        self.target_field.setPlaceholderText("Mesh skinné")
        self.target_button = QtWidgets.QPushButton("<<")
        self.target_button.setFixedWidth(32)
        self.target_button.setToolTip("Prend le mesh skinné sélectionné.")
        self.skin_label = QtWidgets.QLabel("")
        self.skin_label.setStyleSheet("color: #888;")

        # SKIN LAYERS (menu actions)
        self.init_button = QtWidgets.QPushButton("Initialize Layers")
        self.init_button.setToolTip("Skin > Initialize Skin Layers sur le mesh cible.")
        self.delete_layers_button = QtWidgets.QPushButton("Delete Layers")
        self.delete_layers_button.setToolTip("Skin > Delete Skin Layers (les poids du skinCluster restent).")
        self.reset_button = QtWidgets.QPushButton("Reset to Default Weights")
        self.reset_button.setToolTip("Skin > Reset to Default Weights.")

        # LAYERS
        self.layer_list = QtWidgets.QListWidget()
        self.layer_list.setMinimumHeight(160)
        self.layer_list.setToolTip("Case : layer actif / inactif. Double-clic : renommer.")

        self.add_layer_button = QtWidgets.QPushButton("+ Add")
        self.delete_layer_button = QtWidgets.QPushButton("Delete")
        self.refresh_button = QtWidgets.QPushButton("Refresh")

        self.opacity_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_field = QtWidgets.QSpinBox()
        self.opacity_field.setRange(0, 100)
        self.opacity_field.setSuffix(" %")
        self.opacity_field.setFixedWidth(65)

        # WINDOW
        self.open_button = QtWidgets.QPushButton("Open Full Skin Tools Window")
        self.open_button.setToolTip("Fenêtre complète (Paint, Mirror, Effects...) : Skin > Skin Tools.")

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

        layout.addWidget(self.status_label)

        # TARGET
        target_box, target_layout = self._box("TARGET")
        target_row = QtWidgets.QHBoxLayout()
        target_row.addWidget(self.target_field, 1)
        target_row.addWidget(self.target_button)
        target_layout.addLayout(target_row)
        target_layout.addWidget(self.skin_label)
        layout.addWidget(target_box)

        # SKIN LAYERS
        setup_box, setup_layout = self._box("SKIN LAYERS")
        setup_row = QtWidgets.QHBoxLayout()
        setup_row.addWidget(self.init_button)
        setup_row.addWidget(self.delete_layers_button)
        setup_layout.addLayout(setup_row)
        setup_layout.addWidget(self.reset_button)
        layout.addWidget(setup_box)

        # LAYERS
        layers_box, layers_layout = self._box("LAYERS")
        layers_layout.addWidget(self.layer_list)

        layer_buttons = QtWidgets.QHBoxLayout()
        layer_buttons.addWidget(self.add_layer_button)
        layer_buttons.addWidget(self.delete_layer_button)
        layer_buttons.addWidget(self.refresh_button)
        layers_layout.addLayout(layer_buttons)

        opacity_row = QtWidgets.QHBoxLayout()
        opacity_row.addWidget(QtWidgets.QLabel("Opacity"))
        opacity_row.addWidget(self.opacity_slider, 1)
        opacity_row.addWidget(self.opacity_field)
        layers_layout.addLayout(opacity_row)

        layout.addWidget(layers_box)

        layout.addWidget(self.open_button)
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

        self.target_button.clicked.connect(lambda: self.set_target_from_selection())

        self.init_button.clicked.connect(lambda: self.run_menu_on_target("Initialize Skin Layers"))
        self.delete_layers_button.clicked.connect(lambda: self.run_menu_on_target("Delete Skin Layers"))
        self.reset_button.clicked.connect(lambda: self.run_menu_on_target("Reset to Default Weights"))

        self.add_layer_button.clicked.connect(lambda: self.add_layer())
        self.delete_layer_button.clicked.connect(lambda: self.delete_layer())
        self.refresh_button.clicked.connect(lambda: self.refresh_layers())

        self.layer_list.itemChanged.connect(lambda item: self.layer_item_changed(item))
        self.layer_list.currentItemChanged.connect(lambda current, previous: self.current_layer_changed())

        self.opacity_slider.valueChanged.connect(lambda value: self.opacity_field.setValue(value))
        self.opacity_field.valueChanged.connect(lambda value: self.opacity_slider.setValue(value))
        self.opacity_slider.sliderReleased.connect(lambda: self.set_opacity(self.opacity_slider.value()))
        self.opacity_field.editingFinished.connect(lambda: self.set_opacity(self.opacity_field.value()))

        self.open_button.clicked.connect(lambda: self.open_window())

    # ------------------------------------------------------
    # STATE
    # ------------------------------------------------------

    def update_state(self):
        """Status text + buttons enabled from the Maya version, the API and the target."""

        version_ok = skinToolsU.maya_version_ok()
        self.api = skinToolsU.skin_api() if version_ok else None

        if not version_ok:
            self.status_label.setText(f"Maya {sceneU.maya_version()} : Skin Tools demande Maya 2027 ou plus.")
            self.status_label.setStyleSheet("color: #e0a458;")
        elif self.api is None:
            self.status_label.setText(
                "API des layers introuvable : seuls les boutons du menu Skin et la fenêtre complète marchent."
            )
            self.status_label.setStyleSheet("color: #e0a458;")
        else:
            self.status_label.setText("Skin Tools (Maya 2027) : skinning par layers.")
            self.status_label.setStyleSheet("color: #888;")

        has_target = sceneU.exists(self.target)

        for button in (self.init_button, self.delete_layers_button, self.reset_button):
            button.setEnabled(version_ok and has_target)

        layers_ok = version_ok and has_target and self.api is not None

        for widget in (self.add_layer_button, self.delete_layer_button, self.refresh_button,
                       self.layer_list, self.opacity_slider, self.opacity_field):
            widget.setEnabled(layers_ok)

        self.open_button.setEnabled(version_ok)

    def set_target_from_selection(self):
        """Target = first selected mesh with a skinCluster."""

        for node in sceneU.selected_transforms(shape_types="mesh"):
            if skinU.get_skin_cluster(node):
                self.set_target(node)
                return

        log.warning("Sélectionne un mesh avec un skinCluster.")

    def set_target(self, mesh):
        """Use 'mesh' (skinned) as target: called by the tab when a mesh is picked in the list."""

        skin = skinU.get_skin_cluster(mesh) if sceneU.exists(mesh) else None

        self.target = mesh if skin else None
        self.target_field.setText(mesh.split("|")[-1] if skin else "")
        self.skin_label.setText(skin or "")

        self.update_state()
        self.refresh_layers()

    # ------------------------------------------------------
    # MENU ACTIONS
    # ------------------------------------------------------

    def run_menu_on_target(self, label):
        """Run 'Skin > label' with the target selected (the Maya selection is restored)."""

        if not sceneU.exists(self.target):
            log.warning("Choisis d'abord un mesh skinné.")
            return

        try:
            if not skinToolsU.run_menu_item_on(label, self.target):
                log.warning(f"'Skin > {label}' introuvable dans le menu Skin de Maya.")
        except Exception as error:
            log.error(f"{label} : {error}")

        self.refresh_layers()

    def open_window(self):
        if not skinToolsU.open_skin_tools():
            log.warning("Skin Tools introuvable : 'Skin > Skin Tools' dans le menu Rigging de Maya.")

    # ------------------------------------------------------
    # LAYERS
    # ------------------------------------------------------

    def layers(self):
        if not self.api or not self.target:
            return None

        return skinToolsU.get_layers(self.api, self.target)

    def refresh_layers(self):
        """Layer list of the target (top layer first), the current layer kept."""

        current = self.current_layer_id()

        self.layer_list.blockSignals(True)

        try:
            self.layer_list.clear()
            layers = self.layers()

            if layers is None:
                if self.target and self.api:
                    item = QtWidgets.QListWidgetItem("Pas de layers : 'Initialize Layers'")
                    item.setFlags(QtCore.Qt.NoItemFlags)
                    self.layer_list.addItem(item)
                return

            for layer in reversed(list(layers.list())):
                depth = 0
                parent = getattr(layer, "parent", None)

                while parent is not None and depth < 10:
                    depth += 1
                    parent = getattr(parent, "parent", None)

                item = QtWidgets.QListWidgetItem("    " * depth + str(layer.name))
                item.setData(QtCore.Qt.UserRole, layer.id)
                item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable | QtCore.Qt.ItemIsEditable)
                item.setCheckState(QtCore.Qt.Checked if getattr(layer, "enabled", True) else QtCore.Qt.Unchecked)
                self.layer_list.addItem(item)

                if layer.id == current:
                    self.layer_list.setCurrentItem(item)
        except Exception as error:
            log.error(f"Skin layers : {error}")
        finally:
            self.layer_list.blockSignals(False)

        self.current_layer_changed()

    def current_layer_id(self):
        item = self.layer_list.currentItem()
        return item.data(QtCore.Qt.UserRole) if item else None

    def find_layer(self, layer_id):
        layers = self.layers()

        if layers is None or layer_id is None:
            return None

        for layer in layers.list():
            if layer.id == layer_id:
                return layer

        return None

    def current_layer_changed(self):
        """Opacity widgets follow the current layer."""

        layer = self.find_layer(self.current_layer_id())
        value = int(round(float(getattr(layer, "opacity", 1.0)) * 100)) if layer else 100

        for widget in (self.opacity_slider, self.opacity_field):
            widget.blockSignals(True)
            widget.setValue(value)
            widget.blockSignals(False)

    def edit_layer(self, label, action):
        """action(layer) on the current layer in one undo chunk, then refresh."""

        layer = self.find_layer(self.current_layer_id())

        if layer is None:
            log.warning("Choisis un layer.")
            return

        sceneU.run_undo(label, action, layer)

    def add_layer(self):
        layers = self.layers()

        if layers is None:
            log.warning("Initialise d'abord les layers du mesh ('Initialize Layers').")
            return

        name, ok = QtWidgets.QInputDialog.getText(self, "Add Layer", "Layer name :", text="New Layer")

        if not ok or not name.strip():
            return

        layer = sceneU.run_undo("Add Skin Layer", layers.add, name.strip())

        self.refresh_layers()

        if layer is not None:
            for row in range(self.layer_list.count()):
                if self.layer_list.item(row).data(QtCore.Qt.UserRole) == layer.id:
                    self.layer_list.setCurrentRow(row)

    def delete_layer(self):
        layer = self.find_layer(self.current_layer_id())

        if layer is None:
            log.warning("Choisis un layer.")
            return

        answer = QtWidgets.QMessageBox.question(self, "Delete Layer", f"Supprimer le layer '{layer.name}' ?")

        if answer != QtWidgets.QMessageBox.Yes:
            return

        self.edit_layer("Delete Skin Layer", lambda current: self.layers().delete(current))
        self.refresh_layers()

    def layer_item_changed(self, item):
        """Check box = enabled, edited text = new name."""

        layer = self.find_layer(item.data(QtCore.Qt.UserRole))

        if layer is None:
            return

        enabled = item.checkState() == QtCore.Qt.Checked
        name = item.text().strip()

        def apply():
            if bool(getattr(layer, "enabled", True)) != enabled:
                layer.enabled = enabled

            if name and name != layer.name:
                layer.name = name

        sceneU.run_undo("Edit Skin Layer", apply)

        self.refresh_layers()

    def set_opacity(self, percent):
        self.edit_layer("Skin Layer Opacity", lambda layer: setattr(layer, "opacity", percent / 100.0))
