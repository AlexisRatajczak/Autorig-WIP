# ====================================================================================================================
# SKIN IMPORT / EXPORT
# ====================================================================================================================
#
#   export_skins() dumps the skinCluster of meshes to a dict / .json: for every joint of the skin, the weight it
#   applies on each vertex (only the non zero ones). import_skins() puts them back (all meshes or some of them,
#   on the mesh of the file or on another mesh with the same vertex count), matched by vertex index.
#
#   Reading uses the API (fast). Writing uses setAttr on weightList (undoable: one undo chunk for the import).
#
#   QUERY       find_skin_cluster(mesh), list_skinned_meshes(), mesh_shape(mesh), vertex_count(mesh),
#               influence_indices(skin), summary(data)
#   EXPORT      export_skins(meshes, filepath), read_weights(mesh, skin)
#   IMPORT      import_skins(source, meshes, target_mesh, normalize), _ensure_skin, _write_weights
#
# ====================================================================================================================

import json

import maya.cmds as cmds
import maya.mel as mel
import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma

from .. import log


SCHEMA_VERSION = 1
WEIGHT_TOLERANCE = 1e-6


# --------------------------------------------------
# QUERY
# --------------------------------------------------

def mesh_shape(mesh):
    """Non intermediate mesh shape of 'mesh' (transform or shape), or None."""

    if not mesh or not cmds.objExists(mesh):
        return None

    if cmds.nodeType(mesh) == "mesh":
        return mesh

    shapes = cmds.listRelatives(mesh, shapes=True, noIntermediate=True, type="mesh", fullPath=True) or []

    return shapes[0] if shapes else None


def find_skin_cluster(mesh):
    """skinCluster deforming 'mesh', or None."""

    shape = mesh_shape(mesh)

    if not shape:
        return None

    try:
        skin = mel.eval(f'findRelatedSkinCluster "{shape}"')
    except Exception:
        skin = None

    return skin or None


def list_skinned_meshes():
    """Transforms (full paths) of the scene meshes deformed by a skinCluster, sorted by short name."""

    result = set()

    for shape in cmds.ls(type="mesh", noIntermediate=True, long=True) or []:

        if find_skin_cluster(shape):
            parents = cmds.listRelatives(shape, parent=True, fullPath=True) or []

            if parents:
                result.add(parents[0])

    return sorted(result, key=lambda node: node.split("|")[-1].lower())


def vertex_count(mesh):
    try:
        return int(cmds.polyEvaluate(mesh, vertex=True))
    except Exception:
        return None


def _fn_skin(skin):
    selection = om.MSelectionList()
    selection.add(skin)
    return oma.MFnSkinCluster(selection.getDependNode(0))


def _dag_path(node):
    selection = om.MSelectionList()
    selection.add(node)
    return selection.getDagPath(0)


def influence_indices(skin):
    """{influence short name: logical matrix index} of 'skin'."""

    fn_skin = _fn_skin(skin)

    return {
        path.partialPathName(): int(fn_skin.indexForInfluenceObject(path))
        for path in fn_skin.influenceObjects()
    }


def summary(data):
    """[(mesh, skin_cluster, vertex_count, [joints])] of an export dict (file order)."""

    return [
        (name, mesh_data.get("skin_cluster"), mesh_data.get("vertex_count"), list(mesh_data.get("influences") or []))
        for name, mesh_data in (data.get("meshes") or {}).items()
    ]


# --------------------------------------------------
# EXPORT
# --------------------------------------------------

def read_weights(mesh, skin):
    """
    {joint: {"vertices": [index], "values": [weight]}} of 'skin' on 'mesh': for every
    influence, the weight it applies on each vertex (zero weights left out).
    """

    shape = mesh_shape(mesh)
    fn_skin = _fn_skin(skin)
    path = _dag_path(shape)

    component = om.MFnSingleIndexedComponent()
    vertices = component.create(om.MFn.kMeshVertComponent)
    component.setCompleteData(om.MFnMesh(path).numVertices)

    flat, influence_count = fn_skin.getWeights(path, vertices)
    names = [influence.partialPathName() for influence in fn_skin.influenceObjects()]

    result = {name: {"vertices": [], "values": []} for name in names}

    for flat_index, weight in enumerate(flat):

        if weight <= WEIGHT_TOLERANCE:
            continue

        vertex, column = divmod(flat_index, influence_count)
        entry = result[names[column]]
        entry["vertices"].append(vertex)
        entry["values"].append(round(weight, 6))

    return result


def export_skins(meshes, filepath=None):

    """
    Skin weights of 'meshes' (the ones without skinCluster are skipped) to a dict,
    written to 'filepath' (.json) when given.

    {
        "version": 1,
        "meshes": {
            <mesh>: {"name", "skin_cluster", "vertex_count", "skin_method", "max_influences",
                     "maintain_max_influences", "influences": [joint],
                     "weights": {joint: {"vertices": [index], "values": [weight]}}}
        }
    }
    """

    data = {"version": SCHEMA_VERSION, "meshes": {}}

    for mesh in meshes:

        skin = find_skin_cluster(mesh)

        if not skin:
            log.warning(f"'{mesh.split('|')[-1]}' n'a pas de skinCluster : ignoré.")
            continue

        name = (cmds.ls(mesh) or [mesh])[0]
        weights = read_weights(mesh, skin)

        data["meshes"][name] = {
            "name": name,
            "skin_cluster": skin,
            "vertex_count": vertex_count(mesh),
            "skin_method": cmds.getAttr(f"{skin}.skinningMethod"),
            "max_influences": cmds.getAttr(f"{skin}.maxInfluences"),
            "maintain_max_influences": cmds.getAttr(f"{skin}.maintainMaxInfluences"),
            "influences": list(weights),
            "weights": weights,
        }

    if filepath:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(data, file)

    log.success(
        f"Skin : {len(data['meshes'])} mesh(es) exporté(s){f' -> {filepath}' if filepath else ''}."
    )

    return data


