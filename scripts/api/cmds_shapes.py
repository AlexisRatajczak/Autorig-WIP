# ====================================================================================================================
# API - SHAPES
# ====================================================================================================================
#
#   Façade sur la librairie de shapes de ctrls (ctrl_utilities : config/shapesCtrl_config.json) et sur
#   shape_utilities (couleur, épaisseur, copie, miroir, transform des CVs des ctrls existants).
#
#       from api import shapes
#
#       shapes.list_library_shapes("abstract")                  # noms d'une catégorie
#       shapes.replace_shape("L_hand_ctrl", "gear", size=2)
#       shapes.set_ctrl_style("L_hand_ctrl", color=(1, 0.2, 0.2), line_width=2, outliner=True)
#       shapes.mirror_shapes("L_hand_ctrl")                      # -> R_hand_ctrl
#
# ====================================================================================================================
# TABLE OF CONTENTS
# ====================================================================================================================
#
#   LIBRARY
#       list_library_shapes(category), list_shape_categories(), get_shape_category(name)
#       get_shape_icon(name), get_icons_dir(), reload_library()
#   CTRLS
#       scene_ctrls(prefix, suffix)                     - ctrls (transforms avec curves) de la scène
#       selected_ctrls(), get_ctrl_curves(ctrl)
#       replace_shape(ctrls, shape, size, keep_style)   - shape de la librairie sur des ctrls existants
#       rename_ctrl_shapes(ctrl)                        - '{ctrl}Shape', '{ctrl}Shape1', ...
#   STYLE
#       get_ctrl_style(ctrl)                            - (couleur, épaisseur)
#       set_ctrl_style(ctrls, color, line_width, outliner) - couleur (shapes + outliner) / épaisseur
#       set_outliner_color(ctrl, color)
#   COPY / MIRROR
#       copy_shapes(source, targets, copy_style)        - shapes de 'source' sur 'targets'
#       mirror_shapes(ctrls, world, copy_style, source_side) - L_ <-> R_
#       get_mirror_name(ctrl)
#   TRANSFORM
#       transform_shapes(ctrls, translate, rotate, scale, center_pivot) - transforme les CVs (pas le ctrl)
#       get_shapes_center(ctrl)
#
# ====================================================================================================================

import maya.cmds as cmds

from core.utilities import ctrl_utilities
from core.utilities import shape_utilities

from importlib import reload

reload(ctrl_utilities)
reload(shape_utilities)


__all__ = [
    # library
    "list_library_shapes", "list_shape_categories", "get_shape_category", "get_shape_icon", "get_icons_dir",
    "reload_library",
    # ctrls
    "scene_ctrls", "selected_ctrls", "get_ctrl_curves", "replace_shape", "rename_ctrl_shapes",
    # style
    "get_ctrl_style", "set_ctrl_style", "set_outliner_color",
    # copy / mirror
    "copy_shapes", "mirror_shapes", "get_mirror_name",
    # transform
    "transform_shapes", "get_shapes_center",
]


def _list(nodes):
    if nodes is None:
        return shape_utilities.selected_ctrls(warn=False)
    return [getattr(node, "name", node) for node in (nodes if isinstance(nodes, (list, tuple)) else [nodes])]


# --------------------------------------------------
# LIBRARY
# --------------------------------------------------

def list_library_shapes(category=None):
    """Noms des shapes de la librairie (ordre du json), d'une catégorie si donnée ('basic', 'abstract'...)."""

    return [name for name in ctrl_utilities.SHAPES if category is None or ctrl_utilities.shape_category(name) == category]


def list_shape_categories():
    """Catégories de la librairie, des plus simples aux plus abstraites."""

    return list(ctrl_utilities.SHAPE_CATEGORIES)


get_shape_category = ctrl_utilities.shape_category
get_shape_icon = ctrl_utilities.shape_icon_path


def get_icons_dir():
    """Dossier global des icônes ('icons_dir' du json)."""

    return ctrl_utilities.ICONS_DIR


def reload_library():
    """Relit shapesCtrl_config.json. Retourne le nombre de shapes."""

    ctrl_utilities.SHAPES.clear()
    ctrl_utilities.SHAPES.update(ctrl_utilities.load_shapes())

    return len(ctrl_utilities.SHAPES)


# --------------------------------------------------
# CTRLS
# --------------------------------------------------

