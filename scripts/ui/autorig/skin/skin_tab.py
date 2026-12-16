from . import skin_mesh_list_panel, skin_io_panel, skin_tools_panel, skin_utils_panel, skin_scan_panel
from .. import base_tab

from importlib import reload

reload(base_tab)
reload(skin_mesh_list_panel)
reload(skin_io_panel)
reload(skin_tools_panel)
reload(skin_utils_panel)
reload(skin_scan_panel)


# ==========================================================
# SKIN TAB
# ==========================================================

class SkinTab(base_tab.BaseTab):

    """Meshes | skin scan, log; toolbar: skin utils, Maya 2027 skin tools, import / export."""

    TAB_NAME = "skin"
    TOP_SIZES = (250, 550)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.mesh_panel = skin_mesh_list_panel.SkinMeshPanel()
        self.scan_panel = skin_scan_panel.SkinScanPanel()

        # Toolbar pages.
        self.skin_utils_panel = skin_utils_panel.SkinUtilsPanel()
        self.skin_tools_panel = skin_tools_panel.SkinToolsPanel()
        self.io_panel = skin_io_panel.SkinIOPanel()

    def main_widgets(self):
        return [self.mesh_panel, self.scan_panel]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        self.toolbar_area.add_page(
            "🔧", "Skin Utils", self.skin_utils_panel,
            "Outils de skin : transfer skin, rename skinCluster, unused influences..."
        )
        self.toolbar_area.add_page(
            "🧩", "Skin Tools", self.skin_tools_panel,
            "Skin Tools de Maya 2027 (skinning par layers)"
        )
        self.toolbar_area.add_page(
            "💾", "Import/Export", self.io_panel,
            "Import / export des poids de skin (.json) : par joint, le poids sur chaque vertex"
        )

    def create_connections(self):

        self.mesh_panel.meshSelected.connect(lambda mesh: self.scan_panel.scan(mesh))
        self.mesh_panel.meshSelected.connect(lambda mesh: self.skin_tools_panel.set_target(mesh))

        self.skin_utils_panel.skinChanged.connect(lambda: self.mesh_panel.refresh())
        self.skin_utils_panel.skinChanged.connect(lambda: self.scan_panel.scan(self.scan_panel.mesh))

        self.io_panel.skinImported.connect(lambda: self.mesh_panel.refresh())
        self.io_panel.skinImported.connect(lambda: self.scan_panel.scan(self.scan_panel.mesh))
