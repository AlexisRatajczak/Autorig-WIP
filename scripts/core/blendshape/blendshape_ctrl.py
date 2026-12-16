# ====================================================================================================================
# BLENDSHAPE CTRL
# ====================================================================================================================
#
#   Ctrls and direct connections for blendShape targets (Blendshape tab, right click on a shape).
#
#   SIDES
#       mirror_side_name(name)                          - (name with L <-> R swapped, side) or (None, None):
#                                                         L_x / x_L / x_L_y / Left / Right
#   ZONE
#       get_target_delta(node, alias, mesh)             - {vertex: delta (object space)} of a target at 1.0
#       get_moving_zone(mesh, node, alias)              - (world position on the surface, radius) of the
#                                                         vertices moved by the target, or None
#   CTRL
#       create_target_control(mesh, node, alias, mirror) - ctrl '{shape}_ctrl' + offset group on the moving
#                                                         zone; 'mirror': also the side ctrl (mirror shape
#                                                         zone, else mirrored position), behavior mirror X
#   CONNECTION
#       get_selected_channels()                         - [(node, attr)] selected in the channel box
#       connect_selected_attribute(node, alias, mirror, sign) - selected attribute -> target weight, direct
#                                                         or signed ('positive' / 'negative': condition > 0 /
#                                                         < 0, reused if it exists); 'mirror': the side node,
#                                                         same attribute and sign -> mirror target
#       get_signed_driver(node, attr, sign)             - '{node}_{attr}_{pos|neg}_cnd' (created / rewired)
#       disconnect_targets([(node, alias)])             - weights disconnected, unused drivers deleted
#       read_target_connection(node, alias)             - {source, sign, driver settings} of a weight (export)
#       apply_target_connection(node, alias, data)      - rebuild it (import): condition + its settings
#
# ====================================================================================================================

import re

import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om

from .. import log
from ..utilities import blendshape_utilities
from ..utilities import ctrl_utilities
from . import blendshape_workflow

from importlib import reload

reload(blendshape_utilities)
reload(ctrl_utilities)


# Ctrl colors (override index): left blue, right red, center yellow.
SIDE_COLORS = {"L": 6, "R": 13, None: 17}

CONTROL_SHAPE = "circle"
CONTROL_SUFFIX = "ctrl"
OFFSET_SUFFIX = "offset"

# Vertices kept in the zone: delta above this ratio of the largest delta.
ZONE_THRESHOLD = 0.05

# Side tokens (pattern, replacement, side), tried in this order: prefix, suffix, inner, Left / Right.
_SIDE_RULES = (
    (r"^L_", "R_", "L"), (r"^R_", "L_", "R"),
    (r"_L$", "_R", "L"), (r"_R$", "_L", "R"),
    (r"_L_", "_R_", "L"), (r"_R_", "_L_", "R"),
    (r"Left", "Right", "L"), (r"Right", "Left", "R"),
)


# --------------------------------------------------
# SIDES
# --------------------------------------------------

def mirror_side_name(name):

    """
    (mirrored name, side "L" / "R") of 'name' with its side token swapped: prefix 'L_', suffix '_L',
    inner '_L_', or 'Left' (and the R versions). (None, None) without side.
    Ex: 'AU1_InnerBrowRaiser_L' -> ('AU1_InnerBrowRaiser_R', 'L').
    """

    if not name:
        return None, None

    for pattern, replacement, side in _SIDE_RULES:
        if re.search(pattern, name):
            return re.sub(pattern, replacement, name, count=1), side

    return None, None


# --------------------------------------------------
# ZONE
# --------------------------------------------------

def _mesh_fn(mesh):
    """MFnMesh of the (deformed, non intermediate) shape of 'mesh', or None."""

    shapes = [shape for shape in (cmds.listRelatives(mesh, shapes=True, type="mesh", fullPath=True) or [])
              if not cmds.getAttr(f"{shape}.intermediateObject")]

    if not shapes:
        return None

    return om.MFnMesh(om.MSelectionList().add(shapes[0]).getDagPath(0))


