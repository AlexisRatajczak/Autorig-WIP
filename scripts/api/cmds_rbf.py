# ====================================================================================================================
# API - RBF
# ====================================================================================================================
#
#   Façade sur rbf_utilities (node fpRbfSolver : drivers -> poses -> driven).
#
#       from api import rbf
#
#       solver = rbf.create_rbf("brow", side="Left", kernel="Gaussian")
#       solver.set_drivers(["L_brow_ctrl.translate"])
#       solver.set_driven(["L_brow_in_jnt.rotate"])
#       solver.add_pose(name="rest")
#       rbf.export_rbf_file("D:/hero/face.rbf.json")
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   RbfSolver                                       - classe (drivers, driven, poses, mirror, data)
#   PLUGIN      load_rbf_plugin(), unload_rbf_plugin()
#   NODES       list_rbf_nodes(), get_rbf(name), create_rbf(base_name, side, index, **settings), delete_rbf(name)
#               mirror_rbf(name, negate_attrs), duplicate_rbf(name)
#   NAMING      rbf_name(base_name, side, index), free_rbf_name(base_name, side, index), get_rbf_mirror_name(name)
#   PLUGS       expand_plugs(plugs), get_plug_values(plugs), set_plug_values(plugs, values), mirror_plug(plug)
#   FILE        export_rbf_file(filepath, nodes), import_rbf_file(source, names)
#   CONSTANTS   KERNELS, OUTPUT_MODES
#
# ====================================================================================================================

import maya.cmds as cmds

from core.utilities import rbf_utilities

from importlib import reload

reload(rbf_utilities)


__all__ = [
    "RbfSolver", "KERNELS", "OUTPUT_MODES",
    # plugin
    "load_rbf_plugin", "unload_rbf_plugin",
    # nodes
    "list_rbf_nodes", "get_rbf", "create_rbf", "delete_rbf", "mirror_rbf", "duplicate_rbf",
    # naming
    "rbf_name", "free_rbf_name", "get_rbf_mirror_name",
    # plugs
    "expand_plugs", "get_plug_values", "set_plug_values", "mirror_plug",
    # file
    "export_rbf_file", "import_rbf_file",
]


RbfSolver = rbf_utilities.RbfSolver
KERNELS = rbf_utilities.KERNELS
OUTPUT_MODES = rbf_utilities.OUTPUT_MODES

# --------------------------------------------------
# PLUGIN
# --------------------------------------------------

load_rbf_plugin = rbf_utilities.load_plugin
unload_rbf_plugin = rbf_utilities.unload_plugin

# --------------------------------------------------
# NODES
# --------------------------------------------------

list_rbf_nodes = rbf_utilities.list_rbf_nodes


def get_rbf(name):
    """RbfSolver d'un node existant."""

    if not cmds.objExists(name):
        raise ValueError(f"RBF '{name}' introuvable.")

    return rbf_utilities.RbfSolver(name)


def create_rbf(base_name, side="Center", index=0, **settings):
    """Nouveau node RBF nommé '{C|L|R}_{base_name}_{index:02d}_rbf' (index libre). settings : kernel, radius..."""

    rbf_utilities.load_plugin()
    return rbf_utilities.RbfSolver.create_named(base_name, side=side, index=index, **settings)


def delete_rbf(name):
    return get_rbf(name).delete()


def mirror_rbf(name, negate_attrs=()):
    """RBF miroir (L_ <-> R_ drivers / driven, mêmes poses), lié au premier."""

    return get_rbf(name).create_mirror(negate_attrs)


def duplicate_rbf(name, base_name=None, side=None, index=None):
    return get_rbf(name).duplicate(base_name, side, index)


# --------------------------------------------------
# NAMING
# --------------------------------------------------

rbf_name = rbf_utilities.build_name
free_rbf_name = rbf_utilities.free_name
get_rbf_mirror_name = rbf_utilities.get_mirror_name

# --------------------------------------------------
# PLUGS
# --------------------------------------------------

expand_plugs = rbf_utilities.expand_plugs
get_plug_values = rbf_utilities.get_plug_values
set_plug_values = rbf_utilities.set_plug_values
mirror_plug = rbf_utilities.mirror_plug

# --------------------------------------------------
# FILE
# --------------------------------------------------


def export_rbf_file(filepath=None, nodes=None):
    """Tous les RBF (ou 'nodes') -> dict, écrit dans 'filepath' (.json) si donné."""

    return rbf_utilities.export_rbfs(nodes=nodes, filepath=filepath)


import_rbf_file = rbf_utilities.import_rbfs
