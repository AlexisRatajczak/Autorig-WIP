import os

from PySide6 import QtWidgets, QtCore, QtGui

from ....core import log
from ....core.utilities import build_utilities as buildU
from ....core.utilities import guide_utilities as guideU

from importlib import reload

reload(log)
reload(buildU)
reload(guideU)


# ==========================================================
# BUILD FOLDER PANEL (folder init)
# ==========================================================

class BuildFolderPanel(QtWidgets.QFrame):

    """
    Character folder of the build + its rig data: choose / open the folder, its state
    (initialized or not), 'Initialize Folder' (hidden .data + build.json + one folder per type).
    """

    folderChanged = QtCore.Signal(str)          # folder chosen / edited (already initialized or not)
    folderInitialized = QtCore.Signal(str)      # .data/build.json just created
    refreshRequested = QtCore.Signal()
    rigDataChanged = QtCore.Signal(object)

    def __init__(self, config_getter=None, parent=None):
        """'config_getter': callable giving the build config written in build.json at initialization."""

        super().__init__(parent)

        self.setFrameShape(QtWidgets.QFrame.StyledPanel)
        self.config_getter = config_getter or (lambda: {})

        self.build_widgets()
        self.build_layout()
        self.create_connections()

        self.refresh_rig_combo()
        self.update_state()

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def build_widgets(self):

        self.title = QtWidgets.QLabel("BUILD")
        self.title.setStyleSheet("font-weight: bold; font-size: 13px;")

        self.rig_combo = QtWidgets.QComboBox()
        self.rig_combo.setMinimumWidth(220)
        self.rig_combo.setToolTip("Rig data buildé / exporté (rempli par l'étape Guides).")

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.setFixedHeight(22)
        self.refresh_button.setToolTip("Recharge les rig data et les versions.")

        self.folder_field = QtWidgets.QLineEdit()
        self.folder_field.setPlaceholderText("Dossier du personnage : <dossier>/.data/<type>/vNNN/*")
        self.browse_button = QtWidgets.QPushButton("...")
        self.browse_button.setFixedWidth(30)
        self.open_button = QtWidgets.QPushButton("Open")
        self.open_button.setToolTip("Ouvre le dossier dans l'explorateur.")

        self.state_label = QtWidgets.QLabel("")
        self.initialize_button = QtWidgets.QPushButton("Initialize Folder")
        self.initialize_button.setToolTip(
            "Crée le dossier caché .data (build.json + un dossier par type) : le dossier devient un dossier de build."
        )

    def build_layout(self):

        layout = QtWidgets.QGridLayout(self)

        layout.addWidget(self.title, 0, 0)

        layout.addWidget(QtWidgets.QLabel("Rig Data"), 1, 0)
        layout.addWidget(self.rig_combo, 1, 1)
        layout.addWidget(self.refresh_button, 1, 2)

        layout.addWidget(QtWidgets.QLabel("Folder"), 2, 0)
        folder_row = QtWidgets.QHBoxLayout()
        folder_row.addWidget(self.folder_field, 1)
        folder_row.addWidget(self.browse_button)
        folder_row.addWidget(self.open_button)
        layout.addLayout(folder_row, 2, 1, 1, 2)

        state_row = QtWidgets.QHBoxLayout()
        state_row.addWidget(self.state_label, 1)
        state_row.addWidget(self.initialize_button)
        layout.addLayout(state_row, 3, 1, 1, 2)

        layout.setColumnStretch(1, 1)

    def create_connections(self):

        self.refresh_button.clicked.connect(lambda: (self.refresh_rig_combo(), self.refreshRequested.emit()))
        self.browse_button.clicked.connect(lambda: self.browse_folder())
        self.open_button.clicked.connect(lambda: self.open_folder())
        self.folder_field.editingFinished.connect(lambda: self.folder_edited(ask=True))
        self.initialize_button.clicked.connect(lambda: self.initialize_folder())
        self.rig_combo.currentIndexChanged.connect(lambda index: self.rigDataChanged.emit(self.rig_data()))

    # ------------------------------------------------------
    # RIG DATA
    # ------------------------------------------------------

    def rig_data(self):
        return self.rig_combo.currentData()

    def refresh_rig_combo(self, select=None):
        current = select or self.rig_combo.currentData()

        self.rig_combo.blockSignals(True)

        try:
            self.rig_combo.clear()

            for rig in guideU.list_rig_data():
                self.rig_combo.addItem(rig, rig)

            index = self.rig_combo.findData(current) if current else -1
            self.rig_combo.setCurrentIndex(index if index != -1 else 0)
        finally:
            self.rig_combo.blockSignals(False)

    # ------------------------------------------------------
    # FOLDER
    # ------------------------------------------------------

    def folder(self):
        return self.folder_field.text().strip()

    def set_folder(self, folder):
        """Set the folder text (no signal)."""

        self.folder_field.blockSignals(True)
        self.folder_field.setText(folder or "")
        self.folder_field.blockSignals(False)
        self.update_state()

    def is_ready(self):
        return buildU.is_initialized(self.folder())

    def browse_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Build Folder", self.folder())

        if folder:
            self.set_folder(folder)
            self.folder_edited(ask=True)

    def folder_edited(self, ask=False):
        """
        Folder chosen: not initialized -> 'Initialize Folder' proposed ('ask'); initialized ->
        its type folders ensured. folderChanged is emitted in both cases.
        """

        folder = self.folder()

        if folder and not buildU.is_initialized(folder) and ask:
            answer = QtWidgets.QMessageBox.question(
                self, "Initialize Folder",
                f"'{folder}' n'est pas un dossier de build.\n\nL'initialiser (dossier caché .data + build.json) ?"
            )

            if answer == QtWidgets.QMessageBox.Yes:
                self.initialize_folder(ask=False)
                return

        if folder and buildU.is_initialized(folder):
            try:
                buildU.data_folder(folder).ensure_type_dirs()
            except OSError as error:
                log.warning(f"Dossiers de types : {error}")

        self.update_state()
        self.folderChanged.emit(folder)

    def initialize_folder(self, ask=True):
        """Create <folder>/.data (build.json with the current config + a folder per type)."""

        folder = self.folder()

        if not folder:
            log.warning("Choisis d'abord le dossier du personnage.")
            return

        if ask and not os.path.isdir(folder):
            answer = QtWidgets.QMessageBox.question(self, "Initialize Folder", f"Créer le dossier '{folder}' ?")

            if answer != QtWidgets.QMessageBox.Yes:
                return

        try:
            build = buildU.initialize(folder, config=self.config_getter())
        except Exception as error:
            log.error(f"Initialize : {error}")
            return

        log.success(f"Dossier de build initialisé : {folder} ({build.get('name')})")

        self.update_state()
        self.folderInitialized.emit(folder)
        self.folderChanged.emit(folder)

    def update_state(self):
        """State label + 'Initialize Folder' button."""

        folder = self.folder()
        ready = self.is_ready()

        if not folder:
            text, color = "Choisis le dossier du personnage.", "#888"
        elif ready:
            try:
                build = buildU.data_folder(folder).load_build()
                text = f"✓ Initialisé : {build.get('name')}  (créé {build.get('created', '')[:10]})"
            except Exception as error:
                text = f"✓ Initialisé (build.json illisible : {error})"
            color = "#5fd68a"
        else:
            text, color = "✗ Dossier non initialisé : 'Initialize Folder' pour créer .data/build.json", "#e0a458"

        self.state_label.setText(text)
        self.state_label.setStyleSheet(f"color: {color};")
        self.initialize_button.setVisible(bool(folder) and not ready)

    def open_folder(self):
        folder = self.folder()

        if folder and os.path.isdir(folder):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(folder))
        else:
            log.warning("Le dossier n'existe pas.")
