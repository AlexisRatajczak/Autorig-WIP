# ====================================================================================================================
# BASE BUILDER
# ====================================================================================================================
#
#   Default module build (joints, ctrls, setup) from the PreBuild data dict, driven by MainBuild. Inherits the
#   BasicCtrl Builder (data helpers, ctrl creation, shape, space switch, setup passes) and adds the joint chain built
#   from the guides, one ctrl per guide and the constraints. Module builders (arm, legBiped, simpleIk, spine, ...)
#   inherit it and override only what they need (create_module_joints, create_setup, connect_setup, ...).
#
#   Builder (BasicCtrl Builder)
#       DATA            level_count, get_chain_guides, get_chain_positions, get_chain_joints
#       JOINTS          build_joints, create_joints, get_joint_type, create_module_joints, create_root_joint,
#                       duplicate_joints,
#                       get_joint_orientation, get_chain_plane_normal, orient_joint
#       CONTROLS        create_controls, create_joint_shape, simple_connection,
#                       constraint_method, constrain, get_attributes_host, connect_control, connect_control_direct
#
# ====================================================================================================================

import maya.cmds as cmds
import maya.api.OpenMaya as om

from ..simpleCtrl import builder as simpleCtrl_builder
from ....utilities import joint_utilities
from ....utilities import ctrl_utilities
from ....utilities import cnstrMtx_utilities
from ....utilities import cnstr_utilities
from ....utilities import switchSpace_utilities

from importlib import reload

reload(simpleCtrl_builder)
reload(joint_utilities)
reload(ctrl_utilities)
reload(cnstrMtx_utilities)
reload(cnstr_utilities)
reload(switchSpace_utilities)


