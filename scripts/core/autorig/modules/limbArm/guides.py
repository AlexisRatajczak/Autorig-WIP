# ====================================================================================================================
# ARM - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'Arm' module (LimbGuides), ATTRIBUTES from attributes.json
#            (merged with limb/ through 'extends', correctives through 'includes').
#            Correctives (CorrectiveGuidesMixin): shoulder in / out / up / down, elbow in / out, wrist in / out / up /
#            down.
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
        (0, "ball_arm", ("in", "out", "up", "down")),
        (1, "hinge_flex", ("in", "out")),
        (2, "ball_arm", ("in", "out", "up", "down")),
    )

    MODULE_NAME = "Limb_Arm"

    MODULE_DESCRIPTION = "Bras IK / FK (épaule, coude, poignet), basé sur Limb."
    DEFAULT_NAME = "Arm"

    # Guides inherited from limb: shoulder, elbow, wrist.

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
