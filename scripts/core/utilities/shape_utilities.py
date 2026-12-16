# ====================================================================================================================
# SHAPE UTILITIES
# ====================================================================================================================
#
#   Scene helpers on ctrl shapes (nurbsCurve under a transform), used by the Shapes tab. The curve data itself
#   (get / set shapes data, transform_shape) lives in ctrl_utilities.Control.
#
#   SELECTION
#       selected_ctrls(warn)                            - selected transforms holding curves
#       run_on_selection(label, action)                 - action(ctrl) on each selected ctrl, one undo chunk
#       scene_ctrls(prefix, suffix)                     - scene transforms with curves matching a prefix / suffix
#   NAMES
#       short_name(node), side_prefix(ctrl), mirror_name(ctrl)
#   SHAPES
#       curve_shapes(ctrl)                              - nurbsCurve shapes of a ctrl
#       control(ctrl)                                   - ctrl_utilities.Control of a ctrl
#       rename_shapes(ctrl)                             - '{ctrl}Shape', '{ctrl}Shape1', ...
#       clean_shapes_data(data, color, line_width, keep_style) - shapes data ready to paste
#       shapes_center(ctrl)                             - object space center of the CVs
#       mirror_world_cvs(source, target)                - target CVs = source CVs mirrored on world X
#   STYLE
#       get_style(ctrl), set_style(ctrl, color, line_width, apply_color)
#       set_outliner_color(ctrl, color), refresh_outliners()
#
# ====================================================================================================================

import copy

import maya.cmds as cmds

from .. import log
from . import ctrl_utilities
from . import scene_utilities

from importlib import reload

reload(ctrl_utilities)
reload(scene_utilities)


SIDE_PREFIXES = {"L_": "R_", "R_": "L_"}


# --------------------------------------------------
# SELECTION
# --------------------------------------------------

def selected_ctrls(warn=True):
    """
    Selected transforms holding curves (a selected shape or CV gives its transform),
    each once, in selection order. Full paths.
    """

    result = scene_utilities.selected_transforms(shape_types="nurbsCurve")

    if not result and warn:
        log.warning("Sélectionne un ou plusieurs ctrls (transforms avec des curves).")

    return result


def run_on_selection(label, action):
    """action(ctrl) on every selected ctrl in one undo chunk, selection kept. Returns the ctrls."""

    ctrls = selected_ctrls()

    if not ctrls:
        return []

    def run_all():
        for ctrl in ctrls:
            action(ctrl)

    scene_utilities.run_undo(label, run_all, keep_selection=True)

    return ctrls


def scene_ctrls(prefix="", suffix=""):
    """Transforms (full paths) holding curves whose short name starts with 'prefix' and ends with 'suffix'."""

    result = []

    for node in scene_utilities.transforms_with_shapes("nurbsCurve"):
        name = node.split("|")[-1]

        if prefix and not name.startswith(prefix):
            continue
        if suffix and not name.endswith(suffix):
            continue

        result.append(node)

    return sorted(result, key=lambda node: node.split("|")[-1].lower())


# --------------------------------------------------
# NAMES
# --------------------------------------------------

def short_name(node):
    """Shortest unique name of 'node' (what ctrl_utilities uses to name its temp curves)."""

    return (cmds.ls(node) or [node])[0]


def side_prefix(ctrl):
    """'L_' / 'R_' prefix of the short name of 'ctrl', None without side."""

    name = short_name(ctrl).split("|")[-1]

    for prefix in SIDE_PREFIXES:
        if name.startswith(prefix):
            return prefix

    return None


def mirror_name(ctrl):
    """L_ <-> R_ name of 'ctrl' (short name), None without side prefix."""

    name = short_name(ctrl).split("|")[-1]

    for prefix, other in SIDE_PREFIXES.items():
        if name.startswith(prefix):
            return other + name[len(prefix):]

    return None


# --------------------------------------------------
# SHAPES
# --------------------------------------------------