def _expand_components(components):
    """Vertex indices of a componentList (['vtx[0:5]', 'vtx[9]', ...])."""

    indices = []

    for component in components or []:

        match = re.search(r"\[(\d+)(?::(\d+))?\]", component)

        if match:
            start = int(match.group(1))
            end = int(match.group(2)) if match.group(2) else start
            indices.extend(range(start, end + 1))

    return indices


def get_target_delta(node, alias, mesh=None):

    """
    {vertex index: om.MVector delta, object space} of the target 'alias' at 1.0. Read from the
    stored deltas (inputPointsTarget / inputComponentsTarget), else, for a live target mesh,
    evaluated on 'mesh' (weight 0 -> 1, restored) if its weight plug is free. {} if unknown.
    """

    index = blendshape_utilities.get_weight_index(node, alias)

    if index is None:
        return {}

    item = f"{node}.inputTarget[0].inputTargetGroup[{index}].inputTargetItem[6000]"

    try:
        points = cmds.getAttr(f"{item}.inputPointsTarget") or []
        components = cmds.getAttr(f"{item}.inputComponentsTarget") or []
    except (RuntimeError, ValueError):
        points, components = [], []

    vertices = _expand_components(components)

    if points and len(points) == len(vertices):
        return {vertex: om.MVector(point[0], point[1], point[2]) for vertex, point in zip(vertices, points)}

    # Live target mesh: evaluate the weight.
    plug = f"{node}.{alias}"
    fn = _mesh_fn(mesh) if mesh else None

    if fn is None or cmds.listConnections(plug, source=True, destination=False) or not cmds.getAttr(plug, settable=True):
        return {}

    old = cmds.getAttr(plug)

    try:
        cmds.setAttr(plug, 0.0)
        rest = fn.getPoints(om.MSpace.kObject)
        cmds.setAttr(plug, 1.0)
        posed = fn.getPoints(om.MSpace.kObject)
    finally:
        cmds.setAttr(plug, old)

    return {i: om.MVector(posed[i] - rest[i]) for i in range(len(rest)) if (posed[i] - rest[i]).length() > 1e-6}


def get_moving_zone(mesh, node, alias):

    """
    (om.MPoint world, radius) of the zone moved by the target: vertices whose delta is above
    ZONE_THRESHOLD x the largest one, centroid weighted by the delta length, snapped on the mesh
    surface; radius = weighted RMS distance of those vertices to it. None if nothing moves.
    """

    fn = _mesh_fn(mesh)
    delta = get_target_delta(node, alias, mesh)

    if fn is None or not delta:
        return None

    largest = max(vector.length() for vector in delta.values())

    if largest < 1e-6:
        return None

    world = om.MMatrix(cmds.getAttr(f"{mesh}.worldMatrix[0]"))
    points = fn.getPoints(om.MSpace.kObject)

    zone = [(i, vector.length()) for i, vector in delta.items() if i < len(points) and vector.length() >= largest * ZONE_THRESHOLD]

    total = sum(weight for _, weight in zone)

    centroid = om.MVector()

    for i, weight in zone:
        centroid += om.MVector(points[i] * world) * (weight / total)

    radius = (sum(weight * (om.MVector(points[i] * world) - centroid).length() ** 2 for i, weight in zone) / total) ** 0.5

    surface, _ = fn.getClosestPoint(om.MPoint(centroid), om.MSpace.kWorld)

    return surface, radius


# --------------------------------------------------
# CTRL
# --------------------------------------------------

def _leaf_name(alias):
    """Shape name without its group prefix."""

    return alias.split(blendshape_workflow.GROUP_SEPARATOR)[-1]


