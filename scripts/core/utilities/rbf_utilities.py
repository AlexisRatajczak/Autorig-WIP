# ====================================================================================================================
# RBF UTILITIES
# ====================================================================================================================
#
#   Tools around the 'fpRbfSolver' node (plugins/fp_rbfSolver.py): drivers -> input[], output[] -> driven, poses
#   stored on the node (driver values + driven values). Workflow:
#
#       rbf = RbfSolver("L_brow_rbf").create(kernel="Gaussian")
#       rbf.set_drivers(["L_brow_ctrl.translate"])                 # compound plugs expanded (X, Y, Z)
#       rbf.set_driven(["L_brow_in_jnt.rotate", "L_brow_out_jnt.translateY"])
#       rbf.add_pose(name="rest")                                  # current driver + driven values
#       rbf.disconnect_driven()                                    # edit the driven by hand...
#       rbf.add_pose(name="up")                                    # ...move driver + driven, capture
#       rbf.connect_driven()
#
#   Pose Weights mode (output[i] = weight of poses[i], ex: blendshape targets): set_driven not needed,
#   connect_pose_weight(index, plug).
#
#   Naming: '{C|L|R}_{baseName}_{index:02d}_rbf', stored on the node (rbfBaseName / rbfSide / rbfIndex). A mirror
#   RBF (L_ <-> R_ drivers / driven, same poses) is linked both ways through 'mirrorRbf' (message).
#
#   MODULE
#       load_plugin(), unload_plugin()                  - load / unload fp_rbfSolver.py
#       list_rbf_nodes()                                - every fpRbfSolver of the scene
#       build_name(base_name, side, index)              - '{C|L|R}_{base}_{index:02d}_rbf'
#       free_name(base_name, side, index, ignore)       - build_name with the first free index from 'index'
#       get_mirror_name(name), mirror_plug(plug)        - L_ <-> R_ swap of a node name / of the node of a plug
#       expand_plugs(plugs)                             - compound plugs -> scalar child plugs
#       get_plug_values(plugs), set_plug_values(plugs, values) - read / write scalar plugs
#   RBFSOLVER (class)
#       __init__(name)                                  - wraps a node name, creates nothing
#       create(kernel, radius, regularization, mode, clamp, normalize) - node + settings
#       create_named(base_name, side, index, **settings) [classmethod] - node named from side / base / index
#       exists(), delete()
#       NAMING      get_naming(), set_naming(base_name, side, index) (renames the node)
#       COPY        duplicate(base_name, side, index), create_mirror(negate_attrs), get_mirror(), link_mirror(other)
#       SETTINGS    set_kernel, set_radius, set_regularization, set_clamp_inputs, set_output_mode, set_clamp_weights,
#                   set_normalize_weights, get_settings
#       DRIVERS     set_drivers(plugs), get_drivers(), get_driver_values()
#       DRIVEN      set_driven(plugs), get_driven(), get_driven_values(), disconnect_driven(), connect_driven(),
#                   is_driven_connected(), connect_pose_weight(index, plug)
#       POSES       pose_indices(), add_pose(input_values, output_values, name, enabled), update_pose(index, ...),
#                   remove_pose(index), clear_poses(), get_pose(index), get_poses(), set_pose_enabled(index, enabled),
#                   rename_pose(index, name), find_pose(name), go_to_pose(index, driven)
#       DATA        get_data(), set_data(data, connect_driven), from_data(data) [classmethod]
#   FILE
#       export_rbfs(nodes, filepath)                    - every RBF (or 'nodes') to a dict / .json
#       import_rbfs(source, names)                      - rebuild / update the RBFs of a dict / .json
#
# ====================================================================================================================

import os

import maya.cmds as cmds

PLUGIN_NAME = "fp_rbfSolver"
# Project root plugins folder: FACIAL_PIPELINE/plugins (this file: FACIAL_PIPELINE/scripts/core/utilities).
PLUGIN_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "plugins"))
PLUGIN_PATH = os.path.join(PLUGIN_DIR, f"{PLUGIN_NAME}.py")

