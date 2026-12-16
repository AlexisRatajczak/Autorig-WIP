# ====================================================================================================================
# EYE - BUILDER
# ====================================================================================================================
#
#   Eye module: one eye joint (root guide) aiming at an aim ctrl (aim guide locator), MATRIX aim constraint
#   (cnstrMtx_utilities.AimCnstrMtx, aimMatrix node) with an up object chosen in the settings.
#
#       {prefix}_aim_ctrl           aim target, at the aim guide. Module root ctrl: MainBuild parents it under
#                                   the parent guide ctrl (head), space switch from spaceSwitchTargets.
#       {prefix}_aim_grp            at the eye, under the same parent as the aim ctrl, driven by the aim
#                                   constraint (offsetParentMatrix, maintain offset: no pop at build).
#           {prefix}_ctrl           FK eye ctrl under the aim group: rotation added on top of the aim.
#       {prefix}_jnt                eye joint, follows the FK ctrl (parent constraint of matrix).
#
#   The aim constraint is built in create_space_switches (MainBuild: once every ctrl has its final parent),
#   the aim group being moved under the final parent of the aim ctrl first.
#
#   Builder (simpleBase Builder)
#       DATA            get_aim_guide, get_up_object, get_aim_axes
#       CONTROLS        create_controls, create_aim_control, create_aim_group, get_module_root_control
#       AIM             create_space_switches, build_aim, lock_aim_control
#
# ====================================================================================================================

import maya.cmds as cmds
import maya.api.OpenMaya as om

from ..simpleBase import builder as base_builder
from ....utilities import ctrl_utilities
from ....utilities import cnstrMtx_utilities

from importlib import reload

reload(base_builder)
reload(ctrl_utilities)
reload(cnstrMtx_utilities)


