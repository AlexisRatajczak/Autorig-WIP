# ====================================================================================================================
# GUIDE UTILITIES
# ====================================================================================================================
#
#   Scene queries / edits on the RIG_DATA and GUIDE_DATA network nodes and their guides (used by the Rig UI).
#   A module ('*_GUIDE_DATA') is linked to its rig by  module.message -> '*_RIG_DATA'.rigData[i].
#
#   RIG DATA
#       list_rig_data()                                 - '*_RIG_DATA' network nodes, sorted
#       rig_name(rig_data)                              - rigName attribute
#       list_modules(rig_data)                          - modules of a rig data (every '*_GUIDE_DATA' when None)
#       rig_data_plugs(module)                          - '*_RIG_DATA.rigData[i]' plugs fed by the module
#       connected_rig_data(module)                      - RIG_DATA nodes of a module
#       move_to_rig_data(modules, target)               - reconnect modules to another rig data (None = disconnect)
#       delete_rig_data(rig_data, with_modules)         - delete a rig data (and its modules)
#   MODULES
#       get_attribute(node, attr, as_string)            - attribute value, None when missing
#       root_guide(module)                              - root guide of a module, or None
#       root_or_module(module)                          - root guide, else the module itself
#       module_parents(modules)                         - {module: parent module} from the scene hierarchy
#       module_guides(module, roots_only)               - root + guides[] + '*_PIVOT' guides
#       guide_modules(guides)                           - modules owning guides
#   GUIDES
#       guide_shapes(guides)                            - display shapes of guides
#       selected_guides()                               - selected transforms that are guides
#       set_draw_on_top(guides, state)                  - alwaysDrawOnTop on the guide shapes
#       scale_guide_shapes(guides, factor)              - scale the guide shapes around each guide
#
# ====================================================================================================================

import maya.cmds as cmds


GUIDE_SHAPE_TYPES = ("nurbsCurve", "nurbsSurface", "locator")


def _connected(plug, full=False, node_type=None):
    kwargs = {"type": node_type} if node_type else {}

    return cmds.listConnections(plug, source=True, destination=False, fullNodeName=full, **kwargs) or []


def _has_attr(node, attr):
    return bool(node) and cmds.objExists(node) and cmds.attributeQuery(attr, node=node, exists=True)


# --------------------------------------------------
# RIG DATA
# --------------------------------------------------

def list_rig_data():
    return sorted(cmds.ls("*_RIG_DATA", type="network") or [])


def rig_name(rig_data):
    return get_attribute(rig_data, "rigName")


def list_modules(rig_data=None):
    """Modules ('*_GUIDE_DATA') of 'rig_data' (rigData[] connections), every module when None."""

    if rig_data is None:
        return sorted(cmds.ls("*_GUIDE_DATA", type="network") or [])

    if not _has_attr(rig_data, "rigData"):
        return []

    return sorted(set(_connected(f"{rig_data}.rigData")))


def rig_data_plugs(module):
    """'*_RIG_DATA.rigData[i]' plugs fed by the .message of 'module'."""

    plugs = cmds.listConnections(f"{module}.message", source=False, destination=True, plugs=True) or []

    return [
        plug for plug in plugs
        if plug.partition(".")[0].endswith("_RIG_DATA") and plug.partition(".")[2].startswith("rigData")
    ]


def connected_rig_data(module):
    return sorted({plug.partition(".")[0] for plug in rig_data_plugs(module)})


def move_to_rig_data(modules, target):
    """
    Disconnect each module from its RIG_DATA (rigData[i] removed) and connect it to the
    first free rigData[i] of 'target' (None = only disconnect). Returns the moved modules.
    """

    if target and not cmds.objExists(target):
        raise ValueError(f"'{target}' does not exist.")

    if target and not _has_attr(target, "rigData"):
        cmds.addAttr(target, longName="rigData", attributeType="message", multi=True)

    moved = []

    for module in modules:

        if not cmds.objExists(module):
            continue

        for plug in rig_data_plugs(module):
            cmds.disconnectAttr(f"{module}.message", plug)
            cmds.removeMultiInstance(plug, b=True)

        if target:
            used = set(cmds.getAttr(f"{target}.rigData", multiIndices=True) or [])
            index = 0

            while index in used:
                index += 1

            cmds.connectAttr(f"{module}.message", f"{target}.rigData[{index}]", force=True)

        moved.append(module)

    return moved


def delete_rig_data(rig_data, with_modules=False):
    """Delete 'rig_data', and its modules (guides.delete()) with 'with_modules'. Returns the deleted modules."""

    from ..autorig.modules import registry

    deleted = []

    if with_modules:
        for module in list_modules(rig_data):

            if not cmds.objExists(module):
                continue

            instance = registry.load_guide(module)

            if instance:
                instance.delete()
            else:
                cmds.delete(module)

            deleted.append(module)

    if cmds.objExists(rig_data):
        cmds.delete(rig_data)

    return deleted


# --------------------------------------------------
# MODULES
# --------------------------------------------------

def get_attribute(node, attr, as_string=False):
    """Value of 'node.attr', None when the node / attribute is missing."""

    if not node or not cmds.objExists(f"{node}.{attr}"):
        return None

    try:
        return cmds.getAttr(f"{node}.{attr}", asString=True) if as_string else cmds.getAttr(f"{node}.{attr}")
    except Exception:
        return None


def root_guide(module):
    if not _has_attr(module, "rootGuide"):
        return None

    roots = _connected(f"{module}.rootGuide")
    return roots[0] if roots else None