def _build_control(name, position, size, side, mirrored=False):

    """
    Ctrl 'name' (CONTROL_SHAPE, side color) at world 'position', world oriented, under its offset
    group '{base}_offset' (the placement, channels at 0). 'mirrored': behavior mirror X on the
    offset (scale -1 on the local axis most aligned with world X: same values, mirrored motion).
    Returns the ctrl name.
    """

    control = ctrl_utilities.Control(name, shape=CONTROL_SHAPE, size=size, color=SIDE_COLORS.get(side, SIDE_COLORS[None]))
    control.create()

    cmds.xform(control.name, worldSpace=True, translation=list(position)[:3])

    control.create_offset(suffix=OFFSET_SUFFIX, use_group=True, mirror=("X",) if mirrored else None)

    return control.name


def create_target_control(mesh, node, alias, mirror=False):

    """
    Ctrl '{shape}_ctrl' + its offset group on the zone moved by the target (get_moving_zone), size
    from the zone radius. mirror: also the ctrl of the other side ('_L' <-> '_R' in the shape name),
    on the zone of the mirror shape if it exists, else at the X mirrored position, with a behavior
    mirror X on its offset. An existing ctrl of the same name is kept (warning). Returns the ctrls.
    """

    zone = get_moving_zone(mesh, node, alias)

    if zone is None:
        log.warning(f"'{alias}' : aucun vertex ne bouge (shape vide ?), ctrl non créé.")
        return []

    position, radius = zone
    size = max(radius * 0.35, 0.05)

    leaf = _leaf_name(alias)
    mirror_leaf, side = mirror_side_name(leaf)

    created = []

    name = f"{leaf}_{CONTROL_SUFFIX}"

    if cmds.objExists(name):
        log.warning(f"'{name}' existe déjà, conservé.")
    else:
        created.append(_build_control(name, position, size, side))

    if not mirror:
        return created

    if not mirror_leaf:
        log.warning(f"'{leaf}' : pas de côté (L / R) dans le nom, pas de ctrl mirror.")
        return created

    mirror_name = f"{mirror_leaf}_{CONTROL_SUFFIX}"

    if cmds.objExists(mirror_name):
        log.warning(f"'{mirror_name}' existe déjà, conservé.")
        return created

    # Zone of the mirror shape when it exists, else the mirrored position.
    mirror_alias = _mirror_alias(node, alias)
    mirror_zone = get_moving_zone(mesh, node, mirror_alias) if mirror_alias else None

    if mirror_zone is not None:
        mirror_position, _ = mirror_zone
    else:
        mirror_position = om.MPoint(-position.x, position.y, position.z)

    other_side = "R" if side == "L" else "L"

    created.append(_build_control(mirror_name, mirror_position, size, other_side, mirrored=True))

    return created


def _mirror_alias(node, alias):
    """Alias of the mirror shape of 'alias' (side swapped in its leaf name) on 'node', or None."""

    leaf = _leaf_name(alias)
    mirror_leaf, _ = mirror_side_name(leaf)

    if not mirror_leaf:
        return None

    mirror_alias = alias[: len(alias) - len(leaf)] + mirror_leaf

    if mirror_alias in blendshape_utilities.list_targets(node):
        return mirror_alias

    # Same leaf in another group.
    for candidate in blendshape_utilities.list_targets(node):
        if _leaf_name(candidate) == mirror_leaf:
            return candidate

    return None


# --------------------------------------------------
# CONNECTION
# --------------------------------------------------

def get_selected_channels():

    """
    [(node, attr)] of the attributes selected in the channel box (main / shape / history / output
    sections), on every selected object. [] without channel box (batch) or selection.
    """

    try:
        channel_box = mel.eval("$_tmp = $gChannelBoxName")
    except RuntimeError:
        return []

    selected = []

    for objects_flag, attrs_flag in (
        ("mainObjectList", "selectedMainAttributes"),
        ("shapeObjectList", "selectedShapeAttributes"),
        ("historyObjectList", "selectedHistoryAttributes"),
        ("outputObjectList", "selectedOutputAttributes"),
    ):
        objects = cmds.channelBox(channel_box, query=True, **{objects_flag: True}) or []
        attrs = cmds.channelBox(channel_box, query=True, **{attrs_flag: True}) or []

        for obj in objects:
            for attr in attrs:
                long_name = cmds.attributeQuery(attr, node=obj, longName=True) if cmds.attributeQuery(attr, node=obj, exists=True) else None
                if long_name:
                    selected.append((obj, long_name))

    return selected


