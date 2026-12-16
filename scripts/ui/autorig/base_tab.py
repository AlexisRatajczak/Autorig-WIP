import json

from PySide6 import QtWidgets, QtCore

from . import side_toolbar, log_panel
from ...core import log

from importlib import reload

reload(log_panel)
reload(side_toolbar)


# ==========================================================
# BASE TAB (same widget hierarchy for every tab)
# ==========================================================
#
#   Tab (QWidget)
#    └ QVBoxLayout (margins 5)
#       └ toolbar_area          side_toolbar.ToolbarArea   (pages: build_toolbar)
#          └ vertical_splitter  QSplitter(Vertical)
#             ├ top_splitter    QSplitter(Horizontal)      main panels (main_widgets)
#             └ log_panel       LogPanel
#
#   A tab only gives its panels:
#
#       class SkinTab(BaseTab):
#           TOP_SIZES = (250, 750)
#
#           def create_panels(self):            # every panel (main + toolbar pages)
#               self.mesh_panel = ...
#           def main_widgets(self):             # left -> right in top_splitter
#               return [self.mesh_panel, self.scan_panel]
#           def build_toolbar(self):            # toolbar pages (optional)
#               self.toolbar_area.add_page(...)
#           def create_connections(self):       # signals between panels (optional)
#           def initialize(self):               # first refresh / restore (optional)
#
#   Order: create_panels -> log panel -> layout -> build_toolbar -> create_connections -> load_settings
#   -> initialize. Splitter sizes are saved per tab (save_settings / load_settings), with the code defaults
#   they were saved with: editing TOP_SIZES / VERTICAL_SIZES makes the next opening use the new defaults.
#
# ==========================================================

class BaseTab(QtWidgets.QWidget):

    TAB_NAME = "tab"                # QSettings keys of the splitter sizes
    TOP_SIZES = None                # top_splitter sizes (one per main widget)
    TOP_STRETCH = None              # top_splitter stretch factors
    VERTICAL_SIZES = (650, 150)     # main area / log
    TOOLBAR_PANEL_WIDTH = None      # side panel width (ToolbarArea default when None)
    MARGINS = 5

    TOP_SIZES_KEY = None            # override of the QSettings keys (compatibility)
    VERTICAL_SIZES_KEY = None

    def __init__(self, parent=None):
        super().__init__(parent)

        self.settings = QtCore.QSettings("AlexisTools", "AutoRig")

        self.build_widgets()
        self.build_layout()
        self.build_toolbar()
        self.create_connections()
        self.load_settings()
        self.initialize()

    # ------------------------------------------------------
    # HOOKS (subclasses)
    # ------------------------------------------------------

    def create_panels(self):
        """Create every panel of the tab (main ones + toolbar pages)."""

        raise NotImplementedError

    def main_widgets(self):
        """Main panels placed left -> right in top_splitter."""

        raise NotImplementedError

    def build_toolbar(self):
        """Pages of the side toolbar: self.toolbar_area.add_page(icon, name, widget, tooltip)."""

    def create_connections(self):
        """Signals between the panels."""

    def initialize(self):
        """First refresh once everything is built and connected."""

    # ------------------------------------------------------
    # BUILD (same for every tab)
    # ------------------------------------------------------

    def build_widgets(self):
        self.create_panels()

        self.log_panel = log_panel.LogPanel()
        log.register(self.log_panel.write)

    def build_layout(self):

        self.top_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)

        for widget in self.main_widgets():
            self.top_splitter.addWidget(widget)

        for index, factor in enumerate(self.TOP_STRETCH or ()):
            self.top_splitter.setStretchFactor(index, factor)

        if self.TOP_SIZES:
            self.top_splitter.setSizes(list(self.TOP_SIZES))

        self.vertical_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self.vertical_splitter.addWidget(self.top_splitter)
        self.vertical_splitter.addWidget(self.log_panel)
        self.vertical_splitter.setSizes(list(self.VERTICAL_SIZES))

        self.toolbar_area = side_toolbar.ToolbarArea(self.vertical_splitter, panel_width=self.TOOLBAR_PANEL_WIDTH)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(self.MARGINS, self.MARGINS, self.MARGINS, self.MARGINS)
        layout.addWidget(self.toolbar_area)

    def show_page(self, page):
        """Open the toolbar page 'page' (clicking its button again closes it)."""

        self.toolbar_area.show_page(page)

    # ------------------------------------------------------
    # SETTINGS (splitter sizes)
    # ------------------------------------------------------

    def _keys(self):
        return (
            self.TOP_SIZES_KEY or f"{self.TAB_NAME}/topSizes",
            self.VERTICAL_SIZES_KEY or f"{self.TAB_NAME}/verticalSizes",
        )

    @staticmethod
    def _as_int_sizes(value):
        """QSettings value -> [int] (it can come back as strings, or a single string)."""

        if value is None:
            return []

        if isinstance(value, (str, bytes)):
            value = [value]

        try:
            return [int(float(item)) for item in value]
        except (TypeError, ValueError):
            return []

    def _defaults_signature(self):
        """Code defaults the saved sizes were made with: changing TOP_SIZES / VERTICAL_SIZES resets them."""

        return json.dumps([list(self.TOP_SIZES or ()), list(self.VERTICAL_SIZES or ())])

    def load_settings(self):
        """Saved splitter sizes, only if they were saved with the current code defaults."""

        top_key, vertical_key = self._keys()

        if self.settings.value(f"{self.TAB_NAME}/sizesDefaults") != self._defaults_signature():
            return      # never saved, or TOP_SIZES / VERTICAL_SIZES changed in the code: defaults win

        top = self._as_int_sizes(self.settings.value(top_key))
        vertical = self._as_int_sizes(self.settings.value(vertical_key))

        if len(top) == self.top_splitter.count() and sum(top) > 0:
            self.top_splitter.setSizes(top)

        if len(vertical) == self.vertical_splitter.count() and sum(vertical) > 0:
            self.vertical_splitter.setSizes(vertical)

    def save_settings(self):
        top_key, vertical_key = self._keys()

        self.settings.setValue(top_key, self.top_splitter.sizes())
        self.settings.setValue(vertical_key, self.vertical_splitter.sizes())
        self.settings.setValue(f"{self.TAB_NAME}/sizesDefaults", self._defaults_signature())
