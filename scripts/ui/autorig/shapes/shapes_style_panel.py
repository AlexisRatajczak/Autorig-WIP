import colorsys
import json
import os

from PySide6 import QtWidgets, QtCore

from . import shapes_common
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(shapes_common)
reload(shapeU)
reload(sceneU)


# ----------------------------------------------------------
# PALETTE: 100 colors, 10 per row, gradient families
# (layout idea from the "Broad" palette of Color Marker by Klaudio Ladavac).
# Each family: one channel ramps, the two others are fixed.
# ----------------------------------------------------------

PALETTE_COLUMNS = 10
LINE_WIDTH_SLIDER_MAX = 10.0

SWATCH_SIZE = 22

# Base presets: the rig default colors (side -> type -> RGB).
COLORS_CONFIG_PATH = os.path.normpath(os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "..", "config", "colorCtrl_config.json"
))
CONFIG_GROUPS = (("FK", ("FK Main", "FK Secondary")),
                 ("IK", ("IK Main", "IK Secondary")),
                 ("Tweaker", ("Tweaker Main", "Tweaker Secondary")))


def load_config_colors():
    """{side: {type: (r, g, b)}} from colorCtrl_config.json ({} when missing / invalid)."""

    try:
        with open(COLORS_CONFIG_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError) as error:
        log.warning(f"Presets de base illisibles ({COLORS_CONFIG_PATH}) : {error}")
        return {}

    colors = {}

    for side, types in (data or {}).items():
        if not isinstance(types, dict):
            continue

        colors[side] = {
            name: tuple(float(v) for v in rgb[:3])
            for name, rgb in types.items()
            if isinstance(rgb, (list, tuple)) and len(rgb) >= 3
        }

    return colors


def _ramp(color, start, end, count):
    """'count' colors, color(t) with t going from 'start' to 'end'."""

    return [color(start + (end - start) * i / float(count - 1)) for i in range(count)]


PALETTE = (
    _ramp(lambda t: (t, 0.25, 0.30), 0.60, 1.00, 10)        # reds
    + _ramp(lambda t: (0.90, t, 0.17), 0.20, 1.00, 20)      # oranges -> yellows
    + _ramp(lambda t: (t, 0.80, 0.20), 1.00, 0.20, 20)      # yellow greens -> greens
    + _ramp(lambda t: (0.15, 0.65, t), 0.17, 0.96, 10)      # greens -> teals
    + _ramp(lambda t: (0.25, t, 0.85), 1.00, 0.20, 20)      # cyans -> blues
    + _ramp(lambda t: (t, 0.30, 0.70), 0.17, 0.96, 10)      # violets -> pinks
    + _ramp(lambda t: (0.95, 0.30, t), 0.58, 0.20, 10)      # pinks -> corals
)


def to_linear(rgb):
    """Display (sRGB) -> linear: what overrideColorRGB needs to show the swatch color."""

    return tuple(
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in rgb
    )


def to_display(rgb):
    """Linear -> display (sRGB): inverse of to_linear (read back an override color)."""

    return tuple(
        value * 12.92 if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055
        for value in rgb
    )


def to_hex(rgb):
    return "#" + "".join(f"{int(round(max(0.0, min(1.0, v)) * 255)):02x}" for v in rgb)


def _css(rgb):
    r, g, b = (int(max(0.0, min(1.0, v)) * 255) for v in rgb)
    return f"rgb({r},{g},{b})"


def slider_style(stops):
    """Horizontal slider with a gradient groove: 'stops' = [(position 0-1, rgb), ...]."""

    gradient = ", ".join(f"stop:{position:.3f} {_css(rgb)}" for position, rgb in stops)

    return (
        "QSlider { min-height: 16px; }"
        "QSlider::groove:horizontal { height: 8px; border-radius: 4px; border: 1px solid #222;"
        f" background: qlineargradient(x1:0, y1:0, x2:1, y2:0, {gradient}); }}"
        "QSlider::handle:horizontal { width: 8px; margin: -5px 0; border-radius: 4px;"
        " background: #f0f0f0; border: 1px solid #222; }"
        "QSlider::sub-page:horizontal, QSlider::add-page:horizontal { background: transparent; }"
    )


HUE_STYLE = slider_style([(i / 6.0, colorsys.hsv_to_rgb((i % 6) / 6.0, 1, 1)) for i in range(7)])


# ==========================================================
# SHAPES STYLE PANEL (color + line width)
# ==========================================================

