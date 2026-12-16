# ====================================================================================================================
# FACE EYE - BUILDER
# ====================================================================================================================
#
#   Builder - every step is inherited from eye.Builder (aim ctrl, aim group, FK eye ctrl, eye joint, matrix aim
#             constraint). Override here what is specific to the face eye.
#
# ====================================================================================================================

from ..eye import builder as eye_builder

from importlib import reload

reload(eye_builder)


class Builder(eye_builder.Builder):

    pass
