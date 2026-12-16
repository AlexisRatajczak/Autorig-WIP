"""'Shapes' tab of the Auto Rig Tool, also usable alone in its own window:

    from scripts.ui.autorig import shapes
    shapes.show()
"""


def show():
    """Open the Shapes tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("shapes")


def close():
    """Close the standalone Shapes window."""

    from .. import standalone

    standalone.close("shapes")
