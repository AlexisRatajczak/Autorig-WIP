# ====================================================================================================================
# FACE BASE - BUILDER
# ====================================================================================================================
#
#   FaceBuilder - shared build of the face modules (faceBrows, faceLips, faceEyelids), from the simpleBase Builder:
#
#   JOINTS (all under the main joint, flat)
#       main    {prefix}_jnt                    root guide: the main parent (ex: L_mainBrow_00_jnt), joints[0]
#       simple  {prefix}_{i}_jnt                one per simple guide, under the main joint, guide orientation
#       ribbon  {prefix}_{i}_ribbon_jnt         one per segment of the ribbon surface (faceSurface), under the main
#                                               joint, on the surface (aimVector along the ribbon, upVector normal)
#   CONTROLS
#       main    {prefix}_ctrl                   drives the main joint; module root ctrl (MainBuild parents it)
#       simple  {prefix}_{i}_ctrl               under the main ctrl, drives its simple joint
#       ribbon  {prefix}_{i}_ribbon_ctrl        under '{prefix}_{i}_ribbon_attach_grp' (under the main ctrl, follows
#                                               its follicle: ParentCnstrMtx, no scale), drives its ribbon joint
#   SETUP (module setup group in MISC)
#       {prefix}_ribbon_srf                     copy of the given surface, world space (frozen, inheritsTransform
#                                               off), knots kept, skinned to the simple joints (ribbonSkinInfluences)
#       {prefix}_ribbon_follicles_grp           one follicle per ribbon ctrl ({prefix}_{i}_ribbon_fol)
#
#   Without surface: main + simple joints / ctrls only (warning). Skin joints (JNT_bindskin): the ribbon joints,
#   else the simple joints.
#
#   Segments: between the isoparms of the surface in the ribbon direction (ribbonDirection, Auto = the longest).
#   ribbonPlacement 'Segment Centers': one at the middle of each segment; 'Isoparms': one on each isoparm.
#   ribbonControlCount > 0 forces the count (spread evenly the same way).
#
#   FaceBuilder (simpleBase Builder)
#       NAMING          prefix, get_simple_guides
#       DATA            get_surface_input, get_ribbon_direction, get_segment_ratios
#       JOINTS          build_joints, create_face_joint, get_skin_joints
#       SURFACE         create_ribbon_surface, create_ribbon_joints
#       CONTROLS        create_controls, create_main_control, create_simple_controls, create_ribbon_controls,
#                       create_matrix_control
#       SETUP           create_setup, skin_ribbon_surface
#
# ====================================================================================================================

import maya.cmds as cmds

from ..simpleBase.builder import Builder as BaseBuilder
from ....utilities import joint_utilities
from ....utilities import ctrl_utilities
from ....utilities import cnstrMtx_utilities
from ....utilities import ribbon_utilities
from ....utilities import skinCluster_utilities

from importlib import reload

reload(joint_utilities)
reload(ctrl_utilities)
reload(cnstrMtx_utilities)
reload(ribbon_utilities)
reload(skinCluster_utilities)


Ribbon = ribbon_utilities.Ribbon