def curve_shapes(ctrl):
    """nurbsCurve shapes of 'ctrl' (full paths, in order)."""

    return cmds.listRelatives(ctrl, shapes=True, type="nurbsCurve", fullPath=True) or []


def control(ctrl):
    """ctrl_utilities.Control of 'ctrl' (short unique name)."""

    return ctrl_utilities.Control(short_name(ctrl))


def rename_shapes(ctrl):
    """Rename the curves of 'ctrl' '{ctrl}Shape', '{ctrl}Shape1', ..."""

    base = short_name(ctrl).split("|")[-1]

    for index, shape in enumerate(curve_shapes(ctrl)):
        cmds.rename(shape, f"{base}Shape" + (str(index) if index else ""))


def clean_shapes_data(data, color=None, line_width=None, keep_style=True):
    """
    Copy of get_shapes_data() 'data' ready to be pasted on another ctrl: shape names
    dropped (rebuilt from the target), color / line width replaced unless 'keep_style'.
    """

    data = copy.deepcopy(data)

    for shape_data in data.get("shapes") or []:

        shape_data["name"] = None

        if not keep_style:
            shape_data["color"] = color
            shape_data["line_width"] = line_width

    return data


def shapes_center(ctrl):
    """Object space center (bounding box) of the CVs of 'ctrl', (0, 0, 0) without CV."""

    points = []

    for shape in curve_shapes(ctrl):
        for cv in cmds.ls(f"{shape}.cv[*]", flatten=True) or []:
            points.append(cmds.xform(cv, query=True, objectSpace=True, translation=True))

    if not points:
        return (0.0, 0.0, 0.0)

    return tuple(
        (min(point[i] for point in points) + max(point[i] for point in points)) * 0.5
        for i in range(3)
    )


def mirror_world_cvs(source, target):
    """Place each CV of 'target' at the world position of the matching 'source' CV, X negated."""

    for source_shape, target_shape in zip(curve_shapes(source), curve_shapes(target)):

        source_cvs = cmds.ls(f"{source_shape}.cv[*]", flatten=True) or []
        target_cvs = cmds.ls(f"{target_shape}.cv[*]", flatten=True) or []

        for source_cv, target_cv in zip(source_cvs, target_cvs):
            x, y, z = cmds.xform(source_cv, query=True, worldSpace=True, translation=True)
            cmds.xform(target_cv, worldSpace=True, translation=(-x, y, z))


# --------------------------------------------------
# STYLE
# --------------------------------------------------

def get_style(ctrl):
    """(color, line_width) of the first curve of 'ctrl', (None, None) without curve."""

    shapes = curve_shapes(ctrl)

    if not shapes:
        return None, None

    ctrl_obj = control(ctrl)

    return ctrl_obj.get_shape_color(shapes[0]), ctrl_obj.get_shape_line_width(shapes[0])


def set_style(ctrl, color=None, line_width=None, apply_color=True):
    """Color (index / RGB / None = override off) and / or line width on every curve of 'ctrl'."""

    for shape in curve_shapes(ctrl):

        if apply_color:
            ctrl_utilities.Control._apply_shape_color(shape, color)

        if line_width is not None and cmds.objExists(f"{shape}.lineWidth"):
            cmds.setAttr(f"{shape}.lineWidth", line_width)


def set_outliner_color(ctrl, color):
    """
    Outliner color of the ctrl transform: RGB (0-1), or None to turn it off.
    An index color is not supported by the outliner (ignored).
    """

    if not cmds.objExists(f"{ctrl}.useOutlinerColor"):
        return

    if color is None:
        cmds.setAttr(f"{ctrl}.useOutlinerColor", False)
        return

    if not isinstance(color, (list, tuple)):
        return

    cmds.setAttr(f"{ctrl}.useOutlinerColor", True)
    cmds.setAttr(f"{ctrl}.outlinerColor", *color)


def refresh_outliners():
    """Redraw the outliners (the outliner color is not always refreshed by itself)."""

    try:
        from maya import mel
        mel.eval("AEdagNodeCommonRefreshOutliners();")
    except Exception:
        pass