class Builder(base_builder.Builder):

    CONTROL_SHAPE = "circle"
    AIM_CONTROL_COLOR_TYPE = "IK Main"

    def __init__(self, module, data, main):
        super().__init__(module, data, main)

        # Naming of the root guide (prefix property): {side}_{baseName}_{index:02d}.
        root_guide = self.get_root_guide()

        self.base_name, self.side, self.module_index = (
            self.main.get_guide_naming(root_guide) if root_guide else (data.get("baseName", "Eye"), "C", 0)
        )

        self.aim_control = None
        self.aim_group = None
        self.eye_control = None
        self.aim_constraint = None

    # ======================================================
    # DATA
    # ======================================================

    def get_aim_guide(self):
        """Aim guide locator ('aimGuide'), or None."""

        return self.get_message("aimGuide")

    def get_up_object(self):

        """
        Build driver of 'upObject': the joint (else ctrl) built from a guide, or the object itself.
        None (warning) when empty / missing: the aim then uses the world up.
        """

        node = self.get_message("upObject")

        if not node:
            cmds.warning(f"{self.prefix} : pas d'Up Object, la contrainte d'aim prend le up monde (Y).")
            return None

        driver = self.resolve_space_target(node)

        if not driver:
            cmds.warning(f"{self.prefix} : Up Object '{node}' introuvable au build, up monde (Y).")

        return driver

    def get_aim_axes(self):
        """(aim axis, up axis) of the eye ('aimAxis' / 'upAxis'), defaults +Z / +Y if parallel or null."""

        aim = self.get_vector_attribute("aimAxis", default=(0.0, 0.0, 1.0))
        up = self.get_vector_attribute("upAxis", default=(0.0, 1.0, 0.0))

        aim_vector, up_vector = om.MVector(aim), om.MVector(up)

        if aim_vector.length() < 1e-6 or up_vector.length() < 1e-6 or aim_vector.isParallel(up_vector):
            cmds.warning(f"{self.prefix} : Aim Axis / Up Axis invalides (nuls ou parallèles), +Z / +Y utilisés.")
            return (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)

        return tuple(aim), tuple(up)

    # ======================================================
    # CONTROLS
    # ======================================================

    def create_controls(self):

        """
        [aim ctrl, eye ctrl]: the aim ctrl first (module root ctrl for MainBuild), the aim group at the eye,
        the eye FK ctrl under it, and the eye joint constrained to the eye ctrl.
        """

        guide = self.get_root_guide()

        if not guide or not cmds.objExists(guide):
            return []

        base_name, side, index = self.main.get_guide_naming(guide)
        joint = f"{side}_{base_name}_{index:02d}_jnt"

        self.aim_control = self.create_aim_control(guide)
        self.aim_group = self.create_aim_group(guide)

        self.eye_control = self.create_control(guide, base_name, side, index, parent=self.aim_group)

        if cmds.objExists(joint):
            self.connect_control(self.eye_control, joint)

        return [control for control in (self.aim_control, self.eye_control) if control]

    def create_aim_control(self, guide):

        """'{prefix}_aim_ctrl' at the aim guide (its world orientation), offset baked under CTRL_grp."""

        aim_guide = self.get_aim_guide()

        if not aim_guide:
            cmds.warning(f"{self.prefix} : pas de guide d'aim ('aimGuide'), aucun ctrl d'aim.")
            return None

        shape = self.data.get("aimCtrlShape") or "target"

        control = ctrl_utilities.Control(
            f"{self.prefix}_aim_ctrl",
            shape=shape,
            size=self.get_float("aimCtrlSize", 1.0),
            color=self.main.get_color(self.data.get("side"), self.AIM_CONTROL_COLOR_TYPE)
        )
        control.create()

        cmds.matchTransform(control.name, aim_guide, position=True, rotation=True)

        self.create_control_offset(control, parent=self.get_controls_group())

        return control.name

    def lock_aim_control(self):
        """Aim ctrl: translate only (rotate / scale locked and hidden). After MainBuild re-baked it."""

        if not self.aim_control or not cmds.objExists(self.aim_control):
            return

        for attr in ("rx", "ry", "rz", "sx", "sy", "sz"):
            cmds.setAttr(f"{self.aim_control}.{attr}", lock=True, keyable=False, channelBox=False)

    def create_aim_group(self, guide):

        """'{prefix}_aim_grp' matched on the eye guide (position + rotation), under CTRL_grp for now."""

        group = cmds.group(empty=True, name=f"{self.prefix}_aim_grp")

        controls_group = self.get_controls_group()

        if controls_group:
            group = cmds.parent(group, controls_group)[0]

        cmds.matchTransform(group, guide, position=True, rotation=True)

        ctrl_utilities.Control(group).transfer_offset_parent_matrix()

        return group

    def get_module_root_control(self):
        """Aim ctrl: MainBuild parents it under the parent guide ctrl (the aim group follows in build_aim)."""

        return self.aim_control or super().get_module_root_control()

    # ======================================================
    # AIM
    # ======================================================

    def create_space_switches(self):

        """Space switch of the aim ctrl (spaceSwitchTargets), then the aim constraint (final parents known)."""

        if self.aim_control:
            self.create_space_switch(self.aim_control)

        self.build_aim()

    def build_aim(self):

        """
        Aim group moved under the final parent of the aim ctrl (its offset group, else itself), world pose
        kept and re-baked, then AimCnstrMtx: aim axis -> aim ctrl, up axis -> up object (or world up),
        maintain offset (the eye keeps its guide orientation at build), output in its offsetParentMatrix.
        """

        if not self.aim_control or not self.aim_group or not cmds.objExists(self.aim_group):
            return None

        offset = self.main.get_offset_group(self.aim_control)
        node = offset if offset and cmds.objExists(offset) else self.aim_control

        parent = (cmds.listRelatives(node, parent=True, fullPath=True) or [None])[0]
        current = (cmds.listRelatives(self.aim_group, parent=True, fullPath=True) or [None])[0]

        if parent and parent != current:
            world_matrix = cmds.xform(self.aim_group, query=True, worldSpace=True, matrix=True)

            self.aim_group = cmds.parent(self.aim_group, parent, relative=True)[0]
            cmds.xform(self.aim_group, worldSpace=True, matrix=world_matrix)

            ctrl_utilities.Control(self.aim_group).transfer_offset_parent_matrix()

        aim_axis, up_axis = self.get_aim_axes()

        self.aim_constraint = cnstrMtx_utilities.AimCnstrMtx(
            self.aim_group,
            self.aim_control,
            worldUpObject=self.get_up_object(),
            mo=True,
            dcmpMtx=False,
            aimVector=aim_axis,
            upVector=up_axis
        )

        self.lock_aim_control()

        return self.aim_constraint
