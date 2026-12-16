# ====================================================================================================================
# LEGBIPED - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'legBiped' module (LimbGuides), ATTRIBUTES from attributes.json
#            (merged with limb/ through 'extends', correctives through 'includes').
#            Correctives (CorrectiveGuidesMixin): hip in / out / front / back, knee front / back, ankle in / out /
#            front / back.
#
# ====================================================================================================================

from pathlib import Path

from ..limb.guides import Guides as LimbGuides
from ..correctiveBase.guides import CorrectiveGuidesMixin
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(CorrectiveGuidesMixin, LimbGuides):

    # (guide position, kind, directions): corrective_utilities.KINDS.
    CORRECTIVE_LAYOUT = (
        (0, "ball_leg", ("in", "out", "front", "back")),
        (1, "hinge_world", ("front", "back")),
        (2, "ball_leg", ("in", "out", "front", "back")),
    )

    MODULE_NAME = "Limb_LegBiped"

    MODULE_DESCRIPTION = "Jambe bipède IK / FK, basée sur Limb."
    DEFAULT_NAME = "LegBiped"

    # Guides inherited from limb: hip, knee, ankle.

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
