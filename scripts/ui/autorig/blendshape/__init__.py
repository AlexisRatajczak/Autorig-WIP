"""'Blendshape' tab of the Auto Rig Tool, also usable alone in its own window:

    from scripts.ui.autorig import blendshape
    blendshape.show()
"""


def show():
    """Open the Blendshape tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("blendshape")


def close():
    """Close the standalone Blendshape window."""

    from .. import standalone

    standalone.close("blendshape")
