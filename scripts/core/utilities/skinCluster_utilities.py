# ====================================================================================================================
# SKINCLUSTER UTILITIES
# ====================================================================================================================
#
#   HELPERS
#       _names(joints)                                          - joint names (names or Joint)
#       get_shape(node)                                         - non intermediate shape of a transform
#       get_cvs(geometry)                                       - CVs (NURBS curve or surface), flattened
#   BIND
#       bind_skin(joints, geometry, name, max_influences, **flags) - skinCluster with Maya Bind Skin options
#       skin_to_closest_joints(joints, geometry, name)             - each CV 100% on its closest joint
#       skin_cvs_to_joints(curve, joints, name)                    - curve CV i 100% on joint i
#       skin_by_segments(joints, surface, name, tolerance)         - NURBS surface: each CV on the joint of its segment
#   SEGMENT HELPERS
#       get_joint_surface_params(shape, joints)                 - joint parameters on the surface, along the ribbon
#       get_cv_greville_params(shape, direction)                - Greville abscissa of each surface CV
#       get_param_joint_index(param, joint_params, tolerance)   - joint owning a parameter (segments)
#       get_segment_joint_index(point, positions, tolerance)    - joint owning a point (segments in positions)
#   SKIN TOOLS
#       skin_cluster_name(geometry, pattern)                    - skinCluster name from the pattern ('{name}_skinCluster')
#       get_skin_cluster(geometry)                              - skinCluster deforming 'geometry', or None
#       get_influences(skin_cluster)                            - influences (joints) of a skinCluster
#       delete_skin(geometry)                                   - unbind / delete the skinCluster of 'geometry'
#       rename_skin_cluster(geometry, pattern)                  - rename the skinCluster with the pattern
#       remove_unused_influences(skin_cluster)                  - influences without weight removed
#       transfer_skin(source, target, pattern, surface_association, influence_association, remove_unused)
#                                                               - target skinned on the source joints, weights copied
#   SKIN SCAN
#       SKINNING_METHODS                                        - skinningMethod index -> label
#       get_vertex_weights(geometry, skin_cluster)              - (influence names, [[weight per influence] per vertex])
#       scan_skin(geometry, tolerance)                          - skinCluster infos + per joint vertex count, real max influences
#       vertices_of_influence(geometry, joint, tolerance)       - vertices weighted on a joint
#       vertices_by_influence_count(geometry, count, comparison) - vertices with >, >=, =, <=, < 'count' influences
#       vertices_with_min_influences(geometry, count, tolerance) - vertices with >= 'count' influences
#
# ====================================================================================================================

import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma


# ==========================================================
# HELPERS
# ==========================================================

def _names(joints):
    """Joint names (names or Joint)."""

    return [getattr(joint, "name", joint) for joint in joints]


def get_shape(node):
    """Non intermediate shape of 'node' (transform or shape)."""

    return (cmds.listRelatives(node, shapes=True, noIntermediate=True, fullPath=True) or [node])[0]


def get_cvs(geometry):
    """CVs of 'geometry' (NURBS curve or surface), flattened."""

    shape = get_shape(geometry)

    pattern = f"{shape}.cv[*][*]" if cmds.nodeType(shape) == "nurbsSurface" else f"{shape}.cv[*]"

    return cmds.ls(pattern, flatten=True) or []


# ==========================================================
# BIND
# ==========================================================

def bind_skin(joints, geometry, name=None, max_influences=2, **flags):

    """
    skinCluster of 'geometry' on 'joints' with the Maya Bind Skin options:
    Selected joints, Closest distance, Classic linear, Normalize Interactive,
    Neighbors, 'max_influences', Maintain max influences, Remove unused.
    'flags' : cmds.skinCluster options overriding these defaults.
    Returns the skinCluster.
    """

    options = {
        "toSelectedBones": True,
        "bindMethod": 0,
        "skinMethod": 0,
        "normalizeWeights": 1,
        "weightDistribution": 1,
        "maximumInfluences": max_influences,
        "obeyMaxInfluences": True,
        "removeUnusedInfluence": True,
        "includeHiddenSelections": False,
    }
    options.update(flags)

    if name:
        options["name"] = name

    return cmds.skinCluster(_names(joints), geometry, **options)[0]


