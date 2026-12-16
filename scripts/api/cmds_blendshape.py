# ====================================================================================================================
# ====================================================================================================================

# ==========================================================
# API - BLENDSHAPE
# ==========================================================
#
# Façade sur blendshape_utilities (alias directs, noms explicites).
#
#   from api import blendshape
#
#   node = blendshape.create_blendshape("C_head_geo", name="C_head_bcs")
#   blendshape.set_target_weight(node, "jawOpen", 1.0)
#
# ==========================================================
# TABLE OF CONTENTS
# ==========================================================
#
# QUERY
#   get_selected_mesh, get_blendshape_nodes, has_blendshape, list_blendshape_targets,
#   get_target_weight_index, build_target_map, get_target_weight, get_next_weight_index,
#   get_blendshape_envelope, get_bcs_node
#
# EDIT
#   set_target_weight, set_blendshape_envelope, create_blendshape, delete_blendshape,
#   rename_blendshape, delete_blendshape_target, connect_blendshape
#
# BATCH (tools_facialRig)
#   connect_blendshapes(meshes)   - connect_blendshape sur le noeud 'bcs' de chaque mesh (sélection par défaut)
#
# TARGETS      create_target, rename_target, is_target_mesh, create_target_mesh, assign_mesh_to_target
# INBETWEENS   list_inbetweens, add_inbetween, delete_inbetween, set_inbetween_value, get / set_inbetween_name,
#              get_inbetween_mesh
# GROUPS       split_target_group, list_target_groups, create / rename / delete_target_group
# TEMPLATES    list_blendshape_templates, import_blendshape_template
# FILE         list_scene_blendshapes, export_blendshapes_file(nodes, filepath), import_blendshapes_file(source, ...)

# ====================================================================================================================
# ====================================================================================================================

import maya.cmds as cmds

from core.utilities import blendshape_utilities
from core.blendshape import blendshape_workflow
from core.blendshape import blendshape_io

from importlib import reload

reload(blendshape_utilities)
reload(blendshape_workflow)
reload(blendshape_io)


__all__ = [
    # query
    "get_selected_mesh", "get_blendshape_nodes", "has_blendshape", "list_blendshape_targets",
    "get_target_weight_index", "build_target_map", "get_target_weight", "get_next_weight_index",
    "get_blendshape_envelope", "get_bcs_node",
    # edit
    "set_target_weight", "set_blendshape_envelope", "create_blendshape", "delete_blendshape",
    "rename_blendshape", "delete_blendshape_target", "connect_blendshape",
    # batch
    "connect_blendshapes",
    # targets (workflow)
    "create_target", "rename_target", "is_target_mesh", "create_target_mesh", "assign_mesh_to_target",
    # inbetweens
    "list_inbetweens", "add_inbetween", "delete_inbetween", "set_inbetween_value", "get_inbetween_name",
    "set_inbetween_name", "get_inbetween_mesh",
    # groups
    "split_target_group", "list_target_groups", "create_target_group", "rename_target_group",
    "delete_target_group",
    # templates
    "list_blendshape_templates", "import_blendshape_template",
    # file
    "list_scene_blendshapes", "export_blendshapes_file", "import_blendshapes_file",
]


# --------------------------------------------------
# QUERY
# --------------------------------------------------

get_selected_mesh = blendshape_utilities.get_selected_mesh
get_blendshape_nodes = blendshape_utilities.get_blendshape_nodes
has_blendshape = blendshape_utilities.has_blendshape
list_blendshape_targets = blendshape_utilities.list_targets
get_target_weight_index = blendshape_utilities.get_weight_index
build_target_map = blendshape_utilities.build_target_map
get_target_weight = blendshape_utilities.get_target_weight
get_next_weight_index = blendshape_utilities.get_next_weight_index
get_blendshape_envelope = blendshape_utilities.get_envelope
get_bcs_node = blendshape_utilities.get_bcs_node

# --------------------------------------------------
# EDIT
# --------------------------------------------------

set_target_weight = blendshape_utilities.set_target_weight
set_blendshape_envelope = blendshape_utilities.set_envelope
create_blendshape = blendshape_utilities.create_blendshape
delete_blendshape = blendshape_utilities.delete_blendshape_node
rename_blendshape = blendshape_utilities.rename_blendshape_node
delete_blendshape_target = blendshape_utilities.delete_target
connect_blendshape = blendshape_utilities.connect_blendshape

# --------------------------------------------------
# BATCH
# --------------------------------------------------

def connect_blendshapes(meshes=None):

    """
    Pour chaque mesh ('meshes', sinon la sélection), connecte son noeud
    blendShape 'bcs' (get_bcs_node) aux ctrls correspondants
    (connect_blendshape). Retourne les noeuds 'bcs' traités.
    """

    if meshes is None:
        meshes = cmds.ls(selection=True) or []
    elif isinstance(meshes, str):
        meshes = [meshes]

    nodes = []

    for mesh in meshes:

        bcs_node = blendshape_utilities.get_bcs_node(mesh)

        if bcs_node:
            blendshape_utilities.connect_blendshape(bcs_node)
            nodes.append(bcs_node)

    return nodes


# --------------------------------------------------
# TARGETS (workflow de l'outil : meshes de sculpt '<target>_shape')
# --------------------------------------------------

create_target = blendshape_workflow.create_target                       # (base_mesh, node, name) target vide
rename_target = blendshape_workflow.rename_target                       # alias + meshes de sculpt
is_target_mesh = blendshape_workflow.is_target_mesh
create_target_mesh = blendshape_workflow.create_target_mesh             # duplicata éditable d'un target / inbetween
assign_mesh_to_target = blendshape_workflow.assign_mesh_to_target       # bake un mesh comme delta

# --------------------------------------------------
# INBETWEENS
# --------------------------------------------------

list_inbetweens = blendshape_workflow.list_inbetweens
add_inbetween = blendshape_workflow.add_inbetween
delete_inbetween = blendshape_workflow.delete_inbetween
set_inbetween_value = blendshape_workflow.set_inbetween_value
get_inbetween_name = blendshape_workflow.get_inbetween_name
set_inbetween_name = blendshape_workflow.set_inbetween_name
get_inbetween_mesh = blendshape_workflow.get_inbetween_mesh

# --------------------------------------------------
# GROUPS ('{group}___{target}')
# --------------------------------------------------

split_target_group = blendshape_workflow.split_target_group
list_target_groups = blendshape_workflow.list_target_groups
create_target_group = blendshape_workflow.create_target_group
rename_target_group = blendshape_workflow.rename_target_group
delete_target_group = blendshape_workflow.delete_target_group

# --------------------------------------------------
# TEMPLATES (config/blendshape_templates)
# --------------------------------------------------

list_blendshape_templates = blendshape_workflow.list_templates
import_blendshape_template = blendshape_workflow.import_template

# --------------------------------------------------
# FILE (import / export .json)
# --------------------------------------------------

list_scene_blendshapes = blendshape_io.list_scene_blendshapes


def export_blendshapes_file(nodes=None, filepath=None):
    """blendShapes 'nodes' (tous ceux de la scène par défaut) -> dict, écrit dans 'filepath' si donné."""

    return blendshape_io.export_blendshapes(nodes if nodes is not None else blendshape_io.list_scene_blendshapes(), filepath)


import_blendshapes_file = blendshape_io.import_blendshapes
