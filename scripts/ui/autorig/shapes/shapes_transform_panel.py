from PySide6 import QtWidgets

from . import shapes_common
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(shapes_common)
reload(shapeU)
reload(sceneU)


AXES = "XYZ"
ROTATE_STEPS = (-90, -45, -15, 15, 45, 90)
SCALE_STEPS = (0.5, 0.75, 0.9, 1.1, 1.5, 2.0)
OFFSET_STEPS = (-10, -5, -1, 1, 5, 10)


# ==========================================================
# SHAPES TRANSFORM PANEL (CVs)
# ==========================================================

class ShapesTransformPanel(shapes_common.Panel):

    """Rotate / scale / offset the CVs of the selected ctrls (the ctrl transform is untouched)."""

    def __init__(self, parent=None):
        super().__init__("TRANSFORM CVs", parent)

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.center_pivot_checkbox = QtWidgets.QCheckBox("Pivot at shape center")
        self.center_pivot_checkbox.setChecked(True)
        self.center_pivot_checkbox.setToolTip("Sinon : rotation / scale autour de l'origine du ctrl.")

        # Rotate: one row per axis, one button per step.
        self.rotate_buttons = {
            (axis, angle): shapes_common.small_button(f"{angle:+d}°", f"Rotate {axis} {angle:+d}°")
            for axis in AXES for angle in ROTATE_STEPS
        }
        self.rotate_fields = [self._spin(-360, 360, 0.0, 1) for _ in AXES]
        self.rotate_button = QtWidgets.QPushButton("Rotate")

        # Scale: quick factors + free factor.
        self.scale_buttons = {
            factor: shapes_common.small_button(f"x{factor:g}", f"Scale x {factor:g}")
            for factor in SCALE_STEPS
        }
        self.scale_field = self._spin(0.001, 1000, 1.2, 3, step=0.1)
        self.scale_button = QtWidgets.QPushButton("Scale")

        # Offset: one row per axis, one button per step.
        self.offset_buttons = {
            (axis, step): shapes_common.small_button(f"{step:+d}", f"Offset {axis} {step:+d}")
            for axis in AXES for step in OFFSET_STEPS
        }
        self.translate_fields = [self._spin(-1000, 1000, 0.0, 3, step=0.1) for _ in AXES]
        self.translate_button = QtWidgets.QPushButton("Offset")

    @staticmethod
    def _spin(minimum, maximum, value, decimals, step=1.0):
        spin = QtWidgets.QDoubleSpinBox()
        spin.setRange(minimum, maximum)
        spin.setDecimals(decimals)
        spin.setSingleStep(step)
        spin.setValue(value)
        spin.setMinimumWidth(0)
        return spin

    @staticmethod
    def _axis_grid(buttons, steps):
        """Rows 'X' / 'Y' / 'Z': colored axis label + one button per step."""

        return shapes_common.button_grid(
            [[shapes_common.axis_label(axis)] + [buttons[(axis, step)] for step in steps] for axis in AXES]
        )

    @staticmethod
    def _fields_row(fields, button):
        """X / Y / Z fields (axis colored labels) + apply button."""

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(3)

        for axis, field in zip(AXES, fields):
            row.addWidget(shapes_common.axis_label(axis))
            row.addWidget(field, 1)

        row.addWidget(button)
        return row

    def build_layout(self):

        self.content.addWidget(self.center_pivot_checkbox)

        # ROTATE
        self.content.addWidget(shapes_common.section("Rotate"))
        self.content.addLayout(self._axis_grid(self.rotate_buttons, ROTATE_STEPS))
        self.content.addLayout(self._fields_row(self.rotate_fields, self.rotate_button))

        # SCALE
        self.content.addWidget(shapes_common.section("Scale"))
        self.content.addLayout(shapes_common.button_grid([[self.scale_buttons[f] for f in SCALE_STEPS]]))

        scale_row = QtWidgets.QHBoxLayout()
        scale_row.setSpacing(3)
        scale_row.addWidget(QtWidgets.QLabel("Factor"))
        scale_row.addWidget(self.scale_field, 1)
        scale_row.addWidget(self.scale_button)
        self.content.addLayout(scale_row)

        # OFFSET
        self.content.addWidget(shapes_common.section("Offset"))
        self.content.addLayout(self._axis_grid(self.offset_buttons, OFFSET_STEPS))
        self.content.addLayout(self._fields_row(self.translate_fields, self.translate_button))

        self.content.addStretch()

    def create_connections(self):

        for (axis, angle), button in self.rotate_buttons.items():
            button.clicked.connect(
                lambda checked=False, a=axis, d=angle: self.rotate_shapes(self._axis_vector(a, d))
            )

        for factor, button in self.scale_buttons.items():
            button.clicked.connect(lambda checked=False, f=factor: self.scale_shapes(f))

        for (axis, step), button in self.offset_buttons.items():
            button.clicked.connect(
                lambda checked=False, a=axis, s=step: self.translate_shapes(self._axis_vector(a, s))
            )

        self.rotate_button.clicked.connect(lambda: self.rotate_shapes([f.value() for f in self.rotate_fields]))
        self.scale_button.clicked.connect(lambda: self.scale_shapes(self.scale_field.value()))
        self.translate_button.clicked.connect(lambda: self.translate_shapes([f.value() for f in self.translate_fields]))

    @staticmethod
    def _axis_vector(axis, value):
        return [float(value) if a == axis else 0.0 for a in AXES]

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def get_pivot(self, ctrl):
        """Object space center of the CVs of 'ctrl' (pivot option), else the ctrl origin."""

        if not self.center_pivot_checkbox.isChecked():
            return (0.0, 0.0, 0.0)

        return shapeU.shapes_center(ctrl)

    def rotate_shapes(self, rotate):
        shapeU.run_on_selection(
            "Rotate Shapes",
            lambda ctrl: shapeU.control(ctrl).transform_shape(rotate=rotate, pivot=self.get_pivot(ctrl))
        )

    def scale_shapes(self, factor):
        shapeU.run_on_selection(
            "Scale Shapes",
            lambda ctrl: shapeU.control(ctrl).transform_shape(scale=factor, pivot=self.get_pivot(ctrl))
        )

    def translate_shapes(self, translate):
        shapeU.run_on_selection(
            "Offset Shapes",
            lambda ctrl: shapeU.control(ctrl).transform_shape(translate=translate)
        )