def skin_to_closest_joints(joints, geometry, name=None):

    """
    Skin 'geometry' to 'joints', then put each CV 100% on its closest joint
    (world distance). Maya's closest distance measures bones, not joints,
    so a CV can land on the parent of a closer joint.
    """

    joints = _names(joints)

    skin = bind_skin(joints, geometry, name=name, max_influences=2, weightDistribution=0, removeUnusedInfluence=False)

    joint_positions = [
        (joint, om.MVector(cmds.xform(joint, query=True, worldSpace=True, translation=True)))
        for joint in joints
    ]

    for cv in get_cvs(geometry):

        position = om.MVector(cmds.pointPosition(cv, world=True))

        closest = min(joint_positions, key=lambda item: (item[1] - position).length())[0]

        cmds.skinPercent(skin, cv, transformValue=[(closest, 1.0)])

    return skin


def skin_cvs_to_joints(curve, joints, name=None):

    """
    Skin 'curve' to 'joints': CV i 100% on joint i (one joint per CV, ex:
    curve_utilities.create_curve on their positions). Returns the skinCluster.
    """

    joints = _names(joints)

    skin = bind_skin(joints, curve, name=name or f"{curve}_skin", max_influences=1, removeUnusedInfluence=False)

    for index, joint in enumerate(joints):
        cmds.skinPercent(skin, f"{curve}.cv[{index}]", transformValue=[(joint, 1.0)])

    return skin


def skin_by_segments(joints, surface, name=None, tolerance=1e-4):

    """
    Skin a NURBS 'surface' to 'joints' (chain order) by segments, one
    influence per CV, compared in surface parameter space along the ribbon
    (CVs of a degree > 1 NURBS are not on the surface):

    - joint parameter : closest surface point (get_joint_surface_params);
    - CV parameter    : its Greville abscissa (get_cv_greville_params);
    - a CV on a joint parameter goes to that joint, between joint i and i + 1 to joint i.

    Returns the skinCluster.
    """

    joints = _names(joints)

    shape = get_shape(surface)

    # Rest parameters, before the skin.
    direction, joint_params = get_joint_surface_params(shape, joints)
    cv_params = get_cv_greville_params(shape, direction)

    skin = bind_skin(joints, surface, name=name, max_influences=2, weightDistribution=0, removeUnusedInfluence=False)

    for cv, param in cv_params:
        index = get_param_joint_index(param, joint_params, tolerance)
        cmds.skinPercent(skin, cv, transformValue=[(joints[index], 1.0)])

    return skin


# ==========================================================
# SEGMENT HELPERS
# ==========================================================

def get_joint_surface_params(shape, joints):

    """
    (direction, [param, ...]) of the joints on the surface: closest point of
    each joint, in the direction ("U" / "V") where their parameters vary most.
    """

    selection = om.MSelectionList()
    selection.add(shape)

    fn_surface = om.MFnNurbsSurface(selection.getDagPath(0))

    uvs = []

    for joint in joints:
        position = om.MPoint(cmds.xform(joint, query=True, worldSpace=True, translation=True))
        _, u, v = fn_surface.closestPoint(position, space=om.MSpace.kWorld)
        uvs.append((u, v))

    u_range = max(u for u, _ in uvs) - min(u for u, _ in uvs)
    v_range = max(v for _, v in uvs) - min(v for _, v in uvs)

    if u_range >= v_range:
        return "U", [u for u, _ in uvs]

    return "V", [v for _, v in uvs]


