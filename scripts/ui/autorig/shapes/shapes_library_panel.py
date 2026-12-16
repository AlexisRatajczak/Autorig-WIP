import math
import os

from PySide6 import QtWidgets, QtCore, QtGui

from . import shapes_common
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import scene_utilities as sceneU
from ....core import log
from ....core.utilities import ctrl_utilities

from importlib import reload

reload(shapes_common)
reload(shapeU)
reload(sceneU)
reload(ctrl_utilities)


# Icons: shapesCtrl_config.json gives the global folder ("icons_dir") and the file of each shape ("icon").
# A missing icon falls back on the thumbnail drawn from the shape points ('Save Missing Icons' writes them).

ICON_SIZE = 72


# ==========================================================
# THUMBNAILS (drawn from the shape points)
# ==========================================================

def _bspline_points(points, degree, samples=8, periodic=False):
    """
    Points along a clamped uniform B-spline (Maya cmds.curve default), or a uniform periodic one
    ('periodic': closed, unique CVs), CV polyline for degree 1.
    """

    count = len(points)

    if degree <= 1 or count <= degree:
        return points

    if periodic:
        # Unique CVs + the first 'degree' repeated, uniform knots, domain [degree, count + degree].
        points = points + points[:degree]
        total = len(points)
        knots = list(range(total + degree + 1))

        def basis_periodic(i, k, t):
            if k == 0:
                return 1.0 if knots[i] <= t < knots[i + 1] else 0.0
            return ((t - knots[i]) / k * basis_periodic(i, k - 1, t)
                    + (knots[i + k + 1] - t) / k * basis_periodic(i + 1, k - 1, t))

        steps = max(2, count * samples)
        result = []

        for step in range(steps + 1):
            t = degree + count * step / steps
            t = min(t, count + degree - 1e-9)
            weights = [basis_periodic(i, degree, t) for i in range(total)]
            result.append([sum(w * p[axis] for w, p in zip(weights, points)) for axis in range(3)])

        return result

    knots = [0] * (degree + 1) + list(range(1, count - degree)) + [count - degree] * (degree + 1)

    def basis(i, k, t):
        if k == 0:
            last = t == knots[-1] and knots[i] < knots[i + 1] == knots[-1]
            return 1.0 if knots[i] <= t < knots[i + 1] or last else 0.0

        left = right = 0.0

        if knots[i + k] != knots[i]:
            left = (t - knots[i]) / (knots[i + k] - knots[i]) * basis(i, k - 1, t)

        if knots[i + k + 1] != knots[i + 1]:
            right = (knots[i + k + 1] - t) / (knots[i + k + 1] - knots[i + 1]) * basis(i + 1, k - 1, t)

        return left + right

    end = float(count - degree)
    steps = max(2, int(end * samples))
    result = []

    for step in range(steps + 1):
        t = end * step / steps
        weights = [basis(i, degree, t) for i in range(count)]
        result.append([sum(w * p[axis] for w, p in zip(weights, points)) for axis in range(3)])

    return result


def _projector(all_points):
    """
    2D projection of the shape: flat shapes are seen from their flat axis (front view),
    3D shapes in a 3/4 view. Returns f(point) -> (x, y) with y up.
    """

    extents = [max(p[i] for p in all_points) - min(p[i] for p in all_points) for i in range(3)]
    largest = max(extents) or 1.0

    if extents[1] < largest * 1e-3:          # flat on Y: top view (X, -Z)
        return lambda p: (p[0], -p[2])
    if extents[2] < largest * 1e-3:          # flat on Z: front view (X, Y)
        return lambda p: (p[0], p[1])
    if extents[0] < largest * 1e-3:          # flat on X: side view (Z, Y)
        return lambda p: (p[2], p[1])

    yaw, pitch = math.radians(45), math.radians(30)

    def project(p):
        x1 = p[0] * math.cos(yaw) - p[2] * math.sin(yaw)
        z1 = p[0] * math.sin(yaw) + p[2] * math.cos(yaw)
        return x1, p[1] * math.cos(pitch) - z1 * math.sin(pitch)

    return project


