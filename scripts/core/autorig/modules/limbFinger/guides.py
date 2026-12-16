# ====================================================================================================================
# FINGER - GUIDES
# ====================================================================================================================
#
#   Guides - guide class of the 'Finger' module (LimbGuides), ATTRIBUTES from attributes.json
#            (merged with limb/ through 'extends', correctives through 'includes').
#            Correctives (CorrectiveGuidesMixin): in / out on every phalanx (every guide but the tip).
#
# ====================================================================================================================

from pathlib import Path

from ..limb.guides import Guides as LimbGuides
from ..correctiveBase.guides import CorrectiveGuidesMixin
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(CorrectiveGuidesMixin, LimbGuides):

    def get_corrective_layout(self, count=None):
        """in / out (curl, 'invertCurl' aware) on every phalanx: every guide but the tip."""

        count = len(self.guides) if count is None else count

        return [(position, "hinge_curl", ("in", "out")) for position in range(max(0, count - 1))]

    MODULE_NAME = "Limb_Finger"

    MODULE_DESCRIPTION = "Doigt, basé sur Limb."
    DEFAULT_NAME = "Finger"

    # Base, middle, distal, tip (+ Add Guide: one more phalanx).
    AUTO_GUIDES = 4
    MAX_GUIDES = 5

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)
