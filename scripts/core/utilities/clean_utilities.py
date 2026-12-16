# ====================================================================================================================
# CLEAN UTILITIES
# ====================================================================================================================
#
#   Scene cleaning run at the end of the build (Clean phase of the Build tab). Every function returns the
#   number of deleted nodes.
#
#   delete_nodes(patterns)                  - nodes matching the names / wildcards (one per line accepted)
#   delete_guides(rig_datas, with_data)     - guides of the rig data (and their modules / rig data)
#   delete_unknown()                        - unknown nodes and unknown plugins
#   delete_unused()                         - unused shading nodes (Hypershade 'Delete Unused Nodes')
#   delete_empty_groups()                   - transforms without children nor shape (not referenced)
#
# ====================================================================================================================

import maya.cmds as cmds
import maya.mel as mel

from . import guide_utilities as guideU

from importlib import reload

reload(guideU)


def _deletable(nodes):
    """Existing, not referenced nodes, unlocked (each once, children of deleted parents skipped)."""

    result = []

    for node in cmds.ls(nodes, long=True) or []:

        if cmds.referenceQuery(node, isNodeReferenced=True):
            continue

        if any(node.startswith(parent + "|") for parent in result):
            continue

        if node not in result:
            result.append(node)

    for node in result:
        try:
            cmds.lockNode(node, lock=False)
        except RuntimeError:
            pass

    return result


def _delete(nodes):
    nodes = _deletable(nodes)

    if nodes:
        cmds.delete(nodes)

    return len(nodes)


def split_patterns(patterns):
    """'a_GRP, b*\\nc' or a list -> ['a_GRP', 'b*', 'c']."""

    if isinstance(patterns, str):
        patterns = patterns.replace(",", "\n").splitlines()

    return [pattern.strip() for pattern in patterns or [] if pattern and pattern.strip()]


# --------------------------------------------------
# DELETE
# --------------------------------------------------

def delete_nodes(patterns):
    """Delete the nodes matching 'patterns' (names / wildcards). Returns the deleted count."""

    nodes = []

    for pattern in split_patterns(patterns):
        nodes.extend(cmds.ls(pattern, long=True) or [])

    return _delete(nodes)


def delete_guides(rig_datas=None, with_data=False):

    """
    Delete the guides (root guide hierarchy + guides + pivots) of every module of 'rig_datas'
    (every rig data when None). with_data: also the modules and the rig data nodes.
    """

    rig_datas = [rig for rig in (rig_datas or guideU.list_rig_data()) if rig and cmds.objExists(rig)]
    count = 0

    for rig_data in rig_datas:
        modules = guideU.list_modules(rig_data)
        guides = []

        for module in modules:
            guides.extend(guideU.module_guides(module))

        count += _delete(guides)

        if with_data:
            count += _delete(modules + [rig_data])

    return count


def delete_unknown():
    """Delete the unknown nodes and remove the unknown plugins. Returns the deleted nodes + plugins count."""

    count = _delete(cmds.ls(type=("unknown", "unknownDag", "unknownTransform")) or [])

    for plugin in cmds.unknownPlugin(query=True, list=True) or []:
        try:
            cmds.unknownPlugin(plugin, remove=True)
            count += 1
        except RuntimeError:
            continue

    return count


def delete_unused():
    """Hypershade 'Delete Unused Nodes'. Returns the deleted nodes count."""

    before = len(cmds.ls() or [])
    mel.eval("MLdeleteUnused;")

    return max(0, before - len(cmds.ls() or []))


def delete_empty_groups():
    """Delete the transforms without children nor shape, repeated until none is left. Returns the count."""

    count = 0

    while True:
        empty = [
            node for node in cmds.ls(exactType="transform", long=True) or []
            if not cmds.listRelatives(node, children=True)
            and not cmds.listConnections(node, source=True, destination=False)
            and not cmds.referenceQuery(node, isNodeReferenced=True)
        ]

        deleted = _delete(empty)

        if not deleted:
            return count

        count += deleted
