"""RBF editor for Maya (fpRbfSolver node): 'RBF' tab of the Auto Rig Tool, or alone in its window.

    from scripts.ui.autorig import rbf
    rbf.show()
"""


def show():
    """Open the RBF tab alone in its own dockable window."""

    from importlib import reload
    from .. import standalone

    reload(standalone)

    return standalone.show("rbf")


def close():
    """Close the standalone RBF window."""

    from .. import standalone

    standalone.close("rbf")


def reload_all():
    """Reload every module after editing the code, without restarting Maya."""
    import sys

    close()

    for name in [name for name in sys.modules if name.startswith(__name__ + ".")]:
        del sys.modules[name]

    return show()