def _connect(source, target):
    """source -> target (force), warning instead of raising. True if connected (or already was)."""

    if cmds.isConnected(source, target):
        log.info(f"Déjà connecté : {source} -> {target}")
        return True

    try:
        cmds.connectAttr(source, target, force=True)
    except RuntimeError as error:
        log.warning(f"Connexion impossible {source} -> {target} : {error}")
        return False

    log.info(f"Connecté : {source} -> {target}")
    return True


# Signed connection: (condition operation, factor applied to the attribute, node suffix).
SIGNS = {
    "positive": (2, 1.0, "pos"),       # Greater Than 0 -> attribute
    "negative": (4, -1.0, "neg"),      # Less Than 0    -> -attribute (weight stays positive)
}

# Marker attribute of the nodes created here (sign), used to reuse / clean them.
DRIVER_ATTR = "bsDriverSign"


def _driver_base(source_node, attr):
    """Name base of the driver nodes of 'source_node.attr' (short name, '.' / '|' removed)."""

    return f"{source_node.split('|')[-1]}_{attr}".replace(".", "_")


def get_signed_driver(source_node, attr, sign):

    """
    'condition' node '{node}_{attr}_{pos|neg}_cnd' giving the positive (attr > 0 -> attr) or
    negative (attr < 0 -> -attr, through '{..}_neg_mdl') part of 'source_node.attr', 0 otherwise.
    Created if missing; an existing one is rewired (source, operation, values), so it can be
    shared by several shapes. Returns its output plug ('{cnd}.outColorR').
    """

    operation, factor, suffix = SIGNS[sign]
    base = f"{_driver_base(source_node, attr)}_{suffix}"
    source = f"{source_node}.{attr}"

    condition = f"{base}_cnd"

    if not cmds.objExists(condition) or cmds.nodeType(condition) != "condition":
        condition = cmds.createNode("condition", name=condition)

    if not cmds.attributeQuery(DRIVER_ATTR, node=condition, exists=True):
        cmds.addAttr(condition, longName=DRIVER_ATTR, dataType="string")

    cmds.setAttr(f"{condition}.{DRIVER_ATTR}", sign, type="string")

    value = source

    if factor != 1.0:

        mult = f"{base}_mdl"

        # multDoubleLinear (named 'multDL' since Maya 2026): checked by its plugs, not its type name.
        if not (cmds.objExists(mult) and cmds.attributeQuery("input2", node=mult, exists=True)
                and cmds.attributeQuery("output", node=mult, exists=True)):
            mult = cmds.createNode("multDoubleLinear", name=mult)

        if not cmds.attributeQuery(DRIVER_ATTR, node=mult, exists=True):
            cmds.addAttr(mult, longName=DRIVER_ATTR, dataType="string")

        cmds.setAttr(f"{mult}.{DRIVER_ATTR}", sign, type="string")

        _force_connect(source, f"{mult}.input1")
        cmds.setAttr(f"{mult}.input2", factor)

        value = f"{mult}.output"

    _force_connect(source, f"{condition}.firstTerm")
    cmds.setAttr(f"{condition}.secondTerm", 0.0)
    cmds.setAttr(f"{condition}.operation", operation)

    _force_connect(value, f"{condition}.colorIfTrueR")

    for channel in ("R", "G", "B"):
        cmds.setAttr(f"{condition}.colorIfFalse{channel}", 0.0)

    return f"{condition}.outColorR"


def _force_connect(source, target):
    """source -> target unless already connected (no warning on an existing connection)."""

    if not cmds.isConnected(source, target):
        cmds.connectAttr(source, target, force=True)


