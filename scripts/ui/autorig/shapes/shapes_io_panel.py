import os

from PySide6 import QtWidgets, QtCore

from ....core.utilities import scene_utilities as sceneU
from ....core.utilities import shape_utilities as shapeU
from ....core.utilities import guide_utilities as guideU
from ....core.utilities import data_utilities as dataU
from .. import data_dialogs
from ....core import log

from importlib import reload
reload(sceneU)
reload(shapeU)
reload(guideU)
reload(dataU)
reload(data_dialogs)


def default_name():
    """'<rig name>' of the first rig data of the scene (file '<name>.shapes.json'), else 'ctrls'."""

    rigs = guideU.list_rig_data()
    return (guideU.rig_name(rigs[0]) if rigs else None) or "ctrls"


# ==========================================================
# CTRL SHAPES PANEL
# ==========================================================

class ShapesImportExportPanel(QtWidgets.QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.import_data = None

        self.build_widgets()
        self.build_layout()
        self.create_connections()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.export_hint = QtWidgets.QLabel("Selected ctrls, or every ctrl if nothing is selected.")
        self.export_hint.setWordWrap(True)

        self.export_button = QtWidgets.QPushButton("Export Shapes...")

        self.file_field = QtWidgets.QLineEdit()
        self.file_field.setReadOnly(True)
        self.file_field.setPlaceholderText("No .json loaded")

        self.browse_button = QtWidgets.QPushButton("Browse...")
        self.browse_button.setFixedWidth(80)

        self.info_label = QtWidgets.QLabel("")
        self.info_label.setWordWrap(True)

        # Which ctrls (like the rig import: all, or a checked list).
        self.mode_all = QtWidgets.QRadioButton("All ctrls")
        self.mode_selected = QtWidgets.QRadioButton("Selected ctrls")
        self.mode_all.setChecked(True)

        self.mode_group = QtWidgets.QButtonGroup(self)
        self.mode_group.addButton(self.mode_all)
        self.mode_group.addButton(self.mode_selected)

        self.ctrl_search = QtWidgets.QLineEdit()
        self.ctrl_search.setPlaceholderText("Search ctrls...")
        self.ctrl_search.setClearButtonEnabled(True)

        self.ctrl_list = QtWidgets.QListWidget()
        self.ctrl_list.setFixedHeight(160)
        self.ctrl_list.setToolTip("Ctrls du fichier : coche ceux à importer (grisés = absents de la scène).")

        self.check_all_button = QtWidgets.QPushButton("All")
        self.check_none_button = QtWidgets.QPushButton("None")
        self.check_selection_button = QtWidgets.QPushButton("From Scene")
        self.check_selection_button.setToolTip("Coche uniquement les ctrls sélectionnés dans Maya.")

        self.selection_widget = QtWidgets.QWidget()

        # What to apply.
        self.shapes_checkbox = QtWidgets.QCheckBox("Shapes")
        self.shapes_checkbox.setToolTip("Reconstruit les curves (CVs, degree, form).")
        self.color_checkbox = QtWidgets.QCheckBox("Color")
        self.color_checkbox.setToolTip("Couleur d'override des curves.")
        self.line_width_checkbox = QtWidgets.QCheckBox("Line Width")
        self.line_width_checkbox.setToolTip("Épaisseur des curves.")

        for checkbox in (self.shapes_checkbox, self.color_checkbox, self.line_width_checkbox):
            checkbox.setChecked(True)

        self.import_button = QtWidgets.QPushButton("Import Shapes")
        self.import_button.setEnabled(False)

        self.report_label = QtWidgets.QLabel("")
        self.report_label.setWordWrap(True)

    def build_layout(self):

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        root.addWidget(scroll)

        container = QtWidgets.QWidget()
        scroll.setWidget(container)

        layout = QtWidgets.QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        export_box = QtWidgets.QFrame()
        export_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        export_layout = QtWidgets.QVBoxLayout(export_box)

        export_layout.addWidget(self._title("EXPORT CTRL SHAPES"))
        export_layout.addWidget(self.export_hint)
        export_layout.addWidget(self.export_button)

        layout.addWidget(export_box)

        import_box = QtWidgets.QFrame()
        import_box.setFrameShape(QtWidgets.QFrame.StyledPanel)
        import_layout = QtWidgets.QVBoxLayout(import_box)

        import_layout.addWidget(self._title("IMPORT CTRL SHAPES"))

        file_row = QtWidgets.QHBoxLayout()
        file_row.addWidget(self.file_field)
        file_row.addWidget(self.browse_button)
        import_layout.addLayout(file_row)

        import_layout.addWidget(self.info_label)

        import_layout.addWidget(self.mode_all)
        import_layout.addWidget(self.mode_selected)

        selection_layout = QtWidgets.QVBoxLayout(self.selection_widget)
        selection_layout.setContentsMargins(0, 0, 0, 0)
        selection_layout.addWidget(self.ctrl_search)
        selection_layout.addWidget(self.ctrl_list)

        check_row = QtWidgets.QHBoxLayout()
        check_row.addWidget(self.check_all_button)
        check_row.addWidget(self.check_none_button)
        check_row.addWidget(self.check_selection_button)
        selection_layout.addLayout(check_row)

        import_layout.addWidget(self.selection_widget)

        apply_row = QtWidgets.QHBoxLayout()
        apply_row.addWidget(QtWidgets.QLabel("Import"))
        apply_row.addWidget(self.shapes_checkbox)
        apply_row.addWidget(self.color_checkbox)
        apply_row.addWidget(self.line_width_checkbox)
        apply_row.addStretch()
        import_layout.addLayout(apply_row)

        import_layout.addWidget(self.import_button)
        import_layout.addWidget(self.report_label)

        layout.addWidget(import_box)
        layout.addStretch()

    def _title(self, text):
        label = QtWidgets.QLabel(text)
        label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet("font-weight: bold;")
        return label

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):

        self.export_button.clicked.connect(self.export_shapes)
        self.browse_button.clicked.connect(self.browse_json)
        self.import_button.clicked.connect(self.import_shapes)

        self.mode_all.toggled.connect(self.update_mode_ui)
        self.mode_selected.toggled.connect(self.update_mode_ui)
        self.ctrl_search.textChanged.connect(self.apply_ctrl_search)
        self.check_all_button.clicked.connect(lambda: self.set_all_checked(True))
        self.check_none_button.clicked.connect(lambda: self.set_all_checked(False))
        self.check_selection_button.clicked.connect(self.check_from_scene)

        for checkbox in (self.shapes_checkbox, self.color_checkbox, self.line_width_checkbox):
            checkbox.toggled.connect(self.update_import_button)

        self.update_mode_ui()

    def update_mode_ui(self, *_):
        """The ctrl list is only shown in 'Selected ctrls' mode."""

        self.selection_widget.setVisible(self.mode_selected.isChecked())

    def update_import_button(self, *_):
        """Import needs a loaded file and at least one of shapes / color / line width."""

        options = any(c.isChecked() for c in (self.shapes_checkbox, self.color_checkbox, self.line_width_checkbox))
        self.import_button.setEnabled(bool(self.import_data) and options)

    def populate_ctrl_list(self, controls):
        """Checkable list of the ctrls of the file; the ones missing from the scene are greyed and unchecked."""

        self.ctrl_list.clear()

        for ctrl in sorted(controls, key=str.lower):
            exists = sceneU.exists(ctrl)

            item = QtWidgets.QListWidgetItem(ctrl if exists else f"{ctrl}   (missing)")
            item.setData(QtCore.Qt.UserRole, ctrl)
            item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.Checked if exists else QtCore.Qt.Unchecked)

            if not exists:
                item.setForeground(QtCore.Qt.gray)
                item.setToolTip("Absent de la scène.")

            self.ctrl_list.addItem(item)

        self.apply_ctrl_search()

    def list_items(self):
        return [self.ctrl_list.item(row) for row in range(self.ctrl_list.count())]

    def apply_ctrl_search(self, *_):
        text = self.ctrl_search.text().strip().lower()

        for item in self.list_items():
            item.setHidden(bool(text) and text not in item.data(QtCore.Qt.UserRole).lower())

    def set_all_checked(self, state):
        """Check / uncheck the visible ctrls (search filter respected)."""

        for item in self.list_items():
            if not item.isHidden():
                item.setCheckState(QtCore.Qt.Checked if state else QtCore.Qt.Unchecked)

    def check_from_scene(self):
        """Check only the ctrls selected in Maya (short names compared)."""

        selected = {node.split("|")[-1] for node in shapeU.selected_ctrls(warn=False)}

        if not selected:
            log.warning("Sélectionne des ctrls dans Maya.")
            return

        for item in self.list_items():
            name = item.data(QtCore.Qt.UserRole).split("|")[-1]
            item.setCheckState(QtCore.Qt.Checked if name in selected else QtCore.Qt.Unchecked)

    def checked_ctrls(self):
        return [
            item.data(QtCore.Qt.UserRole) for item in self.list_items()
            if item.checkState() == QtCore.Qt.Checked
        ]

    def clear_import(self):
        """Forget the loaded file: Import stays disabled until a valid .json is loaded."""

        self.import_data = None
        self.file_field.clear()
        self.info_label.setText("")
        self.ctrl_list.clear()
        self.import_button.setEnabled(False)

    def show_import_report(self, report):
        """Result of an import: counts, then the ctrls missing from the scene and the failures."""

        lines = [
            f"Applied: {len(report['applied'])}",
            f"Missing: {len(report['missing'])}",
            f"Failed: {len(report['failed'])}",
        ]

        if report["missing"]:
            lines.append("Missing ctrls: " + ", ".join(report["missing"]))

        for ctrl, error in report["failed"]:
            lines.append(f"! {ctrl}: {error}")

        self.report_label.setText("\n".join(lines))

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def export_shapes(self):

        """Export the selected ctrls (else every ctrl), the list being read before the file dialog."""

        selection = sceneU.get_selection()

        try:
            data = dataU.CtrlShapesData.from_scene({"controls": selection or None})
        except Exception as error:
            log.warning(f"Export failed: {error}")
            return

        if not data.controls():
            log.warning("No ctrl to export.")
            return

        target = data_dialogs.ask_export(
            self, dataU.CtrlShapesData, data_dialogs.character_name(default_name()), "Export Ctrl Shapes"
        )

        if not target:
            return

        try:
            path = target.commit(data)
        except Exception as error:
            log.warning(f"Export failed: {error}")
            return

        self.report_label.setText(f"Exported {data.summary()} -> {os.path.basename(path)}")

    def browse_json(self):

        """Load a ctrl shapes .json and show how many of its ctrls exist in the scene."""

        path = data_dialogs.ask_import(self, dataU.CtrlShapesData, "Import Ctrl Shapes")

        if not path:
            return

        self.clear_import()
        self.report_label.setText("")

        try:
            data = dataU.CtrlShapesData.read(path)
        except Exception as error:
            log.warning(f"Could not read '{path}': {error}")
            return

        controls = data.controls()

        if not controls:
            log.warning(f"'{os.path.basename(path)}' has no ctrl shapes.")
            return

        self.import_data = data
        self.file_field.setText(path)
        self.populate_ctrl_list(controls)
        self.update_import_button()

        found = sum(1 for ctrl in controls if sceneU.exists(ctrl))

        self.info_label.setText(f"Ctrls: {len(controls)}    In scene: {found}")

    def import_shapes(self):

        """
        Apply the loaded file on all its ctrls (or the checked ones), shapes and / or
        color and / or line width, in one undo chunk.
        """

        if not self.import_data:
            log.warning("Load a .json first.")
            return

        controls = None

        if self.mode_selected.isChecked():
            controls = self.checked_ctrls()

            if not controls:
                log.warning("Coche au moins un ctrl.")
                return

        options = {
            "shapes": self.shapes_checkbox.isChecked(),
            "color": self.color_checkbox.isChecked(),
            "line_width": self.line_width_checkbox.isChecked(),
        }

        if not any(options.values()):
            log.warning("Coche Shapes, Color et / ou Line Width.")
            return

        report = sceneU.run_undo(
            "Import Ctrl Shapes", self.import_data.import_scene, controls=controls, **options
        )

        if report is not None:
            self.show_import_report(report)
