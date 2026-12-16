from PySide6 import QtWidgets

from . import shapes_common
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(shapes_common)
reload(shapeU)
reload(sceneU)


# ==========================================================
# SHAPES COPY PANEL (copy / paste + mirror)
# ==========================================================

class ShapesCopyPanel(shapes_common.Panel):

    """Copy / paste the shapes between ctrls, mirror them L_ <-> R_."""

    def __init__(self, parent=None):
        super().__init__("COPY / PASTE / MIRROR", parent)

        self.clipboard = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    def build_widgets(self):

        self.copy_button = QtWidgets.QPushButton("Copy")
        self.copy_button.setToolTip("Copie les shapes du premier ctrl sélectionné.")
        self.paste_button = QtWidgets.QPushButton("Paste")
        self.paste_button.setEnabled(False)
        self.paste_style_checkbox = QtWidgets.QCheckBox("Paste color / line width")
        self.clipboard_label = QtWidgets.QLabel("Clipboard: empty")
        self.clipboard_label.setWordWrap(True)

        self.mirror_world_checkbox = QtWidgets.QCheckBox("World mirror (X)")
        self.mirror_world_checkbox.setChecked(True)
        self.mirror_world_checkbox.setToolTip(
            "Coché : les CVs du ctrl opposé sont placés en miroir monde sur X.\n"
            "Décoché : copie des CVs en espace objet (ctrls déjà en behavior mirror)."
        )
        self.mirror_style_checkbox = QtWidgets.QCheckBox("Mirror color / line width")

        # Direction: the selected ctrl can be on either side, the direction picks the source.
        self.left_to_right_button = QtWidgets.QPushButton("L  →  R")
        self.right_to_left_button = QtWidgets.QPushButton("R  →  L")
        self.direction_group = QtWidgets.QButtonGroup(self)
        self.direction_group.setExclusive(True)

        for button in (self.left_to_right_button, self.right_to_left_button):
            button.setCheckable(True)
            button.setMinimumWidth(0)
            self.direction_group.addButton(button)

        self.left_to_right_button.setChecked(True)
        self.left_to_right_button.setToolTip("Les shapes des ctrls L_ sont copiées sur les R_.")
        self.right_to_left_button.setToolTip("Les shapes des ctrls R_ sont copiées sur les L_.")

        self.mirror_button = QtWidgets.QPushButton("Mirror Shapes")
        self.mirror_button.setToolTip(
            "Sélectionne des ctrls L_ ou R_ (peu importe le côté) :\n"
            "le sens choisi décide quel côté est la source."
        )

    def build_layout(self):

        self.content.addWidget(shapes_common.section("Copy / Paste"))

        copy_row = QtWidgets.QHBoxLayout()
        copy_row.addWidget(self.copy_button)
        copy_row.addWidget(self.paste_button)
        self.content.addLayout(copy_row)
        self.content.addWidget(self.paste_style_checkbox)
        self.content.addWidget(self.clipboard_label)

        self.content.addWidget(shapes_common.section("Mirror"))

        direction_row = QtWidgets.QHBoxLayout()
        direction_row.setSpacing(3)
        direction_row.addWidget(QtWidgets.QLabel("Direction"))
        direction_row.addWidget(self.left_to_right_button, 1)
        direction_row.addWidget(self.right_to_left_button, 1)
        self.content.addLayout(direction_row)

        options_row = QtWidgets.QHBoxLayout()
        options_row.addWidget(self.mirror_world_checkbox)
        options_row.addWidget(self.mirror_style_checkbox)
        options_row.addStretch()
        self.content.addLayout(options_row)

        self.content.addWidget(self.mirror_button)

        self.content.addStretch()

    def create_connections(self):

        self.copy_button.clicked.connect(self.copy_shapes)
        self.paste_button.clicked.connect(self.paste_shapes)
        self.mirror_button.clicked.connect(self.mirror_shapes)

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def copy_shapes(self):
        """Keep the shapes of the first selected ctrl."""

        ctrls = shapeU.selected_ctrls()

        if not ctrls:
            return

        data = shapeU.control(ctrls[0]).get_shapes_data()

        if not data or not data.get("shapes"):
            log.warning(f"'{ctrls[0]}' n'a pas de curve à copier.")
            return

        self.clipboard = data
        self.paste_button.setEnabled(True)
        self.clipboard_label.setText(f"Clipboard: {data['name']} ({len(data['shapes'])} shape(s))")

    def paste_shapes(self):
        """Apply the copied shapes on the selected ctrls (their color / width kept unless asked)."""

        if not self.clipboard:
            log.warning("Copie d'abord les shapes d'un ctrl.")
            return

        keep_style = self.paste_style_checkbox.isChecked()

        def paste(ctrl):
            color, width = shapeU.get_style(ctrl)
            data = shapeU.clean_shapes_data(self.clipboard, color, width, keep_style=keep_style)

            shapeU.control(ctrl).set_shapes_data(data)
            shapeU.rename_shapes(ctrl)

        ctrls = shapeU.run_on_selection("Paste Shapes", paste)

        if ctrls:
            log.success(f"Shapes collées sur {len(ctrls)} ctrl(s).")

    def source_prefix(self):
        """Side prefix copied from: 'L_' (L -> R) or 'R_' (R -> L)."""

        return "R_" if self.right_to_left_button.isChecked() else "L_"

    def mirror_shapes(self):
        """
        For each selected L_ / R_ ctrl (either side), copy the shapes of the source side
        (direction buttons) onto the opposite ctrl. A pair selected twice is done once.
        """

        world = self.mirror_world_checkbox.isChecked()
        keep_style = self.mirror_style_checkbox.isChecked()
        source_side = self.source_prefix()
        done = []
        pairs = set()

        def mirror(ctrl):
            name = ctrl.split("|")[-1]
            side = shapeU.side_prefix(ctrl)

            if not side:
                log.warning(f"'{name}' n'a pas de préfixe L_ / R_.")
                return

            other = shapeU.mirror_name(ctrl)

            if not sceneU.exists(other):
                log.warning(f"Pas de ctrl opposé pour '{name}'.")
                return

            source, target = (ctrl, other) if side == source_side else (other, ctrl)
            key = (shapeU.short_name(source), shapeU.short_name(target))

            if key in pairs:
                return

            pairs.add(key)

            if not shapeU.curve_shapes(source):
                log.warning(f"'{source.split('|')[-1]}' n'a pas de curve à mirrorer.")
                return

            color, width = shapeU.get_style(target)
            data = shapeU.control(source).get_shapes_data()
            data = shapeU.clean_shapes_data(data, color, width, keep_style=keep_style)

            shapeU.control(target).set_shapes_data(data)
            shapeU.rename_shapes(target)

            if world:
                shapeU.mirror_world_cvs(source, target)

            done.append(target)

        label = "L -> R" if source_side == "L_" else "R -> L"
        shapeU.run_on_selection(f"Mirror Shapes {label}", mirror)

        if done:
            log.success(f"Shapes mirrorées ({label}) sur : {', '.join(name.split('|')[-1] for name in done)}")