def _connect_signed(source_node, attr, target, sign=None):
    """source_node.attr -> target, directly ('sign' None) or through its signed condition. Returns the plug used."""

    source = get_signed_driver(source_node, attr, sign) if sign else f"{source_node}.{attr}"

    return source if _connect(source, target) else None


def connect_selected_attribute(node, alias, mirror=False, channels=None, sign=None):

    """
    Connection of the first attribute selected in the channel box ('channels' [(node, attr)] to give
    them) -> weight of the target 'alias':

        sign None       : direct
        sign "positive" : condition > 0 (attr when positive, else 0)
        sign "negative" : condition < 0 (-attr when negative, else 0)

    The condition of that attribute / sign is reused (rewired) if it exists. mirror: also the node of
    the other side (L <-> R in its name), same attribute and sign -> the mirror shape. Returns the
    connected [(source plug, target)].
    """

    if sign is not None and sign not in SIGNS:
        raise ValueError(f"sign : None, 'positive' ou 'negative', pas '{sign}'.")

    channels = get_selected_channels() if channels is None else channels

    if not channels:
        log.warning("Sélectionne un attribut dans la channel box (sur le ctrl à connecter).")
        return []

    if len(channels) > 1:
        log.warning(f"Plusieurs attributs sélectionnés : seul '{channels[0][0]}.{channels[0][1]}' est connecté.")

    source_node, attr = channels[0]

    connected = []

    target = f"{node}.{alias}"

    plug = _connect_signed(source_node, attr, target, sign)

    if plug:
        connected.append((plug, target))

    if not mirror:
        return connected

    mirror_alias = _mirror_alias(node, alias)
    mirror_node, _ = mirror_side_name(source_node.split("|")[-1])

    if not mirror_alias:
        log.warning(f"'{alias}' : pas de shape mirror trouvée (côté L / R dans le nom).")
        return connected

    if not mirror_node or not cmds.objExists(mirror_node):
        log.warning(f"'{source_node}' : pas de node mirror trouvé ({mirror_node or 'pas de côté dans le nom'}).")
        return connected

    if not cmds.attributeQuery(attr, node=mirror_node, exists=True):
        log.warning(f"'{mirror_node}' n'a pas l'attribut '{attr}'.")
        return connected

    mirror_target = f"{node}.{mirror_alias}"

    plug = _connect_signed(mirror_node, attr, mirror_target, sign)

    if plug:
        connected.append((plug, mirror_target))

    return connected


def _first_source(plug):
    """Source plug of 'plug', unit conversions skipped, or None."""

    sources = cmds.listConnections(plug, source=True, destination=False, plugs=True, skipConversionNodes=True) or []

    return sources[0] if sources else None


def read_target_connection(node, alias):

    """
    Input of the weight of 'alias', for the export (None if not connected):

        {"source": "ctrl.attr", "sign": None}                            direct (or any other node plug)
        {"source": "ctrl.attr", "sign": "positive" | "negative",
         "driver": {"node", "operation", "secondTerm", "colorIfFalse", "factor"}}   through its condition

    The condition settings are saved so a threshold / factor changed by hand comes back on import.
    """

    source = _first_source(f"{node}.{alias}")

    if not source:
        return None

    source_node = source.split(".")[0]

    if cmds.nodeType(source_node) == "condition" and cmds.attributeQuery(DRIVER_ATTR, node=source_node, exists=True):

        sign = cmds.getAttr(f"{source_node}.{DRIVER_ATTR}")
        upstream = _first_source(f"{source_node}.firstTerm")

        if sign in SIGNS and upstream:

            factor = SIGNS[sign][1]
            value_source = _first_source(f"{source_node}.colorIfTrueR")

            if value_source and value_source.split(".")[0] != upstream.split(".")[0]:
                mult = value_source.split(".")[0]
                if cmds.attributeQuery("input2", node=mult, exists=True):
                    factor = cmds.getAttr(f"{mult}.input2")
            elif value_source:
                factor = 1.0

            return {
                "source": upstream,
                "sign": sign,
                "driver": {
                    "node": source_node,
                    "operation": cmds.getAttr(f"{source_node}.operation"),
                    "secondTerm": cmds.getAttr(f"{source_node}.secondTerm"),
                    "colorIfFalse": cmds.getAttr(f"{source_node}.colorIfFalseR"),
                    "factor": factor,
                },
            }

    return {"source": source, "sign": None}