def shape_thumbnail(curves, size=ICON_SIZE, color="#d8d8d8"):
    """QPixmap of the shape 'curves' (SHAPES entry: [{"points", "degree"}, ...])."""

    pixmap = QtGui.QPixmap(size, size)
    pixmap.fill(QtCore.Qt.transparent)

    polylines = [
        _bspline_points(
            [list(p) for p in curve.get("points", [])], curve.get("degree", 1),
            periodic=curve.get("form") in ("periodic", 2)
        )
        for curve in curves or []
    ]
    polylines = [line for line in polylines if len(line) > 1]

    if not polylines:
        return pixmap

    project = _projector([p for line in polylines for p in line])
    projected = [[project(p) for p in line] for line in polylines]

    xs = [x for line in projected for x, _ in line]
    ys = [y for line in projected for _, y in line]

    span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    margin = size * 0.1
    scale = (size - 2 * margin) / span
    center_x = (max(xs) + min(xs)) * 0.5
    center_y = (max(ys) + min(ys)) * 0.5

    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    painter.setPen(QtGui.QPen(QtGui.QColor(color), 1.6))

    for line in projected:
        path = QtGui.QPainterPath()

        for index, (x, y) in enumerate(line):
            point = QtCore.QPointF(size * 0.5 + (x - center_x) * scale, size * 0.5 - (y - center_y) * scale)

            if index:
                path.lineTo(point)
            else:
                path.moveTo(point)

        painter.drawPath(path)

    painter.end()

    return pixmap


def shape_icon(name, curves):
    """Icon file of the shape (json 'icons_dir' + 'icon') if it exists, else the drawn thumbnail."""

    image = ctrl_utilities.shape_icon_path(name)

    if os.path.isfile(image):
        pixmap = QtGui.QPixmap(image)

        if not pixmap.isNull():
            return QtGui.QIcon(pixmap.scaled(ICON_SIZE, ICON_SIZE, QtCore.Qt.KeepAspectRatio,
                                             QtCore.Qt.SmoothTransformation))

    return QtGui.QIcon(shape_thumbnail(curves))


# ==========================================================
# SHAPES LIBRARY PANEL
# ==========================================================

