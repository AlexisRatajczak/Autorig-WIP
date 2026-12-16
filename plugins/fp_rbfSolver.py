# ====================================================================================================================
# FP RBF SOLVER - MAYA PLUGIN (Python API 2.0)
# ====================================================================================================================
#
#   'fpRbfSolver' node: radial basis function interpolation between poses. Loaded by rbf_utilities.load_plugin().
#
#   Inputs
#       input[]                 driver values (one per driver plug, ex: ctrl.translateX)
#       poses[]                 poseName, poseEnable, poseInput[] (driver values of the pose), poseValue[] (driven
#                               values of the pose)
#       kernel                  Gaussian (default) / Linear / Cubic / Thin Plate / Multiquadric / Inverse Multiquadric
#       radius                  kernel width (0 = auto: mean distance between the poses)
#       regularization          added on the matrix diagonal (smoother, no exact pose match)
#       clampInputs             each input clamped between the min / max of the enabled poses on that input: no
#                               extrapolation past the poses, the output holds the last pose (default on)
#       outputMode              Values: output[j] = interpolated poseValue[j]
#                               Pose Weights: output[i] = weight of poses[i] (ex: drive blendshapes)
#       clampWeights            Pose Weights: weights clamped to 0-1
#       normalizeWeights        Pose Weights: weights sum to 1
#       drivenPlug[]            driven plug names (rbf_utilities reconnect), not used by the compute
#   Output
#       output[]                Values: one per poseValue index / Pose Weights: one per pose logical index
#
#   The weight matrix is solved again only when the poses or the solver settings change (cache key).
#
#   RbfSolver (MPxNode)     creator, initialize, compute, solve, clamp_to_poses, evaluate
#   MODULE                  _read_doubles, _distance, _kernel, _solve_linear, initializePlugin, uninitializePlugin
#
# ====================================================================================================================

import math

import maya.api.OpenMaya as om


def maya_useNewAPI():
    """Python API 2.0 plugin."""
    pass


NODE_NAME = "fpRbfSolver"

# Local / development range (0x00000000 - 0x0007ffff): never ship it in a public plugin.
NODE_ID = om.MTypeId(0x0007F3A1)

KERNELS = ("Gaussian", "Linear", "Cubic", "Thin Plate", "Multiquadric", "Inverse Multiquadric")
OUTPUT_MODES = ("Values", "Pose Weights")

MODE_VALUES = 0
MODE_WEIGHTS = 1

# Diagonal added when the matrix is singular (ex: Linear kernel with one pose).
SINGULAR_EPSILON = 1e-6


# --------------------------------------------------
# MATH
# --------------------------------------------------

def _read_doubles(array_handle):

    """Dense list of an MArrayDataHandle of doubles, by logical index (missing indices = 0)."""

    values = {}

    for physical in range(len(array_handle)):
        array_handle.jumpToPhysicalElement(physical)
        values[array_handle.elementLogicalIndex()] = array_handle.inputValue().asDouble()

    if not values:
        return []

    dense = [0.0] * (max(values) + 1)

    for index, value in values.items():
        dense[index] = value

    return dense


def _distance(a, b):
    """Euclidean distance between two lists of the same size."""
    return math.sqrt(sum((x - y) * (x - y) for x, y in zip(a, b)))


def _kernel(distance, radius, kernel):

    """Kernel value at 'distance', 'radius' = width (> 0)."""

    r = distance / radius

    if kernel == 1:
        return r

    if kernel == 2:
        return r * r * r

    if kernel == 3:
        return r * r * math.log(r) if r > 0.0 else 0.0

    if kernel == 4:
        return math.sqrt(1.0 + r * r)

    if kernel == 5:
        return 1.0 / math.sqrt(1.0 + r * r)

    return math.exp(-r * r)


def _solve_linear(matrix, targets):

    """
    Solve matrix . X = targets (N x N, N x M) by Gauss-Jordan elimination with partial
    pivoting. Returns X (N x M), or None if the matrix is singular.
    """

    size = len(matrix)
    columns = len(targets[0]) if targets else 0

    rows = [list(matrix[i]) + list(targets[i]) for i in range(size)]

    for col in range(size):

        pivot = max(range(col, size), key=lambda row: abs(rows[row][col]))

        if abs(rows[pivot][col]) < 1e-12:
            return None

        rows[col], rows[pivot] = rows[pivot], rows[col]

        pivot_value = rows[col][col]
        rows[col] = [value / pivot_value for value in rows[col]]

        for row in range(size):

            if row == col:
                continue

            factor = rows[row][col]

            if factor:
                rows[row] = [value - factor * ref for value, ref in zip(rows[row], rows[col])]

    return [row[size:size + columns] for row in rows]


# --------------------------------------------------
# NODE
# --------------------------------------------------