NODE_TYPE = "fpRbfSolver"

# Same order as the node enums (plugins/fp_rbfSolver.py).
KERNELS = ("Gaussian", "Linear", "Cubic", "Thin Plate", "Multiquadric", "Inverse Multiquadric")
OUTPUT_MODES = ("Values", "Pose Weights")

# Naming (same sides as the autorig modules).
SIDES = ("Center", "Left", "Right")
SIDE_PREFIXES = {"Center": "C", "Left": "L", "Right": "R"}
MIRROR_SIDES = {"Left": "Right", "Right": "Left"}
NAME_SUFFIX = "rbf"

# Dynamic attributes of the naming / mirror link (added by RbfSolver.set_naming / link_mirror).
NAMING_ATTRS = ("rbfBaseName", "rbfSide", "rbfIndex")
MIRROR_ATTR = "mirrorRbf"


# --------------------------------------------------
# PLUGIN
# --------------------------------------------------

def load_plugin():

    """Load fp_rbfSolver.py (PLUGIN_PATH) if needed. Returns True when loaded."""

    try:
        if cmds.pluginInfo(PLUGIN_NAME, query=True, loaded=True):
            return True
    except RuntimeError:
        pass

    if not os.path.exists(PLUGIN_PATH):
        cmds.warning(f"Plugin RBF introuvable : {PLUGIN_PATH}")
        return False

    cmds.loadPlugin(PLUGIN_PATH, quiet=True)

    return bool(cmds.pluginInfo(PLUGIN_NAME, query=True, loaded=True))


def unload_plugin():

    """Unload the plugin (to reload a new version). Refused while fpRbfSolver nodes exist."""

    try:
        if not cmds.pluginInfo(PLUGIN_NAME, query=True, loaded=True):
            return True
    except RuntimeError:
        return True

    if list_rbf_nodes():
        cmds.warning("Des nodes fpRbfSolver existent encore : supprime-les (ou nouvelle scène) avant de décharger le plugin.")
        return False

    cmds.unloadPlugin(PLUGIN_NAME, force=True)

    return True


def list_rbf_nodes():
    """Every fpRbfSolver node of the scene ([] if the plugin is not loaded)."""

    try:
        return cmds.ls(type=NODE_TYPE) or []
    except RuntimeError:
        return []


# --------------------------------------------------
# NAMING
# --------------------------------------------------

def build_name(base_name, side="Center", index=0):
    """'{C|L|R}_{base_name}_{index:02d}_rbf' (side: SIDES name or index)."""

    side = SIDES[_enum_index(side, SIDES)]

    return f"{SIDE_PREFIXES[side]}_{base_name}_{int(index):02d}_{NAME_SUFFIX}"


def free_name(base_name, side="Center", index=0, ignore=None):

    """build_name with the first index >= 'index' whose name is free ('ignore': a node allowed to own it)."""

    index = int(index)

    while True:

        name = build_name(base_name, side, index)

        if not cmds.objExists(name) or name == ignore:
            return name, index

        index += 1


def get_mirror_name(name):
    """'name' with its side prefix swapped (L_ <-> R_), else None."""

    short = name.split("|")[-1]

    for side, mirror in (("L_", "R_"), ("R_", "L_")):
        if short.startswith(side):
            return mirror + short[len(side):]

    return None


def mirror_plug(plug):
    """'L_x.attr' -> 'R_x.attr' (and back); a plug without side prefix is kept as is."""

    if not plug:
        return plug

    node, _, attr = plug.partition(".")
    mirror = get_mirror_name(node)

    return f"{mirror}.{attr}" if mirror else plug


# --------------------------------------------------
# PLUGS
# --------------------------------------------------

