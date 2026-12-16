# ====================================================================================================================
# CORRECTIVE UTILITIES
# ====================================================================================================================
#
#   Shared by the correctiveBase guides (placement of the corrective guides) and builders (RBF poses): the world
#   direction of a corrective around a joint, from its kind and direction name, and the corrective guide shape.
#
#   KINDS (how the direction names map to the joint, all directions perpendicular to the joint aim axis)
#       ball_arm        free swing, up / down = world Y, in / out = world Z (front / back)        shoulder, wrist
#       ball_leg        free swing, front / back = world Z, in / out = toward / away from the body  hip, ankle,
#                       center (world X, side from the joint position)                              clavicle
#       hinge_flex      bend plane only (around the joint up axis), in = flexion (toward the       elbow
#                       parent bone), out = extension
#       hinge_world     bend plane only, the world direction (front / back / up / down) picks       knee, toes
#                       the side of the bend
#       hinge_curl      bend plane only, in = positive rotation around the up axis (finger curl,   finger phalanges
#                       'invert' flips it), out = negative
#   A reference parallel to the bone (ex: up / down on a vertical arm) falls back on a signed second reference
#   (up / down = away from / toward the body, front / back = world up / down, in / out = world front / back).
#
#   FUNCTIONS
#       direction_vector(kind, direction, aim, up, position, flex, invert)  - unit world direction (MVector)
#       pose_vector(aim, direction, angle)                                    - aim swung toward it by 'angle'
#       chain_frame(positions, index, guide_matrix)                           - (aim, up) of a guide chain joint
#       frame_matrix(position, aim, direction)                                - world matrix X = aim, Y = direction
#       add_guide_shape(node, size, color)                                    - corrective guide curves
#
# ====================================================================================================================

import math

import maya.cmds as cmds
import maya.api.OpenMaya as om


KINDS = ("ball_arm", "ball_leg", "hinge_flex", "hinge_world", "hinge_curl")

WORLD_DIRECTIONS = {
    "up": om.MVector(0, 1, 0),
    "down": om.MVector(0, -1, 0),
    "front": om.MVector(0, 0, 1),
    "back": om.MVector(0, 0, -1),
}

# Corrective guide display color (overrideColor index: pink).
GUIDE_COLOR = 9


def _project(vector, aim):
    """'vector' without its component along 'aim' (unit), normalized, or None when (almost) parallel."""

    projected = vector - aim * (vector * aim)

    return projected.normal() if projected.length() > 1e-3 else None


def direction_vector(kind, direction, aim, up, position, flex=None, invert=False):

    """
    Unit world direction (MVector, perpendicular to 'aim') a corrective of 'kind' / 'direction' points to
    around a joint (see KINDS). aim / up: joint world axes, position: joint world position, flex: world
    vector from the joint toward its parent joint (hinge_flex), invert: flips hinge_curl.
    """

    aim = om.MVector(aim).normal()
    up = _project(om.MVector(up), aim) or _project(om.MVector(0, 1, 0), aim) or _project(om.MVector(0, 0, 1), aim)

    # +rotation around 'up' swings the aim toward 'side' (right hand rule).
    side = (up ^ aim).normal()

    if kind == "hinge_curl":
        vector = -side if invert else side
        return vector if direction == "in" else -vector

    if kind == "hinge_flex":
        reference = _project(om.MVector(flex), aim) if flex is not None else None
        reference = reference or _project(WORLD_DIRECTIONS["front"], aim) or side
        vector = side if side * reference >= 0.0 else -side
        return vector if direction == "in" else -vector

    position = om.MVector(position)
    lateral = om.MVector(1.0 if position.x >= -1e-4 else -1.0, 0.0, 0.0)

    if direction in WORLD_DIRECTIONS:
        reference = WORLD_DIRECTIONS[direction]
    elif kind == "ball_arm":
        reference = WORLD_DIRECTIONS["front"] if direction == "in" else WORLD_DIRECTIONS["back"]
    else:
        reference = -lateral if direction == "in" else lateral

    if kind == "hinge_world":
        dot = side * reference
        if abs(dot) > 1e-3:
            return side if dot > 0.0 else -side

    # Reference along the bone (ex: up / down on a vertical arm): a signed second reference, so opposite directions
    # never collapse (up = away from the body, down = toward it; front / back = world up / down; in / out = front / back).
    fallback = {
        "up": lateral, "down": -lateral,
        "front": WORLD_DIRECTIONS["up"], "back": WORLD_DIRECTIONS["down"],
        "in": WORLD_DIRECTIONS["front"], "out": WORLD_DIRECTIONS["back"],
    }.get(direction)

    vector = _project(reference, aim) or (_project(fallback, aim) if fallback is not None else None)

    if vector is None:
        vector = -side if direction in ("down", "back", "out") else side

    return vector


