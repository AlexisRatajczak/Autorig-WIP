# ====================================================================================================================
# TWEAKER BASE - GUIDES
# ====================================================================================================================
#
#   Guides - 'Tweaker_Base' module (BaseGuides): root guide only. Its position / orientation place the joint, the
#            ctrl and the small NURBS the ctrl is attached to (normal = surfaceAxis of the guide). ATTRIBUTES from
#            attributes.json (merged with simpleBase/ through 'extends'). Base of the tweaker modules: subclass it.
#
# ====================================================================================================================

from pathlib import Path

from ..simpleBase.guides import Guides as BaseGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(BaseGuides):

    MODULE_NAME = "Tweaker_Base"

    MODULE_DESCRIPTION = (
        "Tweaker : un joint + ctrl attaché (follicule) à un petit NURBS créé et orienté sur le guide. "
        "Attribut 'attach' sur le ctrl pour switcher entre attaché ou non."
    )
    DEFAULT_NAME = "Tweaker"

    # Root guide only.
    AUTO_GUIDES = 1
    MAX_GUIDES = 1

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