class Builder(simpleCtrl_builder.Builder):

    # Joint label type per guide joint (create_joints), ex: ("Hip", "Knee", "Foot"). Missing / None: "Other",
    # otherType = joint name without its side (joint_utilities.set_joint_label). Only types unique in the rig:
    # Mirror Skin Weights matches joints by side + type (+ otherType).
    JOINT_TYPES = ()

    # mirrorOrientation: the joints driven by a mirrored ctrl (connect_control) are mirrored too (scale -1
    # on the same axis). Off for chains blended with an IK chain (limb, foot) or driving a curve / surface.
    MIRROR_JOINTS = True

    # ======================================================
    # DATA
    # ======================================================

    @property
    def level_count(self):
        return max(0, min(self.MAX_LEVELS, self.get_int("levelCount", 1)))

    def get_chain_guides(self):

        """Guides of the ribbon chain: ribbonJointGuides (in order), else the module guides if 2 or more."""

        guides = [guide for guide in (self.data.get("ribbonJointGuides") or []) if cmds.objExists(guide)]

        if len(guides) >= 2:
            return guides

        module_guides = [guide for guide in (self.data.get("guides") or {}) if cmds.objExists(guide)]

        return module_guides if len(module_guides) >= 2 else guides

    def get_chain_positions(self):
        """World positions of the chain guides."""

        return [cmds.xform(guide, query=True, worldSpace=True, translation=True) for guide in self.get_chain_guides()]

    def get_chain_joints(self):
        """Joints built from the chain guides (missing ones skipped)."""

        joints = []

        for guide in self.get_chain_guides():

            joint = self.resolve_space_target(guide)

            if joint and cmds.objExists(joint):
                joints.append(joint)

        return joints

    # ======================================================
    # JOINTS
    # ======================================================

    def build_joints(self, suffix="jnt"):

        self.joints = self.create_joints(suffix=suffix)
        self.joints.extend(self.create_module_joints())

        return self.joints

    def create_joints(self, suffix="jnt"):

        """
        Module joint chain from its guides. Each joint transform is baked into its
        offsetParentMatrix (Joint.freeze_transform): clean channels.
        """

        joints = []

        guides = list(self.data["guides"].keys())

        aim_vector = self.get_vector_attribute("aimVector", default=(1, 0, 0))
        up_vector = self.get_vector_attribute("upVector", default=(0, 0, 1))

        # jointOrientation:
        #   Chain Plane : up on the chain plane normal (same bend axis, IK plane);
        #                 straight chain / 2 guides: up = Y axis of each guide;
        #   Guide Up    : up = Y axis of each guide;
        #   Guides      : exact orientation of each guide (no aim).
        orientation = self.get_joint_orientation()

        plane_normal = self.get_chain_plane_normal(guides) if orientation == "Chain Plane" else None

        parent = None

        for index, guide in enumerate(guides):

            next_guide = guides[index + 1] if index + 1 < len(guides) else None

            joint_data = {
                "baseName": self.data["baseName"],
                "side": self.data["side"],
                "parent": parent,
                "index": index,
                "guide": guide,
                # Label type on the main (skin) chain only: FK / IK chains stay Other.
                "type": self.get_joint_type(index) if suffix == "jnt" else None
            }

            joint = joint_utilities.Joint(joint_data, suffix=suffix)

            joint.create_joint()
            joint.match_transform(matchRot=orientation == "Guides")

            base_name, side, guide_index = self.main.get_guide_naming(guide)
            joint.rename(baseName=base_name, side=side, index=guide_index)

            if orientation != "Guides":

                self.orient_joint(
                    joint.name,
                    guide,
                    next_guide,
                    aim_vector=aim_vector,
                    up_vector=up_vector,
                    world_up=plane_normal
                )

                # Last joint: parent orientation.
                if next_guide is None:
                    cmds.setAttr(f"{joint.name}.jointOrient", 0, 0, 0)

            joint.freeze_transform()

            joints.append(joint)

            parent = joint.name

        return joints

    def get_joint_type(self, index):
        """Joint label type of the guide joint 'index' (JOINT_TYPES), None ("Other") past the list."""

        return self.JOINT_TYPES[index] if index < len(self.JOINT_TYPES) else None

    def create_module_joints(self):
        """Override to add extra joints (ex: pole, twist)."""
        return []

    def create_root_joint(self, reference=None, suffix="root_jnt"):

        """
        Module root joint '{side}_{baseName}_{index}_{suffix}' matched on 'reference'
        (first module joint by default), baked. The module chains go under it; it
        becomes joints[0]. Stored in self.root_joint and returned.
        """

        reference = reference or self.joints[0]

        base_name, side, index = self.main.get_guide_naming(reference.guide)

        joint = joint_utilities.Joint(
            {"baseName": base_name, "side": side, "index": index, "guide": reference.guide},
            suffix=suffix
        )
        joint.create_joint()
        joint.match_transform(reference.name, matchPos=True, matchRot=True)
        joint.freeze_transform()

        self.root_joint = joint

        return joint

    def duplicate_joints(self, replace_name={"_jnt": "_fk_jnt"}):

        """
        Duplicate the module chain from self.joints[0] (Joint.duplicate_chain).
        'replace_name' {old: new} renames each copy. Returns the Joints, root first.
        """

        if not self.joints:
            return []

        root = self.joints[0]
        root = root.name if isinstance(root, joint_utilities.Joint) else root

        if not root or not cmds.objExists(root):
            return []

        return joint_utilities.Joint.duplicate_chain(root, replace_name=replace_name)

    JOINT_ORIENTATIONS = ("Chain Plane", "Guide Up", "Guides")

    def get_joint_orientation(self):
        """Joint orientation mode (jointOrientation), 'Chain Plane' by default."""

        value = self.data.get("jointOrientation")

        return value if value in self.JOINT_ORIENTATIONS else self.JOINT_ORIENTATIONS[0]

    def get_chain_plane_normal(self, guides, tolerance=1e-3):

        """
        Normalized world normal of the guide chain plane: (middle - first) ^
        (last - middle). None with fewer than 3 guides or a straight chain.
        """

        guides = [guide for guide in guides if cmds.objExists(guide)]

        if len(guides) < 3:
            return None

        first, middle, last = (
            om.MVector(cmds.xform(guide, query=True, worldSpace=True, translation=True))
            for guide in (guides[0], guides[len(guides) // 2], guides[-1])
        )

        upper = middle - first
        lower = last - middle

        normal = upper ^ lower

        if normal.length() < tolerance * upper.length() * lower.length():
            return None

        normal.normalize()

        return (normal.x, normal.y, normal.z)

    def get_mirror_local_axes(self, matrix):

        """
        Local axes to flip for the behavior mirror of a ctrl at the world 'matrix' (before its mirror),
        from the joint orientation of the module. The R frame must be the exact reflection of the frame
        the L module would build from the mirrored guides (same rotate values -> mirrored motion):

            frame of a guide (ctrl matched on it, 'Guides')  -> None: default rule, the local axis most
                                                                aligned with the mirrored world axis
                                                                (inverse of guides.mirror_guide)
            'Chain Plane' (up = chain plane normal)          -> the up axis: the normal of mirrored
                                                                guides is the reflected one negated
            'Guide Up' / straight chain (up = guide Y)       -> the up axis if the guide Y is the axis
                                                                mirror_guide flipped, else the third axis

        None (default rule) for a frame not built on a module guide (pole, world ctrls...).
        """

        axes = self.get_mirror_axes()

        if not axes or self.get_joint_orientation() == "Guides":
            return None

        guides = [guide for guide in (self.data.get("guides") or {}) if cmds.objExists(guide)]

        if not guides:
            return None

        m = om.MMatrix(matrix)
        rows = [om.MVector(m.getElement(r, 0), m.getElement(r, 1), m.getElement(r, 2)) for r in range(3)]

        if any(row.length() < 1e-9 for row in rows):
            return None

        rows = [row.normal() for row in rows]
        position = om.MVector(m.getElement(3, 0), m.getElement(3, 1), m.getElement(3, 2))

        aim_vector = self.get_vector_attribute("aimVector", default=(1, 0, 0))
        up_vector = self.get_vector_attribute("upVector", default=(0, 0, 1))

        aim = max(range(3), key=lambda k: abs(aim_vector[k]))
        up = max((k for k in range(3) if k != aim), key=lambda k: abs(up_vector[k]))
        third = 3 - aim - up

        guide_positions = [om.MVector(cmds.xform(guide, query=True, worldSpace=True, translation=True)) for guide in guides]
        span = max([(p - guide_positions[0]).length() for p in guide_positions] + [1.0])

        index = min(range(len(guides)), key=lambda i: (guide_positions[i] - position).length())

        if (guide_positions[index] - position).length() > 1e-3 * span:
            return None

        def guide_rows(guide):
            g = cmds.xform(guide, query=True, worldSpace=True, matrix=True)
            return [om.MVector(g[r * 4:r * 4 + 3]).normal() for r in range(3)], g

        # Ctrl on its guide frame: guide rule.
        rows_guide, _ = guide_rows(guides[index])

        if all(abs(rows[r] * rows_guide[r] - 1.0) < 1e-4 for r in range(3)):
            return None

        normal = self.get_chain_plane_normal(guides) if self.get_joint_orientation() == "Chain Plane" else None
        normal = om.MVector(normal) if normal else None

        # Aim constraint up: the reference vector projected perpendicular to the aim axis.
        if normal is not None:
            normal = normal - rows[aim] * (normal * rows[aim])
            normal = normal.normal() if normal.length() > 1e-6 else None

        flips = []

        for axis in axes:

            if normal is not None and abs(rows[up] * normal) > 0.999:
                flips.append(up)
                continue

            # Up from a guide Y (this guide, else a previous one: last joint on its parent orientation).
            found = None

            for i in range(index, -1, -1):

                g_rows, g_matrix = guide_rows(guides[i])

                guide_up = g_rows[1] - rows[aim] * (g_rows[1] * rows[aim])

                if guide_up.length() > 1e-6 and abs(rows[up] * guide_up.normal()) > 0.999:
                    found = g_matrix
                    break

            if found is None:
                return None

            flips.append(up if ctrl_utilities.mirror_local_axis(found, axis) == 1 else third)

        return flips

    def orient_joint(self, joint, guide, target, aim_vector=(1, 0, 0), up_vector=(0, 0, 1), world_up=None):

        """
        Aim the joint at 'target' (temporary aim constraint). Up: 'world_up' (ex:
        chain plane normal) if given, else the guide Y axis. Without target the
        joint keeps its parent orientation.
        """

        if not target or not cmds.objExists(target) or not cmds.objExists(joint):
            return

        if world_up:
            up_kwargs = {"worldUpType": "vector", "worldUpVector": tuple(world_up)}
        else:
            up_kwargs = {"worldUpType": "objectrotation", "worldUpVector": (0, 1, 0), "worldUpObject": guide}

        aim = cmds.aimConstraint(
            target,
            joint,
            aimVector=aim_vector,
            upVector=up_vector,
            name=f"{joint}_AIM_temp",
            **up_kwargs
        )

        cmds.delete(aim)

    # ======================================================
    # CONTROLS
    # ======================================================

    def create_controls(self):

        """
        Default: one ctrl per guide, chained to the previous one and connected to
        its joint. 'noCtrl': the shape goes on the joint itself. The root space
        switch comes later (create_space_switches).
        """

        controls = []

        guides = list(self.data.get("guides", {}).keys())

        parent = None
        no_ctrl = self.no_ctrl()

        for guide in guides:

            if not cmds.objExists(guide):
                continue

            base_name, side, index = self.main.get_guide_naming(guide)
            joint = f"{side}_{base_name}_{index:02d}_jnt"

            if not cmds.objExists(joint):
                continue

            if no_ctrl:
                control = self.create_joint_shape(guide, base_name, side, index, joint)
            else:
                control = self.create_control(guide, base_name, side, index, parent=parent)
                self.connect_control(control, joint)

            controls.append(control)

            parent = control

        return controls

    def create_joint_shape(self, guide, base_name, side, index, joint, shape=None, size=1.0, color=None):

        """
        'No Ctrl' mode: build the ctrl shape (same shape / color / offset as
        create_control) on a temporary transform matched on the guide, then move it
        onto the joint, which becomes the animated node.
        """

        if shape is None:
            shape = self.shape_ctrl() or self.CONTROL_SHAPE

        if color is None:
            color = self.get_control_color()

        temp_name = f"{side}_{base_name}_{index:02d}_ctrlShape_TEMP"

        control = ctrl_utilities.Control(temp_name, shape=shape, size=size, color=color)
        control.create()

        self.adjust_control_shape(control)

        cmds.matchTransform(control.name, guide, position=True, rotation=True)

        control.transfer_to_joint(joint)

        return joint

    def simple_connection(self):
        """'Simple Connection' option."""
        return bool(self.data.get("simpleConnection"))

    def constraint_method(self):
        """'Constraint Type' option: 'Matrix' (cnstrMtx_utilities, default) or 'Classic' (native Maya constraints)."""

        value = self.data.get("constraintType")

        if isinstance(value, int) and 0 <= value < len(cnstr_utilities.METHODS):
            return cnstr_utilities.METHODS[value]

        return value if value in cnstr_utilities.METHODS else cnstr_utilities.METHODS[0]

    def constrain(self, kind, target, ctrls, **kwargs):

        """
        Constraint 'kind' ('parent', 'point', 'orient', 'scale', 'aim', 'poleVector')
        of 'target' on 'ctrls', matrix or classic from constraint_method(). Same
        kwargs for both (mo, dcmpMtx, scale, aimVector...). Returns the constraint.
        """

        return cnstr_utilities.create_constraint(kind, target, ctrls, method=self.constraint_method(), **kwargs)

    def get_attributes_host(self, default=None):

        """
        Ctrl holding the module custom attributes, from 'attributesHost' (a guide,
        resolved to its ctrl, or its joint in 'No Ctrl' mode). Returns 'default'
        (the first module ctrl if not given) when unset or missing. The guide may
        belong to another module: call after every module is built.
        """

        if default is None and self.controls:
            default = self.controls[0]

        targets = self.data.get("attributesHost") or []

        if isinstance(targets, str):
            targets = [targets]

        if not targets or not cmds.objExists(targets[0]):
            return default

        guide = targets[0]

        base_name, side, index = self.main.get_guide_naming(guide)

        for suffix in ("ctrl", "jnt"):

            candidate = f"{side}_{base_name}_{index:02d}_{suffix}"

            if cmds.objExists(candidate):
                return candidate

        cmds.warning(f"Attributes host guide '{guide}' has no built ctrl.")

        return default

    def connect_control(self, control, joint):

        """Connect the ctrl to the joint: parent constraint (constrain), or direct channels with 'simpleConnection'."""

        if not cmds.objExists(control) or not cmds.objExists(joint):
            return None

        if self.simple_connection():
            return self.connect_control_direct(control, joint)

        mirror_axes = self.get_mirror_axes()

        if mirror_axes:

            control_matrix = cmds.getAttr(f"{control}.worldMatrix[0]")

            if self.MIRROR_JOINTS:
                # Mirrored joint: same frame as the mirrored ctrl (scale -1 on the local axis most
                # aligned with each mirrorOrientation world axis), children kept in place.
                self.set_world_frame(joint, control_matrix, keep_children=True)
                return self.constrain("parent", joint, control, dcmpMtx=False)

            # Joint kept positive (MIRROR_JOINTS off): the ctrl frame without its mirror (the axes it
            # flipped), following the ctrl with this offset.
            self.set_world_frame(joint, ctrl_utilities.flip_local_axes(
                control_matrix, self.get_mirror_flips(control, control_matrix)
            ))

            return self.constrain("parent", joint, control, dcmpMtx=False, mo=True)

        return self.constrain("parent", joint, control, dcmpMtx=False)

    @staticmethod
    def set_world_frame(node, matrix, keep_children=False):

        """
        Place 'node' on the world 'matrix' (16 floats) through its offsetParentMatrix (local matrix in
        its parent), channels and jointOrient reset: same convention as the baked joints / ctrls.

        keep_children : the static children (offsetParentMatrix not driven) keep their world pose,
                        their offsetParentMatrix re-baked in the new frame (ex: mirrored joint).
        """

        children = []

        if keep_children:
            for child in cmds.listRelatives(node, children=True, type="transform", fullPath=True) or []:
                if not cmds.listConnections(f"{child}.offsetParentMatrix", source=True, destination=False):
                    children.append((child, om.MMatrix(cmds.getAttr(f"{child}.worldMatrix[0]"))))

        # DAG parent world inverse: node.parentInverseMatrix also holds the node's own offsetParentMatrix.
        local = om.MMatrix(matrix) * cnstrMtx_utilities.parent_world_inverse(node)

        cmds.setAttr(f"{node}.offsetParentMatrix", list(local), type="matrix")
        cmds.setAttr(f"{node}.translate", 0, 0, 0)
        cmds.setAttr(f"{node}.rotate", 0, 0, 0)
        cmds.setAttr(f"{node}.scale", 1, 1, 1)

        if cmds.attributeQuery("jointOrient", node=node, exists=True):
            cmds.setAttr(f"{node}.jointOrient", 0, 0, 0)

        if not children:
            return

        node_inverse = om.MMatrix(cmds.getAttr(f"{node}.worldInverseMatrix[0]"))

        for child, world in children:
            # Child channels kept: offsetParentMatrix = channels^-1 x world x node worldInverse.
            channels = om.MMatrix(cmds.getAttr(f"{child}.matrix"))
            cmds.setAttr(f"{child}.offsetParentMatrix", list(channels.inverse() * world * node_inverse), type="matrix")

    def connect_control_direct(self, control, joint):

        """
        Simple connection: ctrl translate / rotate / scale -> joint channels (already
        zero). Lighter than a constraint, but the ctrl and joint must be aligned.
        """

        for attr in ("translate", "rotate", "scale"):
            cmds.connectAttr(f"{control}.{attr}", f"{joint}.{attr}", force=True)

        return None