class FaceBuilder(BaseBuilder):

    # Ribbon / skinned joints kept positive (mirrorOrientation: only the ctrls are mirrored).
    MIRROR_JOINTS = False

    # Simple ctrls (one per guide).
    CONTROL_SHAPE = "circle"
    CONTROL_COLOR_TYPE = "FK Secondary"

    # Main ctrl (root guide).
    MAIN_CONTROL_COLOR_TYPE = "FK Main"

    # Ribbon ctrls (one per segment).
    RIBBON_CONTROL_COLOR_TYPE = "Tweaker Main"

    RIBBON_JOINT_SUFFIX = "ribbon_jnt"
    RIBBON_CONTROL_SUFFIX = "ribbon_ctrl"

    def __init__(self, module, data, main):

        super().__init__(module, data, main)

        self.main_joint = None
        self.simple_joints = []
        self.ribbon_joints = []

        self.main_control = None
        self.simple_controls = []
        self.ribbon_controls = []

        self.surface = None
        self.ribbon_direction = None
        self.ribbon_ratios = []
        self.follicle_group = None
        self.follicles = []
        self.skin_cluster = None

    # ======================================================
    # NAMING
    # ======================================================

    @property
    def prefix(self):
        """{side}_{baseName}_{index:02d} from the root guide name (a guide name label never enters it)."""

        root = self.get_root_guide()

        if root:
            return root.split("|")[-1].split("_GUIDE")[0]

        return f"{(self.data.get('side') or 'Center')[0]}_{self.data.get('baseName', 'Face')}_{self.get_int('index', 0):02d}"

    def get_simple_guides(self):
        """Module guides after the root (one simple joint / ctrl each)."""

        return [guide for guide in list(self.data.get("guides") or {})[1:] if cmds.objExists(guide)]

    # ======================================================
    # DATA
    # ======================================================

    def get_surface_input(self):
        """The given ribbon surface (faceSurface), or None."""

        return self.get_message("faceSurface")

    def get_ribbon_direction(self, surface):
        """"U" / "V": ribbonDirection, Auto = the longest direction of 'surface'."""

        value = self.data.get("ribbonDirection")

        return Ribbon.resolve_direction(surface, value if value in ("U", "V") else None)

    def get_segment_ratios(self, surface, direction):

        """
        Normalized parameters (0..1 along 'direction', as follicles and pointOnSurface percentages) of the ribbon
        ctrls, read on the real isoparms of the surface (uneven segments kept):
            'Segment Centers'   the middle of each segment (between two isoparms)
            'Isoparms'          each isoparm, ends included
        ribbonControlCount > 0 forces the count, spread evenly the same way.
        """

        isoparms = self.data.get("ribbonPlacement") == "Isoparms"
        count = self.get_int("ribbonControlCount", 0)

        if count > 0:
            if isoparms:
                count = max(2, count)
                return [i / (count - 1) for i in range(count)]

            return [(i + 0.5) / count for i in range(count)]

        shape = Ribbon.get_surface_shape(surface)
        minimum, maximum = cmds.getAttr(f"{shape}.minMaxRange{direction}")[0]
        length = (maximum - minimum) or 1.0

        knots = [(knot - minimum) / length for knot in Ribbon.get_isoparms(surface, direction)] or [0.0, 1.0]

        if isoparms:
            return knots

        return [(start + end) * 0.5 for start, end in zip(knots[:-1], knots[1:])]

    # ======================================================
    # JOINTS
    # ======================================================

    def build_joints(self, suffix="jnt"):

        """
        Main joint (root guide), simple joints under it (one per guide, flat), then the ribbon surface copy and
        its joints (under the main joint too) when a surface is given. self.joints = [main] + simple + ribbon.
        """

        guides = list((self.data.get("guides") or {}).keys())

        if not guides:
            self.joints = []
            return self.joints

        self.main_joint = self.create_face_joint(guides[0])
        self.simple_joints = [self.create_face_joint(guide, parent=self.main_joint.name) for guide in self.get_simple_guides()]

        self.ribbon_joints = []

        surface = self.get_surface_input()

        if surface:
            self.create_ribbon_surface(surface)
            self.create_ribbon_joints()
        else:
            cmds.warning(f"{self.prefix} : pas de Ribbon Surface, seulement les joints simples.")

        self.joints = [self.main_joint] + self.simple_joints + self.ribbon_joints

        return self.joints

    def create_face_joint(self, guide, parent=None):

        """Joint named after 'guide' (get_guide_naming), on its position and orientation, under 'parent', baked."""

        base_name, side, index = self.main.get_guide_naming(guide)

        joint = joint_utilities.Joint(
            {"baseName": base_name, "side": side, "parent": parent, "index": index, "guide": guide}
        )

        joint.create_joint()
        joint.match_transform(matchRot=True)
        joint.rename(baseName=base_name, side=side, index=index)
        joint.freeze_transform()

        return joint

    def get_skin_joints(self):
        """Mesh skin joints: the ribbon joints, else the simple joints (else the main joint)."""

        if self.ribbon_joints:
            return list(self.ribbon_joints)

        if self.simple_joints:
            return list(self.simple_joints)

        return [self.main_joint] if self.main_joint else []

    # ======================================================
    # SURFACE
    # ======================================================

    def create_ribbon_surface(self, source):

        """
        '{prefix}_ribbon_srf': copy of 'source' in world space (transforms frozen, no history, no intermediate
        shape), UV range in 0..1 (uniform isoparms when possible), hidden, inheritsTransform off, in the module
        setup group. The source surface is left untouched.
        """

        copy = cmds.duplicate(source, name=f"{self.prefix}_ribbon_srf")[0]

        for shape in cmds.listRelatives(copy, shapes=True, fullPath=True) or []:
            if cmds.getAttr(f"{shape}.intermediateObject"):
                cmds.delete(shape)

        for attr in ("translate", "rotate", "scale", "visibility"):
            for child in ([attr] if attr == "visibility" else [f"{attr}{axis}" for axis in "XYZ"]):
                cmds.setAttr(f"{copy}.{child}", lock=False)

        if cmds.listRelatives(copy, parent=True):
            copy = cmds.parent(copy, world=True)[0]

        cmds.makeIdentity(copy, apply=True, translate=True, rotate=True, scale=True)
        cmds.delete(copy, constructionHistory=True)

        # Knots / spans kept as given (segments = the user's isoparms): parameters are normalized on the fly.
        cmds.setAttr(f"{copy}.visibility", 0)

        copy = self.parent_to_setup(copy)
        cmds.setAttr(f"{copy}.inheritsTransform", 0)

        self.surface = copy
        self.ribbon_direction = self.get_ribbon_direction(copy)
        self.ribbon_ratios = self.get_segment_ratios(copy, self.ribbon_direction)

        return copy

    def create_ribbon_joints(self):

        """One '{prefix}_{i}_ribbon_jnt' per segment ratio, on the surface frame, under the main joint, baked."""

        aim_vector = self.get_vector_attribute("aimVector", default=(1, 0, 0))
        up_vector = self.get_vector_attribute("upVector", default=(0, 0, 1))

        self.ribbon_joints = []

        for i, ratio in enumerate(self.ribbon_ratios):

            joint = joint_utilities.Joint(
                {"baseName": self.prefix.split("_", 1)[1].rsplit("_", 1)[0], "side": self.prefix[0],
                 "parent": self.main_joint.name, "index": i},
                suffix=self.RIBBON_JOINT_SUFFIX,
            )

            joint.name = f"{self.prefix}_{i:02d}_{self.RIBBON_JOINT_SUFFIX}"
            joint.create_joint()

            matrix = Ribbon.get_surface_matrix(self.surface, ratio, self.ribbon_direction, aim_vector, up_vector)
            cmds.xform(joint.name, worldSpace=True, matrix=matrix)

            joint.freeze_transform()

            self.ribbon_joints.append(joint)

        return self.ribbon_joints

    # ======================================================
    # CONTROLS
    # ======================================================

    def create_controls(self):

        """[main ctrl] + simple ctrls (under it, flat) + ribbon ctrls (on their follicles, under it)."""

        guides = list((self.data.get("guides") or {}).keys())

        if not guides or not self.main_joint:
            return []

        self.main_control = self.create_main_control(guides[0])
        self.simple_controls = self.create_simple_controls()
        self.ribbon_controls = self.create_ribbon_controls() if self.surface else []

        return [self.main_control] + self.simple_controls + self.ribbon_controls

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

    def create_simple_controls(self):
        """One ctrl per simple guide, all under the main ctrl, each driving its simple joint."""

        controls = []
        sides = {"L": "Left", "R": "Right", "C": "Center"}

        for guide, joint in zip(self.get_simple_guides(), self.simple_joints):

            base_name, side, index = self.main.get_guide_naming(guide)

            # Color of the guide side (a guide name with a side prefix: L_corner in a Center lip -> Left color).
            color = self.main.get_color(sides.get(side, self.data.get("side")), self.CONTROL_COLOR_TYPE)

            control = self.create_control(guide, base_name, side, index, parent=self.main_control, color=color)
            self.connect_control(control, joint.name)

            controls.append(control)

        return controls

    def create_ribbon_controls(self):

        """
        Per ribbon joint: a follicle on the surface at its ratio, '{prefix}_{i}_ribbon_attach_grp' under the main
        ctrl following the follicle (ParentCnstrMtx, maintain offset, no scale: the main ctrl scale is kept),
        '{prefix}_{i}_ribbon_ctrl' on the joint frame under it, driving the ribbon joint.
        """

        self.follicle_group = cmds.group(empty=True, name=f"{self.prefix}_ribbon_follicles_grp")
        cmds.setAttr(f"{self.follicle_group}.inheritsTransform", 0)
        self.follicle_group = self.parent_to_setup(self.follicle_group)

        shape = self.data.get("ribbonCtrlShape") or "sphere"
        size = self.get_float("ribbonCtrlSize", 0.4)
        color = self.main.get_color(self.data.get("side"), self.RIBBON_CONTROL_COLOR_TYPE)

        controls = []
        self.follicles = []

        for i, (ratio, joint) in enumerate(zip(self.ribbon_ratios, self.ribbon_joints)):

            # Follicle parameters are normalized (0..1 whatever the surface range), like 'ratio'.
            u, v = Ribbon.get_surface_uv(self.ribbon_direction, ratio)

            follicle = ribbon_utilities.create_follicle(self.surface, u, v, f"{self.prefix}_{i:02d}_ribbon_fol")
            follicle = cmds.parent(follicle, self.follicle_group)[0]
            self.follicles.append(follicle)

            matrix = cmds.xform(joint.name, query=True, worldSpace=True, matrix=True)

            group = cmds.group(empty=True, name=f"{self.prefix}_{i:02d}_ribbon_attach_grp", parent=self.main_control)
            cmds.xform(group, worldSpace=True, matrix=matrix)
            ctrl_utilities.Control(group).transfer_offset_parent_matrix()

            cnstrMtx_utilities.ParentCnstrMtx(group, follicle, mo=True, dcmpMtx=False, scale=False)

            control = self.create_matrix_control(
                f"{self.prefix}_{i:02d}_{self.RIBBON_CONTROL_SUFFIX}", matrix, group, shape=shape, size=size, color=color
            )

            self.connect_control(control, joint.name)

            controls.append(control)

        return controls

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
        """Skin the ribbon surface copy (after the ctrls / joints exist). Returns the setup nodes."""

        if not self.surface:
            return []

        self.skin_ribbon_surface()

        return [node for node in (self.surface, self.follicle_group) if node]

    def skin_ribbon_surface(self):

        """
        Skin '{prefix}_ribbon_srf' to the simple joints (the main joint without simple joint), ribbonSkinInfluences
        max per CV (1: each CV 100% on its closest joint). Returns the skinCluster.
        """

        drivers = [joint.name for joint in self.simple_joints] or [self.main_joint.name]
        influences = max(1, self.get_int("ribbonSkinInfluences", 2))

        name = f"{self.prefix}_ribbon_skinCluster"

        if influences == 1 or len(drivers) == 1:
            self.skin_cluster = skinCluster_utilities.skin_to_closest_joints(drivers, self.surface, name=name)
        else:
            self.skin_cluster = skinCluster_utilities.bind_skin(
                drivers, self.surface, name=name, max_influences=min(influences, len(drivers)), dropoffRate=4.0
            )

        return self.skin_cluster
