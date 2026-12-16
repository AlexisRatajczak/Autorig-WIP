# ====================================================================================================================
# BLENDSHAPE IMPORT / EXPORT
# ====================================================================================================================
#
#   export_blendshapes() dumps blendShape nodes to a dict / .json: base mesh, vertex count, envelope and, per
#   target (alias, group prefix included), its weight and every item (1.0 + inbetweens: value, custom name,
#   raw deltas = inputPointsTarget + inputComponentsTarget). import_blendshapes() rebuilds them (all, or only
#   some targets), on the mesh of the file or on another mesh with the same vertex count.
#
#   The deltas are copied as stored (no space conversion): the targets are recreated with
#   blendshape_workflow.create_target / add_inbetween, the same way they were made.
#
#   Connections: each target also saves its weight input (blendshape_ctrl.read_target_connection: ctrl
#   attribute, direct or through its positive / negative condition, settings included), rebuilt on import
#   ('connections') once every target exists, when the source still exists.
#
#   QUERY       list_scene_blendshapes(mesh), base_mesh(node), vertex_count(mesh), summary(data)
#   EXPORT      export_blendshapes(nodes, filepath), _read_item
#   IMPORT      import_blendshapes(source, selection, base_mesh, replace, weights), _write_item, _find_node
#
# ====================================================================================================================

import json

import maya.cmds as cmds

from .. import log
from ..utilities import blendshape_utilities as bsU
from . import blendshape_workflow as bsW
from . import blendshape_ctrl as bsC

from importlib import reload

reload(bsU)
reload(bsW)
reload(bsC)


SCHEMA_VERSION = 1


# --------------------------------------------------
# QUERY
# --------------------------------------------------

def list_scene_blendshapes(mesh=None):
    """blendShape nodes of 'mesh' (its history), or of the whole scene when None."""

    if mesh:
        return bsU.get_blendshape_nodes(mesh)

    return cmds.ls(type="blendShape") or []


def base_mesh(node):
    """Transform (short name) of the first geometry deformed by 'node', or None."""

    geometry = cmds.blendShape(node, query=True, geometry=True) or []

    if not geometry:
        return None

    parents = cmds.listRelatives(geometry[0], parent=True) or []

    return parents[0] if parents else geometry[0]


def vertex_count(mesh):
    try:
        return int(cmds.polyEvaluate(mesh, vertex=True))
    except Exception:
        return None


def summary(data):
    """[(node, base_mesh, [target aliases])] of an export dict (file order)."""

    return [
        (name, bs.get("base_mesh"), [target.get("name") for target in bs.get("targets") or []])
        for name, bs in (data.get("blendshapes") or {}).items()
    ]


def _item_plug(node, weight_index, item_index):
    return f"{node}.inputTarget[0].inputTargetGroup[{weight_index}].inputTargetItem[{item_index}]"


# --------------------------------------------------
# EXPORT
# --------------------------------------------------

def _read_item(node, weight_index, item_index):
    """Raw deltas of one item: {"points": [[x, y, z]], "components": ["vtx[0:3]", ...], "connected": bool}."""

    plug = _item_plug(node, weight_index, item_index)

    points, components = [], []

    try:
        points = cmds.getAttr(f"{plug}.inputPointsTarget") or []
        components = cmds.getAttr(f"{plug}.inputComponentsTarget") or []
    except Exception:
        pass

    connected = bool(cmds.listConnections(f"{plug}.inputGeomTarget", source=True, destination=False))

    return {
        "points": [[round(p[0], 6), round(p[1], 6), round(p[2], 6)] for p in points],
        "components": list(components),
        "connected": connected,
    }


