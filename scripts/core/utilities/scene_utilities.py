# ====================================================================================================================
# SCENE UTILITIES
# ====================================================================================================================
#
#   Generic Maya scene helpers used by the UI panels (no UI code here).
#
#   NODES
#       exists(node)                                    - node / plug exists (None / "" -> False)
#       short_name(node)                                - last part of a DAG path
#       node_type(node)                                 - nodeType, None if missing
#   SELECTION
#       get_selection(long)                             - selected nodes
#       select(nodes, add, check)                       - select (missing nodes skipped, empty -> clear)
#       clear_selection()
#       selected_transforms(shape_types, long)          - selected transforms (a shape / component gives its transform),
#                                                         holding one of 'shape_types' if given
#       selected_channel_plugs()                        - 'node.attr' of the channels selected in the channel box
#       transforms_with_shapes(shape_type)              - transforms of every non intermediate 'shape_type' of the scene
#   UNDO
#       undo_chunk(label)                               - context manager: one undo chunk
#       run_undo(label, action, *args, keep_selection)  - action in one undo chunk, error logged, result returned
#   MAYA
#       new_scene(), scene_name()
#       api_version(), maya_version()
#
# ====================================================================================================================

from contextlib import contextmanager

import maya.cmds as cmds

from .. import log


# --------------------------------------------------
# NODES
# --------------------------------------------------

def exists(node):
    """True if 'node' (node or plug) exists."""

    return bool(node) and cmds.objExists(node)


def short_name(node):
    return (node or "").split("|")[-1]


def node_type(node):
    return cmds.nodeType(node) if exists(node) else None


# --------------------------------------------------
# SELECTION
# --------------------------------------------------

def get_selection(long=True):
    return cmds.ls(selection=True, long=long) or []


def select(nodes, add=False, check=True):
    """
    Select 'nodes' (missing ones skipped with 'check'); nothing left = clear the selection.
    check=False for big component lists known to exist (ex: thousands of vertices).
    """

    nodes = [node for node in (nodes or []) if exists(node)] if check else list(nodes or [])

    if nodes:
        cmds.select(nodes, add=add, replace=not add)
    elif not add:
        cmds.select(clear=True)

    return nodes


def clear_selection():
    cmds.select(clear=True)


def selected_transforms(shape_types=None, long=True):
    """
    Selected transforms in selection order, each once (a selected shape or component
    gives its transform). With 'shape_types' (type or tuple of types), only the
    transforms holding a non intermediate shape of one of these types.
    """

    if isinstance(shape_types, str):
        shape_types = (shape_types,)

    result = []

    for node in cmds.ls(selection=True, long=True, objectsOnly=True) or []:

        if cmds.objectType(node, isAType="shape"):
            node = (cmds.listRelatives(node, parent=True, fullPath=True) or [None])[0]

        if not node or not cmds.objectType(node, isAType="transform"):
            continue

        if shape_types:
            shapes = cmds.listRelatives(node, shapes=True, noIntermediate=True, fullPath=True) or []

            if not any(cmds.nodeType(shape) in shape_types for shape in shapes):
                continue

        if node not in result:
            result.append(node)

    if not long:
        result = [(cmds.ls(node) or [node])[0] for node in result]

    return result


def selected_channel_plugs():
    """
    'node.attr' plugs (long attribute names) of the channels selected in the channel box,
    on every selected object. [] when no object or no channel is selected.
    """

    import maya.mel as mel

    channel_box = mel.eval("global string $gChannelBoxName; $temp = $gChannelBoxName;")

    attrs = cmds.channelBox(channel_box, query=True, selectedMainAttributes=True) or []
    nodes = cmds.ls(selection=True) or []

    plugs = []

    for node in nodes:
        for attr in attrs:

            if not cmds.attributeQuery(attr, node=node, exists=True):
                continue

            long_name = cmds.attributeQuery(attr, node=node, longName=True)
            plugs.append(f"{node}.{long_name}")

    return plugs


def transforms_with_shapes(shape_type):
    """Transforms (full paths) of every non intermediate 'shape_type' shape of the scene."""

    shapes = cmds.ls(type=shape_type, noIntermediate=True, long=True) or []

    if not shapes:
        return []

    return sorted(set(cmds.listRelatives(shapes, parent=True, fullPath=True) or []))


# --------------------------------------------------
# UNDO
# --------------------------------------------------

@contextmanager
def undo_chunk(label):
    """with undo_chunk("My Action"): ...  -> one undo for the whole block."""

    cmds.undoInfo(openChunk=True, chunkName=label)

    try:
        yield
    finally:
        cmds.undoInfo(closeChunk=True)


def run_undo(label, action, *args, keep_selection=False, **kwargs):
    """
    action(*args, **kwargs) in one undo chunk named 'label'. An error is logged (None returned).
    'keep_selection': the Maya selection is restored afterwards.
    """

    selection = get_selection() if keep_selection else None

    with undo_chunk(label):
        try:
            return action(*args, **kwargs)
        except Exception as error:
            log.error(f"{label} : {error}")
            return None
        finally:
            if keep_selection:
                select(selection)


# --------------------------------------------------
# MAYA
# --------------------------------------------------

def new_scene():
    """Open a new empty scene (unsaved changes lost)."""

    cmds.file(new=True, force=True)


def scene_name():
    return cmds.file(query=True, sceneName=True) or ""


def api_version():
    try:
        return int(cmds.about(apiVersion=True))
    except Exception:
        return 0


def maya_version():
    return cmds.about(version=True)
