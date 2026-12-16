import os

from PySide6 import QtWidgets, QtCore

from ....core import log
from ....core.utilities import data_utilities as dataU
from .. import data_dialogs
from ....core.utilities import rbf_utilities
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(dataU)
reload(data_dialogs)
reload(rbf_utilities)
reload(sceneU)


# ==========================================================
# RBF IMPORT / EXPORT PANEL
# ==========================================================

class RbfIOPanel(QtWidgets.QWidget):

    """Export the RBF nodes (selected / all) to '<name>.rbf.json', import them back (all or checked ones)."""

    rbfImported = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.import_data = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()
        self.update_mode_ui()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.export_selected = QtWidgets.QRadioButton("Selected RBF nodes")
        self.export_all = QtWidgets.QRadioButton("All RBF nodes")
        self.export_all.setChecked(True)

        self.export_group = QtWidgets.QButtonGroup(self)
        self.export_group.addButton(self.export_selected)
        self.export_group.addButton(self.export_all)

        self.export_button = QtWidgets.QPushButton("Export RBF...")

        self.file_field = QtWidgets.QLineEdit()
        self.file_field.setReadOnly(True)
        self.file_field.setPlaceholderText("No .json loaded")
        self.browse_button = QtWidgets.QPushButton("Browse...")
        self.browse_button.setFixedWidth(80)

        self.info_label = QtWidgets.QLabel("")
        self.info_label.setWordWrap(True)

        self.mode_all = QtWidgets.QRadioButton("All RBF")
        self.mode_selected = QtWidgets.QRadioButton("Checked RBF")
        self.mode_all.setChecked(True)

        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.addButton(self.mode_all)
        self.mode_group.addButton(self.mode_selected)

        self.rbf_list = QtWidgets.QListWidget()
        self.rbf_list.setFixedHeight(160)

        self.import_button = QtWidgets.QPushButton("Import RBF")
        self.import_button.setEnabled(False)

        self.report_label = QtWidgets.QLabel("")
        self.report_label.setWordWrap(True)

    def build_layout(self):

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        export_box, export_layout = self._box("EXPORT RBF")
        export_layout.addWidget(self.export_selected)
        export_layout.addWidget(self.export_all)
        export_layout.addWidget(self.export_button)
        layout.addWidget(export_box)

        import_box, import_layout = self._box("IMPORT RBF")

        file_row = QtWidgets.QHBoxLayout()
        file_row.addWidget(self.file_field)
        file_row.addWidget(self.browse_button)
        import_layout.addLayout(file_row)

        import_layout.addWidget(self.info_label)
        import_layout.addWidget(self.mode_all)
        import_layout.addWidget(self.mode_selected)
        import_layout.addWidget(self.rbf_list)
        import_layout.addWidget(self.import_button)
        import_layout.addWidget(self.report_label)
        layout.addWidget(import_box)

        layout.addStretch()

    @staticmethod
    def _box(text):
        box = QtWidgets.QFrame()
        box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        box_layout = QtWidgets.QVBoxLayout(box)

        title = QtWidgets.QLabel(text)
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold;")
        box_layout.addWidget(title)

        return box, box_layout

    def create_connections(self):
        self.export_button.clicked.connect(lambda: self.export_rbf())
        self.browse_button.clicked.connect(lambda: self.browse_json())
        self.import_button.clicked.connect(lambda: self.import_rbf())
        self.mode_all.toggled.connect(lambda state: self.update_mode_ui())

    def update_mode_ui(self):
        self.rbf_list.setVisible(self.mode_selected.isChecked())

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def export_rbf(self):
        """Export the selected (or every) RBF node with RbfData."""

        nodes = rbf_utilities.list_rbf_nodes()

        if self.export_selected.isChecked():
            selection = set(sceneU.get_selection(long=False))
            nodes = [node for node in nodes if node in selection]

        if not nodes:
            log.warning("Aucun node RBF à exporter.")
            return

        name = data_dialogs.character_name(os.path.splitext(os.path.basename(sceneU.scene_name()))[0] or "scene")
        target = data_dialogs.ask_export(self, dataU.RbfData, name, "Export RBF")

        if not target:
            return

        try:
            data = dataU.RbfData.from_scene({"rbfs": nodes})
            path = target.commit(data)
        except Exception as error:
            target.cancel()
            log.warning(f"Export failed: {error}")
            return

        self.report_label.setText(f"Exported {data.summary()} -> {os.path.basename(path)}")

    def browse_json(self):
        path = data_dialogs.ask_import(self, dataU.RbfData, "Import RBF")

        if not path:
            return

        self.import_data = None
        self.rbf_list.clear()
        self.import_button.setEnabled(False)

        try:
            data = dataU.RbfData.read(path)
        except Exception as error:
            log.warning(f"Could not read '{path}': {error}")
            return

        self.import_data = data
        self.file_field.setText(path)

        for name in data.names():
            item = QtWidgets.QListWidgetItem(name + ("" if sceneU.exists(name) else "   (new)"))
            item.setData(QtCore.Qt.UserRole, name)
            item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.Checked)
            self.rbf_list.addItem(item)

        existing = sum(1 for name in data.names() if sceneU.exists(name))
        self.info_label.setText(f"{data.summary()}    déjà dans la scène : {existing}")
        self.import_button.setEnabled(True)

    def import_rbf(self):
        if not self.import_data:
            log.warning("Load a .json first.")
            return

        names = None

        if self.mode_selected.isChecked():
            names = [
                self.rbf_list.item(row).data(QtCore.Qt.UserRole) for row in range(self.rbf_list.count())
                if self.rbf_list.item(row).checkState() == QtCore.Qt.Checked
            ]

            if not names:
                log.warning("Coche au moins un RBF.")
                return

        report = sceneU.run_undo("Import RBF", self.import_data.import_scene, names=names)

        if report is None:
            return

        lines = [self.import_data.report_text(report)]
        lines += [f"! {name}: {error}" for name, error in report["failed"]]
        self.report_label.setText("\n".join(lines))

        self.rbfImported.emit()