def export_blendshapes(nodes, filepath=None):

    """
    Dump the blendShape 'nodes' to a dict, written to 'filepath' (.json) when given.

    {
        "version": 1,
        "blendshapes": {
            <node>: {"name", "base_mesh", "vertex_count", "envelope",
                     "targets": [{"name", "weight", "items": [{"value", "name", "points", "components"}],
                                  "connection": {"source", "sign", "driver"}}]}     # connection: if connected
        }
    }

    connection: weight input (blendshape_ctrl.read_target_connection): source plug, sign None /
    "positive" / "negative" and the settings of its condition node.

    A target driven by a live mesh (inputGeomTarget) may have no stored delta: it is
    listed in data["warnings"].
    """

    data = {"version": SCHEMA_VERSION, "blendshapes": {}, "warnings": []}

    for node in nodes:

        if not cmds.objExists(node) or cmds.nodeType(node) != "blendShape":
            continue

        mesh = base_mesh(node)
        targets = []

        for alias in bsU.list_targets(node):

            weight_index = bsU.get_weight_index(node, alias)

            if weight_index is None:
                continue

            items = []

            for entry in bsW.list_inbetweens(node, alias):

                value = entry["value"]
                item = _read_item(node, weight_index, bsW._weight_to_item_index(value))

                if item["connected"] and not item["points"]:
                    data["warnings"].append(
                        f"{node}.{alias} @ {value} : piloté par un mesh, delta non stocké (exporté vide)."
                    )

                item.update({"value": value, "name": entry["name"]})
                item.pop("connected")
                items.append(item)

            entry = {
                "name": alias,
                "weight": cmds.getAttr(f"{node}.weight[{weight_index}]"),
                "items": items,
            }

            # Weight input: ctrl attribute, direct or through its positive / negative condition.
            connection = bsC.read_target_connection(node, alias)

            if connection:
                entry["connection"] = connection

            targets.append(entry)

        data["blendshapes"][node] = {
            "name": node,
            "base_mesh": mesh,
            "vertex_count": vertex_count(mesh) if mesh else None,
            "envelope": bsU.get_envelope(node),
            "targets": targets,
        }

    if filepath:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(data, file)

    for warning in data["warnings"]:
        log.warning(warning)

    count = sum(len(bs["targets"]) for bs in data["blendshapes"].values())
    log.success(
        f"BlendShapes : {len(data['blendshapes'])} node(s), {count} target(s) exporté(s)"
        f"{f' -> {filepath}' if filepath else ''}."
    )

    return data


# --------------------------------------------------
# IMPORT
# --------------------------------------------------

def _write_item(node, weight_index, item_index, item):
    """Raw deltas of one item (see _read_item) written on 'node'."""

    plug = _item_plug(node, weight_index, item_index)

    points = [(p[0], p[1], p[2], 1.0) for p in item.get("points") or []]
    components = list(item.get("components") or [])

    cmds.setAttr(f"{plug}.inputPointsTarget", len(points), *points, type="pointArray")
    cmds.setAttr(f"{plug}.inputComponentsTarget", len(components), *components, type="componentList")


def _find_node(mesh, name):
    """blendShape 'name' in the history of 'mesh' (short names compared), else None."""

    for node in bsU.get_blendshape_nodes(mesh):
        if node.split("|")[-1] == name:
            return node

    return None


def _load(source):
    if isinstance(source, str):
        with open(source, "r", encoding="utf-8") as file:
            return json.load(file)

    return source or {}


