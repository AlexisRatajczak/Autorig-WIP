# ====================================================================================================================
# EYE - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'Eye' module (BaseGuides), ATTRIBUTES from attributes.json (merged with
#            simpleBase/ through 'extends').
#
#       root guide      the eye joint (center of the eye, its orientation = the eye joint orientation)
#       aim guide       locator '{module}_aim_PIVOT' under the root, in front of the eye: position of the
#                       aim ctrl (data node message 'aimGuide'), mirrored / duplicated with the module
#       up object       any object chosen in the settings (message 'upObject'): up of the aim constraint
#
# ====================================================================================================================

from pathlib import Path

from ..simpleBase.guides import Guides as BaseGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(BaseGuides):

    MODULE_NAME = "Eye"

    MODULE_DESCRIPTION = (
        "Œil : un joint (guide root) qui vise un ctrl d'aim (locator guide devant l'œil), contrainte d'aim "
        "de matrix avec un up object au choix, ctrl FK de l'œil par-dessus."
    )
    DEFAULT_NAME = "Eye"

    # Only the root guide (eye joint): no chain.
    AUTO_GUIDES = 1
    MAX_GUIDES = 1

    # Aim target locator, in front of the eye (root space, +Z).
    PIVOT_GUIDES = {
        "aimGuide": ("aim", (0, 0, 10)),
    }

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
