def show():
    """Affiche (ou recree) la fenetre principale de l'autorig."""

    from importlib import reload
    from . import main_window

    load_plugins()

    reload(main_window)

    return main_window.MainWindow.show_window()


def load_plugins():
    """Charge les plugins du projet (FACIAL_PIPELINE/plugins) s'ils ne sont pas deja charges."""

    from ...core.utilities import rbf_utilities

    try:
        rbf_utilities.load_plugin()
    except Exception as error:
        import maya.cmds as cmds
        cmds.warning(f"Plugin RBF non charge : {error}")
