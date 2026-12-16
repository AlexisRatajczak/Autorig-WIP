import json
import os

from PySide6 import QtWidgets, QtCore

from . import build_folder_panel, build_steps_panel, build_data_panel
from .. import base_tab
from ....core import log
from ....core.utilities import build_utilities as buildU

from importlib import reload

reload(base_tab)
reload(build_folder_panel)
reload(build_steps_panel)
reload(build_data_panel)
reload(log)
reload(buildU)


SETTINGS_KEY = "buildConfig"


# ==========================================================
# BUILD TAB
# ==========================================================

class BuildTab(base_tab.BaseTab):

    """
    Main tab: builds a character in one go, in main phases (Import, PreBuild, Build, PostBuild, Clean),
    each an ordered list of steps (base steps + custom scripts). The data steps are versioned in the
    character folder (<folder>/.data/<type>/vNNN/*).

        main area       folder_panel (folder + rig data, initialization) over steps_panel (phases + build bar)
        toolbar         data_panel (data of the folder by type)

    The tab only links the panels and keeps the config (user settings + <folder>/.data/build.json).
    """

    TAB_NAME = "build"
    VERTICAL_SIZES = (600, 200)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.loading = False

        self.folder_panel = build_folder_panel.BuildFolderPanel(config_getter=self.get_config)
        self.steps_panel = build_steps_panel.BuildStepsPanel(self.folder_panel.folder, self.folder_panel.rig_data)

        # Toolbar pages.
        self.data_panel = build_data_panel.BuildDataPanel(
            self.folder_panel.folder, lambda: {"rig_data": self.folder_panel.rig_data()}
        )

        # Folder over steps, scrollable.
        content = QtWidgets.QWidget()
        content_layout = QtWidgets.QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.addWidget(self.folder_panel)
        content_layout.addWidget(self.steps_panel)
        content_layout.addStretch()

        self.main_area = QtWidgets.QScrollArea()
        self.main_area.setWidgetResizable(True)
        self.main_area.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.main_area.setWidget(content)

    def main_widgets(self):
        return [self.main_area]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        self.toolbar_area.add_page(
            "🗂", "Data", self.data_panel,
            "Data du dossier par type : versions, fichiers '<name>.<type>.*', import"
        )

    def initialize(self):
        """
        One load at the opening: user settings config, replaced by the build.json of its folder when
        initialized. The steps are built once, nothing is written (no change).
        """

        # Step classes of scripts/steps, read again at each opening (code edited between two openings).
        try:
            buildU.load_steps(reload_modules=True)
        except Exception as error:
            log.error(f"Dossier steps : {error}")

        config = self.saved_config()
        folder = config.get("folder") or ""

        if folder and buildU.is_initialized(folder):
            folder_config = self.read_folder_config(folder)

            if folder_config:
                config = dict(folder_config, folder=folder)

        self.set_config(config)
        self.steps_panel.set_ready(self.folder_panel.is_ready())
        self.refresh_data_panel()

    def create_connections(self):

        # Folder panel
        self.folder_panel.folderChanged.connect(lambda folder: self.folder_changed(folder))
        self.folder_panel.refreshRequested.connect(lambda: (self.steps_panel.refresh_versions(), self.refresh_data_panel()))
        self.folder_panel.rigDataChanged.connect(lambda rig: self.store_config())

        # Steps panel
        self.steps_panel.configChanged.connect(lambda: self.store_config())
        self.steps_panel.exported.connect(lambda: self.refresh_data_panel())
        self.steps_panel.rigDataBuilt.connect(lambda rig: self.folder_panel.refresh_rig_combo(select=rig))
        self.steps_panel.newSceneOpened.connect(lambda: self.folder_panel.refresh_rig_combo())
        self.steps_panel.saveConfigRequested.connect(lambda: self.save_config_file())
        self.steps_panel.loadConfigRequested.connect(lambda: self.load_config_file())

        # Data panel
        self.data_panel.useVersionRequested.connect(lambda key, version: self.steps_panel.use_version(key, version))
        self.data_panel.dataImported.connect(
            lambda key: self.folder_panel.refresh_rig_combo() if key == "guides" else None
        )

    # ------------------------------------------------------
    # LINKS
    # ------------------------------------------------------

    def folder_changed(self, folder):
        """Initialized folder: its build.json config is loaded. Steps locked until it is initialized."""

        config = self.read_folder_config(folder) if folder and buildU.is_initialized(folder) else {}

        if config:
            self.set_config(dict(config, folder=folder))    # versions refreshed by the rows
        else:
            self.steps_panel.refresh_versions()

        self.steps_panel.set_ready(self.folder_panel.is_ready())
        self.store_config()
        self.refresh_data_panel()

    def read_folder_config(self, folder):
        try:
            return buildU.load_build_config(folder) or {}
        except Exception as error:
            log.error(f"build.json : {error}")
            return {}

    def refresh_data_panel(self):
        if getattr(self, "data_panel", None) is not None and self.data_panel.isVisible():
            self.data_panel.refresh()

    # ------------------------------------------------------
    # CONFIG
    # ------------------------------------------------------

    def get_config(self):
        return {
            "rig_data": self.folder_panel.rig_data(),
            "folder": self.folder_panel.folder(),
            "steps": self.steps_panel.get_config(),
        }

    def set_config(self, config):
        self.loading = True

        try:
            self.folder_panel.set_folder(config.get("folder") or "")
            self.steps_panel.set_config(config.get("steps") or {})

            if config.get("rig_data"):
                self.folder_panel.refresh_rig_combo(select=config["rig_data"])
        finally:
            self.loading = False

    def store_config(self):
        """Config kept in the user settings and in <folder>/.data/build.json (initialized folder)."""

        if self.loading:
            return

        config = self.get_config()
        self.settings.setValue(SETTINGS_KEY, json.dumps(config))

        if self.folder_panel.is_ready():
            try:
                buildU.save_build_config(self.folder_panel.folder(), config)
            except Exception as error:
                log.error(f"build.json : {error}")

    def saved_config(self):
        """Config of the user settings ({} when none)."""

        try:
            data = json.loads(self.settings.value(SETTINGS_KEY, "") or "{}")
        except (TypeError, ValueError):
            data = {}

        return data if isinstance(data, dict) else {}

    def save_config_file(self):
        start = os.path.join(self.folder_panel.folder(), "build_config.json")
        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save Build Config", start, "JSON (*.json)")

        if not path:
            return

        try:
            buildU.save_config(path, self.get_config())
            log.success(f"Config de build enregistrée : {path}")
        except Exception as error:
            log.error(f"Save config : {error}")

    def load_config_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Load Build Config", self.folder_panel.folder(), "JSON (*.json)"
        )

        if not path:
            return

        try:
            self.set_config(buildU.load_config(path))
        except Exception as error:
            log.error(f"Load config : {error}")
            return

        self.steps_panel.set_ready(self.folder_panel.is_ready())
        self.steps_panel.refresh_versions()
        self.store_config()
        log.success(f"Config de build chargée : {path}")
