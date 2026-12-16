# ====================================================================================================================
# SKIN TOOLS UTILITIES (Maya 2027 layer based skinning, ngSkinTools based)
# ====================================================================================================================
#
#   Autodesk documents Skin Tools through the Skin menu only (Skin > Skin Tools, Initialize / Delete Skin Layers,
#   Reset to Default Weights), no script command: the items are found by label in Maya's Skin menu and their
#   command is run. The layers go through the Python API of ngSkinTools2, the base of Skin Tools.
#
#   VERSION     maya_version_ok()                       - Maya 2027 or later
#   MENU        find_menu_item(label), run_menu_item(label), run_menu_item_on(label, target)
#   WINDOW      open_skin_tools()                       - Skin > Skin Tools (else ngSkinTools2.open_ui)
#   LAYERS      skin_api(), get_layers(api, target)
#
# ====================================================================================================================

import importlib

import maya.cmds as cmds
import maya.mel as mel

from . import scene_utilities


SKIN_TOOLS_LABEL = "Skin Tools"
MIN_API_VERSION = 20270000

# Python modules tried for the layers API (ngSkinTools2 = base of the Maya 2027 Skin Tools).
API_MODULES = ("ngSkinTools2.api",)
API_PLUGINS = ("ngSkinTools2",)


# --------------------------------------------------
# VERSION
# --------------------------------------------------

def maya_version_ok():
    return scene_utilities.api_version() >= MIN_API_VERSION


# --------------------------------------------------
# MENU
# --------------------------------------------------

def _build_menu(menu):
    """Run the postMenuCommand of a lazily built Maya menu so its items exist."""

    try:
        command = cmds.menu(menu, query=True, postMenuCommand=True)
    except Exception:
        return

    try:
        if callable(command):
            command()
        elif command:
            mel.eval(command)
    except Exception:
        pass


def find_menu_item(label, menu_label="Skin"):
    """Item 'label' of the Maya menu 'menu_label' (built if needed), or None."""

    for menu in cmds.lsUI(menus=True) or []:

        try:
            if cmds.menu(menu, query=True, label=True) != menu_label:
                continue
        except Exception:
            continue

        for attempt in range(2):
            for item in cmds.menu(menu, query=True, itemArray=True) or []:
                try:
                    if cmds.menuItem(item, query=True, label=True) == label:
                        return item
                except Exception:
                    continue

            if attempt == 0:
                _build_menu(menu)

    return None


def run_menu_item(label):
    """Run the command of the Skin menu item 'label'. True if found and run."""

    item = find_menu_item(label)
    command = cmds.menuItem(item, query=True, command=True) if item else None

    if not command:
        return False

    if callable(command):
        command()
    elif (cmds.menuItem(item, query=True, sourceType=True) or "mel") == "python":
        exec(command, {"__name__": "__main__"})
    else:
        mel.eval(command)

    return True


def run_menu_item_on(label, target):
    """Run 'Skin > label' with 'target' selected, the Maya selection restored. True if found."""

    selection = scene_utilities.get_selection()
    scene_utilities.select([target])

    try:
        return run_menu_item(label)
    finally:
        if selection:
            scene_utilities.select(selection)


# --------------------------------------------------
# WINDOW
# --------------------------------------------------

def open_skin_tools():
    """Open the Skin Tools window: Skin menu item, else the ngSkinTools2 UI (plugin version)."""

    if run_menu_item(SKIN_TOOLS_LABEL):
        return True

    try:
        import ngSkinTools2
        ngSkinTools2.open_ui()
        return True
    except Exception:
        return False


# --------------------------------------------------
# LAYERS
# --------------------------------------------------

def skin_api():
    """The layers API module (plugin loaded if needed), or None."""

    for plugin in API_PLUGINS:
        try:
            if not cmds.pluginInfo(plugin, query=True, loaded=True):
                cmds.loadPlugin(plugin, quiet=True)
        except Exception:
            pass

    for name in API_MODULES:
        try:
            return importlib.import_module(name)
        except Exception:
            continue

    return None


def get_layers(api, target):
    """api.Layers of 'target' (mesh / skinCluster), None if not initialized."""

    try:
        layers = api.Layers(target)
        layers.list()
        return layers
    except Exception:
        return None
