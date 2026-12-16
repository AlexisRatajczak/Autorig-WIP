from PySide6 import QtWidgets, QtCore

from . import rbf_create_panel, rbf_edit_panel, rbf_list_panel, rbf_pose_panel, rbf_io_panel
from .. import base_tab

from importlib import reload

reload(base_tab)
reload(rbf_list_panel)
reload(rbf_create_panel)
reload(rbf_edit_panel)
reload(rbf_pose_panel)
reload(rbf_io_panel)


# ==========================================================
# RBF TAB
# ==========================================================

class RbfTab(base_tab.BaseTab):

    """RBF list | create bar over edit + poses, log; toolbar: import / export."""

    TAB_NAME = "rbf"
    TOP_SIZES = (250, 550)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.rbf_list_panel = rbf_list_panel.RbfListPanel()
        self.rbf_create_panel = rbf_create_panel.RbfCreatePanel()
        self.rbf_edit_panel = rbf_edit_panel.RbfEditPanel()
        self.rbf_pose_panel = rbf_pose_panel.RbfPosePanel()

        # Toolbar pages.
        self.io_panel = rbf_io_panel.RbfIOPanel()

        # Edit + pose panels side by side, the create panel on top of both.
        self.edit_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal)
        self.edit_splitter.addWidget(self.rbf_edit_panel)
        self.edit_splitter.addWidget(self.rbf_pose_panel)
        self.edit_splitter.setSizes([380, 400])

        self.edit_area = QtWidgets.QWidget()
        edit_layout = QtWidgets.QVBoxLayout(self.edit_area)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        edit_layout.addWidget(self.rbf_create_panel)
        edit_layout.addWidget(self.edit_splitter, 1)

    def main_widgets(self):
        return [self.rbf_list_panel, self.edit_area]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        self.toolbar_area.add_page(
            "💾", "Import/Export", self.io_panel,
            "Import / export des nodes RBF ('<name>.rbf.json')"
        )

    def create_connections(self):

        self.rbf_list_panel.rbfSelected.connect(self.rbf_edit_panel.set_rbf)
        self.rbf_list_panel.rbfSelected.connect(self.rbf_pose_panel.set_rbf)

        self.rbf_create_panel.createRequested.connect(self.rbf_edit_panel.create_node)

        # New / renamed node: listed and selected (-> rbfSelected reloads every panel).
        self.rbf_edit_panel.rbfCreated.connect(lambda name: self.rbf_list_panel.refresh(select=name))
        self.rbf_edit_panel.rbfRenamed.connect(lambda name: self.rbf_list_panel.refresh(select=name))

        self.rbf_edit_panel.drivenChanged.connect(self.rbf_pose_panel.sync_edit_driven)

        self.io_panel.rbfImported.connect(lambda: self.rbf_list_panel.refresh())

    def initialize(self):
        self.rbf_list_panel.refresh()

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def showEvent(self, event):
        """Re-scan the scene RBF nodes each time the tab is shown."""

        super().showEvent(event)
        self.rbf_list_panel.refresh()