class RbfSolver(om.MPxNode):

    input = None
    kernel = None
    radius = None
    regularization = None
    clampInputs = None
    outputMode = None
    clampWeights = None
    normalizeWeights = None

    poses = None
    poseName = None
    poseEnable = None
    poseInput = None
    poseValue = None

    drivenPlug = None

    output = None

    def __init__(self):

        om.MPxNode.__init__(self)

        # Solved data, reused while the cache key does not change.
        self._cache_key = None
        self._centers = []
        self._weights = []
        self._radius = 1.0

    @classmethod
    def creator(cls):
        return cls()

    @classmethod
    def initialize(cls):

        numeric = om.MFnNumericAttribute()
        enum = om.MFnEnumAttribute()
        typed = om.MFnTypedAttribute()
        compound = om.MFnCompoundAttribute()

        # -- settings ---------------------------------------------------
        cls.kernel = enum.create("kernel", "krn", 0)
        for index, name in enumerate(KERNELS):
            enum.addField(name, index)
        enum.channelBox = True

        cls.radius = numeric.create("radius", "rad", om.MFnNumericData.kDouble, 0.0)
        numeric.setMin(0.0)
        numeric.channelBox = True

        cls.regularization = numeric.create("regularization", "reg", om.MFnNumericData.kDouble, 0.0)
        numeric.setMin(0.0)
        numeric.channelBox = True

        cls.clampInputs = numeric.create("clampInputs", "ci", om.MFnNumericData.kBoolean, True)
        numeric.channelBox = True

        cls.outputMode = enum.create("outputMode", "om", 0)
        for index, name in enumerate(OUTPUT_MODES):
            enum.addField(name, index)
        enum.channelBox = True

        cls.clampWeights = numeric.create("clampWeights", "cw", om.MFnNumericData.kBoolean, True)
        numeric.channelBox = True

        cls.normalizeWeights = numeric.create("normalizeWeights", "nw", om.MFnNumericData.kBoolean, False)
        numeric.channelBox = True

        # -- drivers ----------------------------------------------------
        cls.input = numeric.create("input", "in", om.MFnNumericData.kDouble, 0.0)
        numeric.array = True
        numeric.usesArrayDataBuilder = True

        # -- poses ------------------------------------------------------
        cls.poseName = typed.create("poseName", "pn", om.MFnData.kString)

        cls.poseEnable = numeric.create("poseEnable", "pe", om.MFnNumericData.kBoolean, True)

        cls.poseInput = numeric.create("poseInput", "pi", om.MFnNumericData.kDouble, 0.0)
        numeric.array = True
        numeric.usesArrayDataBuilder = True

        cls.poseValue = numeric.create("poseValue", "pv", om.MFnNumericData.kDouble, 0.0)
        numeric.array = True
        numeric.usesArrayDataBuilder = True

        cls.poses = compound.create("poses", "ps")
        compound.addChild(cls.poseName)
        compound.addChild(cls.poseEnable)
        compound.addChild(cls.poseInput)
        compound.addChild(cls.poseValue)
        compound.array = True
        compound.usesArrayDataBuilder = True

        # -- driven plug names (reconnection only) -----------------------
        cls.drivenPlug = typed.create("drivenPlug", "dp", om.MFnData.kString)
        typed.array = True

        # -- output -----------------------------------------------------
        cls.output = numeric.create("output", "out", om.MFnNumericData.kDouble, 0.0)
        numeric.array = True
        numeric.usesArrayDataBuilder = True
        numeric.writable = False
        numeric.storable = False

        for attribute in (
            cls.kernel, cls.radius, cls.regularization, cls.clampInputs, cls.outputMode, cls.clampWeights,
            cls.normalizeWeights, cls.input, cls.poses, cls.drivenPlug, cls.output
        ):
            cls.addAttribute(attribute)

        for attribute in (
            cls.kernel, cls.radius, cls.regularization, cls.clampInputs, cls.outputMode, cls.clampWeights,
            cls.normalizeWeights, cls.input, cls.poses, cls.poseEnable, cls.poseInput, cls.poseValue
        ):
            cls.attributeAffects(attribute, cls.output)

    # ----------------------------------------
    # COMPUTE
    # ----------------------------------------

    def compute(self, plug, data):

        if plug != self.output and not (plug.isElement and plug.array() == self.output):
            return None

        inputs = _read_doubles(data.inputArrayValue(self.input))

        kernel = data.inputValue(self.kernel).asShort()
        radius = data.inputValue(self.radius).asDouble()
        regularization = data.inputValue(self.regularization).asDouble()
        clamp_inputs = data.inputValue(self.clampInputs).asBool()
        mode = data.inputValue(self.outputMode).asShort()
        clamp = data.inputValue(self.clampWeights).asBool()
        normalize = data.inputValue(self.normalizeWeights).asBool()

        # Enabled poses: (logical index, driver values, driven values). Every logical index kept for Pose Weights.
        poses = []
        all_indices = []

        pose_handle = data.inputArrayValue(self.poses)

        for physical in range(len(pose_handle)):

            pose_handle.jumpToPhysicalElement(physical)

            index = pose_handle.elementLogicalIndex()
            element = pose_handle.inputValue()

            all_indices.append(index)

            if not element.child(self.poseEnable).asBool():
                continue

            poses.append((
                index,
                _read_doubles(om.MArrayDataHandle(element.child(self.poseInput))),
                _read_doubles(om.MArrayDataHandle(element.child(self.poseValue))),
            ))

        dimension = max([len(inputs)] + [len(pose[1]) for pose in poses])
        inputs = inputs + [0.0] * (dimension - len(inputs))

        key = (kernel, radius, regularization, mode, dimension, tuple(
            (index, tuple(pose_input), tuple(pose_value)) for index, pose_input, pose_value in poses
        ))

        if key != self._cache_key:
            self.solve(poses, dimension, kernel, radius, regularization, mode)
            self._cache_key = key

        if clamp_inputs:
            inputs = self.clamp_to_poses(inputs)

        values = self.evaluate(inputs, kernel)

        outputs = {}

        if mode == MODE_WEIGHTS:

            if clamp:
                values = [min(1.0, max(0.0, value)) for value in values]

            total = sum(values)

            if normalize and total > 1e-12:
                values = [value / total for value in values]

            # output[i] = weight of poses[i]: disabled poses at 0.
            outputs = {index: 0.0 for index in all_indices}
            outputs.update({pose[0]: value for pose, value in zip(poses, values)})

        else:
            outputs = dict(enumerate(values))

        out_handle = data.outputArrayValue(self.output)
        builder = out_handle.builder()

        for index, value in outputs.items():
            builder.addElement(index).setDouble(value)

        out_handle.set(builder)
        out_handle.setAllClean()

        data.setClean(plug)

    # ----------------------------------------
    # SOLVE / EVALUATE
    # ----------------------------------------

    def solve(self, poses, dimension, kernel, radius, regularization, mode):

        """
        Weight matrix W (N poses x M outputs) of Phi . W = Y, Phi[i][j] = kernel(|pi - pj|)
        (+ regularization on the diagonal). Y: poseValue (Values) or identity (Pose Weights).
        Radius 0: mean distance between the poses.
        """

        self._centers = [pose[1] + [0.0] * (dimension - len(pose[1])) for pose in poses]
        self._weights = []

        count = len(self._centers)

        if not count:
            return

        if radius <= 0.0:

            distances = [
                _distance(self._centers[i], self._centers[j])
                for i in range(count) for j in range(i + 1, count)
            ]

            radius = sum(distances) / len(distances) if distances else 1.0

        self._radius = radius if radius > 1e-9 else 1.0

        if mode == MODE_WEIGHTS:
            targets = [[1.0 if i == j else 0.0 for j in range(count)] for i in range(count)]
        else:
            width = max(len(pose[2]) for pose in poses)
            targets = [pose[2] + [0.0] * (width - len(pose[2])) for pose in poses]

        matrix = [
            [
                _kernel(_distance(self._centers[i], self._centers[j]), self._radius, kernel)
                + (regularization if i == j else 0.0)
                for j in range(count)
            ]
            for i in range(count)
        ]

        weights = _solve_linear(matrix, targets)

        if weights is None:

            for i in range(count):
                matrix[i][i] += SINGULAR_EPSILON

            weights = _solve_linear(matrix, targets)

        if weights is None:
            om.MGlobal.displayWarning(f"{NODE_NAME} : matrice singulière (poses identiques ?), sortie à 0.")
            weights = [[0.0] * len(targets[0]) for _ in range(count)]

        self._weights = weights

    def clamp_to_poses(self, inputs):

        """
        Each input clamped between the min / max of the solved poses on that input (box of
        the poses): past the last pose the output holds it instead of extrapolating.
        """

        if not self._centers:
            return inputs

        return [
            min(max(value, min(center[i] for center in self._centers)), max(center[i] for center in self._centers))
            for i, value in enumerate(inputs)
        ]

    def evaluate(self, inputs, kernel):

        """Interpolated outputs at 'inputs': sum_i kernel(|x - pi|) * W[i]."""

        if not self._weights:
            return []

        phis = [_kernel(_distance(inputs, center), self._radius, kernel) for center in self._centers]

        width = len(self._weights[0])

        return [sum(phi * row[j] for phi, row in zip(phis, self._weights)) for j in range(width)]


# --------------------------------------------------
# PLUGIN
# --------------------------------------------------

def initializePlugin(plugin):

    fn_plugin = om.MFnPlugin(plugin, "FACIAL_PIPELINE", "1.0", "Any")

    try:
        fn_plugin.registerNode(NODE_NAME, NODE_ID, RbfSolver.creator, RbfSolver.initialize)
    except Exception:
        om.MGlobal.displayError(f"Impossible d'enregistrer le node '{NODE_NAME}'.")
        raise


def uninitializePlugin(plugin):

    fn_plugin = om.MFnPlugin(plugin)

    try:
        fn_plugin.deregisterNode(NODE_ID)
    except Exception:
        om.MGlobal.displayError(f"Impossible de désenregistrer le node '{NODE_NAME}'.")
        raise
