"""'Rig' tab of the Auto Rig Tool, also usable alone in its own window:

    from scripts.ui.autorig import rig
    rig.show()
"""


def show():
    """Open the Rig tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("rig")


def close():
    """Close the standalone Rig window."""

    from .. import standalone

    standalone.close("rig")