def get_cv_greville_params(shape, direction):

    """
    [(cv, param), ...] for every surface CV: its Greville abscissa in
    'direction' (mean of 'degree' consecutive knots of the Maya knot vector).
    """

    axis = "U" if str(direction).upper() == "U" else "V"

    degree = cmds.getAttr(f"{shape}.degree{axis}")

    info = cmds.createNode("surfaceInfo", name="skin_surfaceInfo_temp")

    try:
        cmds.connectAttr(f"{shape}.worldSpace[0]", f"{info}.inputSurface", force=True)
        knots = list(cmds.getAttr(f"{info}.knots{axis}")[0] or [])
    finally:
        cmds.delete(info)

    result = []

    for cv in cmds.ls(f"{shape}.cv[*][*]", flatten=True) or []:

        indices = cv.split(".cv")[-1].strip("[]").split("][")
        index = int(indices[0] if axis == "U" else indices[1])

        window = knots[index:index + degree]
        param = sum(window) / len(window) if window else (knots[-1] if knots else 0.0)

        result.append((cv, param))

    return result


def get_param_joint_index(param, joint_params, tolerance=1e-4):

    """
    Index of the joint owning 'param' ('joint_params' in chain order): on a
    joint -> that joint (last of coincident ones); between i and i + 1 -> i;
    before the first -> 0; past the last -> the last.
    """

    if len(joint_params) < 2:
        return 0

    span = abs(joint_params[-1] - joint_params[0]) or 1.0
    snap = max(tolerance * span, 1e-6)

    coincident = [index for index, value in enumerate(joint_params) if abs(param - value) <= snap]

    if coincident:
        return coincident[-1]

    sign = 1.0 if joint_params[-1] >= joint_params[0] else -1.0

    t = sign * param
    ts = [sign * value for value in joint_params]

    if t < ts[0]:
        return 0

    for index in range(len(ts) - 1):
        if ts[index] <= t < ts[index + 1]:
            return index

    return len(ts) - 1


def get_segment_joint_index(point, positions, tolerance=1e-4):

    """
    Index of the joint owning 'point' (MVector) along the 'positions' chain:
    closest segment, joint i (i + 1 at the segment end). A point on a joint
    goes to that joint (last of coincident ones).
    """

    if len(positions) < 2:
        return 0

    best_index = 0
    best_distance = None
    best_projection = positions[0]

    for i in range(len(positions) - 1):

        start, end = positions[i], positions[i + 1]
        segment = end - start
        length_sq = segment * segment

        u = 0.0 if length_sq < 1e-12 else max(0.0, min(1.0, ((point - start) * segment) / length_sq))

        projection = start + segment * u
        distance = (point - projection).length()

        if best_distance is None or distance < best_distance - 1e-9:
            best_distance = distance
            best_projection = projection
            best_index = i + 1 if u >= 1.0 - tolerance else i

    chain_length = sum((positions[i + 1] - positions[i]).length() for i in range(len(positions) - 1))
    snap = max(tolerance * chain_length, 1e-6)

    coincident = [index for index, position in enumerate(positions) if (best_projection - position).length() <= snap]

    if coincident:
        return coincident[-1]

    return best_index


# ==========================================================
# SKIN TOOLS
# ==========================================================

DEFAULT_SKIN_NAME = "{name}_skinCluster"
SKINNABLE_TYPES = ("mesh", "nurbsSurface", "nurbsCurve", "lattice")


def _short(node):
    return node.split("|")[-1]


def skin_cluster_name(geometry, pattern=DEFAULT_SKIN_NAME):
    """skinCluster name of 'geometry' from 'pattern' ('{name}' = short name of the geometry)."""

    return (pattern or DEFAULT_SKIN_NAME).format(name=_short(geometry))


def get_skin_cluster(geometry):
    """skinCluster deforming 'geometry' (transform or shape), or None."""

    if not geometry or not cmds.objExists(geometry):
        return None

    shape = get_shape(geometry)

    try:
        return mel.eval(f'findRelatedSkinCluster "{shape}"') or None
    except Exception:
        return None


def get_influences(skin_cluster):
    """Influences (joints) of 'skin_cluster', in their order."""

    return cmds.skinCluster(skin_cluster, query=True, influence=True) or []


