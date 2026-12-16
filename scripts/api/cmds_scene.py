# ====================================================================================================================
# API - SCENE
# ====================================================================================================================
#
#   Façade sur scene_utilities : sélection, undo, nodes, version de Maya.
#
#       from api import scene
#
#       with scene.undo_chunk("My Tool"):
#           ...
#       meshes = scene.selected_transforms("mesh")
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   NODES       exists(node), short_name(node), node_type(node)
#   SELECTION   get_selection(long), select(nodes, add, check), clear_selection(),
#               selected_transforms(shape_types, long), selected_channel_plugs(), transforms_with_shapes(shape_type)
#   UNDO        undo_chunk(label) [context manager], run_undo(label, action, *args, keep_selection, **kwargs)
#   MAYA        new_scene(), scene_name(), api_version(), maya_version()
#
# ====================================================================================================================

from core.utilities import scene_utilities

from importlib import reload

reload(scene_utilities)


__all__ = [
    "exists", "short_name", "node_type",
    "get_selection", "select", "clear_selection", "selected_transforms", "selected_channel_plugs",
    "transforms_with_shapes",
    "undo_chunk", "run_undo",
    "new_scene", "scene_name", "api_version", "maya_version",
]


exists = scene_utilities.exists
short_name = scene_utilities.short_name
node_type = scene_utilities.node_type

get_selection = scene_utilities.get_selection
select = scene_utilities.select
clear_selection = scene_utilities.clear_selection
selected_transforms = scene_utilities.selected_transforms
selected_channel_plugs = scene_utilities.selected_channel_plugs
transforms_with_shapes = scene_utilities.transforms_with_shapes

undo_chunk = scene_utilities.undo_chunk
run_undo = scene_utilities.run_undo

new_scene = scene_utilities.new_scene
scene_name = scene_utilities.scene_name
api_version = scene_utilities.api_version
maya_version = scene_utilities.maya_version
