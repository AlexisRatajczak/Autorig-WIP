"""'Skin' tab of the Auto Rig Tool, also usable alone in its own window:

    from scripts.ui.autorig import skin
    skin.show()
"""


def show():
    """Open the Skin tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("skin")


def close():
    """Close the standalone Skin window."""

    from .. import standalone

    standalone.close("skin")
