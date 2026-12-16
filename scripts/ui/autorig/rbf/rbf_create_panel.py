from PySide6 import QtWidgets, QtCore

from . import rbf_common
from ....core.utilities import rbf_utilities

from importlib import reload

reload(rbf_common)
reload(rbf_utilities)


# ==========================================================
# RBF CREATE PANEL
# ==========================================================

class RbfCreatePanel(QtWidgets.QFrame):

    # Create clicked (base name, side, index): RbfEditPanel.create_node does the creation.
    createRequested = QtCore.Signal(str, str, int)

    def __init__(self, parent=None):
        """Name / side / index + Create button, on top of the edit / pose panels."""
        super().__init__(parent)

        self.setObjectName("RbfCreatePanel")

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.name_field = QtWidgets.QLineEdit("brow")
        self.name_field.setPlaceholderText("Base name...")

        self.side_combo = QtWidgets.QComboBox()
        self.side_combo.addItems(rbf_utilities.SIDES)

        self.index_spin = QtWidgets.QSpinBox()
        self.index_spin.setRange(0, 99)

        self.preview_label = QtWidgets.QLabel("")

        self.create_button = QtWidgets.QPushButton("Create RBF")

    def build_layout(self):

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.addWidget(QtWidgets.QLabel("NEW RBF"))
        layout.addWidget(self.side_combo)
        layout.addWidget(self.name_field, 1)
        layout.addWidget(self.index_spin)
        layout.addWidget(self.preview_label)
        layout.addWidget(self.create_button)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):

        self.create_button.clicked.connect(self.request_create)
        self.name_field.returnPressed.connect(self.request_create)

        self.name_field.textChanged.connect(self.update_preview)
        self.side_combo.currentIndexChanged.connect(self.update_preview)
        self.index_spin.valueChanged.connect(self.update_preview)

        self.update_preview()

    def update_preview(self, *_):
        """Node name that Create will build (the index moves on if it is taken)."""

        base_name = self.name_field.text().strip()

        self.preview_label.setText(
            rbf_utilities.build_name(base_name, self.side_combo.currentText(), self.index_spin.value())
            if base_name else ""
        )

    def request_create(self):

        base_name = self.name_field.text().strip()

        if base_name:
            self.createRequested.emit(base_name, self.side_combo.currentText(), self.index_spin.value())
