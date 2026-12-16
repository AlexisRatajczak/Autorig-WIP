from PySide6 import QtWidgets, QtCore

from . import (
    shapes_library_panel,
    shapes_style_panel,
    shapes_copy_panel,
    shapes_transform_panel,
    shapes_ctrl_list_panel,
    shapes_io_panel,
)
from .. import base_tab

from importlib import reload

reload(base_tab)
reload(shapes_io_panel)
reload(shapes_library_panel)
reload(shapes_style_panel)
reload(shapes_copy_panel)
reload(shapes_transform_panel)
reload(shapes_ctrl_list_panel)


# ==========================================================
# SHAPES TAB
# ==========================================================

class ShapesTab(base_tab.BaseTab):

    """
    Ctrl shapes: scene ctrls | library (thumbnails) over copy / paste / mirror, log;
    toolbar: color / line width, CV transform, import / export.
    """

    TAB_NAME = "shapes"
    TOP_SIZES = (250, 550)
    TOP_STRETCH = (1, 2)
    TOOLBAR_PANEL_WIDTH = 400

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.ctrl_list_panel = shapes_ctrl_list_panel.ShapesCtrlListPanel()
        self.library_panel = shapes_library_panel.ShapesLibraryPanel()
        self.copy_panel = shapes_copy_panel.ShapesCopyPanel()

        # Toolbar pages.
        self.style_panel = shapes_style_panel.ShapesStylePanel()
        self.transform_panel = shapes_transform_panel.ShapesTransformPanel()
        self.io_panel = shapes_io_panel.ShapesImportExportPanel()

        # Library on top, copy / paste / mirror under it (resizable).
        self.library_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.library_splitter.addWidget(self.library_panel)
        self.library_splitter.addWidget(self.copy_panel)
        self.library_splitter.setChildrenCollapsible(False)
        self.library_splitter.setStretchFactor(0, 1)
        self.library_splitter.setStretchFactor(1, 0)
        self.library_splitter.setSizes([480, 200])

    def main_widgets(self):
        return [self.ctrl_list_panel, self.library_splitter]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        self.toolbar_area.add_page(
            "🎨", "Color", self.style_panel,
            "Couleur (shapes / outliner) et épaisseur des ctrls"
        )
        self.toolbar_area.add_page(
            "🔄", "Transform", self.transform_panel,
            "Rotate / scale / offset des CVs"
        )
        self.toolbar_area.add_page(
            "💾", "Import/Export", self.io_panel,
            "Import / export des shapes des ctrls (.json)"
        )