def delete_skin(geometry):
    """Unbind the skinCluster of 'geometry' (geometry back to its bind shape). True if there was one."""

    skin = get_skin_cluster(geometry)

    if not skin:
        return False

    try:
        cmds.skinCluster(skin, edit=True, unbind=True)
    except Exception:
        if cmds.objExists(skin):
            cmds.delete(skin)

    return True


def rename_skin_cluster(geometry, pattern=DEFAULT_SKIN_NAME):
    """Rename the skinCluster of 'geometry' with 'pattern'. Returns the new name, or None."""

    skin = get_skin_cluster(geometry)

    if not skin:
        return None

    name = skin_cluster_name(geometry, pattern)

    if skin == name:
        return skin

    return cmds.rename(skin, name)


def remove_unused_influences(skin_cluster):
    """Remove the influences without any weight from 'skin_cluster'. Returns the removed ones."""

    influences = get_influences(skin_cluster)
    weighted = set(cmds.skinCluster(skin_cluster, query=True, weightedInfluence=True) or [])

    unused = [influence for influence in influences if influence not in weighted]

    # A skinCluster needs at least one influence.
    if len(unused) == len(influences):
        unused = unused[1:]

    if unused:
        cmds.skinCluster(skin_cluster, edit=True, removeInfluence=unused)

    return unused


def transfer_skin(source, target, pattern=DEFAULT_SKIN_NAME, surface_association="closestPoint",
                  influence_association=("name", "closestJoint"), remove_unused=True, max_influences=None):

    """
    Skin 'target' like 'source':
        1. joints of the source skinCluster copied (the target is bound on them);
        2. an existing skinCluster on the target is deleted first (unbind);
        3. new skinCluster named with 'pattern' ('{name}_skinCluster');
        4. weights copied (copySkinWeights, 'surface_association' / 'influence_association');
        5. unused influences removed ('remove_unused').
    'max_influences' None = the one of the source skinCluster. Returns the new skinCluster, or None.
    """

    source_skin = get_skin_cluster(source)

    if not source_skin:
        cmds.warning(f"Transfer skin : '{_short(source)}' n'a pas de skinCluster.")
        return None

    joints = get_influences(source_skin)

    if not joints:
        cmds.warning(f"Transfer skin : '{source_skin}' n'a pas d'influence.")
        return None

    delete_skin(target)

    name = skin_cluster_name(target, pattern)

    if cmds.objExists(name):
        name = None  # taken by another node: Maya default name, renamed below if it frees up

    options = {
        "toSelectedBones": True,
        "bindMethod": 0,
        "skinMethod": cmds.getAttr(f"{source_skin}.skinningMethod"),
        "normalizeWeights": 1,
        "maximumInfluences": max_influences or cmds.getAttr(f"{source_skin}.maxInfluences"),
        "obeyMaxInfluences": False,
        "removeUnusedInfluence": False,
    }

    if name:
        options["name"] = name

    target_skin = cmds.skinCluster(joints, target, **options)[0]

    associations = influence_association if isinstance(influence_association, (list, tuple)) else [influence_association]

    cmds.copySkinWeights(
        sourceSkin=source_skin,
        destinationSkin=target_skin,
        noMirror=True,
        surfaceAssociation=surface_association,
        influenceAssociation=list(associations),
    )

    if remove_unused:
        remove_unused_influences(target_skin)

    return target_skin


# ==========================================================
# SKIN SCAN (meshes)
# ==========================================================

SKINNING_METHODS = {0: "Classic Linear", 1: "Dual Quaternion", 2: "Weight Blended"}
NORMALIZE_MODES = {0: "None", 1: "Interactive", 2: "Post"}
WEIGHT_TOLERANCE = 1e-5


