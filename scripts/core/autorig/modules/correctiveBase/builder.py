# ====================================================================================================================
# CORRECTIVE BASE - BUILDER
# ====================================================================================================================
#
#   CorrectiveMixin - corrective ctrls + joints of a module, put FIRST in the builder bases
#                     (class Builder(CorrectiveMixin, limb_builder.Builder)). With the 'correctives' setting, after the
#                     module connect pass (connect_setup), one corrective per corrective guide (guides.py
#                     CorrectiveGuidesMixin) and one RBF per corrected joint.
#   Builder         - 'Corrective_Base' module: a corrective per guide, following the joint of the parent guide, no RBF
#                     (the '_rbf_grp' is there to connect one).
#
#   CORRECTIVE '{joint prefix}_{direction}_corrective' (ex: L_Arm_00_elbow_in_corrective)
#       CTRL    {prefix}_corrective_grp                 module group under CTRL_grp, visibility = host.correctiveCtrlVis
#                 {name}_attach_grp                     inheritsTransform off, offsetParentMatrix = guide orientation
#                                                       ON THE ARTICULATION, following the joint: ROTATION of the main
#                                                       chain joint (IK/FK switch result), POSITION of the closest
#                                                       ribbon sk joint ('useRibbon'), else the same joint; no scale
#                                                       but the rig one
#                   {name}_pivot_rbf_grp                rotation driven by the RBF (swing around the articulation)
#                     {name}_pivot_ctrl                 pivot ctrl, on the articulation
#                       {name}_offset_grp               articulation -> guide position
#                         {name}_rbf_grp                translate / rotate / scale driven by the RBF
#                           {name}_ctrl                 the corrective ctrl
#       JOINT   {name}_jnt                              under the main chain joint, constrained to the ctrl, skin joint
#   RBF '{side}_{baseName}_{index}_{guide label}_corrective_00_rbf' (fpRbfSolver, Values) per corrected joint
#       drivers     aim axis of the joint in its rest frame relative to its parent (rotation only, unit vector):
#                   pick(joint.world x parent.worldInverse) x restLocal^-1 -> vectorProduct (aimVector) X / Y / Z
#       driven      per corrective: rotate of its '_pivot_rbf_grp', translate / rotate / scale of its '_rbf_grp'
#       poses       'rest' (aimVector) + one per corrective: the aim swung by 'correctiveAngle' toward its direction
#                   (corrective_utilities.direction_vector) + CORRECTIVE_EXTREME_POSES ('{direction}_extreme', ex:
#                   elbow / knee flexion at 140). In a pose, the pivots of the correctives of that direction and of
#                   the opposite one (OPPOSITE_DIRECTIONS) turn back
#                   CORRECTIVE_PIVOT_RATIO of the swing (45 at 90, 70 at 140: halfway between the bones), the rest
#                   at rest values: sculpt them in the RBF tab (the postbuild RBF step reimports the saved ones over
#                   them: stable names).
#
#   CorrectiveMixin
#       BASE HOOKS      connect_setup, get_skin_joints
#       DATA            corrective_prefix, get_corrective_chain, get_corrective_position_joint, get_corrective_items,
#                       get_axes_indices
#       BUILD           build_correctives, get_corrective_group, create_corrective_control, create_corrective,
#                       create_corrective_follow,
#                       no_scale_matrix, get_rig_scale_matrix, create_corrective_rbf, add_corrective_visibility
#
# ====================================================================================================================

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om

from ..simpleBase import builder as simpleBase_builder
from ....utilities import ctrl_utilities
from ....utilities import joint_utilities
from ....utilities import attribute_utilities
from ....utilities import corrective_utilities
from ....utilities import rbf_utilities

from importlib import reload

reload(simpleBase_builder)
reload(ctrl_utilities)
reload(joint_utilities)
reload(attribute_utilities)
reload(corrective_utilities)
reload(rbf_utilities)