scene_ctrls = shape_utilities.scene_ctrls
get_ctrl_curves = shape_utilities.curve_shapes
rename_ctrl_shapes = shape_utilities.rename_shapes


def selected_ctrls():
    """Ctrls sélectionnés (transforms avec curves)."""

    return shape_utilities.selected_ctrls(warn=False)


def replace_shape(ctrls, shape, size=1.0, keep_style=True):
    """Remplace les shapes des ctrls (sélection par défaut) par une shape de la librairie. Retourne les ctrls."""

    if shape not in ctrl_utilities.SHAPES:
        raise ValueError(f"Shape '{shape}' absente de la librairie ({len(ctrl_utilities.SHAPES)} shapes).")

    ctrls = _list(ctrls)

    for ctrl in ctrls:
        color, width = shape_utilities.get_style(ctrl)

        shape_utilities.control(ctrl).set_shape(shape, size=size)
        shape_utilities.rename_shapes(ctrl)

        if keep_style:
            shape_utilities.set_style(ctrl, color, width)

    return ctrls


# --------------------------------------------------
# STYLE
# --------------------------------------------------

get_ctrl_style = shape_utilities.get_style
set_outliner_color = shape_utilities.set_outliner_color


def set_ctrl_style(ctrls=None, color=False, line_width=None, outliner=False):

    """
    Couleur et / ou épaisseur des ctrls (sélection par défaut).
    color      : RGB (0-1), index (0-31), None = override off, False = couleur inchangée.
    line_width : épaisseur (-1 = défaut Maya), None = inchangée.
    outliner   : couleur aussi dans l'outliner (RGB seulement).
    """

    ctrls = _list(ctrls)

    for ctrl in ctrls:
        shape_utilities.set_style(ctrl, None if color is False else color, line_width=line_width,
                                  apply_color=color is not False)

        if outliner and color is not False:
            shape_utilities.set_outliner_color(ctrl, color)

    if outliner:
        shape_utilities.refresh_outliners()

    return ctrls


# --------------------------------------------------
# COPY / MIRROR
# --------------------------------------------------

get_mirror_name = shape_utilities.mirror_name


def copy_shapes(source, targets, copy_style=False):
    """
    Shapes de 'source' sur chaque ctrl de 'targets'. copy_style=False : chaque cible garde sa couleur /
    épaisseur ; True : elles sont copiées de la source aussi.
    """

    data = shape_utilities.control(source).get_shapes_data()
    targets = _list(targets)

    for target in targets:
        color, width = shape_utilities.get_style(target)
        shape_utilities.control(target).set_shapes_data(
            shape_utilities.clean_shapes_data(data, color, width, keep_style=copy_style)
        )
        shape_utilities.rename_shapes(target)

    return targets


def mirror_shapes(ctrls=None, world=True, copy_style=False, source_side="L_"):

    """
    Copie les shapes du côté 'source_side' ('L_' ou 'R_') sur le ctrl opposé, pour chaque ctrl (L_ ou R_,
    sélection par défaut). world=True : CVs en miroir monde sur X. copy_style : couleur / épaisseur copiées
    aussi. Retourne les ctrls modifiés.
    """

    done = []
    pairs = set()

    for ctrl in _list(ctrls):
        side = shape_utilities.side_prefix(ctrl)
        other = shape_utilities.mirror_name(ctrl)

        if not side or not other or not cmds.objExists(other):
            continue

        source, target = (ctrl, other) if side == source_side else (other, ctrl)
        key = (shape_utilities.short_name(source), shape_utilities.short_name(target))

        if key in pairs:
            continue

        pairs.add(key)
        copy_shapes(source, [target], copy_style=copy_style)

        if world:
            shape_utilities.mirror_world_cvs(source, target)

        done.append(target)

    return done


# --------------------------------------------------
# TRANSFORM
# --------------------------------------------------

get_shapes_center = shape_utilities.shapes_center


def transform_shapes(ctrls=None, translate=(0, 0, 0), rotate=(0, 0, 0), scale=1.0, center_pivot=True):
    """Transforme les CVs des ctrls (pas le ctrl) ; rotate / scale autour du centre des shapes par défaut."""

    ctrls = _list(ctrls)

    for ctrl in ctrls:
        pivot = shape_utilities.shapes_center(ctrl) if center_pivot else (0.0, 0.0, 0.0)
        shape_utilities.control(ctrl).transform_shape(translate=translate, rotate=rotate, scale=scale, pivot=pivot)

    return ctrls
