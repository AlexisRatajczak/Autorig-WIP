# ====================================================================================================================
# CLAVICLE - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'Clavicle' module (SimpleIkGuides), ATTRIBUTES from attributes.json
#            (merged with simpleIk/ and base/ through 'extends', correctives through 'includes').
#            Correctives (CorrectiveGuidesMixin): clavicle up.
#
# ====================================================================================================================

from pathlib import Path

from ..simpleIk.guides import Guides as SimpleIkGuides
from ..correctiveBase.guides import CorrectiveGuidesMixin
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(CorrectiveGuidesMixin, SimpleIkGuides):

    # (guide position, kind, directions): corrective_utilities.KINDS.
    CORRECTIVE_LAYOUT = (
        (0, "ball_leg", ("up",)),
    )

    MODULE_NAME = "Limb_Clavicle"

    MODULE_DESCRIPTION = "Clavicule, basée sur Simple_Ik."
    DEFAULT_NAME = "Clavicle"

    # Clavicle base -> shoulder.
    AUTO_GUIDES = 2
    MAX_GUIDES = 2

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
