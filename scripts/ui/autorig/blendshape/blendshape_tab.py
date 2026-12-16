from . import blendshape_mesh_list_panel, blendshape_panel, blendshape_io_panel
from .. import base_tab
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(base_tab)
reload(sceneU)
reload(blendshape_io_panel)
reload(blendshape_mesh_list_panel)
reload(blendshape_panel)


# ==========================================================
# BLENDSHAPE TAB
# ==========================================================

class BlendshapeTab(base_tab.BaseTab):

    """Meshes | blendShape targets, log; toolbar: import / export."""

    TAB_NAME = "blendshape"
    TOP_SIZES = (250, 550)

    # ------------------------------------------------------
    # UI
    # ------------------------------------------------------

    def create_panels(self):

        self.mesh_panel = blendshape_mesh_list_panel.MeshPanel()
        self.blendshape_panel = blendshape_panel.BlendshapePanel()

        # Toolbar pages.
        self.io_panel = blendshape_io_panel.BlendshapeIOPanel()

    def main_widgets(self):
        return [self.mesh_panel, self.blendshape_panel]

    def build_toolbar(self):
        """Pages of the side toolbar: add_page(icon, name, widget, tooltip)."""

        self.toolbar_area.add_page(
            "💾", "Import/Export", self.io_panel,
            "Import / export des blendShapes (.json) : tout ou seulement certains targets"
        )

    def create_connections(self):

        self.mesh_panel.meshSelected.connect(self.blendshape_panel.set_mesh)
        self.blendshape_panel.meshPanelRefreshRequested.connect(self.mesh_panel.refresh)
        self.io_panel.blendshapesImported.connect(self.blendshapes_imported)

    # ------------------------------------------------------
    # UI LOGIC
    # ------------------------------------------------------

    def blendshapes_imported(self):
        """Refresh the mesh list and the targets of the current mesh after an import."""

        self.mesh_panel.refresh()

        if self.blendshape_panel.mesh and sceneU.exists(self.blendshape_panel.mesh):
            self.blendshape_panel.set_mesh(self.blendshape_panel.mesh)
