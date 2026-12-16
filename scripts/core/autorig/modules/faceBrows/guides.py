# ====================================================================================================================
# FACE BROWS - GUIDES
# ====================================================================================================================
#
#   Guides - 'Face_Brows' module (FaceGuides): root guide = main brow parent (mainBrow), simple guides under it
#            (one joint + ctrl each), ribbon on a given NURBS (faceSurface). ATTRIBUTES from attributes.json
#            (merged with faceBase/ through 'extends').
#
# ====================================================================================================================

from pathlib import Path

from ..faceBase.guides import FaceGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(FaceGuides):

    MODULE_NAME = "Face_Brows"

    MODULE_DESCRIPTION = (
        "Sourcil : un joint + ctrl principal (mainBrow), des joints + ctrls simples sous lui, et un ruban sur la "
        "NURBS donnée avec un ctrl + joint sur chaque segment."
    )
    DEFAULT_NAME = "mainBrow"

    GUIDE_SPACING = 1.0

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)

    def guide_labels(self, extra=0):
        """in, mid01 .. mid{extra + 1}, out: each addition is a new mid between the last mid and 'out'."""

        return ["in"] + [f"mid{i:02d}" for i in range(1, extra + 2)] + ["out"]
