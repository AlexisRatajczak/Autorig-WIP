# ====================================================================================================================
# FACE LIPS - GUIDES
# ====================================================================================================================
#
#   Guides - 'Face_Lips' module (FaceGuides): one lip per module (upperLip, then a duplicate renamed lowerLip): root
#            guide = the lip parent, simple guides under it (one joint + ctrl each), ribbon on a given NURBS
#            (faceSurface). ATTRIBUTES from attributes.json (merged with faceBase/ through 'extends').
#
# ====================================================================================================================

from pathlib import Path

from ..faceBase.guides import FaceGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(FaceGuides):

    MODULE_NAME = "Face_Lips"

    MODULE_DESCRIPTION = (
        "Lèvre (une par module : upperLip, lowerLip) : un joint + ctrl principal, des joints + ctrls simples sous "
        "lui, et un ruban sur la NURBS donnée avec un ctrl + joint sur chaque segment."
    )
    DEFAULT_NAME = "upperLip"

    GUIDE_SPACING = 1.0

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)

    def guide_labels(self, extra=0):

        """
        R_corner, R_{part}, mid, L_{part}, L_corner (-X -> +X; {part}: upper, or lower when the module name
        contains 'lower'). The side prefix gives the joints / ctrls their side (L_upperLip_00_corner_jnt). Each
        addition adds a pair: R_{part}02 between R_corner and R_{part}, L_{part}02 between L_{part} and L_corner.
        """

        part = self.face_part()

        right = [f"R_{part}{i:02d}" for i in range(extra + 1, 1, -1)] + [f"R_{part}"]
        left = [f"L_{part}"] + [f"L_{part}{i:02d}" for i in range(2, extra + 2)]

        return ["R_corner"] + right + ["mid"] + left + ["L_corner"]
