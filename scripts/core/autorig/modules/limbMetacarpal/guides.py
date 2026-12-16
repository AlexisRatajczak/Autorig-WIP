# ====================================================================================================================
# METACARPAL - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'Metacarpal' module (same as the clavicle), ATTRIBUTES from attributes.json
#            (merged with limbClavicle/, simpleIk/ and base/ through 'extends').
#
# ====================================================================================================================

from pathlib import Path

from ..limbClavicle.guides import Guides as ClavicleGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(ClavicleGuides):

    MODULE_NAME = "Limb_Metacarpal"

    MODULE_DESCRIPTION = "Métacarpe : IK SC sous un ctrl FK, comme la clavicule."
    DEFAULT_NAME = "Metacarpal"

    # No corrective (the clavicle ones are removed from attributes.json).
    CORRECTIVE_LAYOUT = ()

    # Metacarpal base -> knuckle.
    AUTO_GUIDES = 2
    MAX_GUIDES = 2

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
