# ====================================================================================================================
# TWEAKER CURVE - BUILDER
# ====================================================================================================================
#
#   Builder - 'Tweaker_Curve' build (tweakerBase Builder): a tweaker per driver guide (ctrl + joint attached to a
#             small NURBS, ctrl.attach switch) drives a spline IK curve; a ctrl + joint follows each IK joint.
#
#   JOINTS (under the main joint)
#       main        {prefix}_jnt                root guide, driven by the main ctrl, joints[0]
#       driver      {prefix}_{i}_jnt            one per driver guide (guide orientation), driven by its tweaker ctrl;
#                                               the curve CVs follow them (not in the skin set), flat under main
#       tweak       {prefix}_tweak{i}_jnt       one per IK joint, driven by its curve ctrl: the skin joints, as a
#                                               chain main > tweak00 > tweak01 > ... (segmentScaleCompensate off)
#   CONTROLS
#       main        {prefix}_ctrl               module root ctrl (MainBuild parents it), parent of every module ctrl
#       driver      {prefix}_{i}_offset > {prefix}_{i}_follow_grp > {prefix}_{i}_ctrl
#                                               tweaker (tweakerBase.attach_tweaker): the follow group goes on the
#                                               follicle of '{prefix}_{i}_tweaker_srf' by ctrl.attach
#       curve       {prefix}_tweak{i}_follow_grp > _tentacle_grp > _offset > {prefix}_tweak{i}_ctrl > _fk_pivot
#                                               attached to the curve (IK joint i) AND a secondary FK chain: the
#                                               follow group = IK joint i relative to IK joint i-1, applied in the
#                                               frame of ctrl i-1 (fk_pivot). tentacle_grp: rotate from the tentacle
#                                               attributes of the main ctrl (twist, bend, curl, wave)
#   SETUP (module setup group in MISC)
#       {prefix}_crv                            EP curve through the driver guides, world space, its CVs driven by
#                                               the driver joints with the exact EP interpolation weights
#                                               (drive_curve: passes exactly through every driver)
#                                               The LAST driver is an IK ctrl only: it shapes the end of the curve,
#                                               the IK / FK chain stops at the PENULTIMATE driver (more control)
#       {prefix}_ik{i}_jnt                      spline IK chain (ikJointCount joints, even along the curve up to the
#                                               penultimate driver, aim X,
#                                               up Y = root guide Y), {prefix}_ikh (root on curve, twist from the
#                                               first / last driver joints), stretch / squash (main ctrl 'stretch'
#                                               / 'squash' attributes, defaults curveStretch / curveSquash)
#       tweakers surfaces / follicles           {prefix}_{i}_tweaker_srf, {prefix}_{i}_fol
#
#   Builder (tweakerBase Builder)
#       DATA            get_driver_guides, get_up_vector
#       JOINTS          build_joints, create_guide_joint, create_tweak_joints, get_skin_joints
#       CURVE / IK      create_curve, get_curve_samples, create_ik_chain, create_ik_handle, setup_ik_twist,
#                       setup_ik_stretch
#       CONTROLS        create_controls, create_main_control, create_driver_controls, create_tweak_controls,
#                       connect_fk_follow, create_matrix_control
#       TENTACLE        TENTACLE_ATTRIBUTES, create_tentacle_attributes
#       SETUP           create_setup (tweakers attach, curve, stretch), get_curve_weights, drive_curve
#
# ====================================================================================================================

import maya.cmds as cmds
import maya.api.OpenMaya as om

from ..tweakerBase import builder as tweaker_builder
from ....utilities import joint_utilities
from ....utilities import ctrl_utilities
from ....utilities import cnstrMtx_utilities
from ....utilities import attribute_utilities

from importlib import reload

reload(tweaker_builder)
reload(joint_utilities)
reload(ctrl_utilities)
reload(cnstrMtx_utilities)
reload(attribute_utilities)