def root_or_module(module):
    return root_guide(module) or module


def module_parents(modules):
    """
    {module: parent module} from the scene hierarchy, for the listed modules. Few Maya
    queries per module (its guides, full paths), then the DAG ancestors of each root
    guide are walked on the path strings only: the first ancestor owned by another
    listed module is the parent. Falls back on the '.parent' connection.
    """

    owners = {}
    roots = {}

    for module in modules:

        root = _connected(f"{module}.rootGuide", full=True) if _has_attr(module, "rootGuide") else []

        if root:
            roots[module] = root[0]
            owners[root[0]] = module

        if _has_attr(module, "guides"):
            for guide in _connected(f"{module}.guides", full=True):
                owners.setdefault(guide, module)

    parents = {}

    for module in modules:

        root = roots.get(module)

        if root:
            parts = root.split("|")

            for depth in range(len(parts) - 1, 0, -1):
                owner = owners.get("|".join(parts[:depth]))

                if owner and owner != module:
                    parents[module] = owner
                    break

        if module in parents:
            continue

        if _has_attr(module, "parent"):
            linked = _connected(f"{module}.parent")

            if linked and linked[0] != module and linked[0] in modules:
                parents[module] = linked[0]

    # A loop (mixed DAG / '.parent' links) would hide its modules: cut it.
    for module in list(parents):
        seen = {module}
        current = parents.get(module)

        while current:
            if current in seen:
                parents.pop(module, None)
                break

            seen.add(current)
            current = parents.get(current)

    return parents


def module_guides(module, roots_only=False):
    """Root guide, guides[] and pivot guides ('*_PIVOT' message targets) of a module, in order."""

    result = []

    def add(nodes):
        for node in nodes:
            if node not in result:
                result.append(node)

    if _has_attr(module, "rootGuide"):
        add(_connected(f"{module}.rootGuide", node_type="transform"))

    if roots_only:
        return result

    if _has_attr(module, "guides"):
        add(_connected(f"{module}.guides", node_type="transform"))

    for attr in cmds.listAttr(module, userDefined=True) or []:
        if attr in ("rootGuide", "guides", "parent"):
            continue

        try:
            if cmds.getAttr(f"{module}.{attr}", type=True) != "message":
                continue
        except Exception:
            continue

        add(node for node in _connected(f"{module}.{attr}", node_type="transform") if node.endswith("_PIVOT"))

    return result


def guide_modules(guides):
    """Modules owning 'guides' (rootGuide / guides[] / pivot message), each once."""

    result = []

    for guide in guides:
        for plug in cmds.listConnections(f"{guide}.message", source=False, destination=True,
                                         type="network", plugs=True) or []:
            node, _, attr = plug.partition(".")

            # Other modules can target a guide (space switch...): only its own module counts.
            own = attr == "rootGuide" or attr.startswith("guides[") or guide.endswith("_PIVOT")

            if own and node.endswith("_GUIDE_DATA") and node not in result:
                result.append(node)

    return result


# --------------------------------------------------
# GUIDES
# --------------------------------------------------

def guide_shapes(guides):
    """Display shapes of 'guides' (curves, root sphere, pivot locators), intermediates skipped."""

    shapes = []

    for guide in guides:
        for shape in cmds.listRelatives(guide, shapes=True, fullPath=True, noIntermediate=True) or []:
            if cmds.nodeType(shape) in GUIDE_SHAPE_TYPES:
                shapes.append(shape)

    return shapes


def selected_guides():
    """Selected transforms that are guides (rootGuide / guides[] / *_PIVOT of a module)."""

    result = []

    for node in cmds.ls(selection=True, objectsOnly=True) or []:

        if cmds.objectType(node, isAType="shape"):
            node = (cmds.listRelatives(node, parent=True) or [None])[0]

        if not node or not cmds.objectType(node, isAType="transform"):
            continue

        plugs = cmds.listConnections(f"{node}.message", source=False, destination=True, type="network", plugs=True) or []
        is_guide = node.endswith("_PIVOT") or any(
            plug.partition(".")[2] == "rootGuide" or plug.partition(".")[2].startswith("guides[")
            for plug in plugs
        )

        if is_guide and node not in result:
            result.append(node)

    return result


def set_draw_on_top(guides, state):
    """alwaysDrawOnTop on every guide shape. Returns the shape count."""

    shapes = [shape for shape in guide_shapes(guides) if cmds.attributeQuery("alwaysDrawOnTop", node=shape, exists=True)]

    for shape in shapes:
        cmds.setAttr(f"{shape}.alwaysDrawOnTop", bool(state))

    return len(shapes)


def scale_guide_shapes(guides, factor):
    """
    Scale the shapes of each guide around the guide itself (the transform is untouched):
    CVs of the curves / sphere, localScale of the locators. Returns the guide count.
    """

    done = 0

    for guide in guides:

        components = []
        pivot = cmds.xform(guide, query=True, worldSpace=True, rotatePivot=True)

        for shape in guide_shapes([guide]):
            shape_type = cmds.nodeType(shape)

            if shape_type == "nurbsCurve":
                components.append(f"{shape}.cv[*]")
            elif shape_type == "nurbsSurface":
                components.append(f"{shape}.cv[*][*]")
            elif shape_type == "locator":
                scale = cmds.getAttr(f"{shape}.localScale")[0]
                cmds.setAttr(f"{shape}.localScale", *(value * factor for value in scale))

        if components:
            cmds.scale(factor, factor, factor, components, relative=True, pivot=pivot)

        done += 1

    return done
