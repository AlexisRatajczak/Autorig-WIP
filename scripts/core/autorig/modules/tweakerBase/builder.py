# ====================================================================================================================
# TWEAKER BASE - BUILDER
# ====================================================================================================================
#
#   Builder - 'Tweaker_Base' build (simpleBase Builder): one joint + one ctrl on the root guide, the ctrl attached to a
#             small NURBS created on the guide through a follicle, with an 'attach' switch on the ctrl.
#
#   JOINT       {prefix}_jnt                exact guide orientation, driven by the ctrl (connect_control)
#   CONTROLS    {prefix}_offset             module root (MainBuild parents it, space switch on it)
#                 {prefix}_follow_grp       offsetParentMatrix = blendMatrix(rest, follicle) weighted by ctrl.attach
#                   {prefix}_ctrl           drives the joint
#   SETUP (module setup group in MISC)
#       {prefix}_surfaces_grp
#         {prefix}_tweaker_srf              square NURBS (surfaceSize) on the guide, normal = guide surfaceAxis, frozen,
#                                           no matrix constraint: static in world (to skin / wrap / blendShape)
#       {prefix}_follicles_grp
#         {prefix}_fol                      follicle at the surface center (uv 0.5), inheritsTransform off
#
#   ctrl.attach (0 - 1, default from the 'attach' setting): 1 = the ctrl follows the follicle (the surface deformed
#   by a blendShape / skin / wrap), 0 = it stays under its offset (module parent).
#
#   Builder (simpleBase Builder)
#       OPTIONS         get_joint_orientation, offset_group, no_ctrl, simple_connection, get_surface_axis,
#                       get_attach_default
#       CONTROLS        create_controls, create_follow_group
#       SETUP           create_setup, attach_tweaker (surface + follicle + attach switch of any ctrl with a follow
#                       group: reused by tweakerCurve), get_tweaker_group (surfaces / follicles groups),
#                       create_tweaker_surface, create_tweaker_follicle,
#                       attach_to_follicle
#
# ====================================================================================================================

import maya.cmds as cmds

from ..simpleBase import builder as simpleBase_builder
from ....utilities import cnstrMtx_utilities
from ....utilities import ribbon_utilities
from ....utilities import attribute_utilities

from importlib import reload

reload(simpleBase_builder)
reload(cnstrMtx_utilities)
reload(ribbon_utilities)
reload(attribute_utilities)


