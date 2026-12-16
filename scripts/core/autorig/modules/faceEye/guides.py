# ====================================================================================================================
# FACE EYE - GUIDES
# ====================================================================================================================
#
#   Guides - 'Face_Eye' module: the Eye module (eye joint on the root guide aiming at an aim ctrl, aim guide locator
#            in front of the eye, up object) in the face module family. ATTRIBUTES from attributes.json (merged with
#            eye/ through 'extends').
#
# ====================================================================================================================

from pathlib import Path

from ..eye.guides import Guides as EyeGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(EyeGuides):

    MODULE_NAME = "Face_Eye"

    MODULE_DESCRIPTION = (
        "Œil du visage : joint de l'œil (guide root) qui vise un ctrl d'aim devant l'œil (contrainte d'aim de "
        "matrix, up object au choix), ctrl FK de l'œil par-dessus."
    )
    DEFAULT_NAME = "Eye"

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
