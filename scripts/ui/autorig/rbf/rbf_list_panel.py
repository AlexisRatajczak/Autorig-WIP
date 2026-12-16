from PySide6 import QtWidgets, QtCore

from . import rbf_common
from ....core.utilities import rbf_utilities
from ....core.utilities import scene_utilities as sceneU
from ....core import log

from importlib import reload

reload(sceneU)
reload(rbf_common)
reload(rbf_utilities)
reload(log)


# ==========================================================
# RBF LIST PANEL
# ==========================================================

class RbfListPanel(QtWidgets.QFrame):

    # Selected fpRbfSolver node ("" when none).
    rbfSelected = QtCore.Signal(str)

    def __init__(self, parent=None):
        """Initialize the RBF list panel (every fpRbfSolver of the scene)."""
        super().__init__(parent)

        self.setObjectName("RbfListPanel")
        self.build_widgets()
        self.build_layout()
        self.create_connections()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):
        """Create all widgets used by the RBF list panel."""

        self.title = QtWidgets.QLabel("RBF NODES")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search RBF...")

        self.rbf_list = QtWidgets.QListWidget()

        self.select_button = QtWidgets.QPushButton("Select Node")
        self.delete_button = QtWidgets.QPushButton("Delete")

    def build_layout(self):
        """Build the RBF list panel layout."""

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        header = QtWidgets.QHBoxLayout()
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.refresh_button)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.select_button)
        buttons.addWidget(self.delete_button)

        layout.addLayout(header)
        layout.addWidget(self.search_field)
        layout.addWidget(self.rbf_list)
        layout.addLayout(buttons)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):

        self.refresh_button.clicked.connect(lambda: self.refresh())
        self.search_field.textChanged.connect(self.filter_rbf)
        self.rbf_list.currentItemChanged.connect(self.selection_changed)
        self.select_button.clicked.connect(self.select_node)
        self.delete_button.clicked.connect(self.delete_node)

    def current_rbf(self):
        """Name of the selected RBF node, or ""."""

        item = self.rbf_list.currentItem()

        return item.text() if item else ""

    def refresh(self, select=None):

        """
        Re-scan the scene fpRbfSolver nodes (plugin loaded first), keep / select 'select',
        then emit rbfSelected.
        """

        rbf_utilities.load_plugin()

        current = select or self.current_rbf()

        self.rbf_list.blockSignals(True)
        self.rbf_list.clear()

        for name in sorted(rbf_utilities.list_rbf_nodes()):

            item = QtWidgets.QListWidgetItem(name)
            item.setToolTip(f"{len(rbf_utilities.RbfSolver(name).pose_indices())} pose(s)")

            self.rbf_list.addItem(item)

            if name == current:
                self.rbf_list.setCurrentItem(item)

        if not self.rbf_list.currentItem() and self.rbf_list.count():
            self.rbf_list.setCurrentRow(0)

        self.rbf_list.blockSignals(False)

        self.filter_rbf(self.search_field.text())
        self.rbfSelected.emit(self.current_rbf())

    def filter_rbf(self, text):
        """Hide the RBF nodes whose name does not contain the search text."""

        text = text.strip().lower()

        for index in range(self.rbf_list.count()):
            item = self.rbf_list.item(index)
            item.setHidden(text not in item.text().lower())

    def selection_changed(self, *_):
        self.rbfSelected.emit(self.current_rbf())

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def select_node(self):
        """Select the RBF node in Maya (attribute editor / channel box)."""

        name = self.current_rbf()

        if sceneU.exists(name):
            sceneU.select([name])

    def delete_node(self):

        name = self.current_rbf()

        if not name:
            return

        answer = QtWidgets.QMessageBox.question(self, "RBF", f"Supprimer '{name}' ?")

        if answer != QtWidgets.QMessageBox.Yes:
            return

        rbf_common.run(rbf_utilities.RbfSolver(name).delete)
        log.info(f"RBF '{name}' supprimé.")

        self.refresh()