class Builder(simpleBase_builder.Builder):

    CONTROL_SHAPE = "sphere"
    CONTROL_COLOR_TYPE = "Tweaker Main"

    # Ctrl switch: 1 = follows the follicle, 0 = stays under its offset.
    ATTACH_ATTR = "attach"
    ATTACH_SEPARATOR = "TWEAKER"

    SURFACE_AXES = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}

    def __init__(self, module, data, main):

        super().__init__(module, data, main)

        self.control = None
        self.offset = None
        self.follow_group = None

        self.surface = None
        self.follicle = None
        self.attach_blend = None
        self.attach_plug = None

    @property
    def prefix(self):
        """{side}_{baseName}_{index:02d} of the root guide (the ctrl / joint naming)."""

        guide = self.get_root_guide()

        if not guide:
            return f"{(self.data.get('side') or 'Center')[0]}_{self.data.get('baseName', 'Tweaker')}_00"

        base_name, side, index = self.main.get_guide_naming(guide)

        return f"{side}_{base_name}_{index:02d}"

    # ======================================================
    # OPTIONS
    # ======================================================

    def get_joint_orientation(self):
        """The joint takes the exact guide orientation (same frame as the ctrl and the surface)."""
        return "Guides"

    def offset_group(self):
        """Always an offset group: MainBuild parents it, the follow group goes between it and the ctrl."""
        return True

    def no_ctrl(self):
        return False

    def simple_connection(self):
        """Never direct channels: the joint must follow the ctrl world matrix (follow group included)."""
        return False

    def get_surface_axis(self):
        """Local axis of the guide giving the surface normal ('surfaceAxis', Z by default)."""

        value = self.data.get("surfaceAxis")

        if isinstance(value, int) and 0 <= value < 3:
            value = "XYZ"[value]

        return value if value in self.SURFACE_AXES else "Z"

    def get_attach_default(self):
        """Default value of ctrl.attach ('attach' setting, on by default)."""

        value = self.data.get(self.ATTACH_ATTR)

        return 1.0 if value is None else float(bool(value))

    # ======================================================
    # CONTROLS
    # ======================================================

    def create_controls(self):

        """'{prefix}_ctrl' on the root guide under its offset group, a follow group inserted between them, driving the joint."""

        guide = self.get_root_guide()

        if not guide or not cmds.objExists(guide) or not self.joints:
            return []

        base_name, side, index = self.main.get_guide_naming(guide)

        self.control = self.create_control(guide, base_name, side, index)
        self.offset = self.main.get_offset_group(self.control)
        self.follow_group = self.create_follow_group(self.control)

        self.connect_control(self.control, self.joints[0].name)

        return [self.control]

    def create_follow_group(self, control):

        """'{name}_follow_grp' under the ctrl offset (identity), the ctrl under it (local transform kept)."""

        base = control[: -len("_ctrl")] if control.endswith("_ctrl") else control
        offset = self.main.get_offset_group(control)
        parent = offset if offset and cmds.objExists(offset) else None

        group = cmds.group(empty=True, name=f"{base}_follow_grp", parent=parent) if parent else cmds.group(empty=True, name=f"{base}_follow_grp")

        if not parent:
            cmds.xform(group, worldSpace=True, matrix=cmds.xform(control, query=True, worldSpace=True, matrix=True))

        cmds.parent(control, group, relative=True)

        return group

    # ======================================================
    # SETUP
    # ======================================================

    def create_setup(self):

        """Small surface on the guide, follicle at its center, follow group attached to it (ctrl.attach switch)."""

        if not self.control or not self.follow_group:
            return []

        self.surface, self.follicle, self.attach_blend = self.attach_tweaker(
            self.control, self.follow_group, self.get_root_guide(), self.prefix
        )

        return [self.surface, self.follicle]

    def attach_tweaker(self, control, follow_group, guide, name):

        """
        Full tweaker attach of 'control' (any module ctrl with an offset group + follow group, create_follow_group):
        '{name}_tweaker_srf' on 'guide', '{name}_fol' at its center, 'follow_group' blended on the follicle by
        control.attach. Returns (surface, follicle, blendMatrix).
        """

        surface = self.create_tweaker_surface(guide, name)
        follicle = self.create_tweaker_follicle(surface, name)
        blend = self.attach_to_follicle(control, follow_group, follicle, name)

        return surface, follicle, blend

    def get_tweaker_group(self, kind):

        """
        '{prefix}_{kind}_grp' ('surfaces' / 'follicles') in the module setup group (MISC), created on first call
        and cached. Returns its name.
        """

        cache = self.__dict__.setdefault("_tweaker_groups", {})
        group = cache.get(kind)

        if group and cmds.objExists(group):
            return group

        group = cmds.group(empty=True, name=f"{self.prefix}_{kind}_grp")
        group = self.parent_to_setup(group)

        cache[kind] = group

        return group

    def create_tweaker_surface(self, guide, name):

        """
        '{name}_tweaker_srf': square NURBS (surfaceSize, 1 patch, degree 3) at 'guide', its normal on the guide
        surfaceAxis, frozen (CVs in world), hidden, in '{prefix}_surfaces_grp'. No matrix constraint: static,
        to skin / wrap / blendShape on the face.
        """

        size = self.get_float("surfaceSize", 1.0)

        surface = cmds.nurbsPlane(
            name=f"{name}_tweaker_srf",
            axis=self.SURFACE_AXES[self.get_surface_axis()],
            width=size,
            lengthRatio=1.0,
            patchesU=1,
            patchesV=1,
            degree=3,
            constructionHistory=False,
        )[0]

        cmds.matchTransform(surface, guide, position=True, rotation=True)
        cmds.makeIdentity(surface, apply=True, translate=True, rotate=True, scale=True)

        cmds.setAttr(f"{surface}.visibility", 0)

        surface = self.parent_to_setup(surface, self.get_tweaker_group("surfaces"))

        return surface

    def create_tweaker_follicle(self, surface, name):

        """'{name}_fol' at the surface center (uv 0.5, the guide position), world space (inheritsTransform off)."""

        follicle = ribbon_utilities.create_follicle(surface, 0.5, 0.5, f"{name}_fol")

        follicle = self.parent_to_setup(follicle, self.get_tweaker_group("follicles"))

        cmds.setAttr(f"{follicle}.inheritsTransform", 0)
        cmds.setAttr(f"{follicle}.visibility", 0)

        return follicle

    def attach_to_follicle(self, control, follow_group, follicle, name):

        """
        'follow_group' on 'follicle' (ParentCnstrMtx, maintain offset, no scale), blended with its rest matrix by
        control.attach (blendMatrix '{name}_attach_bm': 0 = rest under the offset, 1 = follicle) into its
        offsetParentMatrix. Returns the blendMatrix.
        """

        constraint = cnstrMtx_utilities.ParentCnstrMtx(follow_group, follicle, mo=True, dcmpMtx=False, scale=False)

        rest = constraint.target_data["offsetParentMatrix"]

        blend = cmds.createNode("blendMatrix", name=f"{name}_attach_bm")
        cmds.setAttr(f"{blend}.inputMatrix", rest, type="matrix")
        cmds.connectAttr(constraint.outMatrix, f"{blend}.target[0].targetMatrix", force=True)

        attribute_utilities.add_separator(control, self.ATTACH_SEPARATOR)

        plug = attribute_utilities.add_attribute(
            control, self.ATTACH_ATTR, attr_type="double", default=self.get_attach_default(),
            minimum=0.0, maximum=1.0, keyable=True,
        )

        cmds.setAttr(plug, self.get_attach_default())
        cmds.connectAttr(plug, f"{blend}.target[0].weight", force=True)

        cmds.connectAttr(f"{blend}.outputMatrix", f"{follow_group}.offsetParentMatrix", force=True)

        return blend
