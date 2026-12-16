import importlib

import maya.cmds as cmds
import maya.OpenMayaUI as omui

from PySide6 import QtWidgets, QtCore
from shiboken6 import wrapInstance

from . import theme

from importlib import reload

reload(theme)


# ==========================================================
# STANDALONE TABS
# ==========================================================
#
#   One tab of the Auto Rig Tool alone in its own dockable window (workspaceControl):
#
#       from scripts.ui.autorig import skin
#       skin.show()
#
#   Each tab package (__init__.py) calls show(key) / close(key) of this module.
#
# ==========================================================

# key: (module of the tab, class, window title)
TABS = {
    "build": ("build.build_tab", "BuildTab", "Auto Rig - Build"),
    "rig": ("rig.rig_tab", "RigTab", "Auto Rig - Rig"),
    "shapes": ("shapes.shapes_tab", "ShapesTab", "Auto Rig - Shapes"),
    "blendshape": ("blendshape.blendshape_tab", "BlendshapeTab", "Auto Rig - Blendshape"),
    "skin": ("skin.skin_tab", "SkinTab", "Auto Rig - Skin"),
    "rbf": ("rbf.rbf_tab", "RbfTab", "Auto Rig - RBF"),
}

_instances = {}


def control_name(key):
    return f"AutoRig{key.capitalize()}WorkspaceControl"


class TabWindow(QtWidgets.QWidget):

    """A tab widget wrapped with the Auto Rig theme (#AutoRigTool stylesheet)."""

    def __init__(self, key, parent=None):
        super().__init__(parent)

        module_name, class_name, title = TABS[key]

        module = importlib.import_module(f"{__package__}.{module_name}")
        reload(module)

        self.key = key
        self.tab = getattr(module, class_name)()

        self.setObjectName("AutoRigTool")
        self.setWindowTitle(title)
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        self.setStyleSheet(theme.STYLESHEET)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tab)

    def save_settings(self):
        save = getattr(self.tab, "save_settings", None)

        if callable(save):
            try:
                save()
            except Exception:
                pass

    def closeEvent(self, event):
        self.save_settings()
        super().closeEvent(event)


def _clear(key):
    """Delete the previous Qt instance of 'key', if any."""

    instance = _instances.pop(key, None)

    if instance is None:
        return

    try:
        instance.save_settings()
        instance.setParent(None)
        instance.deleteLater()
    except Exception:
        pass


def _build_into(key, parent_ptr):
    _clear(key)

    instance = TabWindow(key)
    _instances[key] = instance

    parent = wrapInstance(int(parent_ptr), QtWidgets.QWidget)
    layout = parent.layout()

    if layout is None:
        layout = QtWidgets.QVBoxLayout(parent)
        layout.setContentsMargins(0, 0, 0, 0)

    layout.addWidget(instance)

    return instance


def restore(key):
    """Rebuild the tab in the current workspaceControl (Maya uiScript: creation + restore)."""

    return _build_into(key, omui.MQtUtil.getCurrentParent())


def show(key, width=1200, height=750):
    """Open (or re-open) the tab 'key' alone in its dockable window. Returns the TabWindow."""

    if key not in TABS:
        raise KeyError(f"Unknown tab '{key}' : {', '.join(TABS)}")

    control = control_name(key)

    if cmds.workspaceControl(control, query=True, exists=True):
        cmds.deleteUI(control)

    _clear(key)

    cmds.workspaceControl(
        control,
        label=TABS[key][2],
        retain=False,
        floating=True,
        initialWidth=width,
        initialHeight=height,
        uiScript=f"from {__package__} import standalone; standalone.restore('{key}')",
    )

    # The uiScript timing depends on the Maya version: build it ourselves if not done yet.
    if key not in _instances:
        control_ptr = omui.MQtUtil.findControl(control)

        if control_ptr:
            _build_into(key, control_ptr)

    cmds.workspaceControl(control, edit=True, restore=True)

    return _instances.get(key)


def close(key):
    """Close the window of the tab 'key'."""

    control = control_name(key)

    _clear(key)

    if cmds.workspaceControl(control, query=True, exists=True):
        cmds.deleteUI(control)