class CorrectiveMixin(object):

    CORRECTIVE_CONTROL_SHAPE = "diamond"
    CORRECTIVE_COLOR_TYPE = "Tweaker Secondary"
    CORRECTIVE_SUFFIX = "corrective"

    # Pivot ctrl on the articulation (its '_pivot_rbf_grp' rotation driven by the RBF).
    CORRECTIVE_PIVOT_SHAPE = "circle"
    CORRECTIVE_PIVOT_COLOR_TYPE = "Tweaker Main"

    # Ctrl visibility switch, on the module attributes host.
    CORRECTIVE_VIS_ATTR = "correctiveCtrlVis"
    CORRECTIVE_SEPARATOR = "CORRECTIVE"

    # Driven channels of each '_rbf_grp' and their rest values.
    RBF_CHANNELS = (
        ("translateX", 0.0), ("translateY", 0.0), ("translateZ", 0.0),
        ("rotateX", 0.0), ("rotateY", 0.0), ("rotateZ", 0.0),
        ("scaleX", 1.0), ("scaleY", 1.0), ("scaleZ", 1.0),
    )

    # Driven channels of each '_pivot_rbf_grp' (rotation around the articulation) and their rest values.
    PIVOT_RBF_CHANNELS = (("rotateX", 0.0), ("rotateY", 0.0), ("rotateZ", 0.0))

    # Part of the joint swing the pivot turns back in a pose (0.5: 45 at 90, 70 at 140).
    CORRECTIVE_PIVOT_RATIO = 0.5

    # In a pose, the corrective of the opposite direction gets its pivot turned too.
    OPPOSITE_DIRECTIONS = {"in": "out", "out": "in", "up": "down", "down": "up", "front": "back", "back": "front"}

    # {chain position: ((direction, joint angle), ...)}: extra '{direction}_extreme' poses (ex: elbow / knee flexion).
    CORRECTIVE_EXTREME_POSES = {}

    # --------------------------------------------------
    # BASE HOOKS
    # --------------------------------------------------

    def connect_setup(self, *args, **kwargs):
        """Module connect pass, then the correctives (the main chain and its switch exist by now)."""

        result = super().connect_setup(*args, **kwargs)

        self.build_correctives()

        return result

    def get_skin_joints(self):
        """Module skin joints + the corrective joints."""

        joints = list(super().get_skin_joints())

        return joints + [joint for joint in getattr(self, "corrective_joints", []) if joint not in joints]

    # --------------------------------------------------
    # DATA
    # --------------------------------------------------

    def corrective_prefix(self):
        """'{side}_{baseName}_{index:02d}' of the module data (module groups / shared nodes)."""

        side = (self.data.get("side") or "Center")[0]

        return f"{side}_{self.data.get('baseName') or 'Module'}_{int(self.data.get('index') or 0):02d}"

    def get_corrective_chain(self):
        """Main chain joint names by guide position: limb bind chain (IK/FK switch result), else the module joints."""

        chain = getattr(self, "bind_joints", None) or self.joints

        return [getattr(joint, "name", joint) for joint in chain]

    def get_corrective_position_joint(self, joint):

        """
        Joint giving the corrective position of the main chain 'joint': with a ribbon ('useRibbon' and sk joints),
        the sk joint closest to it (ex: the one on the elbow), else 'joint' itself.
        """

        sk_joints = [getattr(sk, "name", sk) for sk in (getattr(self, "sk_joints", None) or [])]
        sk_joints = [sk for sk in sk_joints if cmds.objExists(sk)]

        if not self.data.get("useRibbon") or not sk_joints:
            return joint

        position = om.MVector(cmds.xform(joint, query=True, worldSpace=True, translation=True))

        return min(sk_joints, key=lambda sk: (om.MVector(cmds.xform(sk, query=True, worldSpace=True, translation=True)) - position).length())

    def get_corrective_items(self):

        """{chain position: [(guide, kind, direction)]} of the corrective guides ('correctiveGuides')."""

        items = {}

        for guide in self.data.get("correctiveGuides") or []:

            if not cmds.objExists(guide) or not cmds.attributeQuery("correctiveIndex", node=guide, exists=True):
                continue

            items.setdefault(cmds.getAttr(f"{guide}.correctiveIndex"), []).append((
                guide, cmds.getAttr(f"{guide}.correctiveKind") or "ball_leg", cmds.getAttr(f"{guide}.correctiveDirection") or "up"
            ))

        return items

    def get_axes_indices(self):
        """((aim index, aim sign), (up index, up sign)) of the joints, from aimVector / upVector."""

        aim_vector = self.get_vector_attribute("aimVector", default=(1.0, 0.0, 0.0))
        up_vector = self.get_vector_attribute("upVector", default=(0.0, 0.0, 1.0))

        aim = max(range(3), key=lambda k: abs(aim_vector[k]))
        up = max((k for k in range(3) if k != aim), key=lambda k: abs(up_vector[k]))

        return (aim, 1.0 if aim_vector[aim] >= 0 else -1.0), (up, 1.0 if up_vector[up] >= 0 else -1.0)

    # --------------------------------------------------
    # BUILD
    # --------------------------------------------------

    def build_correctives(self):

        """
        'correctives' on: per corrected chain joint, its correctives (create_corrective, following the joint) and
        its RBF (create_corrective_rbf); ctrls added to self.controls, joints to the skin. Returns the ctrls.
        """

        self.corrective_joints = getattr(self, "corrective_joints", [])
        self.corrective_controls = getattr(self, "corrective_controls", [])
        self.corrective_rbfs = getattr(self, "corrective_rbfs", [])

        if not self.data.get("correctives"):
            return []

        items = self.get_corrective_items()

        if not items:
            return []

        chain = self.get_corrective_chain()

        for position in sorted(items):

            if position >= len(chain) or not cmds.objExists(chain[position]):
                cmds.warning(f"{self.corrective_prefix()} : pas de joint pour les correctives du guide {position}, ignorés.")
                continue

            joint = chain[position]
            joint_prefix = joint[: -len("_jnt")] if joint.endswith("_jnt") else joint

            follow = self.get_corrective_position_joint(joint)

            built = []

            for guide, kind, direction in items[position]:

                name = f"{joint_prefix}_{direction}_{self.CORRECTIVE_SUFFIX}"
                matrix = cmds.xform(guide, query=True, worldSpace=True, matrix=True)

                control, corrective_joint, rbf_group, pivot_group = self.create_corrective(name, matrix, joint, follow, joint)

                built.append((rbf_group, pivot_group, kind, direction))

            parent = chain[position - 1] if position > 0 else None

            self.corrective_rbfs.append(self.create_corrective_rbf(
                joint_prefix, joint, built, parent, self.CORRECTIVE_EXTREME_POSES.get(position, ())
            ))

        self.add_corrective_visibility()

        return list(self.corrective_controls)

    def get_corrective_group(self):
        """'{prefix}_corrective_grp' under CTRL_grp (created once)."""

        name = f"{self.corrective_prefix()}_{self.CORRECTIVE_SUFFIX}_grp"

        if cmds.objExists(name):
            return name

        parent = self.get_controls_group()

        return cmds.group(empty=True, name=name, parent=parent) if parent else cmds.group(empty=True, name=name)

    def create_corrective_control(self, name, parent, shape, size, color_type):
        """Ctrl 'name' under 'parent' at identity. Returns its name (added to self.controls)."""

        control = ctrl_utilities.Control(
            name, shape=shape, size=size, color=self.main.get_color(self.data.get("side"), color_type)
        )
        control.create()

        control_name = cmds.parent(control.name, parent, relative=True)[0]

        for attr, value in (("translate", 0.0), ("rotate", 0.0), ("scale", 1.0)):
            for axis in "XYZ":
                cmds.setAttr(f"{control_name}.{attr}{axis}", value)

        if control_name not in self.controls:
            self.controls.append(control_name)

        return control_name

    def create_corrective(self, name, matrix, rotation_source=None, position_source=None, joint_parent=None, pivot=None):

        """
        Corrective 'name' at the world 'matrix' (16 floats, scale removed), pivoting on the articulation:
            {name}_attach_grp       guide orientation at the 'pivot' point (world, default: position_source
                                    position, else the guide one), following rotation_source / position_source
                                    (create_corrective_follow; static without source)
              {name}_pivot_rbf_grp  rotation driven by the RBF (the corrective swings around the articulation)
                {name}_pivot_ctrl
                  {name}_offset_grp pivot -> guide position
                    {name}_rbf_grp  translate / rotate / scale driven by the RBF
                      {name}_ctrl
        and its joint under 'joint_parent' (else JNT_grp) constrained to the ctrl.
        Returns (ctrl, joint, rbf group, pivot rbf group).
        """

        transform = om.MTransformationMatrix(om.MMatrix(matrix))
        transform.setScale([1.0, 1.0, 1.0], om.MSpace.kWorld)
        matrix = om.MMatrix(transform.asMatrix())

        if pivot is None and position_source and cmds.objExists(position_source):
            pivot = cmds.xform(position_source, query=True, worldSpace=True, translation=True)

        pivot_transform = om.MTransformationMatrix(matrix)

        if pivot is not None:
            pivot_transform.setTranslation(om.MVector(*pivot), om.MSpace.kWorld)

        pivot_matrix = pivot_transform.asMatrix()

        attach = cmds.group(empty=True, name=f"{name}_attach_grp", parent=self.get_corrective_group())
        cmds.setAttr(f"{attach}.inheritsTransform", 0)

        if rotation_source and cmds.objExists(rotation_source):
            cmds.connectAttr(self.create_corrective_follow(name, list(pivot_matrix), rotation_source, position_source), f"{attach}.offsetParentMatrix", force=True)
        else:
            cmds.setAttr(f"{attach}.offsetParentMatrix", list(pivot_matrix), type="matrix")

        size = self.get_float("correctiveCtrlSize", 0.3)

        pivot_rbf_group = cmds.group(empty=True, name=f"{name}_pivot_rbf_grp", parent=attach)
        pivot_control = self.create_corrective_control(
            f"{name}_pivot_ctrl", pivot_rbf_group, self.CORRECTIVE_PIVOT_SHAPE, size * 1.5, self.CORRECTIVE_PIVOT_COLOR_TYPE
        )

        offset = cmds.group(empty=True, name=f"{name}_offset_grp", parent=pivot_control)
        cmds.xform(offset, objectSpace=True, matrix=list(matrix * pivot_matrix.inverse()))

        rbf_group = cmds.group(empty=True, name=f"{name}_rbf_grp", parent=offset)

        control_name = self.create_corrective_control(
            f"{name}_ctrl", rbf_group, self.CORRECTIVE_CONTROL_SHAPE, size, self.CORRECTIVE_COLOR_TYPE
        )

        self.corrective_pivot_controls = getattr(self, "corrective_pivot_controls", [])
        self.corrective_pivot_controls.append(pivot_control)

        parent = joint_parent if joint_parent and cmds.objExists(joint_parent) else self.get_joints_group()

        joint = cmds.createNode("joint", name=f"{name}_jnt", parent=parent) if parent else cmds.createNode("joint", name=f"{name}_jnt")
        cmds.setAttr(f"{joint}.radius", 0.5)

        self.set_world_frame(joint, cmds.getAttr(f"{control_name}.worldMatrix[0]"))
        self.constrain("parent", joint, control_name, dcmpMtx=False)

        self.corrective_controls.append(control_name)
        self.corrective_joints.append(joint)

        return control_name, joint, rbf_group, pivot_rbf_group

    def create_corrective_follow(self, name, matrix, rotation_source, position_source=None):

        """
        World matrix plug of a corrective following its joint: offset x rig scale x base, base = rotation_source
        world (no scale) with the translation of position_source (blendMatrix, translate weight only) when it
        differs; offset = 'matrix' in the base frame at build. Returns '{name}_attach_mm.matrixSum'.
        """

        base = self.no_scale_matrix(rotation_source)

        if position_source and position_source != rotation_source and cmds.objExists(position_source):

            prefix = rotation_source[: -len("_jnt")] if rotation_source.endswith("_jnt") else rotation_source
            blend = f"{prefix}_{self.CORRECTIVE_SUFFIX}_follow_bm"

            if not cmds.objExists(blend):
                blend = cmds.createNode("blendMatrix", name=blend)
                cmds.connectAttr(base, f"{blend}.inputMatrix", force=True)
                cmds.connectAttr(self.no_scale_matrix(position_source), f"{blend}.target[0].targetMatrix", force=True)

                for attr, value in (("weight", 1.0), ("translateWeight", 1.0), ("rotateWeight", 0.0), ("scaleWeight", 0.0), ("shearWeight", 0.0)):
                    cmds.setAttr(f"{blend}.target[0].{attr}", value)

            base = f"{blend}.outputMatrix"

        scale = self.get_rig_scale_matrix()

        reference = om.MMatrix(cmds.getAttr(base))

        if scale:
            reference = om.MMatrix(cmds.getAttr(scale)) * reference

        mult = cmds.createNode("multMatrix", name=f"{name}_attach_mm")
        cmds.setAttr(f"{mult}.matrixIn[0]", list(om.MMatrix(matrix) * reference.inverse()), type="matrix")

        slot = 1

        if scale:
            cmds.connectAttr(scale, f"{mult}.matrixIn[{slot}]", force=True)
            slot += 1

        cmds.connectAttr(base, f"{mult}.matrixIn[{slot}]", force=True)

        return f"{mult}.matrixSum"

    def no_scale_matrix(self, node):
        """'{node}_corrective_pm.outputMatrix': world matrix of 'node' without scale / shear (one per node)."""

        prefix = node[: -len("_jnt")] if node.endswith("_jnt") else node
        pick = f"{prefix}_{self.CORRECTIVE_SUFFIX}_pm"

        if not cmds.objExists(pick):
            pick = cmds.createNode("pickMatrix", name=pick)
            cmds.connectAttr(f"{node}.worldMatrix[0]", f"{pick}.inputMatrix", force=True)
            cmds.setAttr(f"{pick}.useScale", 0)
            cmds.setAttr(f"{pick}.useShear", 0)

        return f"{pick}.outputMatrix"

    def get_rig_scale_matrix(self):
        """Scale only matrix of the rig top group ('{rig}_corrective_scale_pm.outputMatrix'), or None."""

        rig = self.get_rig_group("rig")

        if not rig:
            return None

        pick = f"{rig}_{self.CORRECTIVE_SUFFIX}_scale_pm"

        if not cmds.objExists(pick):
            pick = cmds.createNode("pickMatrix", name=pick)
            cmds.connectAttr(f"{rig}.worldMatrix[0]", f"{pick}.inputMatrix", force=True)

            for attr in ("useTranslate", "useRotate", "useShear"):
                cmds.setAttr(f"{pick}.{attr}", 0)

        return f"{pick}.outputMatrix"

    def create_corrective_rbf(self, joint_prefix, joint, correctives, parent=None, extremes=None):

        """
        RBF of the chain 'joint' driving its 'correctives' ([(rbf group, pivot rbf group, kind, direction)]):
        pivot group rotation + rbf group translate / rotate / scale of each; driver = the joint aim
        axis in its rest frame relative to its DAG parent, poses 'rest' + one per corrective (aim swung by
        correctiveAngle toward its direction) + 'extremes' ([(direction, angle)]: '{direction}_extreme' poses);
        in each pose the pivots of the correctives of that direction and of the opposite one (OPPOSITE_DIRECTIONS)
        are turned back by CORRECTIVE_PIVOT_RATIO of the
        swing (pivot_pose_rotation: 45 at 90, 70 at 140), every other output at rest. 'parent': chain joint before
        it (hinge_flex direction). Returns the RbfSolver.
        """

        (aim_index, aim_sign), (up_index, up_sign) = self.get_axes_indices()

        aim_local = [0.0, 0.0, 0.0]
        aim_local[aim_index] = aim_sign

        # Driver: rotation of joint.world x parent.worldInverse (pickMatrix: no scale / shear / translate, the
        # stretch never skews it) x restLocal^-1, aim axis through it.
        dag_parent = (cmds.listRelatives(joint, parent=True) or [None])[0]

        name_prefix = f"{joint_prefix}_{self.CORRECTIVE_SUFFIX}_driver"

        local = cmds.createNode("multMatrix", name=f"{name_prefix}_local_mm")
        cmds.connectAttr(f"{joint}.worldMatrix[0]", f"{local}.matrixIn[0]", force=True)

        if dag_parent:
            cmds.connectAttr(f"{dag_parent}.worldInverseMatrix[0]", f"{local}.matrixIn[1]", force=True)

        rotation = cmds.createNode("pickMatrix", name=f"{name_prefix}_pm")
        cmds.connectAttr(f"{local}.matrixSum", f"{rotation}.inputMatrix", force=True)

        for attr in ("useScale", "useShear", "useTranslate"):
            cmds.setAttr(f"{rotation}.{attr}", 0)

        rest_local = om.MMatrix(cmds.getAttr(f"{rotation}.outputMatrix"))

        mult = cmds.createNode("multMatrix", name=f"{name_prefix}_mm")
        cmds.connectAttr(f"{rotation}.outputMatrix", f"{mult}.matrixIn[0]", force=True)
        cmds.setAttr(f"{mult}.matrixIn[1]", list(rest_local.inverse()), type="matrix")

        world = om.MMatrix(cmds.getAttr(self.no_scale_matrix(joint)))

        vector = cmds.createNode("vectorProduct", name=f"{joint_prefix}_{self.CORRECTIVE_SUFFIX}_driver_vp")
        cmds.setAttr(f"{vector}.operation", 3)
        cmds.setAttr(f"{vector}.normalizeOutput", 1)
        cmds.setAttr(f"{vector}.input1", *aim_local)
        cmds.connectAttr(f"{mult}.matrixSum", f"{vector}.matrix", force=True)

        # Pose inputs: world directions expressed in the joint rest frame.
        rows = [om.MVector(world.getElement(r, 0), world.getElement(r, 1), world.getElement(r, 2)).normal() for r in range(3)]

        aim = rows[aim_index] * aim_sign
        up = rows[up_index] * up_sign

        position = cmds.xform(joint, query=True, worldSpace=True, translation=True)
        flex = None

        if parent and cmds.objExists(parent):
            parent_position = cmds.xform(parent, query=True, worldSpace=True, translation=True)
            flex = [parent_position[k] - position[k] for k in range(3)]

        angle = self.get_float("correctiveAngle", 90.0)
        invert = bool(self.data.get("invertCurl"))

        # '{L}_{Arm_00_elbow}_corrective_00_rbf': side from the joint prefix, the rest as its base name.
        side = {"L": "Left", "R": "Right"}.get(joint_prefix.split("_")[0], "Center")
        label = joint_prefix.split("_", 1)[1] if "_" in joint_prefix else joint_prefix
        base_name = f"{label}_{self.CORRECTIVE_SUFFIX}"

        name = rbf_utilities.build_name(base_name, side, 0)

        # Stable name (the postbuild RBF step reimports the saved poses on it): an old node of that name is replaced.
        if cmds.objExists(name):
            cmds.delete(name)

        rbf = rbf_utilities.RbfSolver(name).create(kernel="Gaussian", radius=0.0, mode="Values", clamp_inputs=True)
        rbf._write_naming(base_name, side, 0)

        rbf.set_drivers([f"{vector}.outputX", f"{vector}.outputY", f"{vector}.outputZ"])

        # Per corrective: pivot group rotation, then its '_rbf_grp' channels.
        driven, rest_values = [], []

        for group, pivot_group, _, _ in correctives:

            for node, channels in ((pivot_group, self.PIVOT_RBF_CHANNELS), (group, self.RBF_CHANNELS)):
                if node:
                    driven.extend(f"{node}.{attr}" for attr, _ in channels)
                    rest_values.extend(value for _, value in channels)

        rbf.add_pose(input_values=aim_local, output_values=rest_values, name="rest")

        directions = {direction: kind for _, _, kind, direction in correctives}

        # (pose name, direction, joint angle): one per corrective at correctiveAngle, + the extreme poses.
        poses = [(direction, direction, angle) for direction in directions]
        poses += [
            (f"{direction}_extreme", direction, extreme_angle)
            for direction, extreme_angle in (extremes or ()) if direction in directions
        ]

        for pose_name, direction, pose_angle in poses:

            target = corrective_utilities.pose_vector(
                aim, corrective_utilities.direction_vector(directions[direction], direction, aim, up, position, flex, invert), pose_angle
            )

            local = [target * rows[k] for k in range(3)]

            # The correctives of that direction and of the opposite one: pivot turned back by CORRECTIVE_PIVOT_RATIO of
            # the joint swing (both stay halfway between the bones).
            outputs = []
            turned = (direction, self.OPPOSITE_DIRECTIONS.get(direction))

            for group, pivot_group, _, corrective_direction in correctives:

                pivot_values = [value for _, value in self.PIVOT_RBF_CHANNELS]

                if corrective_direction in turned and pivot_group:
                    pivot_values = self.pivot_pose_rotation(pivot_group, aim, target)

                if pivot_group:
                    outputs.extend(pivot_values)

                outputs.extend(value for _, value in self.RBF_CHANNELS)

            rbf.add_pose(input_values=local, output_values=outputs, name=pose_name)

        rbf.set_driven(driven)

        return rbf

    def pivot_pose_rotation(self, pivot_group, aim, target):

        """
        Rotate X / Y / Z (degrees) of 'pivot_group' for a joint swung from 'aim' to 'target' (world): the attach
        group follows the whole swing, the pivot turns it back by CORRECTIVE_PIVOT_RATIO (0.5: the corrective
        stays halfway between the two bones), expressed in the attach group rest frame.
        """

        attach = (cmds.listRelatives(pivot_group, parent=True, fullPath=True) or [None])[0]

        frame = om.MTransformationMatrix(om.MMatrix(cmds.getAttr(f"{attach}.worldMatrix[0]")) if attach else om.MMatrix())
        frame = om.MTransformationMatrix(frame.asRotateMatrix())
        frame = frame.asMatrix()

        # Back rotation in world: from target toward aim, the ratio of the swing.
        back = om.MQuaternion(om.MVector(target), om.MVector(aim), self.CORRECTIVE_PIVOT_RATIO).asMatrix()

        # Local rotation Q with Q x attach(posed) = attach(rest) x half swing: Q = frame x back x frame^-1.
        local = om.MTransformationMatrix(frame * back * frame.inverse())

        rotate_order = cmds.getAttr(f"{pivot_group}.rotateOrder")
        rotation = local.rotation(asQuaternion=False).reorder(rotate_order)

        return [math.degrees(value) for value in (rotation.x, rotation.y, rotation.z)]

    def add_corrective_visibility(self):
        """'correctiveCtrlVis' (CORRECTIVE section) on the attributes host -> the corrective group visibility."""

        get_host = getattr(self, "get_attributes_host", None)
        host = get_host() if callable(get_host) else None
        host = host or (self.controls[0] if self.controls else None)

        group = self.get_corrective_group()

        if not host or not cmds.objExists(host) or host in self.corrective_controls or host in getattr(self, "corrective_pivot_controls", []):
            return None

        plugs = attribute_utilities.add_attributes(host, self.CORRECTIVE_SEPARATOR, [
            {"name": self.CORRECTIVE_VIS_ATTR, "attr_type": "bool", "default": 1, "keyable": False, "channel_box": True},
        ])

        plug = plugs.get(self.CORRECTIVE_VIS_ATTR)

        if plug and not cmds.listConnections(f"{group}.visibility", source=True, destination=False):
            cmds.connectAttr(plug, f"{group}.visibility", force=True)

        return plug


