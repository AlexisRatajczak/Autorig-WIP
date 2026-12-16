# ====================================================================================================================
# FACE EYELIDS - GUIDES
# ====================================================================================================================
#
#   Guides - 'Face_Eyelids' module (FaceGuides): one lid per module (upperLid, then a duplicate renamed lowerLid):
#            root guide = the lid parent, simple guides under it (one joint + ctrl each), ribbon on a given NURBS
#            (faceSurface). ATTRIBUTES from attributes.json (merged with faceBase/ through 'extends').
#
# ====================================================================================================================

from pathlib import Path

from ..faceBase.guides import FaceGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(FaceGuides):

    MODULE_NAME = "Face_Eyelids"

    MODULE_DESCRIPTION = (
        "Paupière (une par module : upperLid, lowerLid) : un joint + ctrl principal, des joints + ctrls simples "
        "sous lui, et un ruban sur la NURBS donnée avec un ctrl + joint sur chaque segment."
    )
    DEFAULT_NAME = "upperLid"

    GUIDE_SPACING = 0.5

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)

    def guide_labels(self, extra=0):

        """
        cornerIn, {part}In, mid, {part}Out, cornerOut ({part}: upper, or lower when the module name contains
        'lower'). Each addition adds a pair: {part}In02 between cornerIn and {part}In, {part}Out02 between
        {part}Out and cornerOut (then 03 next to the corners...).
        """

        part = self.face_part()

        inner = [f"{part}In{i:02d}" for i in range(extra + 1, 1, -1)] + [f"{part}In"]
        outer = [f"{part}Out"] + [f"{part}Out{i:02d}" for i in range(2, extra + 2)]

        return ["cornerIn"] + inner + ["mid"] + outer + ["cornerOut"]
