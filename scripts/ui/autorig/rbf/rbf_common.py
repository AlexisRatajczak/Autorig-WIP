from ....core import log
from ....core.utilities import scene_utilities as sceneU

from importlib import reload

reload(log)
reload(sceneU)


# ==========================================================
# RBF COMMON (shared by the RBF panels)
# ==========================================================
#
#   UI side only: the scene commands are in core/utilities (rbf_utilities, scene_utilities).
#

def selected_channel_plugs():

    """
    'node.attr' plugs of the channels selected in the channel box, on every selected
    object. No channel selected: [] (warning).
    """

    plugs = sceneU.selected_channel_plugs()

    if not plugs:
        log.warning("Sélectionne des objets ET des channels dans la channel box.")

    return plugs


def run(action, *args):

    """Call 'action' in one undo chunk; an error goes to the log. Returns its result (None on error)."""

    return sceneU.run_undo("RBF", action, *args)