def apply_target_connection(node, alias, connection):

    """
    Rebuild a connection of read_target_connection on the weight of 'alias': the source must exist;
    signed ones go through their condition (created / rewired, get_signed_driver), then the saved
    condition settings (operation, threshold, false value, factor) are put back. Returns the plug
    connected, or None (warning).
    """

    source = (connection or {}).get("source")
    sign = (connection or {}).get("sign")
    target = f"{node}.{alias}"

    if not source or "." not in source:
        return None

    if not cmds.objExists(source):
        log.warning(f"{target} : source '{source}' introuvable, connexion ignorée.")
        return None

    if sign is not None and sign not in SIGNS:
        log.warning(f"{target} : signe inconnu '{sign}', connexion ignorée.")
        return None

    source_node, attr = source.split(".", 1)

    plug = _connect_signed(source_node, attr, target, sign)

    driver = (connection or {}).get("driver") or {}

    if plug and sign and driver:

        condition = plug.split(".")[0]

        for attr_name, key in (("operation", "operation"), ("secondTerm", "secondTerm"), ("colorIfFalseR", "colorIfFalse")):
            if driver.get(key) is not None:
                cmds.setAttr(f"{condition}.{attr_name}", driver[key])

        value_source = _first_source(f"{condition}.colorIfTrueR")
        mult = value_source.split(".")[0] if value_source else None

        if driver.get("factor") is not None and mult and cmds.attributeQuery("input2", node=mult, exists=True) \
                and mult != source_node:
            cmds.setAttr(f"{mult}.input2", driver["factor"])

    return plug


def _delete_unused_driver(driver):
    """Delete a driver node of this module (DRIVER_ATTR) no longer driving anything, then its unused inputs."""

    if not driver or not cmds.objExists(driver) or not cmds.attributeQuery(DRIVER_ATTR, node=driver, exists=True):
        return []

    if cmds.listConnections(driver, source=False, destination=True, plugs=True):
        return []

    inputs = cmds.listConnections(driver, source=True, destination=False) or []

    cmds.delete(driver)

    deleted = [driver]

    for node in set(inputs):
        deleted += _delete_unused_driver(node)

    return deleted


def disconnect_targets(targets):

    """
    Disconnect the input of each target weight 'targets' [(blendShape node, alias)]. The condition /
    multDoubleLinear created by connect_selected_attribute that no longer drive anything are deleted.
    Returns the disconnected [(source plug, target)].
    """

    disconnected = []

    for node, alias in targets:

        target = f"{node}.{alias}"

        if not cmds.objExists(target):
            log.warning(f"'{target}' n'existe pas.")
            continue

        sources = cmds.listConnections(target, source=True, destination=False, plugs=True, skipConversionNodes=False) or []

        for source in sources:

            # Unit conversion in between: disconnect it and keep its source to clean.
            source_node = source.split(".")[0]

            cmds.disconnectAttr(source, target)
            disconnected.append((source, target))

            if cmds.nodeType(source_node) == "unitConversion" and not cmds.listConnections(source_node, source=False, destination=True):
                upstream = cmds.listConnections(source_node, source=True, destination=False) or []
                cmds.delete(source_node)
                for node_up in upstream:
                    _delete_unused_driver(node_up)
            else:
                _delete_unused_driver(source_node)

    if disconnected:
        log.info(f"Déconnecté : {len(disconnected)} poids ({', '.join(target for _, target in disconnected)})")
    else:
        log.warning("Aucune connexion sur les shapes sélectionnées.")

    return disconnected
