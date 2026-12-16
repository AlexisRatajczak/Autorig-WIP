import os

from PySide6 import QtWidgets, QtCore, QtGui

from ....core.utilities import build_utilities as buildU

from importlib import reload

reload(buildU)


SCRIPT_TEMPLATE = '''"""Custom build step.

Variables : cmds, mel, log, context (dict partagé du build), folder, rig_datas, files, options, step_id,
StepWarning (problème non bloquant), StepError. Mêmes variables que les étapes de base (scripts/steps).
run(context) est appelée si elle existe : le texte retourné s'affiche dans le status de l'étape.
"""

from api import cmds_data


def run(context):
    rig_datas = context.get("rig_datas") or []

    return f"{len(rig_datas)} rig data"
'''


# ==========================================================
# BUILD STEP OPTIONS DIALOG
# ==========================================================

class BuildStepOptionsDialog(QtWidgets.QDialog):

    """
    Options of one build step, built from the "options" of its STEP block (steps folder): label + one
    widget per option (bool, int, float, text, lines, file, code, choices). Base steps also show their
    Python code, READ ONLY, with 'Copy as Python Code' (new editable Python Code step: copy_requested).
    """

    def __init__(self, step, folder="", parent=None):
        super().__init__(parent)

        self.step = step
        self.folder = folder
        self.info = buildU.step_info(step["type"])
        self.widgets = {}
        self.copy_requested = False

        self.setWindowTitle(f"Options : {buildU.step_label(step)}")
        self.setMinimumWidth(460)

        layout = QtWidgets.QVBoxLayout(self)

        description = QtWidgets.QLabel(self.info["description"])
        description.setWordWrap(True)
        description.setStyleSheet("color: #9a9a9a;")
        layout.addWidget(description)

        form = QtWidgets.QFormLayout()
        form.setLabelAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignTop)

        self.label_field = QtWidgets.QLineEdit(step.get("label") or "")
        self.label_field.setPlaceholderText(self.info["label"])
        form.addRow("Nom", self.label_field)

        values = dict(buildU.default_options(step["type"]))
        values.update(step.get("options") or {})

        for option in self.info["options"]:
            widget = self.create_widget(option, values.get(option["name"]))
            self.widgets[option["name"]] = (option, widget)

            if option["widget"] == "bool":
                form.addRow("", widget)
            else:
                form.addRow(option["label"], widget)

        layout.addLayout(form)

        # Base step: its code, read only (api), copiable into an editable Python Code step.
        if not self.info["custom"]:
            path = self.info["path"] or ""

            code_title = QtWidgets.QLabel(f"Code (lecture seule) : scripts/steps/{os.path.basename(path)}")
            code_title.setStyleSheet("color: #9a9a9a; font-weight: bold;")
            code_title.setToolTip(path)
            layout.addWidget(code_title)

            self.code_view = QtWidgets.QPlainTextEdit(self.info["code"])
            self.code_view.setReadOnly(True)
            self.code_view.setLineWrapMode(QtWidgets.QPlainTextEdit.NoWrap)
            self.code_view.setStyleSheet("font-family: Consolas, Menlo, monospace; color: #c8c8c8;")
            layout.addWidget(self.code_view, 1)

            copy_row = QtWidgets.QHBoxLayout()
            hint = QtWidgets.QLabel("Pour modifier ce code : copie-le dans une étape Python Code (même phase).")
            hint.setStyleSheet("color: #888; font-size: 10px;")
            copy_button = QtWidgets.QPushButton("Copy as Python Code")
            copy_button.setToolTip("Crée une étape Python Code modifiable avec ce code et les options ci-dessus.")
            copy_button.clicked.connect(lambda: self.request_copy())
            copy_row.addWidget(hint, 1)
            copy_row.addWidget(copy_button)
            layout.addLayout(copy_row)
        else:
            layout.addStretch()

        buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        buttons.accepted.connect(lambda: self.accept())
        buttons.rejected.connect(lambda: self.reject())
        layout.addWidget(buttons)

        if not self.info["custom"] or any(option["widget"] == "code" for option in self.info["options"]):
            self.resize(720, 600)

    def request_copy(self):
        self.copy_requested = True
        self.accept()

    # ------------------------------------------------------
    # WIDGETS
    # ------------------------------------------------------

    def create_widget(self, option, value):
        kind = option["widget"]

        if kind == "bool":
            widget = QtWidgets.QCheckBox(option["label"])
            widget.setChecked(bool(value))
            return widget

        if kind in ("lines", "code"):
            widget = QtWidgets.QPlainTextEdit(value or "")

            if kind == "code":
                widget.setLineWrapMode(QtWidgets.QPlainTextEdit.NoWrap)
                widget.setStyleSheet("font-family: Consolas, Menlo, monospace;")
                widget.setPlaceholderText(
                    f"# {buildU.STEP_VARIABLES}\n\nfrom api import cmds_data\n\n"
                    "def run(context):\n    return 'texte du status'"
                )
                widget.setTabStopDistance(4 * widget.fontMetrics().horizontalAdvance(" "))
            else:
                widget.setMaximumHeight(120)
                widget.setPlaceholderText("*_TMP\nguides_GRP")

            return widget

        if kind == "file":
            return self.create_file_widget(value)

        if kind == "int":
            widget = QtWidgets.QSpinBox()
            widget.setRange(-1000000, 1000000)
            widget.setValue(int(value or 0))
            return widget

        if kind == "float":
            widget = QtWidgets.QDoubleSpinBox()
            widget.setRange(-1000000.0, 1000000.0)
            widget.setDecimals(3)
            widget.setValue(float(value or 0.0))
            return widget

        if kind == "choices":
            widget = QtWidgets.QWidget()
            row = QtWidgets.QHBoxLayout(widget)
            row.setContentsMargins(0, 0, 0, 0)
            widget.boxes = {}

            for choice in option["choices"] or []:
                box = QtWidgets.QCheckBox(choice)
                box.setChecked(choice in (value or []))
                row.addWidget(box)
                widget.boxes[choice] = box

            row.addStretch()
            return widget

        return QtWidgets.QLineEdit(str(value or ""))

    def create_file_widget(self, value):
        widget = QtWidgets.QWidget()
        row = QtWidgets.QHBoxLayout(widget)
        row.setContentsMargins(0, 0, 0, 0)

        widget.field = QtWidgets.QLineEdit(value or "")
        widget.field.setPlaceholderText("chemin du .py")

        browse = QtWidgets.QPushButton("...")
        browse.setFixedWidth(30)
        browse.setToolTip("Choisir un script (dossier .data/scripts du build).")
        browse.clicked.connect(lambda: self.browse_script(widget.field))

        new = QtWidgets.QPushButton("New")
        new.setToolTip("Crée un script modèle dans .data/scripts et l'ouvre.")
        new.clicked.connect(lambda: self.new_script(widget.field))

        edit = QtWidgets.QPushButton("Open")
        edit.setToolTip("Ouvre le script dans l'éditeur par défaut.")
        edit.clicked.connect(lambda: self.open_script(widget.field.text()))

        row.addWidget(widget.field, 1)
        row.addWidget(browse)
        row.addWidget(new)
        row.addWidget(edit)

        return widget

    # ------------------------------------------------------
    # SCRIPTS
    # ------------------------------------------------------

    def start_dir(self):
        try:
            return buildU.scripts_dir(self.folder) or ""
        except OSError:
            return self.folder or ""

    def browse_script(self, field):
        start = os.path.dirname(field.text()) if field.text() else self.start_dir()
        path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Script Python", start, "Python (*.py)")

        if path:
            field.setText(path)

    def new_script(self, field):
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Nouveau script", os.path.join(self.start_dir(), "custom_step.py"), "Python (*.py)"
        )

        if not path:
            return

        if not os.path.isfile(path):
            with open(path, "w", encoding="utf-8") as file:
                file.write(SCRIPT_TEMPLATE)

        field.setText(path)
        self.open_script(path)

    def open_script(self, path):
        if path and os.path.isfile(path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(path))

    # ------------------------------------------------------
    # VALUES
    # ------------------------------------------------------

    def label(self):
        return self.label_field.text().strip()

    def options(self):
        values = {}

        for name, (option, widget) in self.widgets.items():
            kind = option["widget"]

            if kind == "bool":
                values[name] = widget.isChecked()
            elif kind in ("lines", "code"):
                values[name] = widget.toPlainText()
            elif kind == "file":
                values[name] = widget.field.text().strip()
            elif kind == "choices":
                values[name] = [choice for choice, box in widget.boxes.items() if box.isChecked()]
            elif kind in ("int", "float"):
                values[name] = widget.value()
            else:
                values[name] = widget.text()

        return values