def import_blendshapes(source, selection=None, base_mesh=None, replace=True, weights=True, connections=True):

    """
    Rebuild the blendShapes of 'source' (export_blendshapes dict, or .json path).

    selection : {node: [alias, ...]} to import only those targets (None = everything).
    base_mesh : mesh receiving every imported blendShape (None = the mesh of the file).
                Its vertex count must match the exported one.
    replace   : existing targets get the file deltas (else they are skipped).
    weights   : restore the target weights and the envelope.
    connections : rebuild the weight connections of the file (ctrl attributes, direct or through
                  their positive / negative condition nodes, settings included), also on the
                  targets skipped by 'replace'; a missing source is a warning.

    The blendShape is found by name on the mesh, else created with that name.
    Returns {"nodes": [node], "targets": ["node.alias"], "skipped": [...], "connections": ["node.alias"],
    "warnings": [...]}.
    """

    data = _load(source)

    report = {"nodes": [], "targets": [], "skipped": [], "connections": [], "warnings": []}

    # (node, alias, connection) rebuilt once every target exists.
    pending = []

    def warn(message):
        report["warnings"].append(message)
        log.warning(message)

    for name, bs in (data.get("blendshapes") or {}).items():

        wanted = None

        if selection is not None:
            wanted = set(selection.get(name) or [])

            if not wanted:
                continue

        mesh = base_mesh or bs.get("base_mesh")

        if not mesh or not cmds.objExists(mesh):
            warn(f"'{name}' : mesh '{mesh}' introuvable, ignoré.")
            continue

        expected = bs.get("vertex_count")
        found = vertex_count(mesh)

        if expected and found != expected:
            warn(f"'{name}' : '{mesh}' a {found} vertex, le fichier {expected} : ignoré.")
            continue

        node = _find_node(mesh, name)

        if not node:
            node = bsU.create_blendshape(mesh, name)

            if not node:
                warn(f"'{name}' : création du blendShape impossible sur '{mesh}'.")
                continue

        report["nodes"].append(node)

        if weights and bs.get("envelope") is not None:
            try:
                bsU.set_envelope(node, bs["envelope"])
            except Exception as error:
                warn(f"{node}.envelope : {error}")

        for target in bs.get("targets") or []:

            alias = target.get("name")

            if not alias or (wanted is not None and alias not in wanted):
                continue

            group_name, _ = bsW.split_target_group(alias)

            if group_name:
                bsW.ensure_group_transform(node, group_name)

            weight_index = bsU.get_weight_index(node, alias)

            if weight_index is not None and not replace:
                report["skipped"].append(f"{node}.{alias}")
                if target.get("connection"):
                    pending.append((node, alias, target["connection"]))
                continue

            if weight_index is None:

                if not bsW.create_target(mesh, node, alias):
                    warn(f"{node}.{alias} : création du target impossible.")
                    continue

                weight_index = bsU.get_weight_index(node, alias)

            existing = {entry["value"] for entry in bsW.list_inbetweens(node, alias)}

            try:

                for item in target.get("items") or []:

                    value = round(float(item.get("value", 1.0)), 3)

                    if value != 1.0:

                        if value not in existing:
                            bsW.add_inbetween(mesh, node, alias, value, item.get("name"))
                        elif item.get("name"):
                            bsW.set_inbetween_name(node, alias, value, item["name"])

                    _write_item(node, weight_index, bsW._weight_to_item_index(value), item)

            except Exception as error:
                warn(f"{node}.{alias} : {error}")
                continue

            if weights and target.get("weight") is not None:
                try:
                    cmds.setAttr(f"{node}.weight[{weight_index}]", target["weight"])
                except Exception:
                    pass  # weight driven / locked: kept

            report["targets"].append(f"{node}.{alias}")

            if target.get("connection"):
                pending.append((node, alias, target["connection"]))

    if connections:
        for node, alias, connection in pending:
            try:
                if bsC.apply_target_connection(node, alias, connection):
                    report["connections"].append(f"{node}.{alias}")
                else:
                    report["warnings"].append(f"{node}.{alias} : connexion non refaite ({connection.get('source')}).")
            except Exception as error:
                warn(f"{node}.{alias} : connexion impossible ({error}).")

    log.success(
        f"BlendShapes : {len(report['targets'])} target(s) importé(s) sur {len(report['nodes'])} node(s), "
        f"{len(report['skipped'])} ignoré(s), {len(report['connections'])} connexion(s), "
        f"{len(report['warnings'])} warning(s)."
    )

    return report
