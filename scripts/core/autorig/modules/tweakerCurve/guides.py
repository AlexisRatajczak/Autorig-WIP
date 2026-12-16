# ====================================================================================================================
# TWEAKER CURVE - GUIDES
# ====================================================================================================================
#
#   Guides - 'Tweaker_Curve' module (tweakerBase Guides): a root guide (the main ctrl / joint) and the driver guides,
#            as an FK chain (root > 01 > 02 > ...), in order along the curve. Each driver guide: a tweaker
#            (ctrl + joint attached to a small NURBS) driving the spline IK curve. "+ Add Guide": a new driver
#            under the last one, GUIDE_SPACING further (direction of the last two drivers, root X for the first ones).
#
# ====================================================================================================================

from pathlib import Path

import maya.cmds as cmds
import maya.api.OpenMaya as om

from ..tweakerBase.guides import Guides as TweakerGuides
from ..ui_schema import attribute_defs, load_ui_settings

_MODULE_DIR = Path(__file__).resolve().parent


class Guides(TweakerGuides):

    MODULE_NAME = "Tweaker_Curve"

    MODULE_DESCRIPTION = (
        "Courbe de tweakers : un tweaker (ctrl + joint attaché à un petit NURBS) par guide pilote une courbe de "
        "spline IK ; des ctrls + joints suivent la chaîne IK (ils suivent les NURBS quand les tweakers sont attachés)."
    )
    DEFAULT_NAME = "TweakerCurve"

    # Root + 4 drivers at creation, no limit.
    AUTO_GUIDES = 5
    MAX_GUIDES = None

    # Distance between two driver guides (local X of the root).
    GUIDE_SPACING = 1.0

    ATTRIBUTES = attribute_defs(load_ui_settings(_MODULE_DIR), MODULE_NAME, DEFAULT_NAME)

    def add_guide(self, offset=None):

        """
        A driver guide at the end of the FK chain (base add_guide: under the last guide): GUIDE_SPACING further in
        the world direction of the last two drivers (root X for the first ones), given as a local offset in the last
        guide. The first driver sits on the root.
        """

        drivers = [guide for guide in self.guides if guide != self.root]

        if offset is None:

            if not drivers:
                translate = (0.0, 0.0, 0.0)
            else:
                last = om.MPoint(cmds.xform(drivers[-1], query=True, worldSpace=True, translation=True))

                if len(drivers) > 1:
                    direction = last - om.MPoint(cmds.xform(drivers[-2], query=True, worldSpace=True, translation=True))
                else:
                    direction = om.MVector(cmds.xform(self.root, query=True, worldSpace=True, matrix=True)[0:3])

                if direction.length() < 1e-6:
                    direction = om.MVector(cmds.xform(self.root, query=True, worldSpace=True, matrix=True)[0:3])

                target = last + direction.normal() * self.GUIDE_SPACING
                local = target * om.MMatrix(cmds.getAttr(f"{drivers[-1]}.worldInverseMatrix[0]"))

                translate = (local.x, local.y, local.z)

            offset = {"translate": translate}

        return super().add_guide(offset=offset)