def get_vertex_weights(geometry, skin_cluster=None):

    """
    Weights of a skinned mesh (API, fast): (influence names, rows) where rows[vertex] is
    the list of the weights of every influence on that vertex.
    """

    skin_cluster = skin_cluster or get_skin_cluster(geometry)

    selection = om.MSelectionList()
    selection.add(skin_cluster)
    selection.add(get_shape(geometry))

    fn_skin = oma.MFnSkinCluster(selection.getDependNode(0))
    path = selection.getDagPath(1)

    component = om.MFnSingleIndexedComponent()
    vertices = component.create(om.MFn.kMeshVertComponent)
    component.setCompleteData(om.MFnMesh(path).numVertices)

    flat, influence_count = fn_skin.getWeights(path, vertices)
    names = [influence.partialPathName() for influence in fn_skin.influenceObjects()]

    rows = [list(flat[index:index + influence_count]) for index in range(0, len(flat), influence_count)]

    return names, rows


def scan_skin(geometry, tolerance=WEIGHT_TOLERANCE):

    """
    Skin infos of the mesh 'geometry', or None without skinCluster:
    {
        "skin_cluster", "skinning_method" (label), "normalize" (label), "max_influences_attr",
        "max_influences"   : real max number of influences on one vertex (weights > tolerance),
        "vertex_count",
        "joints"           : [{"name", "vertices" (count), "max_weight"}] in skinCluster order,
    }
    """

    skin = get_skin_cluster(geometry)

    if not skin:
        return None

    names, rows = get_vertex_weights(geometry, skin)

    counts = [0] * len(names)
    max_weights = [0.0] * len(names)
    real_max = 0

    for row in rows:
        used = 0

        for column, weight in enumerate(row):
            if weight > tolerance:
                used += 1
                counts[column] += 1
                max_weights[column] = max(max_weights[column], weight)

        real_max = max(real_max, used)

    return {
        "skin_cluster": skin,
        "skinning_method": SKINNING_METHODS.get(cmds.getAttr(f"{skin}.skinningMethod"), "?"),
        "normalize": NORMALIZE_MODES.get(cmds.getAttr(f"{skin}.normalizeWeights"), "?"),
        "max_influences_attr": cmds.getAttr(f"{skin}.maxInfluences"),
        "max_influences": real_max,
        "vertex_count": len(rows),
        "joints": [
            {"name": name, "vertices": counts[i], "max_weight": max_weights[i]}
            for i, name in enumerate(names)
        ],
    }


def _vertex_components(geometry, indices):
    shape = get_shape(geometry)
    return [f"{shape}.vtx[{index}]" for index in indices]


def vertices_of_influence(geometry, joint, tolerance=WEIGHT_TOLERANCE):
    """Vertices ('mesh.vtx[i]') of 'geometry' with a weight > tolerance on 'joint'."""

    names, rows = get_vertex_weights(geometry)
    short = joint.split("|")[-1]
    columns = [i for i, name in enumerate(names) if name.split("|")[-1] == short]

    if not columns:
        return []

    column = columns[0]

    return _vertex_components(geometry, [v for v, row in enumerate(rows) if row[column] > tolerance])


INFLUENCE_COMPARISONS = {
    ">=": lambda used, count: used >= count,
    ">": lambda used, count: used > count,
    "=": lambda used, count: used == count,
    "<=": lambda used, count: used <= count,
    "<": lambda used, count: used < count,
}


def vertices_by_influence_count(geometry, count, comparison=">=", tolerance=WEIGHT_TOLERANCE):
    """
    Vertices ('mesh.vtx[i]') of 'geometry' whose influence count (weights > tolerance)
    compares to 'count' with 'comparison' (">=", ">", "=", "<=", "<").
    """

    compare = INFLUENCE_COMPARISONS[comparison]
    _, rows = get_vertex_weights(geometry)

    return _vertex_components(
        geometry,
        [v for v, row in enumerate(rows) if compare(sum(1 for weight in row if weight > tolerance), count)]
    )


def vertices_with_min_influences(geometry, count, tolerance=WEIGHT_TOLERANCE):
    """Vertices ('mesh.vtx[i]') of 'geometry' with 'count' influences or more (weights > tolerance)."""

    return vertices_by_influence_count(geometry, count, ">=", tolerance)
