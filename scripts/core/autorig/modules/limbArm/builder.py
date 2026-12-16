# ====================================================================================================================
# ARM BUILDER
# ====================================================================================================================
#
#   Builder - limb shoulder -> elbow -> wrist: every step is inherited from limb.Builder. Override here what is specific.
#             Correctives (correctiveBase.CorrectiveMixin, 'correctives' setting): after the connect pass.
#
# ====================================================================================================================

from ..correctiveBase import builder as corrective_builder
from ..limb import builder as limb_builder

from importlib import reload

reload(corrective_builder)
reload(limb_builder)


class Builder(corrective_builder.CorrectiveMixin, limb_builder.Builder):

    # Joint labels: shoulder, elbow, wrist.
    JOINT_TYPES = ("Shoulder", "Elbow", "Hand")

    # Elbow flexion extreme corrective pose (pivot 70).
    CORRECTIVE_EXTREME_POSES = {1: (("in", 140.0),)}
