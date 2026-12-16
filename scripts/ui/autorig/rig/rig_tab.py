from PySide6 import QtWidgets, QtCore

from . import (
    rig_guide_settings_panel, rig_guide_tools_panel, rig_guides_library_panel, rig_io_panel, rig_settings_panel, rig_tree_panel,
)
from .. import base_tab
from ....core.autorig.modules import registry
from ....core import log

from importlib import reload

reload(base_tab)
reload(rig_tree_panel)
reload(rig_settings_panel)
reload(rig_guides_library_panel)
reload(rig_io_panel)
reload(rig_guide_tools_panel)
reload(rig_guide_settings_panel)
reload(registry)
reload(log)


# ==========================================================
# RIG TAB
# ==========================================================

class RigTab(base_tab.BaseTab):

    """Guides outliner | guide settings, log; toolbar: settings, modules, guide tools, import / export."""

    TAB_NAME = "rig"
    TOP_SIZES = (250, 550)

    # Delay (ms) without attribute edit before the outliner is updated (guide_attribute_changed).
    GUIDE_CHANGE_DELAY = 150

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.main_panel = rig_tree_panel.MainPanel()
        self.guideSettings_panel = rig_guide_settings_panel.GuideSettingsPanel()

        # Pages of the side toolbar (name -> panel).
        self.pages = {
            "Settings": rig_settings_panel.SettingsPanel(),
            "Modules": rig_guides_library_panel.GuidesPanel(),
            "Guide Tools": rig_guide_tools_panel.GuideToolsPanel(),
            "Import/Export": rig_io_panel.ImportExportPanel(),
        }

    def main_widgets(self):
        return [self.main_panel, self.guideSettings_panel]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        icons = {
            "Settings": ("⚙", "Settings du rig data"),
            "Modules": ("🦴", "Création des modules"),
            "Guide Tools": ("🛠", "Outils guides : sélection, always draw on top, taille des shapes"),
            "Import/Export": ("💾", "Import / export des guides (.json)"),
        }

        for name, widget in self.pages.items():
            icon, tooltip = icons[name]
            self.toolbar_area.add_page(icon, name, widget, tooltip)

    def initialize(self):
        self.sync_settings_with_rig()

    def show_panel(self, page):
        """Open the side toolbar page 'page' (clicking its button again closes it)."""

        self.show_page(page)
    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def create_connections(self):
        """Connect all UI signals to their corresponding actions."""

        self.main_panel.guideSelected.connect(self.guide_selected)
        self.main_panel.rigDataChanged.connect(
            self.pages["Settings"].load_data
        )
        self.main_panel.rigDataChanged.connect(
            self.pages["Guide Tools"].set_rig_data
        )

        self.pages["Settings"].update_button.clicked.connect(
            lambda: self.main_panel.refresh()
        )
        self.pages["Settings"].update_button.clicked.connect(
            lambda: self.main_panel.select_rig_data(self.get_current_rig_name())
        )

        self.pages["Settings"].create_button.clicked.connect(
            lambda: self.main_panel.refresh()
        )
        self.pages["Settings"].create_button.clicked.connect(
            lambda: self.main_panel.select_rig_data(self.get_current_rig_name())
        )

        self.pages["Settings"].rigDataDeleted.connect(
            lambda node: self.main_panel.refresh()
        )

        self.pages["Modules"].create_clicked.connect(
            lambda module: self.pages["Modules"].create_module(
                module,
                self.get_current_rig_name()
            )
        )
        self.pages["Modules"].create_clicked.connect(
            lambda: self.main_panel.refresh()
        )
        self.pages["Modules"].create_clicked.connect(
            lambda: self.main_panel.select_rig_data(self.get_current_rig_name())
        )

        self.pages["Modules"].create_data_node.connect(
            self.module_created
        )

        self.pages["Import/Export"].rigImported.connect(
            self.rig_imported
        )

        # Attribute edits (spinbox drag: one per step) grouped: one update once the edits stop.
        self._changed_guide = None
        self._guide_change_timer = QtCore.QTimer(self)
        self._guide_change_timer.setSingleShot(True)
        self._guide_change_timer.setInterval(self.GUIDE_CHANGE_DELAY)
        self._guide_change_timer.timeout.connect(self.apply_guide_change)

        self.guideSettings_panel.attr_changed.connect(self.guide_attribute_changed)

    def sync_settings_with_rig(self):
        """
        Populate the Settings page with the rig_data restored/selected in
        main_panel on open, so 'rig_data' isn't None the first time a
        Create/Update/Create module button is clicked.
        """

        rig_data = self.main_panel.data_rig

        if rig_data:
            self.pages["Settings"].load_data(rig_data)

    def get_current_rig_name(self):
        """Return the rig_name of the currently loaded Settings rig_data, or None."""

        rig_data = self.pages["Settings"].rig_data

        return rig_data.rig_name if rig_data else None

    # ------------------------------------------------------
    # CORE
    # ------------------------------------------------------

    def module_created(self, data_node):
        """Sync the rig filter, refresh the outliner, then select the new module and its root."""

        settings_rig_data = self.pages["Settings"].rig_data

        if settings_rig_data:
            self.main_panel.select_rig_data(settings_rig_data.rig_name)

        self.main_panel.refresh_outliner()

        self.main_panel.select_guide(data_node)

        base_guides_class = registry.get_base_guides_class()

        if base_guides_class:
            base_guides_class.select_root_node(data_node)

    def rig_imported(self):
        """Refresh the outliner and rig combo after a JSON import."""

        self.main_panel.refresh()

        settings_rig_data = self.pages["Settings"].rig_data

        if settings_rig_data:
            self.main_panel.select_rig_data(settings_rig_data.rig_name)

    def guide_attribute_changed(self, data_node):
        """An attribute of the shown module changed: outliner update deferred (grouped edits)."""

        self._changed_guide = data_node
        self._guide_change_timer.start()

    def apply_guide_change(self):

        """
        Update the outliner after attribute edits, only when it is out of date: the data node was
        renamed (baseName / side / index), so its new name is not in the tree. Any other attribute
        changes nothing in the tree: no rebuild, no reselection, no settings refresh.
        """

        data_node = self._changed_guide
        self._changed_guide = None

        if not data_node or self.main_panel.has_guide(data_node):
            return

        self.main_panel.refresh()
        self.main_panel.select_rig_data(self.get_current_rig_name())
        self.main_panel.select_guide(data_node)

    def guide_selected(self, guide):
        """Update the guide settings panel with the selected guide."""

        self.selected_guide = guide

        self.guideSettings_panel.set_node(
            self.selected_guide
        )