# --------------------------------------------------
# IMPORT
# --------------------------------------------------

def _ensure_skin(mesh, mesh_data, joints):
    """skinCluster of 'mesh' holding 'joints' (created from the file settings, or completed)."""

    skin = find_skin_cluster(mesh)

    if not skin:
        name = mesh_data.get("skin_cluster")
        kwargs = {"name": name} if name and not cmds.objExists(name) else {}

        return cmds.skinCluster(
            joints, mesh,
            toSelectedBones=True,
            normalizeWeights=1,
            skinMethod=mesh_data.get("skin_method") or 0,
            maximumInfluences=max(1, int(mesh_data.get("max_influences") or 4)),
            obeyMaxInfluences=False,
            removeUnusedInfluence=False,
            **kwargs
        )[0]

    current = {name.split("|")[-1] for name in cmds.skinCluster(skin, query=True, influence=True) or []}

    for joint in joints:
        if joint.split("|")[-1] not in current:
            cmds.skinCluster(skin, edit=True, addInfluence=joint, weight=0.0, lockWeights=False)

    return skin


def _write_weights(skin, count, weights, normalize=True):
    """
    Every vertex weight of 'skin' replaced by 'weights' ({joint: {"vertices", "values"}},
    joints of the skin only): influences absent of the file get 0. Returns the number of
    vertices left without weight.
    """

    indices = {name.split("|")[-1]: index for name, index in influence_indices(skin).items()}
    size = max(indices.values()) + 1

    rows = [[0.0] * size for _ in range(count)]

    for joint, entry in weights.items():
        column = indices.get(joint.split("|")[-1])

        if column is None:
            continue

        for vertex, value in zip(entry.get("vertices") or [], entry.get("values") or []):
            if 0 <= vertex < count:
                rows[vertex][column] = value

    empty = 0
    normalize_mode = cmds.getAttr(f"{skin}.normalizeWeights")
    cmds.setAttr(f"{skin}.normalizeWeights", 0)

    try:
        for vertex, row in enumerate(rows):
            total = sum(row)

            if total <= WEIGHT_TOLERANCE:
                empty += 1
            elif normalize and abs(total - 1.0) > WEIGHT_TOLERANCE:
                row = [value / total for value in row]

            cmds.setAttr(f"{skin}.weightList[{vertex}].weights[0:{size - 1}]", *row)
    finally:
        cmds.setAttr(f"{skin}.normalizeWeights", normalize_mode)

    return empty


def import_skins(source, meshes=None, target_mesh=None, normalize=True):

    """
    Put back the skin weights of 'source' (export_skins dict, or .json path).

    meshes      : names of the exported meshes to import (None = all of them).
    target_mesh : mesh receiving the weights (only with ONE mesh imported), None = the mesh of the file.
    normalize   : each vertex normalized after the import (needed when some joints are missing).

    The vertex count must match. Missing joints are skipped (their weight is lost, then
    normalized). The skinCluster is created when the mesh has none, else completed with the
    missing joints. Returns {"applied": [mesh], "skipped": [mesh], "warnings": [str]}.
    """

    if isinstance(source, str):
        with open(source, "r", encoding="utf-8") as file:
            data = json.load(file)
    else:
        data = source or {}

    report = {"applied": [], "skipped": [], "warnings": []}

    def warn(message):
        report["warnings"].append(message)
        log.warning(message)

    entries = [
        (name, mesh_data) for name, mesh_data in (data.get("meshes") or {}).items()
        if meshes is None or name in meshes
    ]

    if target_mesh and len(entries) > 1:
        warn("'On mesh' n'accepte qu'un seul mesh à importer.")
        return report

    for name, mesh_data in entries:

        mesh = target_mesh or name

        if not cmds.objExists(mesh):
            warn(f"'{name}' : mesh '{mesh}' introuvable.")
            report["skipped"].append(name)
            continue

        count = vertex_count(mesh)
        expected = mesh_data.get("vertex_count")

        if expected and count != expected:
            warn(f"'{name}' : '{mesh}' a {count} vertex, le fichier {expected} : ignoré.")
            report["skipped"].append(name)
            continue

        influences = mesh_data.get("influences") or list(mesh_data.get("weights") or {})
        joints = [joint for joint in influences if cmds.objExists(joint)]
        missing = [joint for joint in influences if not cmds.objExists(joint)]

        if missing:
            warn(f"'{name}' : joint(s) absent(s), poids perdus : {', '.join(missing)}")

        if not joints:
            warn(f"'{name}' : aucun joint du fichier dans la scène : ignoré.")
            report["skipped"].append(name)
            continue

        try:
            skin = _ensure_skin(mesh, mesh_data, joints)
            empty = _write_weights(skin, count, mesh_data.get("weights") or {}, normalize=normalize)
        except Exception as error:
            warn(f"'{name}' : {error}")
            report["skipped"].append(name)
            continue

        if empty:
            warn(f"'{mesh}' : {empty} vertex sans poids (joints absents ?).")

        report["applied"].append(mesh)

    log.success(
        f"Skin : {len(report['applied'])} mesh(es) importé(s), {len(report['skipped'])} ignoré(s)."
    )

    return report