def pose_vector(aim, direction, angle):
    """World unit vector of 'aim' swung toward 'direction' (perpendicular unit) by 'angle' degrees."""

    radians = math.radians(angle)

    return (om.MVector(aim).normal() * math.cos(radians) + om.MVector(direction).normal() * math.sin(radians)).normal()


def chain_frame(positions, index, guide_matrix=None):

    """
    (aim, up) world MVectors of joint 'index' of a guide chain ('positions': world points): aim toward the next
    guide (last one: from the previous), up = chain plane normal ((middle - first) ^ (last - middle), as the
    'Chain Plane' joint orientation), else the guide Y axis ('guide_matrix', 16 floats), else world Y.
    """

    points = [om.MVector(point) for point in positions]

    if index + 1 < len(points):
        aim = points[index + 1] - points[index]
    elif index > 0:
        aim = points[index] - points[index - 1]
    else:
        aim = om.MVector(1, 0, 0)

    aim = aim.normal() if aim.length() > 1e-6 else om.MVector(1, 0, 0)

    up = None

    if len(points) >= 3:
        first, middle, last = points[0], points[len(points) // 2], points[-1]
        normal = (middle - first) ^ (last - middle)

        if normal.length() > 1e-3 * (middle - first).length() * (last - middle).length():
            up = _project(normal.normal(), aim)

    if up is None and guide_matrix:
        up = _project(om.MVector(guide_matrix[4:7]), aim)

    return aim, up or _project(om.MVector(0, 1, 0), aim) or _project(om.MVector(0, 0, 1), aim)


def frame_matrix(position, aim, direction):

    """World matrix (16 floats): X = aim, Y = direction (made perpendicular), Z = X ^ Y, at 'position'."""

    x = om.MVector(aim).normal()
    y = _project(om.MVector(direction), x) or _project(om.MVector(0, 1, 0), x) or _project(om.MVector(0, 0, 1), x)
    z = (x ^ y).normal()

    return [x.x, x.y, x.z, 0.0, y.x, y.y, y.z, 0.0, z.x, z.y, z.z, 0.0, position[0], position[1], position[2], 1.0]


def add_guide_shape(node, size=0.6, color=GUIDE_COLOR):

    """
    Corrective guide shapes on the transform 'node': a diamond (octahedron, half size 'size') and a pin along
    its local +Y (the corrective direction), 'color' override. Returns the shapes.
    """

    s = float(size)

    px, nx, py, ny, pz, nz = (s, 0, 0), (-s, 0, 0), (0, s, 0), (0, -s, 0), (0, 0, s), (0, 0, -s)

    # One path over the 12 edges of the octahedron.
    diamond = [px, py, nx, ny, px, pz, nx, nz, px, py, pz, ny, nz, py]
    pin = [(0, 0, 0), (0, s * 2.5, 0)]

    shapes = []

    for index, points in enumerate((diamond, pin)):

        curve = cmds.curve(degree=1, point=points)
        shape = cmds.listRelatives(curve, shapes=True)[0]

        shape = cmds.parent(shape, node, shape=True, relative=True)[0]
        cmds.delete(curve)

        shape = cmds.rename(shape, f"{node.split('|')[-1]}Shape{index + 1}" if index else f"{node.split('|')[-1]}Shape")

        cmds.setAttr(f"{shape}.overrideEnabled", 1)
        cmds.setAttr(f"{shape}.overrideColor", color)

        shapes.append(shape)

    return shapes
