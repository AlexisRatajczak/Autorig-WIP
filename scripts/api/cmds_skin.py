# ====================================================================================================================
# API - SKIN
# ====================================================================================================================
#
#   Façade sur skinCluster_utilities (bind, outils, scan), skin_io (import / export des poids) et
#   skinTools_utilities (Skin Tools de Maya 2027).
#
#       from api import skin
#
#       skin.bind_skin(["C_spine_00_jnt", "C_spine_01_jnt"], "C_body_geo", max_influences=4)
#       skin.transfer_skin("C_body_geo", "C_body_proxy_geo")
#       skin.export_skin_weights(["C_body_geo"], "D:/hero/body.skin.json")
#       info = skin.scan_skin("C_body_geo")                      # type, max influences réel, joints / vertex
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   BIND
#       bind_skin(joints, geometry, name, max_influences, **flags)      - skinCluster (options Bind Skin)
#       skin_to_closest_joints(joints, geometry, name)                  - chaque CV 100% sur son joint le plus proche
#       skin_cvs_to_joints(curve, joints, name)                         - CV i 100% sur le joint i
#       skin_by_segments(joints, surface, name, tolerance)              - surface NURBS par segments
#   QUERY
#       get_skin_cluster(geometry), get_skin_influences(skin_cluster), list_skinned_meshes()
#       skin_cluster_name(geometry, pattern)                            - nom selon le motif '{name}_skinCluster'
#   TOOLS
#       transfer_skin(source, target, pattern, surface_association, influence_association, remove_unused)
#       rename_skin_cluster(geometry, pattern), remove_unused_influences(skin_cluster), unbind_skin(geometry)
#   SCAN
#       scan_skin(geometry)                                             - infos skinCluster + joints / vertex
#       get_vertex_weights(geometry, skin_cluster)                      - (influences, poids par vertex)
#       vertices_of_influence(geometry, joint)                          - vertex influencés par un joint
#       vertices_by_influence_count(geometry, count, comparison)        - vertex avec > / >= / = ... N influences
#   WEIGHTS FILE
#       export_skin_weights(meshes, filepath)                           - poids par joint / vertex -> .json
#       import_skin_weights(source, meshes, target_mesh, normalize)     - .json -> skinClusters
#   SKIN TOOLS (Maya 2027)
#       skin_tools_available(), open_skin_tools(), run_skin_menu_item(label, target), skin_layers_api()
#
# ====================================================================================================================

from core.utilities import skinCluster_utilities
from core.utilities import skinTools_utilities
from core.skin import skin_io

from importlib import reload

reload(skinCluster_utilities)
reload(skinTools_utilities)
reload(skin_io)


__all__ = [
    # bind
    "bind_skin", "skin_to_closest_joints", "skin_cvs_to_joints", "skin_by_segments",
    # query
    "get_skin_cluster", "get_skin_influences", "list_skinned_meshes", "skin_cluster_name",
    # tools
    "transfer_skin", "rename_skin_cluster", "remove_unused_influences", "unbind_skin",
    # scan
    "scan_skin", "get_vertex_weights", "vertices_of_influence", "vertices_by_influence_count",
    # weights file
    "export_skin_weights", "import_skin_weights",
    # skin tools
    "skin_tools_available", "open_skin_tools", "run_skin_menu_item", "skin_layers_api",
]


# --------------------------------------------------
# BIND
# --------------------------------------------------

bind_skin = skinCluster_utilities.bind_skin
skin_to_closest_joints = skinCluster_utilities.skin_to_closest_joints
skin_cvs_to_joints = skinCluster_utilities.skin_cvs_to_joints
skin_by_segments = skinCluster_utilities.skin_by_segments

# --------------------------------------------------
# QUERY
# --------------------------------------------------

get_skin_cluster = skinCluster_utilities.get_skin_cluster
get_skin_influences = skinCluster_utilities.get_influences
list_skinned_meshes = skin_io.list_skinned_meshes
skin_cluster_name = skinCluster_utilities.skin_cluster_name

# --------------------------------------------------
# TOOLS
# --------------------------------------------------

transfer_skin = skinCluster_utilities.transfer_skin
rename_skin_cluster = skinCluster_utilities.rename_skin_cluster
remove_unused_influences = skinCluster_utilities.remove_unused_influences
unbind_skin = skinCluster_utilities.delete_skin

# --------------------------------------------------
# SCAN
# --------------------------------------------------

scan_skin = skinCluster_utilities.scan_skin
get_vertex_weights = skinCluster_utilities.get_vertex_weights
vertices_of_influence = skinCluster_utilities.vertices_of_influence
vertices_by_influence_count = skinCluster_utilities.vertices_by_influence_count

# --------------------------------------------------
# WEIGHTS FILE
# --------------------------------------------------

export_skin_weights = skin_io.export_skins
import_skin_weights = skin_io.import_skins

# --------------------------------------------------
# SKIN TOOLS (Maya 2027)
# --------------------------------------------------

skin_tools_available = skinTools_utilities.maya_version_ok
open_skin_tools = skinTools_utilities.open_skin_tools
run_skin_menu_item = skinTools_utilities.run_menu_item_on
skin_layers_api = skinTools_utilities.skin_api
