from PySide6 import QtWidgets, QtCore

from . import shapes_common
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(shapes_common)
reload(shapeU)
reload(sceneU)


# ==========================================================
# SHAPES CTRL LIST PANEL
# ==========================================================

class ShapesCtrlListPanel(shapes_common.Panel):

    """
    Ctrls of the scene: transforms holding curves whose name starts with the prefix
    and ends with the suffix (empty = no filter), filtered by the search text.
    Selecting in the list selects in Maya.
    """

    def __init__(self, parent=None):
        super().__init__("SCENE CTRLS", parent)

        self.settings = QtCore.QSettings("AlexisTools", "AutoRig")

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.refresh()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.prefix_field = QtWidgets.QLineEdit(self.settings.value("shapesCtrlPrefix", "") or "")
        self.prefix_field.setPlaceholderText("ex: L_")

        self.suffix_field = QtWidgets.QLineEdit(self.settings.value("shapesCtrlSuffix", "_ctrl") or "")
        self.suffix_field.setPlaceholderText("ex: _ctrl")

        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search ctrls...")
        self.search_field.setClearButtonEnabled(True)

        self.ctrl_list = QtWidgets.QListWidget()
        self.ctrl_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)

        self.count_label = QtWidgets.QLabel("")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)
        self.refresh_button.setToolTip("Re-liste les ctrls de la scène.")
        self.select_all_button = QtWidgets.QPushButton("Select All")
        self.from_scene_button = QtWidgets.QPushButton("Select From Scene")
        self.from_scene_button.setToolTip("Sélectionne dans la liste les ctrls sélectionnés dans Maya.")

        self.refresh_timer = QtCore.QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.setInterval(300)

    def build_layout(self):

        self.add_header_widget(self.refresh_button)

        form = QtWidgets.QFormLayout()
        form.addRow("Prefix", self.prefix_field)
        form.addRow("Suffix", self.suffix_field)
        self.content.addLayout(form)

        self.content.addWidget(self.search_field)
        self.content.addWidget(self.ctrl_list, 1)
        self.content.addWidget(self.count_label)

        buttons = QtWidgets.QHBoxLayout()
        buttons.addWidget(self.select_all_button)
        buttons.addWidget(self.from_scene_button)
        self.content.addLayout(buttons)

    def create_connections(self):

        self.prefix_field.textChanged.connect(self.refresh_timer.start)
        self.suffix_field.textChanged.connect(self.refresh_timer.start)
        self.refresh_timer.timeout.connect(self.refresh)

        self.search_field.textChanged.connect(self.apply_search)
        self.ctrl_list.itemSelectionChanged.connect(self.select_in_maya)

        self.refresh_button.clicked.connect(self.refresh)
        self.select_all_button.clicked.connect(self.select_all)
        self.from_scene_button.clicked.connect(self.select_from_scene)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def get_scene_ctrls(self):
        """Transforms with curves matching the prefix / suffix (short names, sorted)."""

        return shapeU.scene_ctrls(self.prefix_field.text().strip(), self.suffix_field.text().strip())

    def refresh(self):
        """Re-list the scene ctrls (selection kept), save the prefix / suffix."""

        self.settings.setValue("shapesCtrlPrefix", self.prefix_field.text())
        self.settings.setValue("shapesCtrlSuffix", self.suffix_field.text())

        selected = {item.data(QtCore.Qt.UserRole) for item in self.ctrl_list.selectedItems()}

        self.ctrl_list.blockSignals(True)

        try:
            self.ctrl_list.clear()

            for node in self.get_scene_ctrls():
                item = QtWidgets.QListWidgetItem(node.split("|")[-1])
                item.setData(QtCore.Qt.UserRole, node)
                item.setToolTip(node)
                self.ctrl_list.addItem(item)

                if node in selected:
                    item.setSelected(True)
        finally:
            self.ctrl_list.blockSignals(False)

        self.apply_search()

    def apply_search(self):
        """Hide the ctrls whose name does not contain the search text."""

        text = self.search_field.text().strip().lower()
        visible = 0

        for index in range(self.ctrl_list.count()):
            item = self.ctrl_list.item(index)
            hidden = bool(text) and text not in item.text().lower()
            item.setHidden(hidden)
            visible += not hidden

        self.count_label.setText(f"{visible} / {self.ctrl_list.count()} ctrl(s)")

    def select_in_maya(self):
        """Select in Maya the ctrls selected in the list."""

        sceneU.select([item.data(QtCore.Qt.UserRole) for item in self.ctrl_list.selectedItems()])

    def select_all(self):
        """Select every visible ctrl of the list (and in Maya)."""

        self.ctrl_list.blockSignals(True)

        try:
            for index in range(self.ctrl_list.count()):
                item = self.ctrl_list.item(index)
                item.setSelected(not item.isHidden())
        finally:
            self.ctrl_list.blockSignals(False)

        self.select_in_maya()

    def select_from_scene(self):
        """Select in the list the ctrls selected in Maya."""

        selected = set(shapeU.selected_ctrls(warn=False))

        self.ctrl_list.blockSignals(True)

        try:
            last = None

            for index in range(self.ctrl_list.count()):
                item = self.ctrl_list.item(index)
                state = item.data(QtCore.Qt.UserRole) in selected
                item.setSelected(state)

                if state:
                    last = item
        finally:
            self.ctrl_list.blockSignals(False)

        if last:
            self.ctrl_list.scrollToItem(last)

    def showEvent(self, event):
        """Re-scan the scene each time the panel is shown."""

        super().showEvent(event)
        self.refresh()