class Builder(CorrectiveMixin, simpleBase_builder.Builder):

    """
    'Corrective_Base': one corrective per guide (CorrectiveMixin.create_corrective), following the joint of the
    parent guide (position + rotation), static without parent. Built in the connect pass: no module root ctrl
    (MainBuild leaves the attach groups in place).
    """

    def build_joints(self, suffix="jnt"):
        """No joint at the joint pass: the corrective joints are built with their ctrls (connect pass)."""

        self.joints = []

        return self.joints

    def create_controls(self):
        return []

    def get_module_root_control(self):
        """None: the corrective attach groups follow the parent joint by themselves."""
        return None

    def create_space_switches(self):
        """None: the correctives follow the parent joint."""
        return None

    def get_parent_joint(self):
        """Joint of the parent guide (resolve_space_target), or None."""

        parent = self.data.get("parent")
        parent = parent[0] if isinstance(parent, (list, tuple)) and parent else parent

        return self.resolve_space_target(parent) if parent else None

    def build_correctives(self):

        """A corrective per guide ('{guide prefix}' naming), on the parent guide joint. Joints -> self.joints."""

        self.corrective_joints = []
        self.corrective_controls = []

        parent_joint = self.get_parent_joint()

        for guide in (self.data.get("guides") or {}):

            if not cmds.objExists(guide):
                continue

            base_name, side, index = self.main.get_guide_naming(guide)

            control, joint, _, _ = self.create_corrective(
                f"{side}_{base_name}_{index:02d}",
                cmds.xform(guide, query=True, worldSpace=True, matrix=True),
                parent_joint, parent_joint, parent_joint
            )

        self.joints = [joint_utilities.as_joint(joint) for joint in self.corrective_joints]

        self.add_corrective_visibility()

        return list(self.corrective_controls)

    def get_skin_joints(self):
        return list(self.corrective_joints) if getattr(self, "corrective_joints", None) else []
