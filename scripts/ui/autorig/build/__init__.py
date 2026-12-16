"""'Build' tab of the Auto Rig Tool (full build: guides, rig, shapes, blendshapes, skin, rbf), also usable alone:

    from scripts.ui.autorig import build
    build.show()
"""


def show():
    """Open the Build tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("build")


def close():
    """Close the standalone Build window."""

    from .. import standalone

    standalone.close("build")
