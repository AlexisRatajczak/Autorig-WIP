# ====================================================================================================================
# FACE EYELIDS - BUILDER
# ====================================================================================================================
#
#   Builder - every step is inherited from faceBase.FaceBuilder (main joint, simple joints under it, ribbon on the
#             given NURBS with a ctrl + joint per segment). Override here what is specific to the eyelids.
#
# ====================================================================================================================

from ..faceBase import builder as face_builder

from importlib import reload

reload(face_builder)


class Builder(face_builder.FaceBuilder):

    pass