class ShapesLibraryPanel(QtWidgets.QFrame):

    """Shapes of shapesCtrl_config.json as thumbnails: replace the shapes of the selected ctrls."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFrameShape(QtWidgets.QFrame.StyledPanel)

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search shapes...")
        self.search_field.setClearButtonEnabled(True)

        self.category_combo = QtWidgets.QComboBox()
        self.category_combo.setToolTip("Catégorie de shapes (simples -> abstraites).")

        self.shape_list = QtWidgets.QListWidget()
        self.shape_list.setViewMode(QtWidgets.QListView.IconMode)
        self.shape_list.setIconSize(QtCore.QSize(ICON_SIZE, ICON_SIZE))
        self.shape_list.setGridSize(QtCore.QSize(ICON_SIZE + 24, ICON_SIZE + 34))
        self.shape_list.setResizeMode(QtWidgets.QListView.Adjust)
        self.shape_list.setMovement(QtWidgets.QListView.Static)
        self.shape_list.setUniformItemSizes(True)
        self.shape_list.setWordWrap(True)
        self.shape_list.setSpacing(4)

        self.size_field = QtWidgets.QDoubleSpinBox()
        self.size_field.setRange(0.001, 1000)
        self.size_field.setDecimals(3)
        self.size_field.setValue(1.0)

        self.keep_style_checkbox = QtWidgets.QCheckBox("Keep color / line width")
        self.keep_style_checkbox.setChecked(True)

        self.reload_button = QtWidgets.QPushButton("Reload")
        self.reload_button.setToolTip("Relit shapesCtrl_config.json et les icônes (dossier 'icons_dir' du json).")
        self.save_icons_button = QtWidgets.QPushButton("Save Missing Icons")
        self.save_icons_button.setToolTip("Enregistre une icône (dessinée depuis les points) pour chaque shape qui n'en a pas.")
        self.replace_button = QtWidgets.QPushButton("Replace Shape")
        self.replace_button.setToolTip("Remplace les shapes des ctrls sélectionnés (double clic sur une shape aussi).")

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(shapes_common.title("SHAPES LIBRARY"))

        search_row = QtWidgets.QHBoxLayout()
        search_row.addWidget(self.search_field, 1)
        search_row.addWidget(self.category_combo)
        layout.addLayout(search_row)
        layout.addWidget(self.shape_list, 1)

        options = QtWidgets.QHBoxLayout()
        options.addWidget(QtWidgets.QLabel("Size"))
        options.addWidget(self.size_field, 1)
        options.addWidget(self.keep_style_checkbox)
        layout.addLayout(options)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.reload_button)
        buttons.addWidget(self.save_icons_button)
        buttons.addWidget(self.replace_button, 1)
        layout.addLayout(buttons)

    def create_connections(self):

        self.search_field.textChanged.connect(lambda text: self.filter_shapes())
        self.category_combo.currentIndexChanged.connect(lambda index: self.filter_shapes())
        self.save_icons_button.clicked.connect(lambda: self.save_missing_icons())
        self.shape_list.itemDoubleClicked.connect(lambda item: self.replace_shape())
        self.reload_button.clicked.connect(self.reload_library)
        self.replace_button.clicked.connect(self.replace_shape)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def refresh(self):
        """One thumbnail per shape, in the json order (categories simple -> abstract)."""

        current = self.category_combo.currentData()

        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("All", None)

        for category in ctrl_utilities.SHAPE_CATEGORIES:
            count = sum(1 for name in ctrl_utilities.SHAPES if ctrl_utilities.shape_category(name) == category)
            self.category_combo.addItem(f"{category.capitalize()} ({count})", category)

        index = self.category_combo.findData(current)
        self.category_combo.setCurrentIndex(max(index, 0))
        self.category_combo.blockSignals(False)

        self.shape_list.clear()

        for name in ctrl_utilities.SHAPES:
            try:
                icon = shape_icon(name, ctrl_utilities.SHAPES[name])
            except Exception as error:
                log.warning(f"Thumbnail '{name}' : {error}")
                icon = QtGui.QIcon()

            category = ctrl_utilities.shape_category(name)

            item = QtWidgets.QListWidgetItem(icon, name)
            item.setData(QtCore.Qt.UserRole, category)
            item.setToolTip(f"{name}  ({category})\n{ctrl_utilities.shape_icon_path(name)}")
            item.setTextAlignment(QtCore.Qt.AlignHCenter | QtCore.Qt.AlignTop)
            self.shape_list.addItem(item)

        self.filter_shapes()

    def filter_shapes(self, *_):
        """Hide the shapes not matching the search text / the category."""

        text = self.search_field.text().strip().lower()
        category = self.category_combo.currentData()

        for index in range(self.shape_list.count()):
            item = self.shape_list.item(index)
            hidden = (bool(text) and text not in item.text().lower()) or (category and item.data(QtCore.Qt.UserRole) != category)
            item.setHidden(bool(hidden))

    def save_missing_icons(self):
        """Write the drawn thumbnail of every shape without icon file into the icons folder."""

        folder = ctrl_utilities.ICONS_DIR

        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as error:
            log.error(f"Dossier d'icônes '{folder}' : {error}")
            return

        saved = 0

        for name, curves in ctrl_utilities.SHAPES.items():
            path = ctrl_utilities.shape_icon_path(name)

            if os.path.isfile(path):
                continue

            if shape_thumbnail(curves, size=128).save(path, "PNG"):
                saved += 1
            else:
                log.warning(f"Icône non enregistrée : {path}")

        log.success(f"{saved} icône(s) enregistrée(s) dans {folder}")
        self.refresh()

    def reload_library(self):
        """Re-read shapesCtrl_config.json and the images."""

        try:
            ctrl_utilities.SHAPES.clear()
            ctrl_utilities.SHAPES.update(ctrl_utilities.load_shapes())
        except Exception as error:
            log.error(f"Shapes library : {error}")

        self.refresh()

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def replace_shape(self):
        """Rebuild the shapes of the selected ctrls from the chosen library shape."""

        item = self.shape_list.currentItem()

        if not item:
            log.warning("Choisis une shape dans la librairie.")
            return

        ctrls = shapeU.selected_ctrls()

        if not ctrls:
            return

        shape = item.text()
        size = self.size_field.value()
        keep_style = self.keep_style_checkbox.isChecked()

        def action():
            for ctrl in ctrls:
                color, width = shapeU.get_style(ctrl)

                shapeU.control(ctrl).set_shape(shape, size=size)
                shapeU.rename_shapes(ctrl)

                if keep_style:
                    shapeU.set_style(ctrl, color, width)

            sceneU.select(ctrls)

        sceneU.run_undo("Replace Shape", action)

        log.success(f"Shape '{shape}' appliquée sur {len(ctrls)} ctrl(s).")