def expand_plugs(plugs, keep_missing=False):

    """
    Scalar plugs of 'plugs': a compound plug (ex: 'ctrl.translate') becomes its children
    ('ctrl.translateX', ...), a scalar plug is kept. Missing plugs are skipped (warning),
    or kept as is with 'keep_missing' (index alignment).
    """

    result = []

    for plug in plugs or []:

        if not cmds.objExists(plug):

            cmds.warning(f"Plug introuvable : {plug}")

            if keep_missing:
                result.append(plug)

            continue

        node, attr = plug.split(".", 1)
        children = cmds.attributeQuery(attr, node=node, listChildren=True) if "[" not in attr else None

        if children:
            result.extend(f"{node}.{child}" for child in children)
        else:
            result.append(plug)

    return result


def get_plug_values(plugs):
    """Float value of each scalar plug."""

    return [float(cmds.getAttr(plug)) for plug in plugs]


def set_plug_values(plugs, values):

    """Set each scalar plug; locked or connected plugs are skipped. Returns the plugs set."""

    done = []

    for plug, value in zip(plugs, values):

        if cmds.getAttr(plug, lock=True) or cmds.listConnections(plug, source=True, destination=False, plugs=True):
            continue

        cmds.setAttr(plug, value)
        done.append(plug)

    return done


def _get_multi(plug):

    """Dense list of a multi double attribute, by logical index (missing indices = 0)."""

    indices = cmds.getAttr(plug, multiIndices=True) or []

    if not indices:
        return []

    values = [0.0] * (max(indices) + 1)

    for index in indices:
        values[index] = float(cmds.getAttr(f"{plug}[{index}]"))

    return values


def _set_multi(plug, values):

    """Write 'values' into a multi double attribute, extra indices removed."""

    for index, value in enumerate(values):
        cmds.setAttr(f"{plug}[{index}]", float(value))

    for index in cmds.getAttr(plug, multiIndices=True) or []:
        if index >= len(values):
            cmds.removeMultiInstance(f"{plug}[{index}]", b=True)


def _enum_index(value, names):

    """Enum index of 'value' (index or name, case insensitive)."""

    if isinstance(value, int):
        return value

    lowered = [name.lower() for name in names]

    if str(value).lower() not in lowered:
        raise ValueError(f"'{value}' inconnu, attendu : {', '.join(names)}")

    return lowered.index(str(value).lower())


# --------------------------------------------------
# RBF SOLVER
# --------------------------------------------------