class Builder(tweaker_builder.Builder):

    # Joints driving a curve / skinned: kept positive (only the ctrls are mirrored).
    MIRROR_JOINTS = False

    # Tweaker ctrls (one per driver guide): CONTROL_SHAPE / CONTROL_COLOR_TYPE of tweakerBase.
    MAIN_CONTROL_COLOR_TYPE = "FK Main"
    TWEAK_CONTROL_COLOR_TYPE = "Tweaker Secondary"

    TWEAK_NAME = "tweak"
    IK_NAME = "ik"

    def __init__(self, module, data, main):

        super().__init__(module, data, main)

        self.main_joint = None
        self.driver_joints = []
        self.tweak_joints = []

        self.main_control = None
        self.driver_controls = []
        self.driver_follow_groups = []
        self.tweak_controls = []
        self.tentacle_groups = []

        self.curve = None
        self.ik_joints = []
        self.ik_handle = None
        self.curve_info = None
        self.chain_end_parameter = None

        self.surfaces = []
        self.follicles = []

    # ======================================================
    # DATA
    # ======================================================

    def get_driver_guides(self):
        """Module guides after the root (one tweaker each), in order along the curve."""

        return [guide for guide in list(self.data.get("guides") or {})[1:] if cmds.objExists(guide)]

    def get_up_vector(self):
        """World Y axis of the root guide (up of the IK chain), normalized."""

        matrix = cmds.xform(self.get_root_guide(), query=True, worldSpace=True, matrix=True)

        return om.MVector(matrix[4:7]).normal()

    # ======================================================
    # JOINTS
    # ======================================================

    def build_joints(self, suffix="jnt"):

        """
        Main joint (root guide), a driver joint per driver guide (under it), the curve through the driver guides,
        the spline IK chain on it (setup group) and a tweak joint per IK joint (under the main joint).
        self.joints = [main] + drivers + tweaks.
        """

        guides = list((self.data.get("guides") or {}).keys())

        if not guides:
            self.joints = []
            return self.joints

        self.main_joint = self.create_guide_joint(guides[0])
        self.driver_joints = [self.create_guide_joint(guide, parent=self.main_joint.name) for guide in self.get_driver_guides()]

        self.tweak_joints = []

        if len(self.driver_joints) < 2:
            cmds.warning(f"{self.prefix} : il faut au moins 2 guides pilotes pour la courbe.")
        else:
            self.create_curve()
            self.create_ik_chain()
            self.create_ik_handle()
            self.create_tweak_joints()

        self.joints = [self.main_joint] + self.driver_joints + self.tweak_joints

        return self.joints

    def create_guide_joint(self, guide, parent=None):

        """Joint named after 'guide' (get_guide_naming), on its position and orientation, under 'parent', baked."""

        base_name, side, index = self.main.get_guide_naming(guide)

        joint = joint_utilities.Joint({"baseName": base_name, "side": side, "parent": parent, "index": index, "guide": guide})

        joint.create_joint()
        joint.match_transform(matchRot=True)
        joint.rename(baseName=base_name, side=side, index=index)
        joint.freeze_transform()

        return joint

    def create_tweak_joints(self):

        """
        '{prefix}_tweak{i}_jnt' on each IK joint frame, baked, as a chain (outliner: main > tweak00 > tweak01 > ...).
        Each joint is still driven in world by its ctrl (the matrix constraint reads its DAG parent live);
        segmentScaleCompensate off: the squash scale of a joint must not be cancelled on its child.
        """

        base_name = self.prefix.split("_", 1)[1].rsplit("_", 1)[0]

        self.tweak_joints = []
        parent = self.main_joint.name

        for i, ik_joint in enumerate(self.ik_joints):

            joint = joint_utilities.Joint({"baseName": base_name, "side": self.prefix[0], "parent": parent, "index": i})

            joint.name = f"{self.prefix}_{self.TWEAK_NAME}{i:02d}_jnt"
            joint.create_joint()

            cmds.xform(joint.name, worldSpace=True, matrix=cmds.xform(ik_joint, query=True, worldSpace=True, matrix=True))

            joint.freeze_transform()
            cmds.setAttr(f"{joint.name}.segmentScaleCompensate", 0)

            self.tweak_joints.append(joint)
            parent = joint.name

        return self.tweak_joints

    def get_skin_joints(self):
        """Mesh skin joints: the tweak joints (else the driver joints, else the main joint)."""

        if self.tweak_joints:
            return list(self.tweak_joints)

        return list(self.driver_joints) or ([self.main_joint] if self.main_joint else [])

    # ======================================================
    # CURVE / IK
    # ======================================================

    def create_curve(self):

        """'{prefix}_crv': EP curve through the driver guides (degree 3, 1 with 2 guides), hidden, world space, in setup."""

        points = [cmds.xform(guide, query=True, worldSpace=True, translation=True) for guide in self.get_driver_guides()]

        curve = cmds.curve(editPoint=points, degree=min(3, len(points) - 1), name=f"{self.prefix}_crv")

        shape = cmds.listRelatives(curve, shapes=True, fullPath=True)[0]
        cmds.rename(shape, f"{self.prefix}_crvShape")

        cmds.setAttr(f"{curve}.visibility", 0)

        curve = self.parent_to_setup(curve)
        cmds.setAttr(f"{curve}.inheritsTransform", 0)

        self.curve = curve

        return curve

    def get_chain_end_index(self):

        """
        Index of the driver where the IK / FK chain ends: the penultimate one. The last driver is an IK ctrl only:
        it shapes the end of the curve (tangent, extra control) but has no chain after the previous one. With only
        2 drivers: the last one.
        """

        count = len(self.driver_joints) or len(self.get_driver_guides())

        return count - 2 if count >= 3 else count - 1

    def get_curve_fn(self):
        """MFnNurbsCurve of the curve shape."""

        selection = om.MSelectionList()
        selection.add(self.curve)

        return om.MFnNurbsCurve(selection.getDagPath(0).extendToShape())

    def get_chain_end_parameter(self):
        """Curve parameter of the chain end: closest point to the chain end driver guide (get_chain_end_index)."""

        guide = self.get_driver_guides()[self.get_chain_end_index()]
        point = om.MPoint(cmds.xform(guide, query=True, worldSpace=True, translation=True))

        return self.get_curve_fn().closestPoint(point, space=om.MSpace.kWorld)[1]

    def get_curve_samples(self, count):
        """'count' world positions evenly spread along the curve length, from its start to the chain end parameter."""

        curve_fn = self.get_curve_fn()

        self.chain_end_parameter = self.get_chain_end_parameter()
        length = curve_fn.findLengthFromParam(self.chain_end_parameter)

        positions = []

        for i in range(count):
            parameter = curve_fn.findParamFromLength(length * i / (count - 1))
            point = curve_fn.getPointAtParam(parameter, om.MSpace.kWorld)
            positions.append((point.x, point.y, point.z))

        return positions

    def create_ik_chain(self):

        """
        '{prefix}_ik{i}_jnt' chain (ikJointCount) evenly along the curve: aim X to the next joint, up Y on the root
        guide Y (last joint: previous orientation), rotations in jointOrient, root in the setup group.
        """

        count = max(2, self.get_int("ikJointCount", 7))
        up = self.get_up_vector()

        joints = []

        for i, position in enumerate(self.get_curve_samples(count)):
            cmds.select(clear=True)
            joints.append(cmds.joint(name=f"{self.prefix}_{self.IK_NAME}{i:02d}_jnt", position=position))

        for i, joint in enumerate(joints):

            if i < len(joints) - 1:
                aim = cmds.aimConstraint(
                    joints[i + 1], joint, aimVector=(1, 0, 0), upVector=(0, 1, 0),
                    worldUpType="vector", worldUpVector=(up.x, up.y, up.z),
                )
                cmds.delete(aim)
            else:
                cmds.xform(joint, worldSpace=True, rotation=cmds.xform(joints[i - 1], query=True, worldSpace=True, rotation=True))

        for parent, child in zip(joints[:-1], joints[1:]):
            cmds.parent(child, parent)

        root = self.parent_to_setup(joints[0])
        cmds.makeIdentity(root, apply=True, rotate=True)

        cmds.setAttr(f"{root}.visibility", 0)

        # Names after parenting (short names: unique, prefix-based).
        self.ik_joints = [joint.split("|")[-1] for joint in joints]

        return self.ik_joints

    def create_ik_handle(self):

        """'{prefix}_ikh': spline IK of the chain on the curve (root on curve), in setup, twist + stretch."""

        handle, effector = cmds.ikHandle(
            startJoint=self.ik_joints[0], endEffector=self.ik_joints[-1], solver="ikSplineSolver",
            curve=self.curve, createCurve=False, parentCurve=False, rootOnCurve=True, simplifyCurve=False,
            name=f"{self.prefix}_ikh",
        )

        cmds.rename(effector, f"{self.prefix}_eff")

        cmds.setAttr(f"{handle}.visibility", 0)

        self.ik_handle = self.parent_to_setup(handle)

        self.setup_ik_twist()

        # Stretch / squash: in create_setup, once the main ctrl (attribute host) exists.
        return self.ik_handle

    def setup_ik_twist(self):

        """
        Advanced twist: Object Rotation Up (Start / End) from the first / last driver joints, up vector = the root
        guide Y in each driver local frame (no twist at rest), forward +X, up +Y.
        """

        handle = self.ik_handle
        up = self.get_up_vector()

        cmds.setAttr(f"{handle}.dTwistControlEnable", 1)
        cmds.setAttr(f"{handle}.dWorldUpType", 4)
        cmds.setAttr(f"{handle}.dForwardAxis", 0)
        cmds.setAttr(f"{handle}.dWorldUpAxis", 0)

        for driver, matrix_attr, vector_attr in (
            (self.driver_joints[0].name, "dWorldUpMatrix", "dWorldUpVector"),
            (self.driver_joints[self.get_chain_end_index()].name, "dWorldUpMatrixEnd", "dWorldUpVectorEnd"),
        ):
            local = up * om.MMatrix(cmds.getAttr(f"{driver}.worldMatrix[0]")).inverse()

            cmds.connectAttr(f"{driver}.worldMatrix[0]", f"{handle}.{matrix_attr}", force=True)
            cmds.setAttr(f"{handle}.{vector_attr}", local.x, local.y, local.z)

    def setup_ik_stretch(self):

        """
        Stretch / squash, driven by two attributes of the main ctrl ('STRETCH' separator):

            stretch (0 - 1, default curveStretch)   ratio = curve length up to the penultimate driver / (rest length
                                                    * setup group world scale) (rig global scale kept, main ctrl
                                                    scale stretched), blended: 1 + stretch * (ratio - 1); the IK
                                                    joints placed from it (setup_ik_samples).
                                                    1: the chain always ends on the penultimate driver (the ctrls
                                                    slide and space out with it); 0: fixed spacing along the curve
            squash (0 - 1, default curveSquash)     tweak joints scaleY / Z = 1 + squash * (stretched ratio^-0.5 - 1)
                                                    (volume kept: thinner when stretched, thicker when compressed)
        """

        host = self.main_control

        attribute_utilities.add_separator(host, "STRETCH")

        stretch_plug = attribute_utilities.add_attribute(
            host, "stretch", attr_type="double", default=1.0 if self.data.get("curveStretch", True) else 0.0,
            minimum=0.0, maximum=1.0, keyable=True, nice_name="Stretch",
        )
        squash_plug = attribute_utilities.add_attribute(
            host, "squash", attr_type="double", default=1.0 if self.data.get("curveSquash", False) else 0.0,
            minimum=0.0, maximum=1.0, keyable=True, nice_name="Squash",
        )

        cmds.setAttr(stretch_plug, 1.0 if self.data.get("curveStretch", True) else 0.0)
        cmds.setAttr(squash_plug, 1.0 if self.data.get("curveSquash", False) else 0.0)

        # Curve length from its start to the chain end (penultimate driver), live: arcLengthDimension at that
        # parameter (fixed: the CVs move, the parameterization does not; the driver stays on its EP parameter).
        # (Created by hand: cmds.arcLengthDimension puts it in the curve underworld, it cannot be parented.)
        curve_shape = cmds.listRelatives(self.curve, shapes=True, fullPath=True)[0]

        dimension_transform = cmds.createNode("transform", name=f"{self.prefix}_chain_arcLen")
        dimension = cmds.createNode("arcLengthDimension", name=f"{self.prefix}_chain_arcLenShape", parent=dimension_transform)

        cmds.connectAttr(f"{curve_shape}.worldSpace[0]", f"{dimension}.nurbsGeometry", force=True)
        cmds.setAttr(f"{dimension}.uParamValue", self.chain_end_parameter)

        cmds.setAttr(f"{dimension_transform}.visibility", 0)
        self.parent_to_setup(dimension_transform)

        info = dimension
        rest_length = cmds.getAttr(f"{info}.arcLength")

        scale = cmds.createNode("decomposeMatrix", name=f"{self.prefix}_stretch_scale_dcmp")
        cmds.connectAttr(f"{self.get_setup_group()}.worldMatrix[0]", f"{scale}.inputMatrix", force=True)

        # multiplyDivide only (multDoubleLinear is a legacy node in recent Maya versions).
        rest = cmds.createNode("multiplyDivide", name=f"{self.prefix}_stretch_rest_md")
        cmds.connectAttr(f"{scale}.outputScaleX", f"{rest}.input1X", force=True)
        cmds.setAttr(f"{rest}.input2X", rest_length)

        ratio = cmds.createNode("multiplyDivide", name=f"{self.prefix}_stretch_md")
        cmds.setAttr(f"{ratio}.operation", 2)
        cmds.connectAttr(f"{info}.arcLength", f"{ratio}.input1X", force=True)
        cmds.connectAttr(f"{rest}.outputX", f"{ratio}.input2X", force=True)

        # Stretch blend: R = 1 + stretch * (ratio - 1).
        stretched = cmds.createNode("blendColors", name=f"{self.prefix}_stretch_bc")
        cmds.connectAttr(f"{ratio}.outputX", f"{stretched}.color1R", force=True)
        cmds.setAttr(f"{stretched}.color2R", 1.0)
        cmds.connectAttr(stretch_plug, f"{stretched}.blender", force=True)

        self.setup_ik_samples(f"{stretched}.outputR", f"{rest}.outputX", f"{scale}.outputScaleX")

        # Squash: volume = stretched ratio ^ -0.5, blended by 'squash', on the tweak joints scale Y / Z.
        volume = cmds.createNode("multiplyDivide", name=f"{self.prefix}_squash_md")
        cmds.setAttr(f"{volume}.operation", 3)
        cmds.connectAttr(f"{stretched}.outputR", f"{volume}.input1X", force=True)
        cmds.setAttr(f"{volume}.input2X", -0.5)

        squashed = cmds.createNode("blendColors", name=f"{self.prefix}_squash_bc")
        cmds.connectAttr(f"{volume}.outputX", f"{squashed}.color1R", force=True)
        cmds.setAttr(f"{squashed}.color2R", 1.0)
        cmds.connectAttr(squash_plug, f"{squashed}.blender", force=True)

        for joint in self.tweak_joints:
            for axis in "YZ":
                cmds.connectAttr(f"{squashed}.outputR", f"{joint.name}.scale{axis}", force=True)

        self.curve_info = info

        return info

    def setup_ik_samples(self, stretched_plug, rest_plug, scale_plug):

        """
        Exact placement of the spline IK joints. The solver walks along the curve with straight bones (chords): with
        fixed bone lengths, the chain end drifts when the curvature changes. Here each bone length is, live, the
        distance between two points evenly spread along the curve arc length:

            covered length  L = stretched ratio * rest length (world, rig scale included)
            point i         motionPath (fraction mode) at i / (n - 1) * L / total curve length
            bone i          distanceBetween(point i - 1, point i) / setup group scale -> IK joint i translateX

        Stretch 1: L = curve length up to the penultimate driver -> the chain ends exactly on it. Stretch 0: L = rest
        length (constant spacing along the curve).
        """

        shape = cmds.listRelatives(self.curve, shapes=True, fullPath=True)[0]
        count = len(self.ik_joints)

        total = cmds.createNode("curveInfo", name=f"{self.prefix}_crv_info")
        cmds.connectAttr(f"{shape}.worldSpace[0]", f"{total}.inputCurve", force=True)

        covered = cmds.createNode("multiplyDivide", name=f"{self.prefix}_chain_length_md")
        cmds.connectAttr(stretched_plug, f"{covered}.input1X", force=True)
        cmds.connectAttr(rest_plug, f"{covered}.input2X", force=True)

        # Fraction step: L / total / (n - 1).
        step = cmds.createNode("multiplyDivide", name=f"{self.prefix}_chain_fraction_md")
        cmds.setAttr(f"{step}.operation", 2)
        cmds.connectAttr(f"{covered}.outputX", f"{step}.input1X", force=True)
        cmds.connectAttr(f"{total}.arcLength", f"{step}.input2X", force=True)

        points = []

        for i in range(count):

            name = f"{self.prefix}_{self.IK_NAME}{i:02d}"

            path = cmds.createNode("motionPath", name=f"{name}_mpath")
            cmds.connectAttr(f"{shape}.worldSpace[0]", f"{path}.geometryPath", force=True)
            cmds.setAttr(f"{path}.fractionMode", 1)

            fraction = cmds.createNode("multiplyDivide", name=f"{name}_fraction_md")
            cmds.connectAttr(f"{step}.outputX", f"{fraction}.input1X", force=True)
            cmds.setAttr(f"{fraction}.input2X", i / float(count - 1))
            cmds.connectAttr(f"{fraction}.outputX", f"{path}.uValue", force=True)

            points.append(f"{path}.allCoordinates")

        for i, joint in enumerate(self.ik_joints[1:], start=1):

            name = f"{self.prefix}_{self.IK_NAME}{i:02d}"

            distance = cmds.createNode("distanceBetween", name=f"{name}_bone_dist")
            cmds.connectAttr(points[i - 1], f"{distance}.point1", force=True)
            cmds.connectAttr(points[i], f"{distance}.point2", force=True)

            local = cmds.createNode("multiplyDivide", name=f"{name}_bone_md")
            cmds.setAttr(f"{local}.operation", 2)
            cmds.connectAttr(f"{distance}.distance", f"{local}.input1X", force=True)
            cmds.connectAttr(scale_plug, f"{local}.input2X", force=True)

            cmds.connectAttr(f"{local}.outputX", f"{joint}.translateX", force=True)

        return points

    # ======================================================
    # CONTROLS
    # ======================================================

    def create_controls(self):

        """[main ctrl] + tweaker ctrls (one per driver guide) + curve ctrls (one per IK joint), all under the main ctrl."""

        guides = list((self.data.get("guides") or {}).keys())

        if not guides or not self.main_joint:
            return []

        self.main_control = self.create_main_control(guides[0])
        self.driver_controls = self.create_driver_controls()
        self.tweak_controls = self.create_tweak_controls() if self.ik_joints else []

        return [self.main_control] + self.driver_controls + self.tweak_controls

    def create_main_control(self, guide):
        """'{prefix}_ctrl' on the root guide (mainCtrlShape / Size, main color), drives the main joint."""

        base_name, side, index = self.main.get_guide_naming(guide)

        control = self.create_control(
            guide, base_name, side, index,
            shape=self.data.get("mainCtrlShape") or "square",
            size=self.get_float("mainCtrlSize", 1.5),
            color=self.main.get_color(self.data.get("side"), self.MAIN_CONTROL_COLOR_TYPE),
        )

        self.connect_control(control, self.main_joint.name)

        return control

    def create_driver_controls(self):

        """A tweaker ctrl per driver guide under the main ctrl (offset > follow group > ctrl), driving its joint."""

        controls = []
        self.driver_follow_groups = []

        for guide, joint in zip(self.get_driver_guides(), self.driver_joints):

            base_name, side, index = self.main.get_guide_naming(guide)

            control = self.create_control(guide, base_name, side, index, parent=self.main_control)

            self.driver_follow_groups.append(self.create_follow_group(control))
            self.connect_control(control, joint.name)

            controls.append(control)

        return controls

    def create_tweak_controls(self):

        """
        Per IK joint i, under the main ctrl:

            {prefix}_tweak{i}_follow_grp        on the curve + FK of the previous ctrl (connect_fk_follow)
              {prefix}_tweak{i}_tentacle_grp    rotate driven by the tentacle attributes (create_tentacle_attributes)
                {prefix}_tweak{i}_offset > {prefix}_tweak{i}_ctrl     drives the tweak joint
                  {prefix}_tweak{i}_fk_pivot    frame of the IK joint at rest: the FK parent of the next ctrl

        All at zero: each ctrl exactly on its IK joint (attached to the curve). A ctrl (or a tentacle rotation)
        moves the next ones around it, like an FK chain, on top of the curve.
        """

        shape = self.data.get("tweakCtrlShape") or "circle"
        size = self.get_float("tweakCtrlSize", 0.3)
        color = self.main.get_color(self.data.get("side"), self.TWEAK_CONTROL_COLOR_TYPE)

        controls = []
        self.tentacle_groups = []
        previous_pivot = None

        for i, (ik_joint, joint) in enumerate(zip(self.ik_joints, self.tweak_joints)):

            name = f"{self.prefix}_{self.TWEAK_NAME}{i:02d}"
            matrix = cmds.xform(ik_joint, query=True, worldSpace=True, matrix=True)

            group = cmds.group(empty=True, name=f"{name}_follow_grp", parent=self.main_control)
            cmds.xform(group, worldSpace=True, matrix=matrix)
            ctrl_utilities.Control(group).transfer_offset_parent_matrix()

            if previous_pivot is None:
                # First ctrl: on its IK joint only.
                cnstrMtx_utilities.ParentCnstrMtx(group, ik_joint, mo=True, dcmpMtx=False, scale=False)
            else:
                self.connect_fk_follow(group, ik_joint, self.ik_joints[i - 1], previous_pivot, name)

            tentacle = cmds.group(empty=True, name=f"{name}_tentacle_grp", parent=group)
            self.tentacle_groups.append(tentacle)

            control = self.create_matrix_control(f"{name}_ctrl", matrix, tentacle, shape=shape, size=size, color=color)

            # FK parent of the next ctrl: the IK joint frame at rest, under this ctrl (its mirror flips undone).
            pivot = cmds.group(empty=True, name=f"{name}_fk_pivot", parent=control)
            cmds.xform(pivot, worldSpace=True, matrix=matrix)
            cmds.setAttr(f"{pivot}.visibility", 0)
            previous_pivot = pivot

            self.connect_control(control, joint.name)

            controls.append(control)

        if self.data.get("tentacleAttributes", True) and controls:
            self.create_tentacle_attributes()

        return controls

    def connect_fk_follow(self, group, ik_joint, previous_ik_joint, previous_pivot, name):

        """
        offsetParentMatrix of 'group' (under the main ctrl): its IK joint relative to the previous IK joint (the
        live curve shape), applied in the frame of the previous ctrl FK pivot (its ctrl + tentacle + FK above):

            ik.world * previousIk.worldInverse * noScale(previousPivot.world) * mainCtrl.worldInverse -> noScale

        Scales removed: the main ctrl scale still scales the ctrls (their parent), the curve positions stay exact.
        """

        pivot_pick = cmds.createNode("pickMatrix", name=f"{name}_fk_pivot_noScale_pm")
        cmds.connectAttr(f"{previous_pivot}.worldMatrix[0]", f"{pivot_pick}.inputMatrix", force=True)

        mult = cmds.createNode("multMatrix", name=f"{name}_fk_follow_mm")
        cmds.connectAttr(f"{ik_joint}.worldMatrix[0]", f"{mult}.matrixIn[0]", force=True)
        cmds.connectAttr(f"{previous_ik_joint}.worldInverseMatrix[0]", f"{mult}.matrixIn[1]", force=True)
        cmds.connectAttr(f"{pivot_pick}.outputMatrix", f"{mult}.matrixIn[2]", force=True)
        cmds.connectAttr(f"{self.main_control}.worldInverseMatrix[0]", f"{mult}.matrixIn[3]", force=True)

        result_pick = cmds.createNode("pickMatrix", name=f"{name}_fk_follow_noScale_pm")
        cmds.connectAttr(f"{mult}.matrixSum", f"{result_pick}.inputMatrix", force=True)

        for pick in (pivot_pick, result_pick):
            cmds.setAttr(f"{pick}.useScale", 0)
            cmds.setAttr(f"{pick}.useShear", 0)

        cmds.connectAttr(f"{result_pick}.outputMatrix", f"{group}.offsetParentMatrix", force=True)

        for attr in ("translate", "rotate"):
            cmds.setAttr(f"{group}.{attr}", 0, 0, 0)

        return mult

    # ======================================================
    # TENTACLE
    # ======================================================

    # (attribute, nice name, default, min, max) on the main ctrl, after a 'TENTACLE' separator. Angles in degrees.
    TENTACLE_ATTRIBUTES = (
        ("twist", "Twist", 0.0, None, None),
        ("bendUpDown", "Bend Up Down", 0.0, None, None),
        ("bendSide", "Bend Side", 0.0, None, None),
        ("curlUpDown", "Curl Up Down", 0.0, None, None),
        ("curlSide", "Curl Side", 0.0, None, None),
        ("waveUpDown", "Wave Up Down", 0.0, None, None),
        ("waveSide", "Wave Side", 0.0, None, None),
        ("waveFrequency", "Wave Frequency", 1.0, 0.0, None),
        ("waveOffset", "Wave Offset", 0.0, None, None),
    )

    def create_tentacle_attributes(self):

        """
        Tentacle attributes on the main ctrl, driving the rotate of each '{prefix}_tweak{i}_tentacle_grp' (n ctrls):
        the rotations add up along the FK chain.

            twist           rotateX, twist / n on each ctrl         -> the tip twisted by 'twist'
            bendUpDown/Side rotateZ / Y, bend / n on each ctrl      -> even bend, the tip turned by 'bend'
            curlUpDown/Side rotateZ / Y, weighted to the tip        -> the tip curls more (total = 'curl')
            wave...         rotateZ / Y = amplitude * sin(frequency * 2pi * i / (n - 1) + offset): animate the
                            offset for a travelling wave (expression '{prefix}_tentacle_wave_expr')

        Returns the attribute plugs.
        """

        host = self.main_control
        count = len(self.tentacle_groups)

        attribute_utilities.add_separator(host, "TENTACLE")

        plugs = {}

        for attr, nice, default, minimum, maximum in self.TENTACLE_ATTRIBUTES:
            plugs[attr] = attribute_utilities.add_attribute(
                host, attr, attr_type="double", default=default, minimum=minimum, maximum=maximum,
                keyable=True, nice_name=nice,
            )

        curl_total = count * (count + 1) / 2.0
        wave_lines = []

        for i, group in enumerate(self.tentacle_groups):

            name = group[: -len("_grp")]

            # Even part: (twist, bendSide, bendUpDown) / n.
            even = cmds.createNode("multiplyDivide", name=f"{name}_even_md")
            for axis, attr in zip("XYZ", ("twist", "bendSide", "bendUpDown")):
                cmds.connectAttr(plugs[attr], f"{even}.input1{axis}", force=True)
                cmds.setAttr(f"{even}.input2{axis}", 1.0 / count)

            # Curl: weighted to the tip, (i + 1) / sum.
            curl = cmds.createNode("multiplyDivide", name=f"{name}_curl_md")
            for axis, attr in (("Y", "curlSide"), ("Z", "curlUpDown")):
                cmds.connectAttr(plugs[attr], f"{curl}.input1{axis}", force=True)
                cmds.setAttr(f"{curl}.input2{axis}", (i + 1) / curl_total)

            total = cmds.createNode("plusMinusAverage", name=f"{name}_pma")
            cmds.connectAttr(f"{even}.output", f"{total}.input3D[0]", force=True)
            cmds.connectAttr(f"{curl}.output", f"{total}.input3D[1]", force=True)

            # input3D[2]: wave (expression).
            ratio = i / float(count - 1) if count > 1 else 0.0
            phase = f"{host}.waveFrequency * 6.283185 * {ratio:.6f} + {host}.waveOffset"

            wave_lines.append(f"{total}.input3D[2].input3Dy = {host}.waveSide * sin({phase});")
            wave_lines.append(f"{total}.input3D[2].input3Dz = {host}.waveUpDown * sin({phase});")

            cmds.connectAttr(f"{total}.output3D", f"{group}.rotate", force=True)

        cmds.expression(name=f"{self.prefix}_tentacle_wave_expr", string="\n".join(wave_lines), alwaysEvaluate=False)

        return plugs

    def create_matrix_control(self, name, matrix, parent, shape="circle", size=1.0, color=None):
        """Ctrl 'name' at the world 'matrix', offset under 'parent' (create_control_offset). Returns its name."""

        control = ctrl_utilities.Control(name, shape=shape, size=size, color=color)
        control.create()

        cmds.xform(control.name, worldSpace=True, matrix=matrix)

        self.create_control_offset(control, parent=parent)

        return control.name

    # ======================================================
    # SETUP
    # ======================================================

    def create_setup(self):

        """Tweaker of each driver ctrl (surface + follicle + attach switch), the curve driven by the driver joints, stretch."""

        self.surfaces = []
        self.follicles = []

        for guide, control, group in zip(self.get_driver_guides(), self.driver_controls, self.driver_follow_groups):

            base_name, side, index = self.main.get_guide_naming(guide)

            surface, follicle, _ = self.attach_tweaker(control, group, guide, f"{side}_{base_name}_{index:02d}")

            self.surfaces.append(surface)
            self.follicles.append(follicle)

        if self.curve:
            self.drive_curve()

        if self.ik_handle and self.main_control:
            self.setup_ik_stretch()

        return [node for node in [self.curve, self.ik_handle] + self.surfaces + self.follicles if node]

    # Interpolation weights under this value are left out (the cubic EP weights decay fast away from a driver).
    CURVE_WEIGHT_TOLERANCE = 1e-5

    def get_curve_weights(self):

        """
        [[w_jk]]: CV j of the EP curve as a linear combination of the driver positions k (fixed knots: the EP -> CV
        map is linear, each row sums to 1, weights may be negative). Read on temporary curves (same command as
        create_curve), each EP moved by +/- delta PERPENDICULAR to its chords: Maya EP curves use chord length knots,
        a perpendicular move keeps the chord lengths (both signs: same knots), so the central difference gives the
        exact weight.
        """

        points = [om.MVector(cmds.xform(guide, query=True, worldSpace=True, translation=True)) for guide in self.get_driver_guides()]
        degree = min(3, len(points) - 1)

        def curve_cvs(positions):
            temp = cmds.curve(editPoint=[(p.x, p.y, p.z) for p in positions], degree=degree)
            cvs = [om.MVector(cv) for cv in cmds.getAttr(f"{temp}.cv[*]")]
            cmds.delete(temp)
            return cvs

        span = max((p - points[0]).length() for p in points) or 1.0
        delta = span * 1e-3

        cv_count = len(cmds.getAttr(f"{self.curve}.cv[*]"))
        weights = [[0.0] * len(points) for _ in range(cv_count)]

        for k, point in enumerate(points):

            direction = self.get_perpendicular(points, k)

            plus = list(points)
            minus = list(points)
            plus[k] = point + direction * delta
            minus[k] = point - direction * delta

            for j, (a, b) in enumerate(zip(curve_cvs(plus), curve_cvs(minus))):
                weights[j][k] = ((a - b) * direction) / (2.0 * delta)

        return weights

    @staticmethod
    def get_perpendicular(points, k):
        """Unit vector perpendicular to the chords of EP k (its previous / next chords: normal of their plane)."""

        chords = [points[k] - points[k - 1]] if k > 0 else []
        chords += [points[k + 1] - points[k]] if k + 1 < len(points) else []
        chords = [chord for chord in chords if chord.length() > 1e-9] or [om.MVector(1, 0, 0)]

        if len(chords) == 2:
            normal = chords[0] ^ chords[1]
            if normal.length() > 1e-6 * chords[0].length() * chords[1].length():
                return normal.normal()

        chord = chords[0]

        for axis in (om.MVector(0, 1, 0), om.MVector(0, 0, 1), om.MVector(1, 0, 0)):
            normal = chord ^ axis
            if normal.length() > 1e-6 * chord.length():
                return normal.normal()

        return om.MVector(0, 1, 0)

    def drive_curve(self):

        """
        Each CV of '{prefix}_crv' = sum of w_jk * (its rest offset in driver k * driver k world matrix): a linear
        blend skinning with the exact EP interpolation weights (wtAddMatrix, negative weights allowed). The curve
        passes exactly through every driver joint (the chain end lands on the penultimate one), a driver rotation
        turns the curve around it (tangent).
        """

        shape = cmds.listRelatives(self.curve, shapes=True, fullPath=True)[0]
        cvs = cmds.getAttr(f"{self.curve}.cv[*]")
        weights = self.get_curve_weights()

        drivers = [joint.name for joint in self.driver_joints]
        rests = [om.MMatrix(cmds.getAttr(f"{driver}.worldMatrix[0]")) for driver in drivers]

        for j, (cv, row) in enumerate(zip(cvs, weights)):

            name = f"{self.prefix}_crv_cv{j:02d}"

            add = cmds.createNode("wtAddMatrix", name=f"{name}_wam")
            slot = 0

            for k, weight in enumerate(row):

                if abs(weight) < self.CURVE_WEIGHT_TOLERANCE:
                    continue

                cv_matrix = om.MMatrix()
                cv_matrix.setElement(3, 0, cv[0])
                cv_matrix.setElement(3, 1, cv[1])
                cv_matrix.setElement(3, 2, cv[2])

                mult = cmds.createNode("multMatrix", name=f"{name}_drv{k:02d}_mm")
                cmds.setAttr(f"{mult}.matrixIn[0]", list(cv_matrix * rests[k].inverse()), type="matrix")
                cmds.connectAttr(f"{drivers[k]}.worldMatrix[0]", f"{mult}.matrixIn[1]", force=True)

                cmds.connectAttr(f"{mult}.matrixSum", f"{add}.wtMatrix[{slot}].matrixIn", force=True)
                cmds.setAttr(f"{add}.wtMatrix[{slot}].weightIn", weight)
                slot += 1

            decompose = cmds.createNode("decomposeMatrix", name=f"{name}_dcmp")
            cmds.connectAttr(f"{add}.matrixSum", f"{decompose}.inputMatrix", force=True)
            cmds.connectAttr(f"{decompose}.outputTranslate", f"{shape}.controlPoints[{j}]", force=True)

        return shape