class ShapesStylePanel(shapes_common.Panel):

    """Color (shapes + outliner) and line width of the selected ctrls."""

    def __init__(self, parent=None):
        super().__init__("COLOR / LINE WIDTH", parent)

        self.color = (1.0, 1.0, 0.0)

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        self.set_current_color(self.color)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.palette_buttons = []

        for rgb in PALETTE:
            button = self.make_swatch(rgb, "Clic : applique la couleur sur les ctrls sélectionnés")
            self.palette_buttons.append((button, rgb))

        # Full width current color bar on top of the panel (click = apply).
        self.color_bar = QtWidgets.QPushButton()
        self.color_bar.setFixedHeight(26)
        self.color_bar.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.color_bar.setCursor(QtCore.Qt.PointingHandCursor)
        self.color_bar.setToolTip("Couleur courante : clic pour l'appliquer.")

        # Base presets (colorCtrl_config.json): one row per side, Main / Secondary per type.
        self.config_colors = load_config_colors()
        self.config_buttons = []

        for side, types in self.config_colors.items():
            for _, names in CONFIG_GROUPS:
                for name in names:
                    if name in types:
                        rgb = types[name]
                        button = self.make_swatch(
                            rgb, f"{side} - {name}  {to_hex(rgb).upper()}\nClic : applique la couleur"
                        )
                        self.config_buttons.append((button, rgb, side, name))

        # Current color (click = apply).
        self.color_button = QtWidgets.QPushButton()
        self.color_button.setFixedSize(45, 25)
        self.color_button.setCursor(QtCore.Qt.PointingHandCursor)
        self.color_button.setToolTip("Couleur courante : clic pour l'appliquer.")

        self.hex_label = QtWidgets.QLabel()
        self.hex_label.setStyleSheet("color: #aaa; font-family: Consolas, monospace;")

        self.get_button = QtWidgets.QPushButton("Get")
        self.get_button.setToolTip("Reprend la couleur (RGB) et l'épaisseur du premier ctrl sélectionné.")

        # HSV sliders (Hue 0-360, Saturation / Value 0-100).
        self.hsv_sliders = []
        self.hsv_fields = []

        for maximum in (360, 100, 100):
            slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(0, maximum)
            slider.setPageStep(10 if maximum == 360 else 5)

            field = QtWidgets.QSpinBox()
            field.setRange(0, maximum)
            field.setFixedWidth(50)

            self.hsv_sliders.append(slider)
            self.hsv_fields.append(field)

        self.hsv_sliders[0].setStyleSheet(HUE_STYLE)

        self.live_color_checkbox = QtWidgets.QCheckBox("Live")
        self.live_color_checkbox.setChecked(False)
        self.live_color_checkbox.setToolTip(
            "Coché : la couleur est appliquée en relâchant un slider H / S / V\n"
            "(un seul undo par mouvement)."
        )

        self.shapes_checkbox = QtWidgets.QCheckBox("Shapes")
        self.shapes_checkbox.setChecked(True)
        self.shapes_checkbox.setToolTip("Couleur d'override des curves du ctrl.")

        self.outliner_checkbox = QtWidgets.QCheckBox("Outliner")
        self.outliner_checkbox.setChecked(True)
        self.outliner_checkbox.setToolTip("Couleur du ctrl dans l'outliner (useOutlinerColor).")

        self.manage_checkbox = QtWidgets.QCheckBox("Color management")
        self.manage_checkbox.setChecked(True)
        self.manage_checkbox.setToolTip(
            "Coché : la couleur des shapes est convertie en linéaire pour que le viewport\n"
            "affiche la couleur de la pastille (l'outliner reçoit la couleur telle quelle)."
        )

        self.apply_color_button = QtWidgets.QPushButton("Apply Color")
        self.color_off_button = QtWidgets.QPushButton("Color Off")
        self.color_off_button.setToolTip("Désactive la couleur (shapes et / ou outliner selon les cases).")

        self.apply_color_button.setMinimumHeight(28)
        self.color_off_button.setMinimumHeight(28)

        self.line_width_field = QtWidgets.QDoubleSpinBox()
        self.line_width_field.setRange(-1, 50)
        self.line_width_field.setDecimals(1)
        self.line_width_field.setSingleStep(0.5)
        self.line_width_field.setValue(1.0)
        self.line_width_field.setFixedWidth(60)
        self.line_width_field.setToolTip("-1 = épaisseur Maya par défaut.")

        # Slider in tenths: -1.0 -> 10.0 (the field goes higher).
        self.line_width_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.line_width_slider.setRange(-10, int(LINE_WIDTH_SLIDER_MAX * 10))
        self.line_width_slider.setSingleStep(1)
        self.line_width_slider.setPageStep(5)
        self.line_width_slider.setValue(10)
        self.line_width_slider.setToolTip("-1 = épaisseur Maya par défaut.")

        self.live_width_checkbox = QtWidgets.QCheckBox("Live")
        self.live_width_checkbox.setChecked(True)
        self.live_width_checkbox.setToolTip(
            "Coché : l'épaisseur est appliquée en relâchant le slider\n"
            "(un seul undo par mouvement)."
        )

        self.apply_width_button = QtWidgets.QPushButton("Apply Width")

    def make_swatch(self, rgb, tooltip):
        button = QtWidgets.QPushButton()
        button.setFixedSize(SWATCH_SIZE, SWATCH_SIZE)
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.setToolTip(tooltip)
        button.setStyleSheet(self.swatch_style(rgb, radius=3))
        return button

    def build_config_grid(self):
        """Grid: header FK / IK / Tweaker (Main + Secondary under each), one row per side."""

        grid = QtWidgets.QGridLayout()
        grid.setHorizontalSpacing(3)
        grid.setVerticalSpacing(3)

        column = 1
        columns = {}

        for group, names in CONFIG_GROUPS:
            header = QtWidgets.QLabel(group)
            header.setAlignment(QtCore.Qt.AlignCenter)
            header.setStyleSheet("color: #9a9a9a; font-size: 10px;")
            grid.addWidget(header, 0, column, 1, len(names))

            for name in names:
                columns[name] = column
                column += 1

            column += 1  # gap between the types
            grid.setColumnMinimumWidth(column - 1, 6)

        rows = {side: row for row, side in enumerate(self.config_colors, start=1)}

        for side, row in rows.items():
            label = QtWidgets.QLabel(side)
            label.setStyleSheet("color: #bbb;")
            grid.addWidget(label, row, 0)

        for button, _, side, name in self.config_buttons:
            grid.addWidget(button, rows[side], columns[name])

        return grid

    def build_layout(self):

        # Current color, full width, right under the title.
        self.content.addWidget(self.color_bar)

        # PALETTE (centered)
        self.content.addWidget(shapes_common.section("Palette"))

        palette = QtWidgets.QGridLayout()
        palette.setSpacing(3)

        for index, (button, _) in enumerate(self.palette_buttons):
            palette.addWidget(button, index // PALETTE_COLUMNS, index % PALETTE_COLUMNS)

        self.content.addLayout(self._centered(palette))

        # PRESETS: rig default colors (config)
        if self.config_buttons:
            self.content.addWidget(shapes_common.section("Presets"))
            self.content.addLayout(self._centered(self.build_config_grid()))

        # COLOR
        self.content.addWidget(shapes_common.section("Color"))

        current_row = QtWidgets.QHBoxLayout()
        current_row.addWidget(self.color_button)
        current_row.addWidget(self.hex_label)
        current_row.addStretch()
        current_row.addWidget(self.get_button)
        self.content.addLayout(current_row)

        hsv_grid = QtWidgets.QGridLayout()
        hsv_grid.setHorizontalSpacing(6)
        hsv_grid.setVerticalSpacing(4)

        for row, (name, slider, field) in enumerate(zip(("Hue", "Sat", "Val"), self.hsv_sliders, self.hsv_fields)):
            hsv_grid.addWidget(QtWidgets.QLabel(name), row, 0)
            hsv_grid.addWidget(slider, row, 1)
            hsv_grid.addWidget(field, row, 2)

        hsv_grid.setColumnStretch(1, 1)
        self.content.addLayout(hsv_grid)

        targets_row = QtWidgets.QHBoxLayout()
        targets_row.addWidget(QtWidgets.QLabel("Apply on"))
        targets_row.addWidget(self.shapes_checkbox)
        targets_row.addWidget(self.outliner_checkbox)
        targets_row.addStretch()
        targets_row.addWidget(self.live_color_checkbox)
        self.content.addLayout(targets_row)

        self.content.addWidget(self.manage_checkbox)

        color_buttons = QtWidgets.QHBoxLayout()
        color_buttons.setSpacing(3)
        color_buttons.addWidget(self.apply_color_button, 2)
        color_buttons.addWidget(self.color_off_button, 1)
        self.content.addLayout(color_buttons)

        # LINE WIDTH
        self.content.addWidget(shapes_common.section("Line Width"))

        slider_row = QtWidgets.QHBoxLayout()
        slider_row.addWidget(self.line_width_slider, 1)
        slider_row.addWidget(self.line_width_field)
        self.content.addLayout(slider_row)

        width_buttons = QtWidgets.QHBoxLayout()
        width_buttons.addWidget(self.live_width_checkbox)
        width_buttons.addStretch()
        width_buttons.addWidget(self.apply_width_button)
        self.content.addLayout(width_buttons)

        self.content.addStretch()

    @staticmethod
    def _centered(item):
        """HBox with 'item' (layout or widget) between two stretches."""

        row = QtWidgets.QHBoxLayout()
        row.addStretch()

        if isinstance(item, QtWidgets.QLayout):
            row.addLayout(item)
        else:
            row.addWidget(item)

        row.addStretch()
        return row

    def create_connections(self):

        for button, rgb in self.palette_buttons:
            button.clicked.connect(lambda checked=False, c=rgb: self.palette_clicked(c))

        for button, rgb, _, _ in self.config_buttons:
            button.clicked.connect(lambda checked=False, c=rgb: self.palette_clicked(c))

        self.color_bar.clicked.connect(self.apply_color)
        self.color_button.clicked.connect(self.apply_color)
        self.get_button.clicked.connect(self.get_from_selection)
        self.apply_color_button.clicked.connect(self.apply_color)
        self.color_off_button.clicked.connect(self.color_off)
        self.apply_width_button.clicked.connect(self.apply_line_width)

        for slider, field in zip(self.hsv_sliders, self.hsv_fields):
            slider.valueChanged.connect(self.hsv_slider_changed)
            slider.sliderReleased.connect(self.hsv_slider_released)
            field.valueChanged.connect(self.hsv_field_changed)

        self.line_width_slider.valueChanged.connect(self.slider_changed)
        self.line_width_slider.sliderReleased.connect(self.slider_released)
        self.line_width_field.valueChanged.connect(self.field_changed)

    # ------------------------------------------------------
    # CURRENT COLOR / HSV
    # ------------------------------------------------------

    @staticmethod
    def swatch_style(rgb, radius=3):
        r, g, b = (int(max(0.0, min(1.0, value)) * 255) for value in rgb)

        return (
            f"QPushButton {{ background-color: rgb({r},{g},{b}); border: 1px solid #222; "
            f"border-radius: {radius}px; min-height: 0; min-width: 0; padding: 0; }}"
            f"QPushButton:hover {{ border: 1px solid white; }}"
        )

    def set_color_button(self, rgb):
        """Paint the current color button with 'rgb' (0-1)."""

        self.color_button.setStyleSheet(self.swatch_style(rgb))
        self.color_bar.setStyleSheet(self.swatch_style(rgb, radius=4))
        self.hex_label.setText(to_hex(rgb).upper())

    def hsv_values(self):
        """(h, s, v) 0-1 from the sliders."""

        h, s, v = (slider.value() for slider in self.hsv_sliders)
        return h / 360.0, s / 100.0, v / 100.0

    def set_hsv_widgets(self, h, s, v):
        """Sliders + fields from (h, s, v) 0-1, without signals."""

        for widget_list in (self.hsv_sliders, self.hsv_fields):
            for widget, value, scale in zip(widget_list, (h, s, v), (360, 100, 100)):
                widget.blockSignals(True)
                widget.setValue(int(round(value * scale)))
                widget.blockSignals(False)

    def update_hsv_gradients(self):
        """Saturation / value grooves follow the current hue (and value / saturation)."""

        h, s, v = self.hsv_values()

        self.hsv_sliders[1].setStyleSheet(slider_style([
            (0.0, colorsys.hsv_to_rgb(h, 0.0, v)), (1.0, colorsys.hsv_to_rgb(h, 1.0, v)),
        ]))
        self.hsv_sliders[2].setStyleSheet(slider_style([
            (0.0, (0.0, 0.0, 0.0)), (1.0, colorsys.hsv_to_rgb(h, s, 1.0)),
        ]))

    def set_current_color(self, rgb):
        """Current color from 'rgb' (0-1): swatch + HSV sliders (hue kept for greys)."""

        self.color = tuple(max(0.0, min(1.0, value)) for value in rgb)
        self.set_color_button(self.color)

        h, s, v = colorsys.rgb_to_hsv(*self.color)

        if s == 0.0 or v == 0.0:
            h = self.hsv_values()[0]

        if v == 0.0:
            s = self.hsv_values()[1]

        self.set_hsv_widgets(h, s, v)
        self.update_hsv_gradients()

    def color_from_hsv(self):
        """Current color from the HSV sliders."""

        self.color = colorsys.hsv_to_rgb(*self.hsv_values())
        self.set_color_button(self.color)
        self.update_hsv_gradients()

    def hsv_slider_changed(self, _value):
        """Slider -> field + color; a click / key on a slider (not a drag) applies when Live."""

        for slider, field in zip(self.hsv_sliders, self.hsv_fields):
            field.blockSignals(True)
            field.setValue(slider.value())
            field.blockSignals(False)

        self.color_from_hsv()

        sender = self.sender()
        dragging = isinstance(sender, QtWidgets.QSlider) and sender.isSliderDown()

        if self.live_color_checkbox.isChecked() and not dragging:
            self.apply_color()

    def hsv_slider_released(self):
        if self.live_color_checkbox.isChecked():
            self.apply_color()

    def hsv_field_changed(self, _value):
        """Field -> slider + color (no apply)."""

        for slider, field in zip(self.hsv_sliders, self.hsv_fields):
            slider.blockSignals(True)
            slider.setValue(field.value())
            slider.blockSignals(False)

        self.color_from_hsv()

    def palette_clicked(self, rgb):
        """A palette / preset color becomes the current color and is applied on the selected ctrls."""

        self.set_current_color(rgb)
        self.apply_color()

    def get_from_selection(self):
        """Read the color (RGB only) and line width of the first selected ctrl."""

        ctrls = shapeU.selected_ctrls()

        if not ctrls:
            return

        color, width = shapeU.get_style(ctrls[0])

        if isinstance(color, (list, tuple)):
            self.set_current_color(to_display(color) if self.manage_checkbox.isChecked() else color)
        elif color is not None:
            log.info(f"Couleur en index ({color}) : seules les couleurs RGB sont reprises.")

        if width is not None:
            self.line_width_field.setValue(width)

    # ------------------------------------------------------
    # LINE WIDTH UI
    # ------------------------------------------------------

    def slider_changed(self, value):
        """Slider -> field; a click / key on the slider (not a drag) applies at once when Live."""

        self.line_width_field.blockSignals(True)
        self.line_width_field.setValue(value / 10.0)
        self.line_width_field.blockSignals(False)

        if self.live_width_checkbox.isChecked() and not self.line_width_slider.isSliderDown():
            self.apply_line_width()

    def slider_released(self):
        """End of a drag: one apply (one undo) when Live."""

        if self.live_width_checkbox.isChecked():
            self.apply_line_width()

    def field_changed(self, value):
        """Field -> slider (clamped to the slider range), without applying."""

        self.line_width_slider.blockSignals(True)
        self.line_width_slider.setValue(int(round(value * 10)))
        self.line_width_slider.blockSignals(False)

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def _color_targets(self):
        """(shapes, outliner) from the checkboxes, warning when both are off."""

        shapes = self.shapes_checkbox.isChecked()
        outliner = self.outliner_checkbox.isChecked()

        if not shapes and not outliner:
            log.warning("Coche 'Shapes' et / ou 'Outliner'.")

        return shapes, outliner

    def _set_color(self, label, color):
        """Color (RGB or None = off) on the shapes and / or the outliner of the selected ctrls."""

        shapes, outliner = self._color_targets()

        if not shapes and not outliner:
            return

        # Swatches are display colors: linear for the viewport override (option), as is for the outliner.
        shape_color = color

        if color is not None and self.manage_checkbox.isChecked():
            shape_color = list(to_linear(color))

        def apply(ctrl):
            if shapes:
                shapeU.set_style(ctrl, shape_color)
            if outliner:
                shapeU.set_outliner_color(ctrl, color)

        if shapeU.run_on_selection(label, apply) and outliner:
            shapeU.refresh_outliners()

    def apply_color(self):
        self._set_color("Ctrl Color", list(self.color))

    def color_off(self):
        self._set_color("Ctrl Color Off", None)

    def apply_line_width(self):
        width = self.line_width_field.value()
        shapeU.run_on_selection(
            "Shape Line Width",
            lambda ctrl: shapeU.set_style(ctrl, line_width=width, apply_color=False)
        )