class RbfSolver:

    def __init__(self, name):
        """Wrap the fpRbfSolver node 'name' (existing or not), creates nothing (see create())."""

        self.name = name

    # ----------------------------------------
    # CREATE
    # ----------------------------------------

    def create(self, kernel="Gaussian", radius=0.0, regularization=0.0, mode="Values", clamp=True, normalize=False,
               clamp_inputs=True):

        """
        Create the node (plugin loaded first) with its settings. A node of the same
        name is reused. Returns self.
        """

        if not load_plugin():
            raise RuntimeError("Plugin fp_rbfSolver non chargé.")

        if not cmds.objExists(self.name):
            self.name = cmds.createNode(NODE_TYPE, name=self.name)

        self.set_kernel(kernel)
        self.set_radius(radius)
        self.set_regularization(regularization)
        self.set_output_mode(mode)
        self.set_clamp_weights(clamp)
        self.set_normalize_weights(normalize)
        self.set_clamp_inputs(clamp_inputs)

        return self

    @classmethod
    def create_named(cls, base_name, side="Center", index=0, **settings):

        """
        New node '{C|L|R}_{base_name}_{index:02d}_rbf' (first free index from 'index'),
        naming stored on it, create() 'settings'. Returns the RbfSolver.
        """

        name, index = free_name(base_name, side, index)

        rbf = cls(name).create(**settings)
        rbf._write_naming(base_name, side, index)

        return rbf

    def exists(self):
        """True if the node exists and is a fpRbfSolver."""

        return cmds.objExists(self.name) and cmds.nodeType(self.name) == NODE_TYPE

    def delete(self):
        """Delete the node (the driven plugs keep their last value)."""

        if cmds.objExists(self.name):
            cmds.delete(self.name)

    # ----------------------------------------
    # NAMING
    # ----------------------------------------

    def get_naming(self):

        """
        {base_name, side, index}: stored naming attributes, else read from the node name
        ('L_brow_00_rbf'), else (name, 'Center', 0).
        """

        if all(cmds.attributeQuery(attr, node=self.name, exists=True) for attr in NAMING_ATTRS):

            return {
                "base_name": cmds.getAttr(f"{self.name}.rbfBaseName") or "",
                "side": SIDES[cmds.getAttr(f"{self.name}.rbfSide")],
                "index": cmds.getAttr(f"{self.name}.rbfIndex"),
            }

        parts = self.name.split("|")[-1].split("_")
        prefixes = {prefix: side for side, prefix in SIDE_PREFIXES.items()}

        if len(parts) >= 4 and parts[0] in prefixes and parts[-1] == NAME_SUFFIX and parts[-2].isdigit():
            return {"base_name": "_".join(parts[1:-2]), "side": prefixes[parts[0]], "index": int(parts[-2])}

        return {"base_name": self.name.split("|")[-1], "side": "Center", "index": 0}

    def set_naming(self, base_name, side="Center", index=0):

        """
        Rename the node '{C|L|R}_{base_name}_{index:02d}_rbf' (first free index from 'index',
        this node aside) and store the naming. The mirror link follows the rename. Returns the name.
        """

        base_name = base_name.strip()

        if not base_name:
            raise ValueError("Nom vide.")

        name, index = free_name(base_name, side, index, ignore=self.name)

        if name != self.name:
            self.name = cmds.rename(self.name, name)

        self._write_naming(base_name, side, index)

        return self.name

    def _write_naming(self, base_name, side, index):

        """Naming attributes (rbfBaseName / rbfSide / rbfIndex), added if missing."""

        if not cmds.attributeQuery("rbfBaseName", node=self.name, exists=True):
            cmds.addAttr(self.name, longName="rbfBaseName", dataType="string")

        if not cmds.attributeQuery("rbfSide", node=self.name, exists=True):
            cmds.addAttr(self.name, longName="rbfSide", attributeType="enum", enumName=":".join(SIDES))

        if not cmds.attributeQuery("rbfIndex", node=self.name, exists=True):
            cmds.addAttr(self.name, longName="rbfIndex", attributeType="long", minValue=0)

        cmds.setAttr(f"{self.name}.rbfBaseName", base_name, type="string")
        cmds.setAttr(f"{self.name}.rbfSide", _enum_index(side, SIDES))
        cmds.setAttr(f"{self.name}.rbfIndex", int(index))

    # ----------------------------------------
    # COPY (duplicate / mirror)
    # ----------------------------------------

    def duplicate(self, base_name=None, side=None, index=None):

        """
        Copy of the node (settings, drivers, poses) named from 'base_name' / 'side' /
        'index' (this node naming by default, next free index). The driven names are
        kept but NOT connected (they stay on this node): set_driven on the copy.
        Returns the new RbfSolver.
        """

        naming = self.get_naming()

        copy = RbfSolver.create_named(
            naming["base_name"] if base_name is None else base_name,
            naming["side"] if side is None else side,
            naming["index"] if index is None else index,
        )

        data = self.get_data()
        copy.set_data(data, connect_driven=False)

        return copy

    def create_mirror(self, negate_attrs=()):

        """
        Mirror RBF (Left <-> Right): drivers / driven on the other side objects (L_ <-> R_),
        same settings and poses, the pose values of the 'negate_attrs' attributes (ex:
        ("translateX",)) negated. Existing mirror (link or name): updated in place.
        Missing mirror plugs are warned (driver input left empty, driven not connected).
        Linked both ways (mirrorRbf). Returns the mirror RbfSolver.
        """

        naming = self.get_naming()

        if naming["side"] not in MIRROR_SIDES:
            raise ValueError(f"{self.name} : side '{naming['side']}', seuls Left / Right se mirrorent.")

        mirror_side = MIRROR_SIDES[naming["side"]]

        mirror = self.get_mirror()

        if mirror is None:

            name = build_name(naming["base_name"], mirror_side, naming["index"])

            if cmds.objExists(name) and cmds.nodeType(name) == NODE_TYPE:
                mirror = RbfSolver(name)
            else:
                mirror = RbfSolver.create_named(naming["base_name"], mirror_side, naming["index"])

        mirror._write_naming(naming["base_name"], mirror_side, mirror.get_naming()["index"])

        data = self.get_data()

        negate = set(negate_attrs or ())

        input_signs = [-1.0 if plug and plug.rpartition(".")[2] in negate else 1.0 for plug in data["drivers"]]
        output_signs = [-1.0 if plug and plug.rpartition(".")[2] in negate else 1.0 for plug in data["driven"]]

        data["drivers"] = [mirror_plug(plug) for plug in data["drivers"]]
        data["driven"] = [mirror_plug(plug) for plug in data["driven"]]

        for pose in data["poses"]:
            pose["input"] = [value * (input_signs[i] if i < len(input_signs) else 1.0) for i, value in enumerate(pose["input"])]
            pose["output"] = [value * (output_signs[i] if i < len(output_signs) else 1.0) for i, value in enumerate(pose["output"])]

        mirror.set_data(data)

        self.link_mirror(mirror)

        return mirror

    def get_mirror(self):
        """RbfSolver linked through 'mirrorRbf', or None."""

        if not cmds.attributeQuery(MIRROR_ATTR, node=self.name, exists=True):
            return None

        sources = cmds.listConnections(f"{self.name}.{MIRROR_ATTR}", source=True, destination=False) or []

        return RbfSolver(sources[0]) if sources else None

    def link_mirror(self, other):

        """Link this node and 'other' both ways (message 'mirrorRbf')."""

        for node, target in ((self.name, other.name), (other.name, self.name)):

            if not cmds.attributeQuery(MIRROR_ATTR, node=target, exists=True):
                cmds.addAttr(target, longName=MIRROR_ATTR, attributeType="message")

            cmds.connectAttr(f"{node}.message", f"{target}.{MIRROR_ATTR}", force=True)

    # ----------------------------------------
    # SETTINGS
    # ----------------------------------------

    def set_kernel(self, kernel):
        """Kernel by index or name (KERNELS)."""
        cmds.setAttr(f"{self.name}.kernel", _enum_index(kernel, KERNELS))

    def set_radius(self, radius):
        """Kernel width, 0 = auto (mean distance between the poses)."""
        cmds.setAttr(f"{self.name}.radius", max(0.0, float(radius)))

    def set_regularization(self, value):
        """Diagonal regularization (0 = exact pose match, higher = smoother)."""
        cmds.setAttr(f"{self.name}.regularization", max(0.0, float(value)))

    def set_clamp_inputs(self, value):
        """Inputs clamped to the min / max of the poses: no extrapolation past the poses."""
        cmds.setAttr(f"{self.name}.clampInputs", bool(value))

    def set_output_mode(self, mode):
        """'Values' (interpolated driven values) or 'Pose Weights' (one weight per pose)."""
        cmds.setAttr(f"{self.name}.outputMode", _enum_index(mode, OUTPUT_MODES))

    def set_clamp_weights(self, value):
        """Pose Weights mode: weights clamped to 0-1."""
        cmds.setAttr(f"{self.name}.clampWeights", bool(value))

    def set_normalize_weights(self, value):
        """Pose Weights mode: weights sum to 1."""
        cmds.setAttr(f"{self.name}.normalizeWeights", bool(value))

    def get_settings(self):

        """{kernel, radius, regularization, clamp_inputs, mode, clamp, normalize}, enums as names."""

        return {
            "kernel": KERNELS[cmds.getAttr(f"{self.name}.kernel")],
            "radius": cmds.getAttr(f"{self.name}.radius"),
            "regularization": cmds.getAttr(f"{self.name}.regularization"),
            "clamp_inputs": cmds.getAttr(f"{self.name}.clampInputs"),
            "mode": OUTPUT_MODES[cmds.getAttr(f"{self.name}.outputMode")],
            "clamp": cmds.getAttr(f"{self.name}.clampWeights"),
            "normalize": cmds.getAttr(f"{self.name}.normalizeWeights"),
        }

    # ----------------------------------------
    # DRIVERS
    # ----------------------------------------

    def set_drivers(self, plugs):

        """
        Connect the driver plugs (compound expanded, expand_plugs) to input[0..n], previous
        drivers disconnected. Existing poses keep their values (same order expected).
        Returns the driver plugs.
        """

        for index in cmds.getAttr(f"{self.name}.input", multiIndices=True) or []:

            destination = f"{self.name}.input[{index}]"

            for source in cmds.listConnections(destination, source=True, destination=False, plugs=True) or []:
                cmds.disconnectAttr(source, destination)

            cmds.removeMultiInstance(destination, b=True)

        plugs = expand_plugs(plugs)

        for index, plug in enumerate(plugs):
            cmds.connectAttr(plug, f"{self.name}.input[{index}]", force=True)

        return plugs

    def get_drivers(self):

        """Driver plugs, in input order (None for an input without connection)."""

        drivers = []

        for index in range(len(_get_multi(f"{self.name}.input"))):

            sources = cmds.listConnections(
                f"{self.name}.input[{index}]", source=True, destination=False, plugs=True, skipConversionNodes=True
            ) or []

            drivers.append(sources[0] if sources else None)

        return drivers

    def get_driver_values(self):
        """Current input values (what the solver reads)."""

        return _get_multi(f"{self.name}.input")

    # ----------------------------------------
    # DRIVEN
    # ----------------------------------------

    def set_driven(self, plugs, connect=True):

        """
        Store the driven plugs (compound expanded) in drivenPlug[] and connect output[i]
        -> plug i (Values mode, 'connect'). Previous driven disconnected. Returns the driven plugs.
        """

        self.disconnect_driven()

        for index in cmds.getAttr(f"{self.name}.drivenPlug", multiIndices=True) or []:
            cmds.removeMultiInstance(f"{self.name}.drivenPlug[{index}]", b=True)

        plugs = expand_plugs(plugs, keep_missing=True)

        for index, plug in enumerate(plugs):
            cmds.setAttr(f"{self.name}.drivenPlug[{index}]", plug, type="string")

        if connect:
            self.connect_driven()

        return plugs

    def get_driven(self):
        """Stored driven plugs, in output order."""

        indices = cmds.getAttr(f"{self.name}.drivenPlug", multiIndices=True) or []

        return [cmds.getAttr(f"{self.name}.drivenPlug[{index}]") for index in sorted(indices)]

    def get_driven_values(self):
        """Current value of each driven plug (the RBF output while connected)."""

        return get_plug_values([plug for plug in self.get_driven() if cmds.objExists(plug)])

    def disconnect_driven(self):

        """Disconnect output[] from the driven plugs (they keep their value): edit a pose by hand."""

        for plug in self.get_driven():

            if not cmds.objExists(plug):
                continue

            # Through a unitConversion (angular driven: rotate) too: its direct source is disconnected.
            sources = cmds.listConnections(plug, source=True, destination=False, plugs=True, skipConversionNodes=True) or []

            if not any(source.split(".")[0] == self.name for source in sources):
                continue

            for source in cmds.listConnections(plug, source=True, destination=False, plugs=True) or []:
                cmds.disconnectAttr(source, plug)

    def connect_driven(self):

        """(Re)connect output[i] -> driven plug i. Missing plugs skipped. Returns the connected plugs."""

        connected = []

        for index, plug in enumerate(self.get_driven()):

            if not cmds.objExists(plug):
                cmds.warning(f"Driven introuvable : {plug}")
                continue

            cmds.connectAttr(f"{self.name}.output[{index}]", plug, force=True)
            connected.append(plug)

        return connected

    def is_driven_connected(self):
        """True if every existing driven plug is fed by this node."""

        for plug in self.get_driven():

            if not cmds.objExists(plug):
                continue

            sources = cmds.listConnections(plug, source=True, destination=False, skipConversionNodes=True) or []

            if self.name not in sources:
                return False

        return True

    def connect_pose_weight(self, index, plug):

        """Pose Weights mode: connect output[index] (weight of poses[index]) to 'plug' (ex: a blendshape weight)."""

        cmds.connectAttr(f"{self.name}.output[{index}]", plug, force=True)

        return plug

    # ----------------------------------------
    # POSES
    # ----------------------------------------

    def pose_indices(self):
        """Logical indices of the poses, sorted."""

        return sorted(cmds.getAttr(f"{self.name}.poses", multiIndices=True) or [])

    def add_pose(self, input_values=None, output_values=None, name=None, enabled=True):

        """
        New pose at the next free index. None values: current driver values / current
        driven values (disconnect_driven first to capture a hand edited driven).
        Returns the pose index.
        """

        indices = self.pose_indices()
        index = indices[-1] + 1 if indices else 0

        self._write_pose(
            index,
            self.get_driver_values() if input_values is None else input_values,
            self.get_driven_values() if output_values is None else output_values,
            name or f"pose{index}",
            enabled
        )

        return index

    def update_pose(self, index, input_values=None, output_values=None):

        """
        Replace the values of pose 'index'. None: current driver / driven values
        (keeps the name and enable state). Returns the index.
        """

        if index not in self.pose_indices():
            raise IndexError(f"{self.name} : pas de pose {index}.")

        pose = self.get_pose(index)

        self._write_pose(
            index,
            self.get_driver_values() if input_values is None else input_values,
            self.get_driven_values() if output_values is None else output_values,
            pose["name"],
            pose["enabled"]
        )

        return index

    def _write_pose(self, index, input_values, output_values, name, enabled):

        """Write the whole pose 'index' (name, enable, poseInput[], poseValue[])."""

        pose = f"{self.name}.poses[{index}]"

        cmds.setAttr(f"{pose}.poseName", name, type="string")
        cmds.setAttr(f"{pose}.poseEnable", bool(enabled))

        _set_multi(f"{pose}.poseInput", input_values)
        _set_multi(f"{pose}.poseValue", output_values)

    def remove_pose(self, index):
        """Remove pose 'index' (the other indices do not move: Pose Weights outputs stay valid)."""

        cmds.removeMultiInstance(f"{self.name}.poses[{index}]", b=True)

    def clear_poses(self):
        """Remove every pose."""

        for index in self.pose_indices():
            self.remove_pose(index)

    def get_pose(self, index):

        """{index, name, enabled, input, output} of pose 'index'."""

        pose = f"{self.name}.poses[{index}]"

        return {
            "index": index,
            "name": cmds.getAttr(f"{pose}.poseName") or "",
            "enabled": bool(cmds.getAttr(f"{pose}.poseEnable")),
            "input": _get_multi(f"{pose}.poseInput"),
            "output": _get_multi(f"{pose}.poseValue"),
        }

    def get_poses(self):
        """get_pose() of every pose, by index."""

        return [self.get_pose(index) for index in self.pose_indices()]

    def set_pose_enabled(self, index, enabled=True):
        """Enable / disable pose 'index' (disabled: ignored by the solve, weight 0)."""

        cmds.setAttr(f"{self.name}.poses[{index}].poseEnable", bool(enabled))

    def rename_pose(self, index, name):
        cmds.setAttr(f"{self.name}.poses[{index}].poseName", name, type="string")

    def find_pose(self, name):
        """Index of the first pose named 'name', or None."""

        for index in self.pose_indices():
            if cmds.getAttr(f"{self.name}.poses[{index}].poseName") == name:
                return index

        return None

    def go_to_pose(self, index, driven=False):

        """
        Put the drivers on pose 'index' (locked / connected plugs skipped). 'driven': also
        set the driven values (only effective once disconnect_driven()). Returns the plugs set.
        """

        pose = self.get_pose(index)

        drivers = self.get_drivers()

        done = set_plug_values(
            [plug for plug in drivers if plug],
            [value for plug, value in zip(drivers, pose["input"]) if plug]
        )

        if driven:
            done += set_plug_values(self.get_driven(), pose["output"])

        return done

    # ----------------------------------------
    # DATA (export / import)
    # ----------------------------------------

    def get_data(self):

        """{name, naming, settings, drivers, driven, poses}: everything to rebuild the node (JSON friendly)."""

        return {
            "name": self.name,
            "naming": self.get_naming(),
            "settings": self.get_settings(),
            "drivers": self.get_drivers(),
            "driven": self.get_driven(),
            "poses": self.get_poses(),
        }

    def set_data(self, data, connect_driven=True):

        """
        Apply get_data() 'data' on this node (created if needed): settings, drivers and
        driven that exist (driven connected if 'connect_driven'), poses rebuilt at their
        index. The naming is applied by from_data only (it renames). Returns self.
        """

        settings = data.get("settings") or {}

        self.create(
            kernel=settings.get("kernel", "Gaussian"),
            radius=settings.get("radius", 0.0),
            regularization=settings.get("regularization", 0.0),
            mode=settings.get("mode", "Values"),
            clamp=settings.get("clamp", True),
            normalize=settings.get("normalize", False),
            clamp_inputs=settings.get("clamp_inputs", True),
        )

        # Drivers by index (a missing one leaves its input empty): the pose values stay aligned.
        self.set_drivers([])

        for index, plug in enumerate(data.get("drivers") or []):

            if plug and cmds.objExists(plug):
                cmds.connectAttr(plug, f"{self.name}.input[{index}]", force=True)
            else:
                cmds.warning(f"{self.name} : driver introuvable '{plug}' (input[{index}]).")

        self.clear_poses()

        for pose in data.get("poses") or []:
            self._write_pose(
                pose["index"], pose.get("input") or [], pose.get("output") or [],
                pose.get("name") or f"pose{pose['index']}", pose.get("enabled", True)
            )

        # Every driven name stored (index = output index), only the existing ones connected.
        self.set_driven([plug for plug in data.get("driven") or [] if plug], connect=connect_driven)

        return self

    @classmethod
    def from_data(cls, data):
        """New RbfSolver built from get_data() 'data' (naming stored when the data has one)."""

        rbf = cls(data["name"]).set_data(data)

        naming = data.get("naming")

        if naming:
            rbf._write_naming(naming["base_name"], naming["side"], naming["index"])

        return rbf


# --------------------------------------------------
# FILE (export / import)
# --------------------------------------------------

FILE_VERSION = 1


def export_rbfs(nodes=None, filepath=None):

    """
    get_data() of 'nodes' (every fpRbfSolver when None) to a dict, written to 'filepath'
    (.json) when given: {"version": 1, "rbfs": [data, ...]}.
    """

    import json

    data = {"version": FILE_VERSION, "rbfs": []}

    for node in (list_rbf_nodes() if nodes is None else nodes):
        if cmds.objExists(node):
            data["rbfs"].append(RbfSolver(node).get_data())

    if filepath:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

    return data


def import_rbfs(source, names=None):

    """
    Rebuild the RBFs of 'source' (export_rbfs dict, or .json path): an existing node is
    updated (set_data), a missing one created (from_data). 'names': only those RBFs.
    Returns {"applied": [name], "failed": [(name, error)]}.
    """

    import json

    if isinstance(source, str):
        with open(source, "r", encoding="utf-8") as file:
            source = json.load(file)

    if not load_plugin():
        raise RuntimeError("Plugin RBF non chargé.")

    report = {"applied": [], "failed": []}

    for data in (source or {}).get("rbfs") or []:

        name = data.get("name")

        if not name or (names is not None and name not in names):
            continue

        try:
            rbf = RbfSolver(name)

            if rbf.exists():
                rbf.set_data(data)
            else:
                RbfSolver.from_data(data)

            report["applied"].append(name)
        except Exception as error:
            report["failed"].append((name, str(error)))
            cmds.warning(f"RBF '{name}' : {error}")

    return report
